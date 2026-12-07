"""
CRUD (Create, Read, Update, Delete) operations for SQLite database.
"""

from datetime import datetime
from typing import List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

import models
import schemas


# ==========================================
# Member CRUD Operations
# ==========================================

def get_members(db: Session, active_only: bool = False) -> List[models.Member]:
    """Retrieve members ordered by ID, optionally filtered to Active only."""
    query = db.query(models.Member)
    if active_only:
        query = query.filter(models.Member.status == "Active")
    return query.order_by(models.Member.id.asc()).all()


def get_member(db: Session, member_id: int) -> Optional[models.Member]:
    """Retrieve a single member by their ID."""
    return db.query(models.Member).filter(models.Member.id == member_id).first()


def get_member_by_code(db: Session, member_code: str) -> Optional[models.Member]:
    """Retrieve a member by case-insensitive member_code (checks both Active and Removed)."""
    return db.query(models.Member).filter(
        func.lower(models.Member.member_code) == member_code.strip().lower()
    ).first()


def get_member_by_name(db: Session, name: str) -> Optional[models.Member]:
    """Retrieve a member by case-insensitive name."""
    return db.query(models.Member).filter(
        func.lower(models.Member.name) == name.strip().lower()
    ).first()


def create_member(db: Session, member_data: schemas.MemberCreate) -> models.Member:
    """Create a new member record in the database."""
    db_member = models.Member(
        member_code=member_data.member_code.strip(),
        name=member_data.name.strip(),
        phone=member_data.phone.strip() if member_data.phone else None,
        status="Active"
    )
    db.add(db_member)
    db.commit()
    db.refresh(db_member)
    return db_member


def update_member(db: Session, member_id: int, member_data: schemas.MemberUpdate) -> Optional[models.Member]:
    """Update an existing member's information."""
    db_member = get_member(db, member_id)
    if not db_member:
        return None

    if member_data.member_code is not None:
        db_member.member_code = member_data.member_code.strip()
    if member_data.name is not None:
        db_member.name = member_data.name.strip()
    if member_data.phone is not None:
        db_member.phone = member_data.phone.strip() if member_data.phone else None

    db.commit()
    db.refresh(db_member)
    return db_member


def remove_member(db: Session, member_id: int, reason: str) -> Optional[models.Member]:
    """Soft-remove a member with a reason and date; preserves member and all payments."""
    db_member = get_member(db, member_id)
    if not db_member:
        return None
    db_member.status = "Removed"
    db_member.removal_reason = reason.strip()
    db_member.removed_at = datetime.now().strftime("%Y-%m-%d")
    db.commit()
    db.refresh(db_member)
    return db_member


def reactivate_member(db: Session, member_id: int) -> Optional[models.Member]:
    """Reactivate a previously removed member with their original member_code."""
    db_member = get_member(db, member_id)
    if not db_member:
        return None
    db_member.status = "Active"
    db_member.removal_reason = None
    db_member.removed_at = None
    db.commit()
    db.refresh(db_member)
    return db_member


def delete_member(db: Session, member_id: int) -> bool:
    """Delete a member and all their associated contributions (cascade)."""
    db_member = get_member(db, member_id)
    if not db_member:
        return False
    db.delete(db_member)
    db.commit()
    return True


# ==========================================
# Contribution CRUD Operations
# ==========================================

def get_contributions(
    db: Session,
    member_id: Optional[int] = None,
    month: Optional[str] = None
) -> List[models.Contribution]:
    """
    Retrieve contributions with their associated member loaded.
    Optionally filter by member_id or month.
    """
    query = db.query(models.Contribution).options(joinedload(models.Contribution.member))

    if member_id:
        query = query.filter(models.Contribution.member_id == member_id)
    if month:
        query = query.filter(func.lower(models.Contribution.month) == month.strip().lower())

    return query.order_by(models.Contribution.id.desc()).all()


def get_contribution(db: Session, contribution_id: int) -> Optional[models.Contribution]:
    """Retrieve a single contribution by its ID."""
    return db.query(models.Contribution).options(
        joinedload(models.Contribution.member)
    ).filter(models.Contribution.id == contribution_id).first()


def get_contribution_by_member_and_month(
    db: Session,
    member_id: int,
    month: str,
    year: Optional[int] = None,
    exclude_id: Optional[int] = None
) -> Optional[models.Contribution]:
    """
    Check if a contribution already exists for a specific member and month.
    Used for duplicate payment prevention.
    """
    query = db.query(models.Contribution).filter(
        models.Contribution.member_id == member_id,
        func.lower(models.Contribution.month) == month.strip().lower()
    )
    if year is not None:
        query = query.filter(models.Contribution.year == year)
    if exclude_id is not None:
        query = query.filter(models.Contribution.id != exclude_id)
    return query.first()


