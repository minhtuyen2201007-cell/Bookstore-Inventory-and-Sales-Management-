import os
from datetime import datetime


def _find_vietnamese_font():
    """Tìm font TrueType hỗ trợ tiếng Việt có sẵn trên Windows."""
    candidates = [
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
        r"C:\Windows\Fonts\calibri.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            bold_path = path.replace(".ttf", "b.ttf")
            if not os.path.exists(bold_path):
                bold_path = path.replace("arial.ttf", "arialbd.ttf").replace("tahoma.ttf", "tahomabd.ttf")
            return path, bold_path if os.path.exists(bold_path) else path
    return None, None


class ExportService:
    @staticmethod
    def export_to_excel(filepath: str, title: str, headers: list, rows: list, summary_lines: list = None):
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils import get_column_letter
        except ImportError:
            return False, "Chưa cài thư viện openpyxl. Hãy chạy: pip install openpyxl"

        try:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Báo cáo"

            # Tiêu đề báo cáo
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max(1, len(headers)))
            title_cell = ws.cell(row=1, column=1, value=title.upper())
            title_cell.font = Font(name="Segoe UI", size=14, bold=True, color="1D4E89")
            title_cell.alignment = Alignment(horizontal="center", vertical="center")
            ws.row_dimensions[1].height = 28

            # Ngày xuất
            ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max(1, len(headers)))
            date_cell = ws.cell(
                row=2,
                column=1,
                value=f"Ngày xuất báo cáo: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            )
            date_cell.font = Font(name="Segoe UI", size=10, italic=True, color="64748B")
            date_cell.alignment = Alignment(horizontal="center")

            # Header bảng
            header_fill = PatternFill(start_color="1D4E89", end_color="1D4E89", fill_type="solid")
            header_font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
            thin_side = Side(style="thin", color="DCE1E7")
            border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

            header_row_idx = 4
            for col_idx, text in enumerate(headers, start=1):
                cell = ws.cell(row=header_row_idx, column=col_idx, value=text)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                cell.border = border
            ws.row_dimensions[header_row_idx].height = 24

            # Dữ liệu
            zebra_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
            data_font = Font(name="Segoe UI", size=10, color="1F2937")
            for r_idx, row_data in enumerate(rows, start=header_row_idx + 1):
                for c_idx, val in enumerate(row_data, start=1):
                    cell = ws.cell(row=r_idx, column=c_idx, value=val)
                    cell.font = data_font
                    cell.border = border
                    if r_idx % 2 == 1:
                        cell.fill = zebra_fill
                    if isinstance(val, (int, float)):
                        cell.alignment = Alignment(horizontal="right", vertical="center")
                        if isinstance(val, float):
                            cell.number_format = "#,##0"
                    else:
                        cell.alignment = Alignment(horizontal="left", vertical="center")

            # Dòng tổng kết
            if summary_lines:
                start_sum = header_row_idx + len(rows) + 2
                for i, line in enumerate(summary_lines):
                    c = ws.cell(row=start_sum + i, column=1, value=line)
                    c.font = Font(name="Segoe UI", size=10, bold=True, color="1F2937")

            # Tự động căn chỉnh độ rộng cột
            for col_idx in range(1, len(headers) + 1):
                max_len = len(str(headers[col_idx - 1]))
                for row_data in rows:
                    if col_idx - 1 < len(row_data):
                        max_len = max(max_len, len(str(row_data[col_idx - 1])))
                ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 4, 12), 45)

            wb.save(filepath)
            return True, f"Đã xuất file Excel thành công:\n{filepath}"
        except Exception as e:
            return False, f"Lỗi khi xuất Excel: {str(e)}"

    @staticmethod
    def export_to_pdf(filepath: str, title: str, headers: list, rows: list, summary_lines: list = None):
        try:
            from fpdf import FPDF
        except ImportError:
            return False, "Chưa cài thư viện fpdf2. Hãy chạy: pip install fpdf2"

        try:
            pdf = FPDF(orientation="L", unit="mm", format="A4")
            pdf.set_auto_page_break(auto=True, margin=14)
            pdf.add_page()

            font_reg, font_bold = _find_vietnamese_font()
            if font_reg:
                pdf.add_font("VNFont", "", font_reg)
                pdf.add_font("VNFont", "B", font_bold)
                font_name = "VNFont"
            else:
                font_name = "Helvetica"

            # Tiêu đề
            pdf.set_font(font_name, "B", 15)
            pdf.set_text_color(29, 78, 137)
            pdf.cell(0, 10, title.upper(), new_x="LMARGIN", new_y="NEXT", align="C")

            pdf.set_font(font_name, "", 9)
            pdf.set_text_color(100, 116, 139)
            pdf.cell(
                0,
                6,
                f"Hệ thống Quản lý Thư viện  |  Ngày xuất: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
                new_x="LMARGIN",
                new_y="NEXT",
                align="C",
            )
            pdf.ln(4)

            # Tính độ rộng cột tỷ lệ theo độ dài nội dung
            usable_w = pdf.w - pdf.l_margin - pdf.r_margin
            weights = []
            for idx, h in enumerate(headers):
                w = max(len(str(h)), 6)
                for r in rows[:50]:
                    if idx < len(r):
                        w = max(w, min(len(str(r[idx])), 36))
                weights.append(w)
            total_w = sum(weights) or 1
            col_widths = [usable_w * (w / total_w) for w in weights]

            # Header bảng
            pdf.set_fill_color(29, 78, 137)
            pdf.set_text_color(255, 255, 255)
            pdf.set_font(font_name, "B", 9)
            for h, cw in zip(headers, col_widths):
                pdf.cell(cw, 8, str(h), border=1, align="C", fill=True)
            pdf.ln()

            # Dữ liệu
            pdf.set_font(font_name, "", 8.5)
            pdf.set_text_color(31, 41, 55)
            for idx, r in enumerate(rows):
                fill = idx % 2 == 1
                pdf.set_fill_color(248, 250, 252)
                for val, cw in zip(r, col_widths):
                    text = f"{val:,.0f}" if isinstance(val, float) else str(val)
                    # Cắt gọn nếu quá dài để không vỡ hàng
                    max_chars = max(int(cw * 0.55), 8)
                    if len(text) > max_chars:
                        text = text[: max_chars - 2] + ".."
                    align = "R" if isinstance(val, (int, float)) else "L"
                    pdf.cell(cw, 7, text, border=1, align=align, fill=fill)
                pdf.ln()

            if summary_lines:
                pdf.ln(5)
                pdf.set_font(font_name, "B", 10)
                pdf.set_text_color(31, 41, 55)
                for line in summary_lines:
                    pdf.cell(0, 6, line, new_x="LMARGIN", new_y="NEXT")

            pdf.output(filepath)
            return True, f"Đã xuất file PDF thành công:\n{filepath}"
        except Exception as e:
            return False, f"Lỗi khi xuất PDF: {str(e)}"
