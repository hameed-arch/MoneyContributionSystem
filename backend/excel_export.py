"""
Excel export generator using openpyxl.
Generates a beautifully formatted Excel spreadsheet of monthly contributions.
"""

import io
from datetime import datetime
from typing import List, Optional
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

import models
import schemas


def generate_contributions_excel(
    contributions: List[models.Contribution],
    other_incomes: Optional[List[models.OtherIncome]] = None,
    selavus: Optional[List[models.Selavu]] = None,
    statement: Optional[schemas.StatementResponse] = None,
) -> io.BytesIO:
    """
    Creates an Excel spreadsheet (.xlsx) containing:
    - Sheet 1: Varavu (Member Contributions)
    - Sheet 2: Other Income (Donations)
    - Sheet 3: Selavu (Money Given Out)
    - Sheet 4: Statement (Monthly & Yearly Summary)
    Returns an in-memory BytesIO buffer ready for HTTP streaming/download.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Varavu (Contributions)"

    # Ensure grid lines are visible
    ws.views.sheetView[0].showGridLines = True

    # ----------------------------------------------------
    # Styles Definition
    # ----------------------------------------------------
    title_font = Font(name="Calibri", size=16, bold=True, color="FFFFFF")
    title_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")  # Deep Blue

    subtitle_font = Font(name="Calibri", size=10, italic=True, color="475569")
    subtitle_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")

    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")  # Blue

    data_font = Font(name="Calibri", size=10, color="0F172A")
    zebra_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

    total_font = Font(name="Calibri", size=11, bold=True, color="0F172A")
    total_fill = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")

    thin_border_side = Side(border_style="thin", color="CBD5E1")
    cell_border = Border(
        left=thin_border_side,
        right=thin_border_side,
        top=thin_border_side,
        bottom=thin_border_side
    )
    total_border = Border(
        top=Side(border_style="thin", color="64748B"),
        bottom=Side(border_style="double", color="64748B")
    )

    align_center = Alignment(horizontal="center", vertical="center")
    align_left = Alignment(horizontal="left", vertical="center")
    align_right = Alignment(horizontal="right", vertical="center")

    # ----------------------------------------------------
    # 1. Title Banner (Rows 1 & 2)
    # ----------------------------------------------------
    ws.merge_cells("A1:G1")
    ws["A1"] = "AR-RAUF TRUST — MONTHLY CONTRIBUTION SYSTEM"
    ws["A1"].font = title_font
    ws["A1"].fill = title_fill
    ws["A1"].alignment = align_center
    ws.row_dimensions[1].height = 36

    ws.merge_cells("A2:G2")
    current_time_str = datetime.now().strftime("%d-%b-%Y %I:%M %p")
    ws["A2"] = f"Report Generated On: {current_time_str} | Total Records: {len(contributions)}"
    ws["A2"].font = subtitle_font
    ws["A2"].fill = subtitle_fill
    ws["A2"].alignment = align_center
    ws.row_dimensions[2].height = 20

    # Row 3 is blank spacing
    ws.row_dimensions[3].height = 10

    # ----------------------------------------------------
    # 2. Table Column Headers (Row 4)
    # ----------------------------------------------------
    headers = ["S.No", "Member Code", "Member Name", "Month", "Amount (₹)", "Payment Date", "Mode / Bill Ref"]
    for col_idx, header_text in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=col_idx, value=header_text)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = align_center
        cell.border = cell_border
    ws.row_dimensions[4].height = 28

    # ----------------------------------------------------
    # 3. Data Rows (Row 5 onwards)
    # ----------------------------------------------------
    total_amount = 0.0
    current_row = 5

    for idx, c in enumerate(contributions, start=1):
        member_code = c.member.member_code if (c.member and c.member.member_code) else "-"
        member_name = c.member.name if c.member else "Unknown Member"
        amount_val = float(c.amount)
        total_amount += amount_val

        ref_str = c.payment_mode or "UPI / Online"
        if c.transaction_id:
            ref_str = f"{ref_str} ({c.transaction_id})"

        row_fill = zebra_fill if (idx % 2 == 0) else white_fill

        # S.No
        c_sno = ws.cell(row=current_row, column=1, value=idx)
        c_sno.alignment = align_center

        # Member Code
        c_code = ws.cell(row=current_row, column=2, value=member_code)
        c_code.alignment = align_center

        # Member Name
        c_name = ws.cell(row=current_row, column=3, value=member_name)
        c_name.alignment = align_left

        # Month
        c_month = ws.cell(row=current_row, column=4, value=c.month)
        c_month.alignment = align_center

        # Amount (formatted as currency)
        c_amount = ws.cell(row=current_row, column=5, value=amount_val)
        c_amount.alignment = align_right
        c_amount.number_format = '₹#,##0.00'

        # Payment Date
        c_date = ws.cell(row=current_row, column=6, value=c.payment_date)
        c_date.alignment = align_center

        # Payment Mode & Bill Ref
        c_ref = ws.cell(row=current_row, column=7, value=ref_str)
        c_ref.alignment = align_left

        # Apply fonts, fills, borders
        for col_idx in range(1, 8):
            cell = ws.cell(row=current_row, column=col_idx)
            cell.font = data_font
            cell.fill = row_fill
            cell.border = cell_border

        ws.row_dimensions[current_row].height = 22
        current_row += 1

    # ----------------------------------------------------
    # 4. Total Summary Row
    # ----------------------------------------------------
    ws.merge_cells(start_row=current_row, start_column=1, end_row=current_row, end_column=4)
    c_tot_label = ws.cell(row=current_row, column=1, value="TOTAL COLLECTION")
    c_tot_label.font = total_font
    c_tot_label.fill = total_fill
    c_tot_label.alignment = align_right

    c_tot_val = ws.cell(row=current_row, column=5, value=total_amount)
    c_tot_val.font = total_font
    c_tot_val.fill = total_fill
    c_tot_val.alignment = align_right
    c_tot_val.number_format = '₹#,##0.00'

    c_tot_dt = ws.cell(row=current_row, column=6, value="")
    c_tot_dt.fill = total_fill

    c_tot_end = ws.cell(row=current_row, column=7, value="")
    c_tot_end.fill = total_fill

    for col_idx in range(1, 8):
        cell = ws.cell(row=current_row, column=col_idx)
        cell.border = total_border

    ws.row_dimensions[current_row].height = 26

    # ----------------------------------------------------
    # 5. Column Widths Adjustment
    # ----------------------------------------------------
    min_widths = {1: 10, 2: 16, 3: 28, 4: 16, 5: 18, 6: 18, 7: 28}
    for col_idx, min_w in min_widths.items():
        col_letter = get_column_letter(col_idx)
        max_len = 0
        for row in range(4, current_row + 1):
            val = str(ws.cell(row=row, column=col_idx).value or "")
            if len(val) > max_len:
                max_len = len(val)
        ws.column_dimensions[col_letter].width = max(min_w, max_len + 4)

    # ----------------------------------------------------
    # Sheet 2: Other Income (Donations)
    # ----------------------------------------------------
    if other_incomes is not None:
        ws_other = wb.create_sheet(title="Other Income")
        ws_other.merge_cells("A1:F1")
        ws_other["A1"] = "AR-RAUF TRUST — OTHER INCOME / DONATIONS (பிற வரவு)"
        ws_other["A1"].font = title_font
        ws_other["A1"].fill = title_fill
        ws_other["A1"].alignment = align_center
        ws_other.row_dimensions[1].height = 32

        o_headers = ["S.No", "Donor Name", "Month", "Amount (₹)", "Date", "Notes"]
        for col_idx, h in enumerate(o_headers, start=1):
            cell = ws_other.cell(row=3, column=col_idx, value=h)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = align_center
            cell.border = cell_border
        ws_other.row_dimensions[3].height = 26

        o_total = 0.0
        r_idx = 4
        for idx, o in enumerate(other_incomes, start=1):
            amt = float(o.amount)
            o_total += amt
            fill = zebra_fill if (idx % 2 == 0) else white_fill
            vals = [idx, o.donor_name, f"{o.month} {o.year}", amt, o.date, o.notes or "-"]
            for c_i, val in enumerate(vals, start=1):
                cell = ws_other.cell(row=r_idx, column=c_i, value=val)
                cell.font = data_font
                cell.fill = fill
                cell.border = cell_border
                if c_i in (1, 3, 5):
                    cell.alignment = align_center
                elif c_i == 4:
                    cell.alignment = align_right
                    cell.number_format = '₹#,##0.00'
                else:
                    cell.alignment = align_left
            ws_other.row_dimensions[r_idx].height = 22
            r_idx += 1

        ws_other.merge_cells(start_row=r_idx, start_column=1, end_row=r_idx, end_column=3)
        c_lbl = ws_other.cell(row=r_idx, column=1, value="TOTAL OTHER INCOME")
        c_lbl.font = total_font
        c_lbl.fill = total_fill
        c_lbl.alignment = align_right
        c_val = ws_other.cell(row=r_idx, column=4, value=o_total)
        c_val.font = total_font
        c_val.fill = total_fill
        c_val.alignment = align_right
        c_val.number_format = '₹#,##0.00'
        for c_i in range(1, 7):
            ws_other.cell(row=r_idx, column=c_i).border = total_border
            ws_other.cell(row=r_idx, column=c_i).fill = total_fill
        for c_i, w in {1: 10, 2: 28, 3: 18, 4: 18, 5: 16, 6: 30}.items():
            ws_other.column_dimensions[get_column_letter(c_i)].width = w

    # ----------------------------------------------------
    # Sheet 3: Selavu (Money Given Out)
    # ----------------------------------------------------
    if selavus is not None:
        ws_sel = wb.create_sheet(title="Selavu")
        ws_sel.merge_cells("A1:H1")
        ws_sel["A1"] = "AR-RAUF TRUST — SELAVU / MONEY GIVEN OUT (செலவு)"
        ws_sel["A1"].font = title_font
        ws_sel["A1"].fill = PatternFill(start_color="991B1B", end_color="991B1B", fill_type="solid")
        ws_sel["A1"].alignment = align_center
        ws_sel.row_dimensions[1].height = 32

        s_headers = ["S.No", "Date", "Recipient", "Phone", "Reason", "Amount (₹)", "Mode / Ref", "Notes"]
        s_header_fill = PatternFill(start_color="DC2626", end_color="DC2626", fill_type="solid")
        for col_idx, h in enumerate(s_headers, start=1):
            cell = ws_sel.cell(row=3, column=col_idx, value=h)
            cell.font = header_font
            cell.fill = s_header_fill
            cell.alignment = align_center
            cell.border = cell_border
        ws_sel.row_dimensions[3].height = 26

        s_total = 0.0
        r_idx = 4
        for idx, s in enumerate(selavus, start=1):
            amt = float(s.amount)
            s_total += amt
            fill = zebra_fill if (idx % 2 == 0) else white_fill
            mode_ref = s.payment_mode or "Cash"
            if s.reference_number:
                mode_ref = f"{mode_ref} ({s.reference_number})"
            vals = [idx, s.date, s.recipient_name, s.phone or "-", s.reason.capitalize(), amt, mode_ref, s.notes or "-"]
            for c_i, val in enumerate(vals, start=1):
                cell = ws_sel.cell(row=r_idx, column=c_i, value=val)
                cell.font = data_font
                cell.fill = fill
                cell.border = cell_border
                if c_i in (1, 2, 4, 5):
                    cell.alignment = align_center
                elif c_i == 6:
                    cell.alignment = align_right
                    cell.number_format = '₹#,##0.00'
                else:
                    cell.alignment = align_left
            ws_sel.row_dimensions[r_idx].height = 22
            r_idx += 1

        ws_sel.merge_cells(start_row=r_idx, start_column=1, end_row=r_idx, end_column=5)
        c_lbl = ws_sel.cell(row=r_idx, column=1, value="TOTAL SELAVU")
        c_lbl.font = total_font
        c_lbl.alignment = align_right
        c_val = ws_sel.cell(row=r_idx, column=6, value=s_total)
        c_val.font = total_font
        c_val.alignment = align_right
        c_val.number_format = '₹#,##0.00'
        for c_i in range(1, 9):
            ws_sel.cell(row=r_idx, column=c_i).border = total_border
            ws_sel.cell(row=r_idx, column=c_i).fill = total_fill
        for c_i, w in {1: 8, 2: 14, 3: 24, 4: 15, 5: 14, 6: 16, 7: 24, 8: 28}.items():
            ws_sel.column_dimensions[get_column_letter(c_i)].width = w

    # ----------------------------------------------------
    # Sheet 4: Monthly & Yearly Statement
    # ----------------------------------------------------
    if statement is not None:
        ws_st = wb.create_sheet(title="Statement")
        ws_st.merge_cells("A1:G1")
        ws_st["A1"] = f"AR-RAUF TRUST — FINANCIAL STATEMENT ({statement.selected_year})"
        ws_st["A1"].font = title_font
        ws_st["A1"].fill = title_fill
        ws_st["A1"].alignment = align_center
        ws_st.row_dimensions[1].height = 32

        st_headers = ["Month", "Opening Balance", "Member Varavu", "Other Income", "Total Varavu", "Total Selavu", "Closing Balance"]
        for col_idx, h in enumerate(st_headers, start=1):
            cell = ws_st.cell(row=3, column=col_idx, value=h)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = align_center
            cell.border = cell_border
        ws_st.row_dimensions[3].height = 26

        r_idx = 4
        for idx, row in enumerate(statement.monthly_summary, start=1):
            fill = zebra_fill if (idx % 2 == 0) else white_fill
            vals = [row.month, row.opening_balance, row.varavu_contributions, row.varavu_other_income, row.total_varavu, row.total_selavu, row.closing_balance]
            for c_i, val in enumerate(vals, start=1):
                cell = ws_st.cell(row=r_idx, column=c_i, value=val)
                cell.font = data_font
                cell.fill = fill
                cell.border = cell_border
                if c_i == 1:
                    cell.alignment = align_left
                else:
                    cell.alignment = align_right
                    cell.number_format = '₹#,##0.00'
            r_idx += 1

        r_idx += 2
        ws_st.merge_cells(start_row=r_idx, start_column=1, end_row=r_idx, end_column=7)
        y_title = ws_st.cell(row=r_idx, column=1, value="YEARLY SUMMARY")
        y_title.font = header_font
        y_title.fill = title_fill
        y_title.alignment = align_center
        r_idx += 1

        y_headers = ["Year", "Opening Balance", "Member Varavu", "Other Income", "Total Varavu", "Total Selavu", "Closing Balance"]
        for col_idx, h in enumerate(y_headers, start=1):
            cell = ws_st.cell(row=r_idx, column=col_idx, value=h)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = align_center
            cell.border = cell_border
        r_idx += 1

        for yr in statement.yearly_summary:
            vals = [yr.year, yr.opening_balance, yr.varavu_contributions, yr.varavu_other_income, yr.total_varavu, yr.total_selavu, yr.closing_balance]
            for c_i, val in enumerate(vals, start=1):
                cell = ws_st.cell(row=r_idx, column=c_i, value=val)
                cell.font = data_font
                cell.border = cell_border
                if c_i == 1:
                    cell.alignment = align_center
                else:
                    cell.alignment = align_right
                    cell.number_format = '₹#,##0.00'
            r_idx += 1

        for c_i in range(1, 8):
            ws_st.column_dimensions[get_column_letter(c_i)].width = 18

    # Save to BytesIO stream
    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    return stream