def create_contribution(db: Session, contribution_data: schemas.ContributionCreate) -> models.Contribution:
    """Create a new contribution record in the database."""
    year = int(contribution_data.payment_date[:4])
    db_contrib = models.Contribution(
        member_id=contribution_data.member_id,
        month=contribution_data.month.capitalize(),
        year=year,
        amount=contribution_data.amount,
        payment_date=contribution_data.payment_date,
        payment_mode=contribution_data.payment_mode or "UPI / Online",
        transaction_id=contribution_data.transaction_id.strip() if contribution_data.transaction_id else None
    )
    db.add(db_contrib)
    db.commit()
    db.refresh(db_contrib)
    return db_contrib


def update_contribution(
    db: Session,
    contribution_id: int,
    contribution_data: schemas.ContributionUpdate
) -> Optional[models.Contribution]:
    """Update an existing contribution record."""
    db_contrib = get_contribution(db, contribution_id)
    if not db_contrib:
        return None

    if contribution_data.member_id is not None:
        db_contrib.member_id = contribution_data.member_id
    if contribution_data.month is not None:
        db_contrib.month = contribution_data.month.capitalize()
    if contribution_data.amount is not None:
        db_contrib.amount = contribution_data.amount
    if contribution_data.payment_date is not None:
        db_contrib.payment_date = contribution_data.payment_date
        db_contrib.year = int(contribution_data.payment_date[:4])
    if contribution_data.payment_mode is not None:
        db_contrib.payment_mode = contribution_data.payment_mode
    if contribution_data.transaction_id is not None:
        db_contrib.transaction_id = contribution_data.transaction_id.strip() if contribution_data.transaction_id else None

    db.commit()
    db.refresh(db_contrib)
    return db_contrib


def delete_contribution(db: Session, contribution_id: int) -> bool:
    """Delete a contribution record by ID."""
    db_contrib = get_contribution(db, contribution_id)
    if not db_contrib:
        return False
    db.delete(db_contrib)
    db.commit()
    return True


# ==========================================
# Dashboard Statistics
# ==========================================

def get_opening_balance(db: Session) -> float:
    """Get the trust opening balance setting (defaults to 0.0)."""
    row = db.query(models.TrustSettings).filter(models.TrustSettings.key == "opening_balance").first()
    if not row:
        return 0.0
    try:
        return float(row.value)
    except ValueError:
        return 0.0


def set_opening_balance(db: Session, amount: float) -> float:
    """Create or update the trust opening balance setting."""
    row = db.query(models.TrustSettings).filter(models.TrustSettings.key == "opening_balance").first()
    if not row:
        row = models.TrustSettings(key="opening_balance", value=str(float(amount)))
        db.add(row)
    else:
        row.value = str(float(amount))
    db.commit()
    return float(row.value)


# ==========================================
# Other Income (Donations / Varavu) CRUD
# ==========================================

def get_other_incomes(
    db: Session,
    month: Optional[str] = None,
    year: Optional[int] = None,
) -> List[models.OtherIncome]:
    query = db.query(models.OtherIncome)
    if month:
        query = query.filter(func.lower(models.OtherIncome.month) == month.strip().lower())
    if year:
        query = query.filter(models.OtherIncome.year == year)
    return query.order_by(models.OtherIncome.date.desc(), models.OtherIncome.id.desc()).all()


def get_other_income(db: Session, income_id: int) -> Optional[models.OtherIncome]:
    return db.query(models.OtherIncome).filter(models.OtherIncome.id == income_id).first()


def create_other_income(db: Session, data: schemas.OtherIncomeCreate) -> models.OtherIncome:
    month_name, year_val = _month_year_from_date(data.date)
    db_item = models.OtherIncome(
        donor_name=data.donor_name.strip(),
        amount=data.amount,
        date=data.date,
        month=month_name,
        year=year_val,
        notes=data.notes.strip() if data.notes else None,
    )
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item


def update_other_income(db: Session, income_id: int, data: schemas.OtherIncomeUpdate) -> Optional[models.OtherIncome]:
    db_item = get_other_income(db, income_id)
    if not db_item:
        return None
    if data.donor_name is not None:
        db_item.donor_name = data.donor_name.strip()
    if data.amount is not None:
        db_item.amount = data.amount
    if data.date is not None:
        db_item.date = data.date
        db_item.month, db_item.year = _month_year_from_date(data.date)
    if data.notes is not None:
        db_item.notes = data.notes.strip() if data.notes else None
    db.commit()
    db.refresh(db_item)
    return db_item


def delete_other_income(db: Session, income_id: int) -> bool:
    db_item = get_other_income(db, income_id)
    if not db_item:
        return False
    db.delete(db_item)
    db.commit()
    return True


# ==========================================
# Dashboard Statistics & Statements
# ==========================================

MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]
MONTH_TO_NUM = {m.lower(): i + 1 for i, m in enumerate(MONTH_NAMES)}


