import customtkinter as ctk
from tkinter import ttk
import config
from services.report_service import ReportService
from views.ui_utils import style_treeview, apply_striped_rows, create_kpi_card
from views.components.chart_widget import LibraryChartWidget
from utils.validators import format_date_vn, format_currency


class DashboardTab(ctk.CTkFrame):
    def __init__(self, master, on_navigate=None):
        super().__init__(master, fg_color="transparent")
        self.on_navigate = on_navigate

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(header, text="Tổng quan Thư viện", font=config.FONT_H1, text_color=config.COLOR_TEXT).grid(
            row=0, column=0, sticky="w"
        )
        ctk.CTkButton(
            header,
            text="Làm mới (F5)",
            width=110,
            height=32,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_NEUTRAL_BTN,
            hover_color=config.COLOR_NEUTRAL_BTN_HOVER,
            text_color=config.COLOR_TEXT,
            font=config.FONT_SMALL_BOLD,
            command=self.refresh,
        ).grid(row=0, column=1, sticky="e")

        # 4 KPI Cards
        kpi_frame = ctk.CTkFrame(self, fg_color="transparent")
        kpi_frame.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        kpi_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        c1, self.lbl_books_val, self.lbl_books_sub = create_kpi_card(
            kpi_frame, "Tổng đầu sách / Bản sao", "0", config.COLOR_PRIMARY, "0 bản sẵn sàng trên kệ"
        )
        c1.grid(row=0, column=0, sticky="ew", padx=(0, 10))

        c2, self.lbl_borrowing_val, self.lbl_borrowing_sub = create_kpi_card(
            kpi_frame, "Sách đang cho mượn", "0", config.COLOR_ACCENT, "0 phiếu đang lưu hành"
        )
        c2.grid(row=0, column=1, sticky="ew", padx=5)

        c3, self.lbl_overdue_val, self.lbl_overdue_sub = create_kpi_card(
            kpi_frame, "Phiếu quá hạn", "0", config.COLOR_DANGER, "0 thẻ độc giả đã hết hạn"
        )
        c3.grid(row=0, column=2, sticky="ew", padx=5)

        c4, self.lbl_fine_val, self.lbl_fine_sub = create_kpi_card(
            kpi_frame, "Doanh thu tiền phạt", "0 đ", config.COLOR_WARNING, "Chưa thu: 0 đ"
        )
        c4.grid(row=0, column=3, sticky="ew", padx=(10, 0))

        # Bảng sách quá hạn cần xử lý ngay
        overdue_card = ctk.CTkFrame(
            self,
            fg_color=config.COLOR_SURFACE,
            corner_radius=config.RADIUS_MD,
            border_width=1,
            border_color=config.COLOR_BORDER,
        )
        overdue_card.grid(row=2, column=0, sticky="nsew", pady=(0, 14))
        overdue_card.grid_columnconfigure(0, weight=1)
        overdue_card.grid_rowconfigure(1, weight=1)

        ov_head = ctk.CTkFrame(overdue_card, fg_color="transparent")
        ov_head.grid(row=0, column=0, columnspan=2, sticky="ew", padx=16, pady=(10, 6))
        ov_head.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            ov_head,
            text="Danh sách sách quá hạn cần nhắc trả",
            font=config.FONT_H2,
            text_color=config.COLOR_DANGER,
        ).grid(row=0, column=0, sticky="w")

        if self.on_navigate:
            ctk.CTkButton(
                ov_head,
                text="Đi tới Mượn / Trả",
                width=130,
                height=28,
                corner_radius=config.RADIUS_SM,
                fg_color=config.COLOR_PRIMARY,
                hover_color=config.COLOR_PRIMARY_HOVER,
                font=config.FONT_SMALL_BOLD,
                command=lambda: self.on_navigate("borrow"),
            ).grid(row=0, column=1, sticky="e")

        style_treeview()
        cols = ("borrow_id", "card_code", "reader", "phone", "title", "due_date", "overdue", "est_fine")
        self.tree_overdue = ttk.Treeview(overdue_card, columns=cols, show="headings", height=5)
        headings = [
            ("borrow_id", "Mã phiếu", 75, "center"),
            ("card_code", "Mã thẻ", 80, "center"),
            ("reader", "Độc giả", 160, "w"),
            ("phone", "Điện thoại", 105, "center"),
            ("title", "Tên sách", 220, "w"),
            ("due_date", "Hạn trả", 95, "center"),
            ("overdue", "Trễ (ngày)", 80, "center"),
            ("est_fine", "Phạt dự kiến", 110, "e"),
        ]
        for cid, text, w, anchor in headings:
            self.tree_overdue.heading(cid, text=text)
            self.tree_overdue.column(cid, width=w, anchor=anchor)
        self.tree_overdue.grid(row=1, column=0, sticky="nsew", padx=(12, 0), pady=(0, 10))

        sb = ttk.Scrollbar(overdue_card, orient="vertical", command=self.tree_overdue.yview)
        sb.grid(row=1, column=1, sticky="ns", padx=(0, 8), pady=(0, 10))
        self.tree_overdue.configure(yscrollcommand=sb.set)
        apply_striped_rows(self.tree_overdue)

        # Biểu đồ thống kê
        self.chart = LibraryChartWidget(self)
        self.chart.grid(row=3, column=0, sticky="nsew")

        self.refresh()

    def refresh(self):
        stats = ReportService.get_dashboard_stats()
        self.lbl_books_val.configure(text=f"{stats['total_titles']} / {stats['total_copies']}")
        self.lbl_books_sub.configure(text=f"{stats['available_copies']} bản sẵn sàng trên kệ")

        self.lbl_borrowing_val.configure(text=str(stats["borrowing_books"]))
        self.lbl_borrowing_sub.configure(text=f"{stats['active_borrows']} phiếu đang lưu hành")

        self.lbl_overdue_val.configure(text=str(stats["overdue_borrows"]))
        self.lbl_overdue_sub.configure(text=f"{stats['expired_readers']} thẻ độc giả đã hết hạn")

        self.lbl_fine_val.configure(text=format_currency(stats["paid_fines"]))
        self.lbl_fine_sub.configure(text=f"Chưa thu: {format_currency(stats['unpaid_fines'])}")

        # Bảng quá hạn
        for item in self.tree_overdue.get_children():
            self.tree_overdue.delete(item)
        overdue_rows = ReportService.get_overdue_books_report()
        for r in overdue_rows:
            borrow_id, card, rname, phone, _isbn, title, due_date, days, est_fine = r
            self.tree_overdue.insert(
                "",
                "end",
                values=(
                    f"#{borrow_id}",
                    card,
                    rname,
                    phone or "—",
                    title,
                    format_date_vn(due_date),
                    f"{days} ngày",
                    format_currency(est_fine),
                ),
                tags=("status_overdue",),
            )

        self.chart.refresh()
