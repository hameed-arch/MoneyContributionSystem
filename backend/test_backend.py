"""
Unit & Integration test script testing database, CRUD, and API handlers directly.
"""

from database import SessionLocal
import schemas
import crud
import main

def test_full_flow():
    db = SessionLocal()
    try:
        # 1. Members
        members = crud.get_members(db)
        print(f"Initial members count: {len(members)}")
        assert isinstance(members, list)

        # Create member with manual member_code
        new_m = crud.create_member(db, schemas.MemberCreate(
            member_code="ARF-TEST-001",
            name="Self Service Donor",
            phone="9998887772"
        ))
        print(f"Created member ID: {new_m.id}, Code: {new_m.member_code}, Name: {new_m.name}")
        assert new_m.id is not None
        assert new_m.member_code == "ARF-TEST-001"
        assert new_m.status == "Active"

        # 2. Member self-service contribution with bill / UPI reference
        contrib = crud.create_contribution(db, schemas.ContributionCreate(
            member_id=new_m.id,
            month="December",
            amount=1500.0,
            payment_date="2026-12-01",
            payment_mode="UPI (Google Pay / PhonePe)",
            transaction_id="UPI-987654321012"
        ))
        print(f"Created contribution ID: {contrib.id}, Amount: {contrib.amount}, Ref: {contrib.transaction_id}")
        assert contrib.transaction_id == "UPI-987654321012"
        assert contrib.payment_mode == "UPI (Google Pay / PhonePe)"

        # 3. Duplicate check: same member + same month + same year
        dup = crud.get_contribution_by_member_and_month(db, member_id=new_m.id, month="December", year=2026)
        assert dup is not None
        print(f"Duplicate protection query successfully identified existing record: ID {dup.id}")

        # 3b. Soft-remove member with reason and verify member_code + contribution preserved
        removed = crud.remove_member(db, new_m.id, "Moved out of town")
        assert removed.status == "Removed"
        assert removed.removal_reason == "Moved out of town"
        assert removed.removed_at is not None
        assert crud.get_member_by_code(db, "arf-test-001") is not None
        assert crud.get_contribution(db, contrib.id) is not None
        active_members = crud.get_members(db, active_only=True)
        assert all(m.id != new_m.id for m in active_members)

        # Reactivate with same member_code
        reactivated = crud.reactivate_member(db, new_m.id)
        assert reactivated.status == "Active"
        assert reactivated.member_code == "ARF-TEST-001"

        # 4. Dashboard Stats
        stats = crud.get_dashboard_stats(db)
        print(f"Dashboard Stats: total_members={stats.total_members}, total_contributions={stats.total_contributions}, payments_recorded={stats.payments_recorded}")

        # 4b. Selavu CRUD & Summary
        selavu_item = crud.create_selavu(db, schemas.SelavuCreate(
            date="2026-12-02",
            recipient_name="Test Medical Help",
            phone="9876500000",
            reason="medical",
            amount=500.0,
            payment_mode="Cash",
            reference_number="BILL-101",
            notes="Medicine support"
        ))
        assert selavu_item.id is not None
        assert selavu_item.month == "December"
        assert selavu_item.year == 2026
        selavu_summary = crud.get_selavu_summary(db)
        assert selavu_summary.total_selavu >= 500.0
        crud.delete_selavu(db, selavu_item.id)
        print("Selavu CRUD and summary verified!")

        # 4c. Other Income (Donations), Opening Balance & Statements
        other_inc = crud.create_other_income(db, schemas.OtherIncomeCreate(
            donor_name="Test Well-Wisher",
            amount=1000.0,
            date="2026-12-03",
            notes="General donation"
        ))
        assert other_inc.id is not None
        prev_ob = crud.get_opening_balance(db)
        crud.set_opening_balance(db, 5000.0)
        stmt = crud.get_statements(db, selected_year=2026)
        assert stmt.opening_balance == 5000.0
        assert len(stmt.monthly_summary) == 12
        crud.set_opening_balance(db, prev_ob)
        crud.delete_other_income(db, other_inc.id)
        print("Other Income, Opening Balance & Statements verified!")

        # 5. Excel Export with Member Code, Other Income, Selavu & Statement sheets
        all_contribs = crud.get_contributions(db)
        all_other = crud.get_other_incomes(db)
        all_selavus = crud.get_selavu_list(db)
        stmt_for_excel = crud.get_statements(db)
        excel_stream = main.generate_contributions_excel(
            all_contribs,
            other_incomes=all_other,
            selavus=all_selavus,
            statement=stmt_for_excel,
        )
        excel_bytes = excel_stream.getvalue()
        assert len(excel_bytes) > 2000
        print(f"Multi-sheet Excel export verified! Generated Excel file size: {len(excel_bytes)} bytes")

        # 6. Cleanup test records directly
        crud.delete_contribution(db, contrib.id)
        db.delete(reactivated)
        db.commit()
        print("Cleanup completed: Test member and contribution removed.")
        print("ALL TESTS PASSED SUCCESSFULLY!")

    finally:
        db.close()

if __name__ == '__main__':
    test_full_flow()