def get_dashboard_stats(db: Session) -> schemas.DashboardStats:
    """
    Calculate and return overview statistics for the Dashboard:
    - Total Active Members
    - Opening Balance, Total Varavu, Total Selavu, Current Balance
    - Current Month Varavu (Contributions + Other Income), Current Month Selavu, Carried Forward
    """
    total_members = db.query(func.count(models.Member.id)).filter(models.Member.status == "Active").scalar() or 0
    opening_balance = get_opening_balance(db)
    total_contributions = float(db.query(func.sum(models.Contribution.amount)).scalar() or 0.0)
    total_other_income = float(db.query(func.sum(models.OtherIncome.amount)).scalar() or 0.0)
    total_varavu = total_contributions + total_other_income
    total_selavu = float(db.query(func.sum(models.Selavu.amount)).scalar() or 0.0)
    current_balance = opening_balance + total_varavu - total_selavu
    payments_recorded = db.query(func.count(models.Contribution.id)).scalar() or 0

    now = datetime.now()
    current_month_name = now.strftime("%B")
    current_year = now.year

    cur_month_contrib = float(db.query(func.sum(models.Contribution.amount)).filter(
        func.lower(models.Contribution.month) == current_month_name.lower(),
        models.Contribution.year == current_year
    ).scalar() or 0.0)
    cur_month_other = float(db.query(func.sum(models.OtherIncome.amount)).filter(
        func.lower(models.OtherIncome.month) == current_month_name.lower(),
        models.OtherIncome.year == current_year
    ).scalar() or 0.0)
    current_month_collection = cur_month_contrib + cur_month_other

    current_month_selavu = float(db.query(func.sum(models.Selavu.amount)).filter(
        func.lower(models.Selavu.month) == current_month_name.lower(),
        models.Selavu.year == current_year
    ).scalar() or 0.0)

    # Carried forward into current month = opening_balance + (all prior varavu) - (all prior selavu)
    carried_forward = opening_balance + (total_varavu - current_month_collection) - (total_selavu - current_month_selavu)

    return schemas.DashboardStats(
        total_members=int(total_members),
        opening_balance=opening_balance,
        total_contributions=total_contributions,
        total_other_income=total_other_income,
        total_varavu=total_varavu,
        total_selavu=total_selavu,
        current_balance=current_balance,
        current_month_collection=current_month_collection,
        current_month_selavu=current_month_selavu,
        carried_forward=carried_forward,
        payments_recorded=int(payments_recorded),
        current_month_name=current_month_name
    )


def get_statements(db: Session, selected_year: Optional[int] = None) -> schemas.StatementResponse:
    """Build monthly statement for selected_year and yearly statement across all years."""
    opening_balance = get_opening_balance(db)
    current_year = datetime.now().year
    if selected_year is None:
        selected_year = current_year

    contribs = db.query(models.Contribution).all()
    others = db.query(models.OtherIncome).all()
    selavus = db.query(models.Selavu).all()

    years_set = {current_year, selected_year}
    for c in contribs:
        if c.year:
            years_set.add(int(c.year))
    for o in others:
        if o.year:
            years_set.add(int(o.year))
    for s in selavus:
        if s.year:
            years_set.add(int(s.year))
    available_years = sorted(years_set)

    # Yearly breakdown
    yearly_summary: list[schemas.YearlyStatementRow] = []
    running_bal = opening_balance
    opening_for_selected_year = opening_balance

    for yr in available_years:
        if yr == selected_year:
            opening_for_selected_year = running_bal
        yr_contrib = sum(float(c.amount) for c in contribs if c.year == yr)
        yr_other = sum(float(o.amount) for o in others if o.year == yr)
        yr_varavu = yr_contrib + yr_other
        yr_selavu = sum(float(s.amount) for s in selavus if s.year == yr)
        closing_bal = running_bal + yr_varavu - yr_selavu
        yearly_summary.append(schemas.YearlyStatementRow(
            year=yr,
            opening_balance=running_bal,
            varavu_contributions=yr_contrib,
            varavu_other_income=yr_other,
            total_varavu=yr_varavu,
            total_selavu=yr_selavu,
            closing_balance=closing_bal,
        ))
        running_bal = closing_bal

    # Monthly breakdown for selected_year
    monthly_summary: list[schemas.MonthlyStatementRow] = []
    month_running = opening_for_selected_year
    for m_idx, m_name in enumerate(MONTH_NAMES, start=1):
        m_contrib = sum(
            float(c.amount) for c in contribs
            if c.year == selected_year and c.month.strip().lower() == m_name.lower()
        )
        m_other = sum(
            float(o.amount) for o in others
            if o.year == selected_year and o.month.strip().lower() == m_name.lower()
        )
        m_varavu = m_contrib + m_other
        m_selavu = sum(
            float(s.amount) for s in selavus
            if s.year == selected_year and s.month.strip().lower() == m_name.lower()
        )
        m_closing = month_running + m_varavu - m_selavu
        monthly_summary.append(schemas.MonthlyStatementRow(
            month=m_name,
            month_number=m_idx,
            opening_balance=month_running,
            varavu_contributions=m_contrib,
            varavu_other_income=m_other,
            total_varavu=m_varavu,
            total_selavu=m_selavu,
            closing_balance=m_closing,
        ))
        month_running = m_closing

    return schemas.StatementResponse(
        opening_balance=opening_balance,
        selected_year=selected_year,
        available_years=available_years,
        monthly_summary=monthly_summary,
        yearly_summary=yearly_summary,
    )


