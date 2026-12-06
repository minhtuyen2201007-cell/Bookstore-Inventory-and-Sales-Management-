from datetime import date, timedelta
import customtkinter as ctk
from tkinter import ttk, messagebox
import config
from services.reader_service import ReaderService
from views.ui_utils import style_treeview, apply_striped_rows, center_window
from utils.validators import format_date_vn, format_currency


class ReadersTab(ctk.CTkFrame):
    """Màn hình Quản lý Độc giả & Thẻ thư viện."""

    STATE_LABELS = {
        "Tất cả trạng thái": "all",
        "Còn hạn": "active",
        "Sắp hết hạn": "expiring",
        "Thẻ hết hạn": "expired",
        "Đã khóa": "locked",
    }

    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ctk.CTkLabel(header, text="Quản lý Độc giả & Thẻ thư viện", font=config.FONT_H1, text_color=config.COLOR_TEXT).pack(
            side="left"
        )

        # Card chứa toolbar + bảng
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

        # Toolbar
        toolbar = ctk.CTkFrame(card, fg_color="transparent")
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=14, pady=(12, 10))
        toolbar.grid_columnconfigure(0, weight=1)

        left_bar = ctk.CTkFrame(toolbar, fg_color="transparent")
        left_bar.grid(row=0, column=0, sticky="w")

        self.ent_search = ctk.CTkEntry(
            left_bar,
            placeholder_text="Tìm theo mã thẻ, họ tên, số điện thoại, email...",
            width=310,
            height=34,
            corner_radius=config.RADIUS_SM,
            border_width=1,
            border_color=config.COLOR_BORDER,
            fg_color=config.COLOR_INPUT_BG,
            font=config.FONT_BODY,
        )
        self.ent_search.pack(side="left", padx=(0, 8))
        self.ent_search.bind("<KeyRelease>", lambda _e: self.refresh())

        self.state_var = ctk.StringVar(value="Tất cả trạng thái")
        ctk.CTkComboBox(
            left_bar,
            values=list(self.STATE_LABELS.keys()),
            variable=self.state_var,
            width=155,
            height=34,
            corner_radius=config.RADIUS_SM,
            border_color=config.COLOR_BORDER,
            fg_color=config.COLOR_SURFACE,
            button_color=config.COLOR_PRIMARY,
            command=lambda _v: self.refresh(),
        ).pack(side="left")

        right_bar = ctk.CTkFrame(toolbar, fg_color="transparent")
        right_bar.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            right_bar,
            text="+ Thêm độc giả",
            width=115,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_PRIMARY,
            hover_color=config.COLOR_PRIMARY_HOVER,
            font=config.FONT_SMALL_BOLD,
            command=lambda: self._open_reader_dialog(None),
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            right_bar,
            text="Gia hạn thẻ",
            width=95,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_ACCENT,
            hover_color=config.COLOR_ACCENT_HOVER,
            font=config.FONT_SMALL_BOLD,
            command=self._renew_selected,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            right_bar,
            text="Sửa",
            width=60,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_NEUTRAL_BTN,
            hover_color=config.COLOR_NEUTRAL_BTN_HOVER,
            text_color=config.COLOR_TEXT,
            font=config.FONT_SMALL_BOLD,
            command=self._edit_selected,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            right_bar,
            text="Khóa/Mở",
            width=80,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_NEUTRAL_BTN,
            hover_color=config.COLOR_NEUTRAL_BTN_HOVER,
            text_color=config.COLOR_TEXT,
            font=config.FONT_SMALL_BOLD,
            command=self._toggle_selected,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            right_bar,
            text="Xóa",
            width=60,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_DANGER,
            hover_color=config.COLOR_DANGER_HOVER,
            font=config.FONT_SMALL_BOLD,
            command=self._delete_selected,
        ).pack(side="left")

        # Table
        style_treeview()
        cols = ("id", "card_code", "full_name", "phone", "issue_date", "expiry_date", "borrowing", "unpaid_fine", "state")
        self.tree = ttk.Treeview(card, columns=cols, show="headings")
        for cid, text, w, anchor in [
            ("id", "ID", 45, "center"),
            ("card_code", "Mã thẻ", 80, "center"),
            ("full_name", "Họ và tên", 180, "w"),
            ("phone", "Điện thoại", 105, "center"),
            ("issue_date", "Ngày cấp", 95, "center"),
            ("expiry_date", "Hạn thẻ", 95, "center"),
            ("borrowing", "Đang mượn", 85, "center"),
            ("unpaid_fine", "Nợ phạt", 100, "e"),
            ("state", "Trạng thái thẻ", 115, "center"),
        ]:
            self.tree.heading(cid, text=text)
            self.tree.column(cid, width=w, anchor=anchor)

        self.tree.grid(row=1, column=0, sticky="nsew", padx=(14, 0), pady=(0, 10))
        self.tree.bind("<Double-1>", lambda _e: self._edit_selected())

        sb = ttk.Scrollbar(card, orient="vertical", command=self.tree.yview)
        sb.grid(row=1, column=1, sticky="ns", padx=(0, 8), pady=(0, 10))
        self.tree.configure(yscrollcommand=sb.set)
        apply_striped_rows(self.tree)

        self.lbl_footer = ctk.CTkLabel(
            card, text="", font=config.FONT_SMALL, text_color=config.COLOR_TEXT_MUTED, anchor="w"
        )
        self.lbl_footer.grid(row=2, column=0, columnspan=2, sticky="ew", padx=14, pady=(0, 10))

        self.refresh()

    def focus_search(self):
        self.ent_search.focus()

    def refresh(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        query = self.ent_search.get().strip()
        state = self.STATE_LABELS.get(self.state_var.get(), "all")
        readers = ReaderService.get_all_readers(query=query, state_filter=state)

        expired_cnt = 0
        expiring_cnt = 0
        for i, r in enumerate(readers):
            st = r.card_state
            if st == "expired":
                tag = "status_overdue"
                expired_cnt += 1
            elif st == "expiring":
                tag = "status_warning"
                expiring_cnt += 1
            elif st == "locked":
                tag = "status_locked"
            else:
                tag = "evenrow" if i % 2 == 0 else "oddrow"

            self.tree.insert(
                "",
                "end",
                values=(
                    r.reader_id,
                    r.card_code,
                    r.full_name,
                    r.phone or "—",
                    format_date_vn(r.issue_date),
                    format_date_vn(r.expiry_date),
                    f"{r.borrowing_count} cuốn",
                    format_currency(r.unpaid_fine) if r.unpaid_fine > 0 else "0 đ",
                    r.card_state_label,
                ),
                tags=(tag,),
            )

        self.lbl_footer.configure(
            text=f"Tổng: {len(readers)} độc giả  |  Thẻ hết hạn: {expired_cnt}  |  Sắp hết hạn (<=15 ngày): {expiring_cnt}"
        )

    def _get_selected_reader_id(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Chưa chọn", "Vui lòng chọn một độc giả trong bảng.")
            return None
        return int(self.tree.item(sel[0])["values"][0])

    def _edit_selected(self):
        rid = self._get_selected_reader_id()
        if rid:
            reader = ReaderService.get_by_id(rid)
            if reader:
                self._open_reader_dialog(reader)

    def _renew_selected(self):
        rid = self._get_selected_reader_id()
        if not rid:
            return
        reader = ReaderService.get_by_id(rid)
        if not reader:
            return

        dialog = ctk.CTkToplevel(self)
        dialog.title("Gia hạn thẻ thư viện")
        dialog.configure(fg_color=config.COLOR_SURFACE)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        center_window(dialog, 360, 200)

        body = ctk.CTkFrame(dialog, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=22, pady=18)

        ctk.CTkLabel(
            body,
            text=f"Gia hạn thẻ: {reader.card_code} - {reader.full_name}",
            font=config.FONT_BODY_BOLD,
            text_color=config.COLOR_TEXT,
        ).pack(anchor="w", pady=(0, 6))
        ctk.CTkLabel(
            body,
            text=f"Hạn hiện tại: {format_date_vn(reader.expiry_date)} ({reader.card_state_label})",
            font=config.FONT_SMALL,
            text_color=config.COLOR_TEXT_MUTED,
        ).pack(anchor="w", pady=(0, 16))

        def do_renew(months):
            ok, msg = ReaderService.renew_card(rid, months=months)
            if ok:
                messagebox.showinfo("Thành công", msg, parent=dialog)
                dialog.destroy()
                self.refresh()
            else:
                messagebox.showerror("Lỗi", msg, parent=dialog)

        btn_row = ctk.CTkFrame(body, fg_color="transparent")
        btn_row.pack(fill="x", pady=(6, 0))
        ctk.CTkButton(
            btn_row, text="+ 6 tháng", height=36, corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_ACCENT, hover_color=config.COLOR_ACCENT_HOVER,
            font=config.FONT_SMALL_BOLD, command=lambda: do_renew(6),
        ).pack(side="left", expand=True, fill="x", padx=(0, 8))
        ctk.CTkButton(
            btn_row, text="+ 1 năm", height=36, corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_PRIMARY, hover_color=config.COLOR_PRIMARY_HOVER,
            font=config.FONT_SMALL_BOLD, command=lambda: do_renew(12),
        ).pack(side="left", expand=True, fill="x")

    def _toggle_selected(self):
        rid = self._get_selected_reader_id()
        if not rid:
            return
        ok, msg = ReaderService.toggle_status(rid)
        if ok:
            messagebox.showinfo("Thành công", msg)
            self.refresh()
        else:
            messagebox.showerror("Lỗi", msg)

    def _delete_selected(self):
        rid = self._get_selected_reader_id()
        if not rid:
            return
        sel = self.tree.selection()[0]
        vals = self.tree.item(sel)["values"]
        if messagebox.askyesno("Xác nhận xóa", f"Bạn có chắc muốn xóa độc giả {vals[1]} - {vals[2]}?"):
            ok, msg = ReaderService.delete_reader(rid)
            if ok:
                messagebox.showinfo("Thành công", msg)
                self.refresh()
            else:
                messagebox.showerror("Không thể xóa", msg)

    def _open_reader_dialog(self, reader=None):
        is_edit = reader is not None
        dialog = ctk.CTkToplevel(self)
        dialog.title("Cập nhật thông tin độc giả" if is_edit else "Thêm độc giả & cấp thẻ mới")
        dialog.configure(fg_color=config.COLOR_SURFACE)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        center_window(dialog, 490, 470)

        body = ctk.CTkFrame(dialog, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=24, pady=18)
        body.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            body,
            text="Cập nhật thông tin độc giả" if is_edit else "Cấp thẻ độc giả mới",
            font=config.FONT_H2,
            text_color=config.COLOR_PRIMARY,
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 14))

        today = date.today()
        default_issue = format_date_vn(reader.issue_date) if is_edit else today.strftime("%d/%m/%Y")
        default_expiry = format_date_vn(reader.expiry_date) if is_edit else (today + timedelta(days=365)).strftime("%d/%m/%Y")
        default_code = reader.card_code if is_edit else ReaderService.generate_next_card_code()

        fields = [
            ("card_code", "Mã thẻ *", default_code),
            ("full_name", "Họ và tên *", reader.full_name if is_edit else ""),
            ("phone", "Số điện thoại", reader.phone if is_edit else ""),
            ("email", "Email", reader.email if is_edit else ""),
            ("address", "Địa chỉ", reader.address if is_edit else ""),
            ("issue_date", "Ngày cấp (DD/MM/YYYY) *", default_issue),
            ("expiry_date", "Ngày hết hạn (DD/MM/YYYY) *", default_expiry),
        ]

        entries = {}
        for idx, (key, label, init_val) in enumerate(fields, start=1):
            ctk.CTkLabel(body, text=label, font=config.FONT_SMALL_BOLD, text_color=config.COLOR_TEXT).grid(
                row=idx, column=0, sticky="w", pady=6, padx=(0, 12)
            )
            ent = ctk.CTkEntry(
                body,
                height=34,
                corner_radius=config.RADIUS_SM,
                border_width=1,
                border_color=config.COLOR_BORDER,
                fg_color=config.COLOR_INPUT_BG,
                font=config.FONT_BODY,
            )
            ent.insert(0, init_val)
            ent.grid(row=idx, column=1, sticky="ew", pady=6)
            entries[key] = ent

        btn_bar = ctk.CTkFrame(body, fg_color="transparent")
        btn_bar.grid(row=len(fields) + 1, column=0, columnspan=2, sticky="e", pady=(18, 0))

        def on_save():
            if is_edit:
                ok, msg = ReaderService.update_reader(
                    reader.reader_id,
                    entries["card_code"].get(),
                    entries["full_name"].get(),
                    entries["phone"].get(),
                    entries["email"].get(),
                    entries["address"].get(),
                    entries["issue_date"].get(),
                    entries["expiry_date"].get(),
                )
            else:
                ok, msg = ReaderService.add_reader(
                    entries["card_code"].get(),
                    entries["full_name"].get(),
                    entries["phone"].get(),
                    entries["email"].get(),
                    entries["address"].get(),
                    entries["issue_date"].get(),
                    entries["expiry_date"].get(),
                )
            if ok:
                messagebox.showinfo("Thành công", msg, parent=dialog)
                dialog.destroy()
                self.refresh()
            else:
                messagebox.showerror("Dữ liệu không hợp lệ", msg, parent=dialog)

        ctk.CTkButton(
            btn_bar, text="Hủy", width=85, height=34, corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_NEUTRAL_BTN, hover_color=config.COLOR_NEUTRAL_BTN_HOVER,
            text_color=config.COLOR_TEXT, command=dialog.destroy,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            btn_bar, text="Lưu thông tin", width=120, height=34, corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_PRIMARY, hover_color=config.COLOR_PRIMARY_HOVER,
            font=config.FONT_SMALL_BOLD, command=on_save,
        ).pack(side="left")
