import customtkinter as ctk
from tkinter import ttk, messagebox
import config
from services.fine_service import FineService
from views.ui_utils import style_treeview, apply_striped_rows, create_kpi_card
from utils.validators import format_date_vn, format_currency


class FinesTab(ctk.CTkFrame):
    """Màn hình Quản lý Tiền phạt & Lịch sử thanh toán."""

    FILTER_MAP = {
        "Tất cả khoản phạt": "all",
        "Chưa thanh toán": "unpaid",
        "Đã thanh toán": "paid",
    }

    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ctk.CTkLabel(header, text="Quản lý Tiền phạt", font=config.FONT_H1, text_color=config.COLOR_TEXT).pack(
            side="left"
        )

        # 2 thẻ tóm tắt gọn gàng
        summary_frame = ctk.CTkFrame(self, fg_color="transparent")
        summary_frame.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        summary_frame.grid_columnconfigure((0, 1), weight=1)

        c1, self.lbl_unpaid_val, self.lbl_unpaid_sub = create_kpi_card(
            summary_frame, "Tổng tiền phạt chưa thu", "0 đ", config.COLOR_DANGER, "0 khoản chưa thanh toán"
        )
        c1.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        c2, self.lbl_paid_val, self.lbl_paid_sub = create_kpi_card(
            summary_frame, "Tổng doanh thu tiền phạt đã thu", "0 đ", config.COLOR_ACCENT, "0 khoản đã thanh toán"
        )
        c2.grid(row=0, column=1, sticky="ew", padx=(8, 0))

        # Card bảng dữ liệu
        card = ctk.CTkFrame(
            self,
            fg_color=config.COLOR_SURFACE,
            corner_radius=config.RADIUS_MD,
            border_width=1,
            border_color=config.COLOR_BORDER,
        )
        card.grid(row=2, column=0, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)

        toolbar = ctk.CTkFrame(card, fg_color="transparent")
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=14, pady=(12, 10))
        toolbar.grid_columnconfigure(0, weight=1)

        left = ctk.CTkFrame(toolbar, fg_color="transparent")
        left.grid(row=0, column=0, sticky="w")

        self.ent_search = ctk.CTkEntry(
            left,
            placeholder_text="Tìm theo mã thẻ, tên độc giả, tên sách, lý do phạt...",
            width=330,
            height=34,
            corner_radius=config.RADIUS_SM,
            border_color=config.COLOR_BORDER,
            fg_color=config.COLOR_INPUT_BG,
        )
        self.ent_search.pack(side="left", padx=(0, 8))
        self.ent_search.bind("<KeyRelease>", lambda _e: self.refresh())

        self.filter_var = ctk.StringVar(value="Tất cả khoản phạt")
        ctk.CTkComboBox(
            left,
            values=list(self.FILTER_MAP.keys()),
            variable=self.filter_var,
            width=165,
            height=34,
            corner_radius=config.RADIUS_SM,
            border_color=config.COLOR_BORDER,
            fg_color=config.COLOR_SURFACE,
            button_color=config.COLOR_PRIMARY,
            command=lambda _v: self.refresh(),
        ).pack(side="left")

        ctk.CTkButton(
            toolbar,
            text="Xác nhận đã thu tiền",
            width=155,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_ACCENT,
            hover_color=config.COLOR_ACCENT_HOVER,
            font=config.FONT_SMALL_BOLD,
            command=self._pay_selected,
        ).grid(row=0, column=1, sticky="e")

        style_treeview()
        cols = ("id", "borrow_id", "reader", "book", "reason", "total", "created", "status", "paid_date")
        self.tree = ttk.Treeview(card, columns=cols, show="headings")
        for cid, text, w, anchor in [
            ("id", "Mã phạt", 60, "center"),
            ("borrow_id", "Phiếu", 55, "center"),
            ("reader", "Độc giả", 155, "w"),
            ("book", "Sách", 160, "w"),
            ("reason", "Lý do phạt", 215, "w"),
            ("total", "Số tiền", 95, "e"),
            ("created", "Ngày lập", 85, "center"),
            ("status", "Trạng thái", 110, "center"),
            ("paid_date", "Ngày thu", 85, "center"),
        ]:
            self.tree.heading(cid, text=text)
            self.tree.column(cid, width=w, anchor=anchor)

        self.tree.grid(row=1, column=0, sticky="nsew", padx=(14, 0), pady=(0, 12))
        sb = ttk.Scrollbar(card, orient="vertical", command=self.tree.yview)
        sb.grid(row=1, column=1, sticky="ns", padx=(0, 8), pady=(0, 12))
        self.tree.configure(yscrollcommand=sb.set)
        apply_striped_rows(self.tree)

        self.refresh()

    def focus_search(self):
        self.ent_search.focus()

    def refresh(self):
        summary = FineService.get_summary()
        self.lbl_unpaid_val.configure(text=format_currency(summary["total_unpaid"]))
        self.lbl_unpaid_sub.configure(text=f"{summary['unpaid_count']} khoản chưa thanh toán")
        self.lbl_paid_val.configure(text=format_currency(summary["total_paid"]))
        self.lbl_paid_sub.configure(text=f"{summary['paid_count']} khoản đã thanh toán")

        for item in self.tree.get_children():
            self.tree.delete(item)

        flt = self.FILTER_MAP.get(self.filter_var.get(), "all")
        fines = FineService.get_fines(status_filter=flt, query=self.ent_search.get().strip())
        for f in fines:
            tag = "status_paid" if f.status == "paid" else "status_unpaid"
            self.tree.insert(
                "",
                "end",
                values=(
                    f.fine_id,
                    f"#{f.borrow_id}",
                    f"{f.card_code} - {f.reader_name}",
                    f.book_title or f.isbn,
                    f.reason,
                    format_currency(f.total_amount),
                    format_date_vn(f.created_date),
                    f.status_label,
                    format_date_vn(f.paid_date),
                ),
                tags=(tag,),
            )

    def _pay_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Chưa chọn", "Vui lòng chọn khoản phạt cần xác nhận thu tiền.")
            return
        vals = self.tree.item(sel[0])["values"]
        fine_id = int(vals[0])
        if str(vals[7]) == "Đã thanh toán":
            messagebox.showinfo("Thông báo", "Khoản phạt này đã được thanh toán.")
            return
        if messagebox.askyesno(
            "Xác nhận thanh toán",
            f"Xác nhận đã thu {vals[5]} tiền phạt từ độc giả {vals[2]}?",
        ):
            ok, msg = FineService.mark_paid(fine_id)
            if ok:
                messagebox.showinfo("Thành công", msg)
                self.refresh()
            else:
                messagebox.showerror("Lỗi", msg)