# ==========================================
# Selavu (Money Given Out) CRUD Operations
# ==========================================

def _month_year_from_date(date_str: str) -> tuple[str, int]:
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    return dt.strftime("%B"), dt.year


def get_selavu_list(
    db: Session,
    month: Optional[str] = None,
    year: Optional[int] = None,
) -> List[models.Selavu]:
    """Retrieve Selavu records ordered by date descending, optionally filtered by month/year."""
    query = db.query(models.Selavu)
    if month:
        query = query.filter(func.lower(models.Selavu.month) == month.strip().lower())
    if year:
        query = query.filter(models.Selavu.year == year)
    return query.order_by(models.Selavu.date.desc(), models.Selavu.id.desc()).all()


def get_selavu(db: Session, selavu_id: int) -> Optional[models.Selavu]:
    """Retrieve a single Selavu record by ID."""
    return db.query(models.Selavu).filter(models.Selavu.id == selavu_id).first()


def create_selavu(db: Session, data: schemas.SelavuCreate) -> models.Selavu:
    """Create a new Selavu (payout) record."""
    month_name, year_val = _month_year_from_date(data.date)
    db_item = models.Selavu(
        date=data.date,
        month=month_name,
        year=year_val,
        recipient_name=data.recipient_name.strip(),
        phone=data.phone.strip() if data.phone else None,
        reason=data.reason.strip().lower(),
        amount=data.amount,
        payment_mode=data.payment_mode or "Cash",
        reference_number=data.reference_number.strip() if data.reference_number else None,
        notes=data.notes.strip() if data.notes else None,
    )
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item


def update_selavu(db: Session, selavu_id: int, data: schemas.SelavuUpdate) -> Optional[models.Selavu]:
    """Update an existing Selavu record."""
    db_item = get_selavu(db, selavu_id)
    if not db_item:
        return None

    if data.date is not None:
        db_item.date = data.date
        db_item.month, db_item.year = _month_year_from_date(data.date)
    if data.recipient_name is not None:
        db_item.recipient_name = data.recipient_name.strip()
    if data.phone is not None:
        db_item.phone = data.phone.strip() if data.phone else None
    if data.reason is not None:
        db_item.reason = data.reason.strip().lower()
    if data.amount is not None:
        db_item.amount = data.amount
    if data.payment_mode is not None:
        db_item.payment_mode = data.payment_mode
    if data.reference_number is not None:
        db_item.reference_number = data.reference_number.strip() if data.reference_number else None
    if data.notes is not None:
        db_item.notes = data.notes.strip() if data.notes else None

    db.commit()
    db.refresh(db_item)
    return db_item


def delete_selavu(db: Session, selavu_id: int) -> bool:
    """Delete a Selavu record by ID."""
    db_item = get_selavu(db, selavu_id)
    if not db_item:
        return False
    db.delete(db_item)
    db.commit()
    return True


def get_selavu_summary(db: Session) -> schemas.SelavuSummary:
    """Return total Selavu, current month Selavu, and current available trust balance."""
    total_selavu = db.query(func.sum(models.Selavu.amount)).scalar() or 0.0
    records_count = db.query(func.count(models.Selavu.id)).scalar() or 0
    now = datetime.now()
    current_month_name = now.strftime("%B")
    current_year = now.year

    current_month_selavu = db.query(func.sum(models.Selavu.amount)).filter(
        func.lower(models.Selavu.month) == current_month_name.lower(),
        models.Selavu.year == current_year
    ).scalar() or 0.0

    opening_balance = get_opening_balance(db)
    total_contributions = db.query(func.sum(models.Contribution.amount)).scalar() or 0.0
    total_other_income = db.query(func.sum(models.OtherIncome.amount)).scalar() or 0.0
    available_balance = opening_balance + float(total_contributions) + float(total_other_income) - float(total_selavu)

    return schemas.SelavuSummary(
        total_selavu=float(total_selavu),
        current_month_selavu=float(current_month_selavu),
        current_month_name=current_month_name,
        available_balance=available_balance,
        records_count=int(records_count)
    )

