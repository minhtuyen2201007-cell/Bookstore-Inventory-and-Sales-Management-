from datetime import date
import customtkinter as ctk
from tkinter import ttk, messagebox, filedialog
import config
from services.report_service import ReportService
from services.fine_service import FineService
from services.export_service import ExportService
from views.ui_utils import style_treeview, apply_striped_rows
from utils.validators import format_date_vn, format_currency


class ReportsTab(ctk.CTkFrame):
    """Màn hình Thống kê, Báo cáo & Xuất Excel / PDF."""

    REPORT_TYPES = [
        "Danh sách sách đang cho mượn",
        "Danh sách sách quá hạn",
        "Báo cáo doanh thu tiền phạt",
    ]

    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._current_title = ""
        self._current_headers = []
        self._current_rows = []
        self._current_summary = []

        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ctk.CTkLabel(header, text="Thống kê & Xuất Báo cáo", font=config.FONT_H1, text_color=config.COLOR_TEXT).pack(
            side="left"
        )

        # Card chính
        card = ctk.CTkFrame(
            self,
            fg_color=config.COLOR_SURFACE,
            corner_radius=config.RADIUS_MD,
            border_width=1,
            border_color=config.COLOR_BORDER,
        )
        card.grid(row=1, column=0, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)

        # Toolbar chọn loại báo cáo + nút Xuất Excel / PDF
        toolbar = ctk.CTkFrame(card, fg_color="transparent")
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=14, pady=(12, 10))
        toolbar.grid_columnconfigure(0, weight=1)

        left = ctk.CTkFrame(toolbar, fg_color="transparent")
        left.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(left, text="Loại báo cáo:", font=config.FONT_SMALL_BOLD).pack(side="left", padx=(0, 8))
        self.report_var = ctk.StringVar(value=self.REPORT_TYPES[0])
        ctk.CTkComboBox(
            left,
            values=self.REPORT_TYPES,
            variable=self.report_var,
            width=260,
            height=34,
            corner_radius=config.RADIUS_SM,
            border_color=config.COLOR_BORDER,
            fg_color=config.COLOR_SURFACE,
            button_color=config.COLOR_PRIMARY,
            command=lambda _v: self.refresh(),
        ).pack(side="left")

        right = ctk.CTkFrame(toolbar, fg_color="transparent")
        right.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            right,
            text="Xuất Excel (.xlsx)",
            width=135,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_ACCENT,
            hover_color=config.COLOR_ACCENT_HOVER,
            font=config.FONT_SMALL_BOLD,
            command=self._export_excel,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            right,
            text="Xuất PDF (.pdf)",
            width=125,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_PRIMARY,
            hover_color=config.COLOR_PRIMARY_HOVER,
            font=config.FONT_SMALL_BOLD,
            command=self._export_pdf,
        ).pack(side="left")

        # Container bảng linh hoạt theo từng loại báo cáo
        self.table_container = ctk.CTkFrame(card, fg_color="transparent")
        self.table_container.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=14, pady=(0, 10))
        self.table_container.grid_columnconfigure(0, weight=1)
        self.table_container.grid_rowconfigure(0, weight=1)
        self.tree = None

        self.lbl_summary = ctk.CTkLabel(
            card,
            text="",
            font=config.FONT_BODY_BOLD,
            text_color=config.COLOR_PRIMARY,
            anchor="w",
        )
        self.lbl_summary.grid(row=2, column=0, columnspan=2, sticky="ew", padx=14, pady=(0, 12))

        self.refresh()

    def _rebuild_tree(self, col_specs):
        for w in self.table_container.winfo_children():
            w.destroy()
        style_treeview()
        col_ids = [c[0] for c in col_specs]
        self.tree = ttk.Treeview(self.table_container, columns=col_ids, show="headings")
        for cid, text, width, anchor in col_specs:
            self.tree.heading(cid, text=text)
            self.tree.column(cid, width=width, anchor=anchor)
        self.tree.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(self.table_container, orient="vertical", command=self.tree.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=sb.set)
        apply_striped_rows(self.tree)

    def refresh(self):
        rtype = self.report_var.get()
        self._current_title = rtype

        if rtype == self.REPORT_TYPES[0]:
            col_specs = [
                ("borrow_id", "Mã phiếu", 75, "center"),
                ("card", "Mã thẻ", 75, "center"),
                ("reader", "Độc giả", 160, "w"),
                ("isbn", "ISBN", 115, "w"),
                ("title", "Tên sách", 230, "w"),
                ("bdate", "Ngày mượn", 95, "center"),
                ("ddate", "Hạn trả", 95, "center"),
                ("status", "Trạng thái", 125, "center"),
            ]
            self._rebuild_tree(col_specs)
            raw = ReportService.get_borrowing_books_report()
            self._current_headers = [c[1] for c in col_specs]
            self._current_rows = []
            for i, r in enumerate(raw):
                bid, card, rname, isbn, title, bdate, ddate, st = r
                row_vals = [f"#{bid}", card, rname, isbn, title, format_date_vn(bdate), format_date_vn(ddate), st]
                self._current_rows.append(row_vals)
                tag = "status_overdue" if "Quá hạn" in st else ("evenrow" if i % 2 == 0 else "oddrow")
                self.tree.insert("", "end", values=row_vals, tags=(tag,))
            summary = f"Tổng số sách đang cho mượn: {len(raw)} cuốn."
            self._current_summary = [summary]
            self.lbl_summary.configure(text=summary)

        elif rtype == self.REPORT_TYPES[1]:
            col_specs = [
                ("borrow_id", "Mã phiếu", 70, "center"),
                ("card", "Mã thẻ", 75, "center"),
                ("reader", "Độc giả", 150, "w"),
                ("phone", "Điện thoại", 100, "center"),
                ("isbn", "ISBN", 110, "w"),
                ("title", "Tên sách", 200, "w"),
                ("ddate", "Hạn trả", 90, "center"),
                ("days", "Trễ (ngày)", 80, "center"),
                ("est", "Phạt dự kiến", 110, "e"),
            ]
            self._rebuild_tree(col_specs)
            raw = ReportService.get_overdue_books_report()
            self._current_headers = [c[1] for c in col_specs]
            self._current_rows = []
            total_est = 0.0
            for r in raw:
                bid, card, rname, phone, isbn, title, ddate, days, est = r
                total_est += est
                row_export = [f"#{bid}", card, rname, phone or "—", isbn, title, format_date_vn(ddate), days, float(est)]
                self._current_rows.append(row_export)
                row_disp = [f"#{bid}", card, rname, phone or "—", isbn, title, format_date_vn(ddate), f"{days} ngày", format_currency(est)]
                self.tree.insert("", "end", values=row_disp, tags=("status_overdue",))
            summary = f"Tổng số sách quá hạn: {len(raw)} cuốn   |   Tổng tiền phạt trễ hạn dự kiến: {format_currency(total_est)}"
            self._current_summary = [summary]
            self.lbl_summary.configure(text=summary)

        else:
            col_specs = [
                ("id", "Mã phạt", 60, "center"),
                ("borrow", "Phiếu", 60, "center"),
                ("reader", "Độc giả", 160, "w"),
                ("book", "Tên sách", 170, "w"),
                ("reason", "Lý do phạt", 220, "w"),
                ("amount", "Số tiền (VND)", 110, "e"),
                ("status", "Trạng thái", 110, "center"),
                ("paid_date", "Ngày thu", 90, "center"),
            ]
            self._rebuild_tree(col_specs)
            fines = FineService.get_fines(status_filter="all")
            fine_sum = FineService.get_summary()
            self._current_headers = [c[1] for c in col_specs]
            self._current_rows = []
            for f in fines:
                row_export = [
                    f.fine_id,
                    f"#{f.borrow_id}",
                    f"{f.card_code} - {f.reader_name}",
                    f.book_title or f.isbn,
                    f.reason,
                    float(f.total_amount),
                    f.status_label,
                    format_date_vn(f.paid_date),
                ]
                self._current_rows.append(row_export)
                row_disp = list(row_export)
                row_disp[5] = format_currency(f.total_amount)
                tag = "status_paid" if f.status == "paid" else "status_unpaid"
                self.tree.insert("", "end", values=row_disp, tags=(tag,))
            summary = (
                f"Tổng phạt đã thu: {format_currency(fine_sum['total_paid'])}   |   "
                f"Chưa thu: {format_currency(fine_sum['total_unpaid'])}   |   "
                f"Tổng cộng: {format_currency(fine_sum['total_all'])}"
            )
            self._current_summary = [summary]
            self.lbl_summary.configure(text=summary)

    def _export_excel(self):
        default_name = f"bao_cao_thu_vien_{date.today().strftime('%Y%m%d')}.xlsx"
        filepath = filedialog.asksaveasfilename(
            title="Lưu báo cáo Excel",
            defaultextension=".xlsx",
            initialfile=default_name,
            filetypes=[("Excel Workbook", "*.xlsx")],
        )
        if not filepath:
            return
        ok, msg = ExportService.export_to_excel(
            filepath, self._current_title, self._current_headers, self._current_rows, self._current_summary
        )
        if ok:
            messagebox.showinfo("Xuất Excel thành công", msg)
        else:
            messagebox.showerror("Lỗi xuất Excel", msg)

    def _export_pdf(self):
        default_name = f"bao_cao_thu_vien_{date.today().strftime('%Y%m%d')}.pdf"
        filepath = filedialog.asksaveasfilename(
            title="Lưu báo cáo PDF",
            defaultextension=".pdf",
            initialfile=default_name,
            filetypes=[("PDF Document", "*.pdf")],
        )
        if not filepath:
            return
        ok, msg = ExportService.export_to_pdf(
            filepath, self._current_title, self._current_headers, self._current_rows, self._current_summary
        )
        if ok:
            messagebox.showinfo("Xuất PDF thành công", msg)
        else:
            messagebox.showerror("Lỗi xuất PDF", msg)
