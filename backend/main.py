"""
FastAPI application for Trust Monthly Contribution Management System.
Provides RESTful APIs for Members, Contributions, Dashboard, and Excel Export.
"""

import os
from contextlib import asynccontextmanager
from typing import List, Optional
from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy import inspect, text

import models
import schemas
import crud
from database import engine, get_db, SessionLocal
from excel_export import generate_contributions_excel

# Create database tables on startup (SQLite or PostgreSQL)
models.Base.metadata.create_all(bind=engine)


# Cross-database schema check & column migration (works on both SQLite and PostgreSQL)
def migrate_columns():
    try:
        inspector = inspect(engine)
        table_names = set(inspector.get_table_names())

        with engine.begin() as conn:
            if "members" in table_names:
                m_columns = {col["name"] for col in inspector.get_columns("members")}
                if "member_code" not in m_columns:
                    conn.execute(text("ALTER TABLE members ADD COLUMN member_code VARCHAR(50)"))
                if "status" not in m_columns:
                    conn.execute(text("ALTER TABLE members ADD COLUMN status VARCHAR(20) DEFAULT 'Active'"))
                if "removal_reason" not in m_columns:
                    conn.execute(text("ALTER TABLE members ADD COLUMN removal_reason VARCHAR(500)"))
                if "removed_at" not in m_columns:
                    conn.execute(text("ALTER TABLE members ADD COLUMN removed_at VARCHAR(20)"))
                conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_members_member_code ON members (member_code)"))
                conn.execute(text("UPDATE members SET status = 'Active' WHERE status IS NULL"))

            if "contributions" in table_names:
                c_columns = {col["name"] for col in inspector.get_columns("contributions")}
                if "payment_mode" not in c_columns:
                    conn.execute(text("ALTER TABLE contributions ADD COLUMN payment_mode VARCHAR(50) DEFAULT 'UPI / Online'"))
                if "transaction_id" not in c_columns:
                    conn.execute(text("ALTER TABLE contributions ADD COLUMN transaction_id VARCHAR(100)"))
                if "year" not in c_columns:
                    conn.execute(text("ALTER TABLE contributions ADD COLUMN year INTEGER"))

        # Backfill missing year values using ORM (database-agnostic)
        db = SessionLocal()
        try:
            missing_year_rows = db.query(models.Contribution).filter(models.Contribution.year.is_(None)).all()
            if missing_year_rows:
                fallback_year = datetime.now().year
                for row in missing_year_rows:
                    dt_str = (row.payment_date or "").strip()
                    if len(dt_str) >= 4 and dt_str[:4].isdigit():
                        row.year = int(dt_str[:4])
                    else:
                        row.year = fallback_year
                db.commit()
        finally:
            db.close()
    except Exception as e:
        print("Migration notice:", e)


migrate_columns()

