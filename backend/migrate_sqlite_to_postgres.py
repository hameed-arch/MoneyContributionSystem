"""
Safe SQLite -> PostgreSQL (Supabase) Data Migration Utility
----------------------------------------------------------
This script NEVER runs automatically and NEVER modifies or deletes SQLite files.
It transfers existing records from a chosen SQLite database file into a PostgreSQL
database while preserving primary keys (IDs), foreign key relationships, and
PostgreSQL auto-increment sequences.

Usage:
  1. Take a backup of your SQLite DB first.
  2. Set DATABASE_URL in backend/.env (or environment) to your PostgreSQL URL.
  3. Run:
     python migrate_sqlite_to_postgres.py --sqlite-path trust.db
"""

import argparse
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

import models


def normalize_pg_url(url: str) -> str:
    url = url.strip()
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    return url


def migrate_data(sqlite_path: Path, pg_url: str, skip_prompt: bool = False) -> None:
    if not sqlite_path.exists():
        print(f"ERROR: SQLite file not found: {sqlite_path}")
        sys.exit(1)

    pg_url = normalize_pg_url(pg_url)
    if not pg_url.startswith("postgresql://"):
        print("ERROR: Target DATABASE_URL must be a postgresql:// connection string.")
        sys.exit(1)

    sqlite_engine = create_engine(
        f"sqlite:///{sqlite_path.resolve().as_posix()}",
        connect_args={"check_same_thread": False},
    )
    pg_connect_args = {}
    if "sslmode=" not in pg_url and "localhost" not in pg_url and "127.0.0.1" not in pg_url:
        pg_connect_args["sslmode"] = "require"
    pg_engine = create_engine(pg_url, connect_args=pg_connect_args, pool_pre_ping=True)

    # Ensure target tables exist
    models.Base.metadata.create_all(bind=pg_engine)

    SrcSession = sessionmaker(bind=sqlite_engine)
    DstSession = sessionmaker(bind=pg_engine)

    src = SrcSession()
    dst = DstSession()

    try:
        src_members = src.query(models.Member).order_by(models.Member.id.asc()).all()
        src_contribs = src.query(models.Contribution).order_by(models.Contribution.id.asc()).all()
        src_selavu = src.query(models.Selavu).order_by(models.Selavu.id.asc()).all()
        src_other = src.query(models.OtherIncome).order_by(models.OtherIncome.id.asc()).all()
        src_settings = src.query(models.TrustSettings).all()

        print("\n--- Source SQLite Summary ---")
        print(f"Source file      : {sqlite_path}")
        print(f"Members          : {len(src_members)}")
        print(f"Contributions    : {len(src_contribs)}")
        print(f"Selavu           : {len(src_selavu)}")
        print(f"Other Income     : {len(src_other)}")
        print(f"Trust Settings   : {len(src_settings)}")

        existing_dst_members = dst.query(models.Member).count()
        existing_dst_contribs = dst.query(models.Contribution).count()
        if existing_dst_members > 0 or existing_dst_contribs > 0:
            print(
                f"\nERROR: Target PostgreSQL database is NOT empty "
                f"(members={existing_dst_members}, contributions={existing_dst_contribs}).\n"
                "Aborting migration to prevent overwriting or ID collisions."
            )
            sys.exit(1)

        if not skip_prompt:
            ans = input("\nProceed with copying these records to PostgreSQL? Type 'YES' to confirm: ").strip()
            if ans != "YES":
                print("Migration cancelled by user. No changes were made.")
                return

        for m in src_members:
            dst.add(models.Member(
                id=m.id,
                member_code=m.member_code,
                name=m.name,
                phone=m.phone,
                status=m.status or "Active",
                removal_reason=m.removal_reason,
                removed_at=m.removed_at,
                created_at=m.created_at,
            ))
        dst.flush()

        for c in src_contribs:
            yr = c.year
            if yr is None and c.payment_date and len(c.payment_date) >= 4 and c.payment_date[:4].isdigit():
                yr = int(c.payment_date[:4])
            dst.add(models.Contribution(
                id=c.id,
                member_id=c.member_id,
                month=c.month,
                year=yr or 2026,
                amount=c.amount,
                payment_date=c.payment_date,
                payment_mode=c.payment_mode,
                transaction_id=c.transaction_id,
                created_at=c.created_at,
            ))

        for s in src_selavu:
            dst.add(models.Selavu(
                id=s.id,
                date=s.date,
                month=s.month,
                year=s.year,
                recipient_name=s.recipient_name,
                phone=s.phone,
                reason=s.reason,
                amount=s.amount,
                payment_mode=s.payment_mode,
                reference_number=s.reference_number,
                notes=s.notes,
                created_at=s.created_at,
            ))

        for o in src_other:
            dst.add(models.OtherIncome(
                id=o.id,
                donor_name=o.donor_name,
                amount=o.amount,
                date=o.date,
                month=o.month,
                year=o.year,
                notes=o.notes,
                created_at=o.created_at,
            ))

        for st in src_settings:
            dst.merge(models.TrustSettings(key=st.key, value=st.value))

        dst.commit()

        # Reset PostgreSQL sequences so future inserts continue from MAX(id) + 1
        with pg_engine.begin() as conn:
            for table in ("members", "contributions", "selavu", "other_incomes"):
                conn.execute(text(
                    f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                    f"COALESCE((SELECT MAX(id) FROM {table}), 1), "
                    f"(SELECT COUNT(*) > 0 FROM {table}))"
                ))

        print("\nMigration completed successfully! All IDs, relationships, and sequences preserved.")
    except Exception as exc:
        dst.rollback()
        print(f"\nMigration failed (rolled back safely): {exc}")
        sys.exit(1)
    finally:
        src.close()
        dst.close()


if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent
    load_dotenv(base_dir / ".env")

    parser = argparse.ArgumentParser(description="Safely migrate SQLite data to PostgreSQL (Supabase).")
    parser.add_argument(
        "--sqlite-path",
        default=str(base_dir / "trust.db"),
        help="Path to source SQLite .db file (default: backend/trust.db)",
    )
    parser.add_argument(
        "--target-url",
        default=os.getenv("DATABASE_URL", ""),
        help="Target PostgreSQL connection URL (defaults to DATABASE_URL env var)",
    )
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Skip interactive confirmation prompt",
    )
    args = parser.parse_args()

    if not args.target_url:
        print("ERROR: Provide --target-url or set DATABASE_URL in environment / backend/.env")
        sys.exit(1)

    migrate_data(Path(args.sqlite_path), args.target_url, skip_prompt=args.confirm)