@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Application startup/shutdown lifecycle (no sample data auto-seeding)."""
    yield


app = FastAPI(
    lifespan=lifespan,
    title="Trust Monthly Contribution Management System API",
    description="Clean, beginner-friendly REST API for managing trust members, monthly payments, and Excel exports.",
    version="1.0.0"
)

# ----------------------------------------------------
# CORS Configuration
# ----------------------------------------------------
# Supports local Angular dev servers and production Vercel frontend via FRONTEND_URL
def _build_cors_origins() -> List[str]:
    origins = [
        "http://localhost:4200",
        "http://127.0.0.1:4200",
    ]
    for env_key in ("FRONTEND_URL", "ALLOWED_ORIGINS"):
        raw = os.getenv(env_key, "").strip()
        if not raw:
            continue
        for item in raw.split(","):
            clean = item.strip().rstrip("/")
            if clean and clean not in origins:
                origins.append(clean)
    return origins


allowed_origins = _build_cors_origins()
use_wildcard = "*" in allowed_origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if use_wildcard else allowed_origins,
    allow_credentials=not use_wildcard,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ----------------------------------------------------
# Safety: No sample members are auto-added on empty DB
# ----------------------------------------------------


@app.get("/", include_in_schema=False)
def root_redirect():
    """Redirect root path to interactive Swagger documentation."""
    return RedirectResponse(url="/docs")


@app.get("/api/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)):
    """Health check endpoint for Render & database connectivity."""
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": engine.dialect.name}


# ====================================================
# Member REST APIs
# ====================================================

@app.post(
    "/api/members",
    response_model=schemas.MemberResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new member",
    tags=["Members"]
)
def create_member(member: schemas.MemberCreate, db: Session = Depends(get_db)):
    """Add a new member to the trust with a unique member_code."""
    if crud.get_member_by_code(db=db, member_code=member.member_code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f'Member code "{member.member_code}" is already in use and cannot be reused.'
        )
    if crud.get_member_by_name(db=db, name=member.name):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f'A member named "{member.name}" already exists.'
        )
    return crud.create_member(db=db, member_data=member)


@app.get(
    "/api/members",
    response_model=List[schemas.MemberResponse],
    summary="Get members",
    tags=["Members"]
)
def get_members(
    active_only: bool = Query(False, description="Set true to return only Active members"),
    db: Session = Depends(get_db)
):
    """Retrieve registered trust members."""
    return crud.get_members(db=db, active_only=active_only)


@app.get(
    "/api/members/{member_id}",
    response_model=schemas.MemberResponse,
    summary="Get one member by ID",
    tags=["Members"]
)
def get_member(member_id: int, db: Session = Depends(get_db)):
    """Retrieve details of a single member by their ID."""
    db_member = crud.get_member(db=db, member_id=member_id)
    if not db_member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Member with ID {member_id} not found."
        )
    return db_member


@app.put(
    "/api/members/{member_id}",
    response_model=schemas.MemberResponse,
    summary="Update a member",
    tags=["Members"]
)
def update_member(member_id: int, member: schemas.MemberUpdate, db: Session = Depends(get_db)):
    """Update member_code, name, or phone number of an existing member."""
    if member.member_code:
        same_code = crud.get_member_by_code(db=db, member_code=member.member_code)
        if same_code and same_code.id != member_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f'Member code "{member.member_code}" is already in use and cannot be reused.'
            )
    if member.name:
        same_name = crud.get_member_by_name(db=db, name=member.name)
        if same_name and same_name.id != member_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f'A member named "{member.name}" already exists.'
            )
    updated = crud.update_member(db=db, member_id=member_id, member_data=member)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Member with ID {member_id} not found."
        )
    return updated


@app.post(
    "/api/members/{member_id}/remove",
    response_model=schemas.MemberResponse,
    summary="Remove a member with reason",
    tags=["Members"]
)
def remove_member(member_id: int, req: schemas.MemberRemoveRequest, db: Session = Depends(get_db)):
    """Mark a member as Removed with a reason and date. Never deletes member or payments."""
    updated = crud.remove_member(db=db, member_id=member_id, reason=req.reason)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Member with ID {member_id} not found."
        )
    return updated


@app.post(
    "/api/members/{member_id}/reactivate",
    response_model=schemas.MemberResponse,
    summary="Reactivate a removed member",
    tags=["Members"]
)
def reactivate_member(member_id: int, db: Session = Depends(get_db)):
    """Reactivate a removed member keeping their original member_code."""
    updated = crud.reactivate_member(db=db, member_id=member_id)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Member with ID {member_id} not found."
        )
    return updated


@app.delete(
    "/api/members/{member_id}",
    status_code=status.HTTP_400_BAD_REQUEST,
    summary="Delete member (disabled for safety)",
    tags=["Members"]
)
def delete_member(member_id: int):
    """Hard-deleting members is disabled to preserve payment history."""
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Deleting members is disabled to protect payment history. Use Remove Member with a reason instead."
    )


# ====================================================
# Contribution REST APIs
# ====================================================

@app.post(
    "/api/contributions",
    response_model=schemas.ContributionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a contribution",
    tags=["Contributions"]
)
def create_contribution(contribution: schemas.ContributionCreate, db: Session = Depends(get_db)):
    """
    Record a member's monthly contribution.
    - Validates member exists
    - Prevents duplicate payment for same member and month
    """
    # 1. Validate that member exists and is Active
    member = crud.get_member(db=db, member_id=contribution.member_id)
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Member with ID {contribution.member_id} does not exist."
        )
    if member.status == "Removed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f'Member "{member.name}" is removed. Reactivate the member before recording a payment.'
        )

    # 2. Duplicate payment protection: check if contribution for this month already exists
    year = int(contribution.payment_date[:4])
    existing = crud.get_contribution_by_member_and_month(
        db=db,
        member_id=contribution.member_id,
        month=contribution.month,
        year=year
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Contribution for this member and month already exists."
        )

    # 3. Create record
    new_contrib = crud.create_contribution(db=db, contribution_data=contribution)
    return schemas.ContributionResponse(
        id=new_contrib.id,
        member_id=new_contrib.member_id,
        member_name=member.name,
        member_code=member.member_code,
        month=new_contrib.month,
        year=new_contrib.year,
        amount=new_contrib.amount,
        payment_date=new_contrib.payment_date,
        payment_mode=new_contrib.payment_mode or "UPI / Online",
        transaction_id=new_contrib.transaction_id,
        created_at=new_contrib.created_at
    )


@app.get(
    "/api/contributions",
    response_model=List[schemas.ContributionResponse],
    summary="Get all contributions",
    tags=["Contributions"]
)
def get_contributions(
    member_id: Optional[int] = Query(None, description="Filter by member ID"),
    month: Optional[str] = Query(None, description="Filter by month name"),
    db: Session = Depends(get_db)
):
    """Retrieve contributions, optionally filtered by member ID or month."""
    contributions = crud.get_contributions(db=db, member_id=member_id, month=month)
    result = []
    for c in contributions:
        result.append(
            schemas.ContributionResponse(
                id=c.id,
                member_id=c.member_id,
                member_name=c.member.name if c.member else "Unknown Member",
                member_code=c.member.member_code if c.member else None,
                month=c.month,
                year=c.year,
                amount=c.amount,
                payment_date=c.payment_date,
                payment_mode=c.payment_mode or "UPI / Online",
                transaction_id=c.transaction_id,
                created_at=c.created_at
            )
        )
    return result


@app.get(
    "/api/contributions/{contribution_id}",
    response_model=schemas.ContributionResponse,
    summary="Get one contribution by ID",
    tags=["Contributions"]
)
def get_contribution(contribution_id: int, db: Session = Depends(get_db)):
    """Retrieve single contribution record by ID."""
    c = crud.get_contribution(db=db, contribution_id=contribution_id)
    if not c:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Contribution with ID {contribution_id} not found."
        )
    return schemas.ContributionResponse(
        id=c.id,
        member_id=c.member_id,
        member_name=c.member.name if c.member else "Unknown Member",
        member_code=c.member.member_code if c.member else None,
        month=c.month,
        year=c.year,
        amount=c.amount,
        payment_date=c.payment_date,
        payment_mode=c.payment_mode or "UPI / Online",
        transaction_id=c.transaction_id,
        created_at=c.created_at
    )


@app.put(
    "/api/contributions/{contribution_id}",
    response_model=schemas.ContributionResponse,
    summary="Update a contribution",
    tags=["Contributions"]
)
def update_contribution(
    contribution_id: int,
    contribution: schemas.ContributionUpdate,
    db: Session = Depends(get_db)
):
    """Update an existing contribution record."""
    existing = crud.get_contribution(db=db, contribution_id=contribution_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Contribution with ID {contribution_id} not found."
        )

    target_member_id = contribution.member_id if contribution.member_id is not None else existing.member_id
    target_month = contribution.month if contribution.month is not None else existing.month
    target_year = existing.year
    if contribution.payment_date is not None:
        target_year = int(contribution.payment_date[:4])

    # Check member exists
    member = crud.get_member(db=db, member_id=target_member_id)
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Member with ID {target_member_id} does not exist."
        )

    # Check for duplicate if member or month changed
    dup = crud.get_contribution_by_member_and_month(
        db=db,
        member_id=target_member_id,
        month=target_month,
        year=target_year,
        exclude_id=contribution_id
    )
    if dup:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Contribution for this member and month already exists."
        )

    updated = crud.update_contribution(db=db, contribution_id=contribution_id, contribution_data=contribution)
    return schemas.ContributionResponse(
        id=updated.id,
        member_id=updated.member_id,
        member_name=member.name,
        member_code=member.member_code,
        month=updated.month,
        year=updated.year,
        amount=updated.amount,
        payment_date=updated.payment_date,
        payment_mode=updated.payment_mode or "UPI / Online",
        transaction_id=updated.transaction_id,
        created_at=updated.created_at
    )


@app.delete(
    "/api/contributions/{contribution_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a contribution",
    tags=["Contributions"]
)
def delete_contribution(contribution_id: int, db: Session = Depends(get_db)):
    """Delete a contribution record."""
    deleted = crud.delete_contribution(db=db, contribution_id=contribution_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Contribution with ID {contribution_id} not found."
        )
    return {"message": f"Contribution {contribution_id} deleted successfully."}


# ====================================================
# Dashboard API
# ====================================================

@app.get(
    "/api/dashboard",
    response_model=schemas.DashboardStats,
    summary="Get dashboard statistics",
    tags=["Dashboard"]
)
def get_dashboard(db: Session = Depends(get_db)):
    """
    Return summary statistics:
    - total_members
    - total_contributions
    - current_month_collection
    - payments_recorded
    """
    return crud.get_dashboard_stats(db=db)


# ====================================================
# Selavu (Money Given Out) REST APIs
# ====================================================

@app.get(
    "/api/selavu",
    response_model=List[schemas.SelavuResponse],
    summary="Get all Selavu (payout) records",
    tags=["Selavu"]
)
def get_selavu_list(
    month: Optional[str] = Query(None, description="Filter by month name"),
    year: Optional[int] = Query(None, description="Filter by year"),
    db: Session = Depends(get_db)
):
    """Retrieve all Selavu records, optionally filtered by month or year."""
    return crud.get_selavu_list(db=db, month=month, year=year)


@app.get(
    "/api/selavu/summary",
    response_model=schemas.SelavuSummary,
    summary="Get Selavu totals and available balance",
    tags=["Selavu"]
)
def get_selavu_summary(db: Session = Depends(get_db)):
    """Return overall Selavu, current month Selavu, and available balance."""
    return crud.get_selavu_summary(db=db)


@app.post(
    "/api/selavu",
    response_model=schemas.SelavuResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a Selavu (payout) record",
    tags=["Selavu"]
)
def create_selavu(selavu: schemas.SelavuCreate, db: Session = Depends(get_db)):
    """Record money given out to someone in need."""
    return crud.create_selavu(db=db, data=selavu)


@app.put(
    "/api/selavu/{selavu_id}",
    response_model=schemas.SelavuResponse,
    summary="Update a Selavu record",
    tags=["Selavu"]
)
def update_selavu(selavu_id: int, selavu: schemas.SelavuUpdate, db: Session = Depends(get_db)):
    """Update an existing Selavu record."""
    updated = crud.update_selavu(db=db, selavu_id=selavu_id, data=selavu)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Selavu record with ID {selavu_id} not found."
        )
    return updated


@app.delete(
    "/api/selavu/{selavu_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a Selavu record",
    tags=["Selavu"]
)
def delete_selavu(selavu_id: int, db: Session = Depends(get_db)):
    """Delete a Selavu record."""
    deleted = crud.delete_selavu(db=db, selavu_id=selavu_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Selavu record with ID {selavu_id} not found."
        )
    return {"message": f"Selavu record {selavu_id} deleted successfully."}


# ====================================================
# Other Income (Donations / Varavu) & Settings APIs
# ====================================================

@app.get(
    "/api/other-income",
    response_model=List[schemas.OtherIncomeResponse],
    summary="Get all other income / donation records",
    tags=["Varavu - Other Income"]
)
def get_other_incomes(
    month: Optional[str] = Query(None, description="Filter by month name"),
    year: Optional[int] = Query(None, description="Filter by year"),
    db: Session = Depends(get_db)
):
    return crud.get_other_incomes(db=db, month=month, year=year)


@app.post(
    "/api/other-income",
    response_model=schemas.OtherIncomeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create an other income / donation record",
    tags=["Varavu - Other Income"]
)
def create_other_income(item: schemas.OtherIncomeCreate, db: Session = Depends(get_db)):
    return crud.create_other_income(db=db, data=item)


@app.put(
    "/api/other-income/{income_id}",
    response_model=schemas.OtherIncomeResponse,
    summary="Update an other income / donation record",
    tags=["Varavu - Other Income"]
)
def update_other_income(income_id: int, item: schemas.OtherIncomeUpdate, db: Session = Depends(get_db)):
    updated = crud.update_other_income(db=db, income_id=income_id, data=item)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Other income record with ID {income_id} not found."
        )
    return updated


@app.delete(
    "/api/other-income/{income_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete an other income / donation record",
    tags=["Varavu - Other Income"]
)
def delete_other_income(income_id: int, db: Session = Depends(get_db)):
    deleted = crud.delete_other_income(db=db, income_id=income_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Other income record with ID {income_id} not found."
        )
    return {"message": f"Other income record {income_id} deleted successfully."}


@app.get(
    "/api/settings/opening-balance",
    response_model=schemas.OpeningBalanceSetting,
    summary="Get opening balance",
    tags=["Settings"]
)
def get_opening_balance(db: Session = Depends(get_db)):
    return schemas.OpeningBalanceSetting(opening_balance=crud.get_opening_balance(db=db))


@app.put(
    "/api/settings/opening-balance",
    response_model=schemas.OpeningBalanceSetting,
    summary="Update opening balance",
    tags=["Settings"]
)
def set_opening_balance(setting: schemas.OpeningBalanceSetting, db: Session = Depends(get_db)):
    val = crud.set_opening_balance(db=db, amount=setting.opening_balance)
    return schemas.OpeningBalanceSetting(opening_balance=val)


@app.get(
    "/api/statements",
    response_model=schemas.StatementResponse,
    summary="Get monthly and yearly Varavu/Selavu/Balance statements",
    tags=["Statements"]
)
def get_statements(
    year: Optional[int] = Query(None, description="Year for monthly statement"),
    db: Session = Depends(get_db)
):
    return crud.get_statements(db=db, selected_year=year)


# ====================================================
# Excel Export API
# ====================================================

@app.get(
    "/api/export/excel",
    summary="Export Varavu, Selavu, and Statement to Excel file",
    tags=["Excel Export"]
)
def export_excel(
    year: Optional[int] = Query(None, description="Year for monthly statement sheet"),
    db: Session = Depends(get_db)
):
    """
    Generates an Excel spreadsheet containing:
    - Varavu (Member Contributions)
    - Other Income (Donations)
    - Selavu (Money Given Out)
    - Monthly & Yearly Financial Statement
    """
    contributions = crud.get_contributions(db=db)
    other_incomes = crud.get_other_incomes(db=db)
    selavus = crud.get_selavu_list(db=db)
    statement = crud.get_statements(db=db, selected_year=year)
    excel_stream = generate_contributions_excel(
        contributions=contributions,
        other_incomes=other_incomes,
        selavus=selavus,
        statement=statement,
    )

    filename = f"ar_rauf_trust_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    return StreamingResponse(
        excel_stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        }
    )

