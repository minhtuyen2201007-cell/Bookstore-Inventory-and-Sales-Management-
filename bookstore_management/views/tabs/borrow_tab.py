from datetime import date, timedelta
import customtkinter as ctk
from tkinter import ttk, messagebox
import config
from services.borrow_service import BorrowService
from services.book_service import BookService
from services.reader_service import ReaderService
from services.settings_service import SettingsService
from views.ui_utils import style_treeview, apply_striped_rows, center_window
from views.components.autocomplete_entry import AutocompleteManager
from utils.validators import format_date_vn, format_currency


class BorrowTab(ctk.CTkFrame):
    """Màn hình Quản lý Mượn / Trả sách."""

    FILTER_MAP = {
        "Tất cả phiếu": "all",
        "Đang mượn": "borrowing",
        "Quá hạn": "overdue",
        "Đã trả": "returned",
    }

    CONDITION_LABELS = {
        "Bình thường": "normal",
        "Hư hỏng": "damaged",
        "Mất sách": "lost",
    }

    def __init__(self, master, current_user=None):
        super().__init__(master, fg_color="transparent")
        self.current_user = current_user
        self.selected_reader = None
        self.borrow_cart = []  # list of Book objects

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ctk.CTkLabel(header, text="Quản lý Mượn / Trả sách", font=config.FONT_H1, text_color=config.COLOR_TEXT).pack(
            side="left"
        )

        self.tabview = ctk.CTkTabview(
            self,
            fg_color=config.COLOR_SURFACE,
            segmented_button_fg_color=config.COLOR_HEADER_BG,
            segmented_button_selected_color="#DBEAFE",
            segmented_button_selected_hover_color="#BFDBFE",
            segmented_button_unselected_color=config.COLOR_HEADER_BG,
            segmented_button_unselected_hover_color="#E2E8F0",
            text_color=config.COLOR_PRIMARY,
            corner_radius=config.RADIUS_MD,
            border_width=1,
            border_color=config.COLOR_BORDER,
        )
        self.tabview.grid(row=1, column=0, sticky="nsew")
        self.tab_list = self.tabview.add("Danh sách Phiếu mượn & Trả sách")
        self.tab_create = self.tabview.add("Lập phiếu mượn mới")

        self._build_list_panel()
        self._build_create_panel()
        self.refresh()

    def focus_search(self):
        self.tabview.set("Danh sách Phiếu mượn & Trả sách")
        self.ent_search.focus()

    # ==================== TAB 1: DANH SÁCH & TRẢ SÁCH ====================
    def _build_list_panel(self):
        p = self.tab_list
        p.grid_columnconfigure(0, weight=1)
        p.grid_rowconfigure(1, weight=1)

        toolbar = ctk.CTkFrame(p, fg_color="transparent")
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=12, pady=(8, 10))
        toolbar.grid_columnconfigure(0, weight=1)

        left = ctk.CTkFrame(toolbar, fg_color="transparent")
        left.grid(row=0, column=0, sticky="w")

        self.ent_search = ctk.CTkEntry(
            left,
            placeholder_text="Tìm theo mã phiếu, mã thẻ, tên độc giả, tên sách...",
            width=330,
            height=34,
            corner_radius=config.RADIUS_SM,
            border_width=1,
            border_color=config.COLOR_BORDER,
            fg_color=config.COLOR_INPUT_BG,
            font=config.FONT_BODY,
        )
        self.ent_search.pack(side="left", padx=(0, 8))
        self.ent_search.bind("<KeyRelease>", lambda _e: self._load_borrows())

        self.filter_var = ctk.StringVar(value="Tất cả phiếu")
        ctk.CTkComboBox(
            left,
            values=list(self.FILTER_MAP.keys()),
            variable=self.filter_var,
            width=145,
            height=34,
            corner_radius=config.RADIUS_SM,
            border_color=config.COLOR_BORDER,
            fg_color=config.COLOR_SURFACE,
            button_color=config.COLOR_PRIMARY,
            command=lambda _v: self._load_borrows(),
        ).pack(side="left")

        right = ctk.CTkFrame(toolbar, fg_color="transparent")
        right.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            right,
            text="Lập phiếu trả",
            width=115,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_ACCENT,
            hover_color=config.COLOR_ACCENT_HOVER,
            font=config.FONT_SMALL_BOLD,
            command=self._open_return_dialog,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            right,
            text="Gia hạn (+7 ngày)",
            width=125,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_NEUTRAL_BTN,
            hover_color=config.COLOR_NEUTRAL_BTN_HOVER,
            text_color=config.COLOR_TEXT,
            font=config.FONT_SMALL_BOLD,
            command=self._extend_selected,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            right,
            text="Xem chi tiết",
            width=95,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_NEUTRAL_BTN,
            hover_color=config.COLOR_NEUTRAL_BTN_HOVER,
            text_color=config.COLOR_TEXT,
            font=config.FONT_SMALL_BOLD,
            command=self._show_detail_dialog,
        ).pack(side="left")

        style_treeview()
        cols = ("id", "card", "reader", "books", "qty", "borrow_date", "due_date", "return_date", "status")
        self.tree_borrows = ttk.Treeview(p, columns=cols, show="headings")
        for cid, text, w, anchor in [
            ("id", "Mã phiếu", 70, "center"),
            ("card", "Mã thẻ", 75, "center"),
            ("reader", "Độc giả", 150, "w"),
            ("books", "Sách mượn", 230, "w"),
            ("qty", "SL", 45, "center"),
            ("borrow_date", "Ngày mượn", 90, "center"),
            ("due_date", "Hẹn trả", 90, "center"),
            ("return_date", "Ngày trả", 90, "center"),
            ("status", "Trạng thái", 125, "center"),
        ]:
            self.tree_borrows.heading(cid, text=text)
            self.tree_borrows.column(cid, width=w, anchor=anchor)

        self.tree_borrows.grid(row=1, column=0, sticky="nsew", padx=(12, 0), pady=(0, 10))
        self.tree_borrows.bind("<Double-1>", lambda _e: self._show_detail_dialog())

        sb = ttk.Scrollbar(p, orient="vertical", command=self.tree_borrows.yview)
        sb.grid(row=1, column=1, sticky="ns", padx=(0, 8), pady=(0, 10))
        self.tree_borrows.configure(yscrollcommand=sb.set)
        apply_striped_rows(self.tree_borrows)

        self.lbl_list_footer = ctk.CTkLabel(
            p, text="", font=config.FONT_SMALL, text_color=config.COLOR_TEXT_MUTED, anchor="w"
        )
        self.lbl_list_footer.grid(row=2, column=0, columnspan=2, sticky="ew", padx=14, pady=(0, 8))

    def _load_borrows(self):
        for item in self.tree_borrows.get_children():
            self.tree_borrows.delete(item)

        flt = self.FILTER_MAP.get(self.filter_var.get(), "all")
        query = self.ent_search.get().strip()
        records = BorrowService.get_borrows(filter_status=flt, query=query)

        overdue_cnt = 0
        borrowing_cnt = 0
        for r in records:
            eff = r.effective_status
            if eff == "overdue":
                tag = "status_overdue"
                overdue_cnt += 1
            elif eff == "returned":
                tag = "status_returned"
            else:
                tag = "status_borrowing"
                borrowing_cnt += 1

            self.tree_borrows.insert(
                "",
                "end",
                values=(
                    r.borrow_id,
                    r.card_code,
                    r.reader_name,
                    r.book_titles,
                    r.book_count,
                    format_date_vn(r.borrow_date),
                    format_date_vn(r.due_date),
                    format_date_vn(r.return_date),
                    r.status_label,
                ),
                tags=(tag,),
            )

        self.lbl_list_footer.configure(
            text=f"Tổng: {len(records)} phiếu  |  Đang mượn trong hạn: {borrowing_cnt}  |  Quá hạn: {overdue_cnt}"
        )

    def _get_selected_borrow_id(self):
        sel = self.tree_borrows.selection()
        if not sel:
            messagebox.showwarning("Chưa chọn phiếu", "Vui lòng chọn một phiếu mượn trong danh sách.")
            return None
        return int(self.tree_borrows.item(sel[0])["values"][0])

    def _extend_selected(self):
        bid = self._get_selected_borrow_id()
        if not bid:
            return
        ok, msg = BorrowService.extend_borrow(bid, extra_days=7)
        if ok:
            messagebox.showinfo("Thành công", msg)
            self._load_borrows()
        else:
            messagebox.showwarning("Không thể gia hạn", msg)

    def _show_detail_dialog(self):
        bid = self._get_selected_borrow_id()
        if not bid:
            return
        details = BorrowService.get_borrow_details(bid)
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Chi tiết phiếu mượn #{bid}")
        dialog.configure(fg_color=config.COLOR_SURFACE)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        center_window(dialog, 640, 360)

        body = ctk.CTkFrame(dialog, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=20, pady=16)

        ctk.CTkLabel(body, text=f"Chi tiết sách trong phiếu mượn #{bid}", font=config.FONT_H2, text_color=config.COLOR_PRIMARY).pack(
            anchor="w", pady=(0, 10)
        )

        cols = ("isbn", "title", "author", "price", "status", "ret_date")
        tree = ttk.Treeview(body, columns=cols, show="headings")
        for cid, text, w, anchor in [
            ("isbn", "ISBN", 110, "w"),
            ("title", "Tên sách", 180, "w"),
            ("author", "Tác giả", 110, "w"),
            ("price", "Giá bìa", 85, "e"),
            ("status", "Tình trạng", 95, "center"),
            ("ret_date", "Ngày trả", 85, "center"),
        ]:
            tree.heading(cid, text=text)
            tree.column(cid, width=w, anchor=anchor)
        tree.pack(fill="both", expand=True)
        apply_striped_rows(tree)

        st_labels = {
            "borrowing": "Đang mượn",
            "normal": "Bình thường",
            "damaged": "Hư hỏng",
            "lost": "Mất sách",
        }
        for i, d in enumerate(details):
            tag = "evenrow" if i % 2 == 0 else "oddrow"
            tree.insert(
                "",
                "end",
                values=(
                    d.isbn,
                    d.title,
                    d.author,
                    format_currency(d.price),
                    st_labels.get(d.return_status, d.return_status),
                    format_date_vn(d.return_date),
                ),
                tags=(tag,),
            )

        ctk.CTkButton(
            body, text="Đóng", width=90, height=32, corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_NEUTRAL_BTN, hover_color=config.COLOR_NEUTRAL_BTN_HOVER,
            text_color=config.COLOR_TEXT, command=dialog.destroy,
        ).pack(anchor="e", pady=(12, 0))

    def _open_return_dialog(self):
        bid = self._get_selected_borrow_id()
        if not bid:
            return

        sel_vals = self.tree_borrows.item(self.tree_borrows.selection()[0])["values"]
        if str(sel_vals[8]) == "Đã trả":
            messagebox.showinfo("Thông báo", f"Phiếu mượn #{bid} đã được trả hoàn tất trước đó.")
            return

        details = BorrowService.get_borrow_details(bid)
        if not details:
            messagebox.showerror("Lỗi", "Không tìm thấy chi tiết sách của phiếu mượn.")
            return

        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Lập phiếu trả sách - Phiếu #{bid}")
        dialog.configure(fg_color=config.COLOR_SURFACE)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        center_window(dialog, 680, 480)

        body = ctk.CTkFrame(dialog, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=22, pady=16)
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(
            body,
            text=f"Lập phiếu trả — Phiếu #{bid} ({sel_vals[1]} - {sel_vals[2]})",
            font=config.FONT_H2,
            text_color=config.COLOR_PRIMARY,
        ).grid(row=0, column=0, sticky="w", pady=(0, 4))

        ctk.CTkLabel(
            body,
            text=f"Ngày mượn: {sel_vals[5]}   |   Ngày hẹn trả: {sel_vals[6]}   |   Ngày trả hôm nay: {date.today().strftime('%d/%m/%Y')}",
            font=config.FONT_SMALL,
            text_color=config.COLOR_TEXT_MUTED,
        ).grid(row=1, column=0, sticky="w", pady=(0, 12))

        # Danh sách sách & chọn tình trạng từng cuốn
        scroll = ctk.CTkScrollableFrame(
            body,
            fg_color=config.COLOR_ROW_ALT,
            corner_radius=config.RADIUS_SM,
            border_width=1,
            border_color=config.COLOR_BORDER,
        )
        scroll.grid(row=2, column=0, sticky="nsew", pady=(0, 12))
        scroll.grid_columnconfigure(0, weight=1)

        cond_vars = {}
        lbl_preview = ctk.CTkLabel(
            body,
            text="",
            font=config.FONT_BODY_BOLD,
            text_color=config.COLOR_DANGER,
            justify="left",
            anchor="w",
        )
        lbl_preview.grid(row=3, column=0, sticky="ew", pady=(0, 10))

        def update_fine_preview(*_args):
            cond_map = {did: self.CONDITION_LABELS[var.get()] for did, var in cond_vars.items()}
            preview = BorrowService.preview_return_fines(bid, cond_map)
            if preview["total_fine"] > 0:
                lines = [f"Số ngày trễ hạn: {preview['overdue_days']} ngày   |   Tổng tiền phạt dự kiến: {format_currency(preview['total_fine'])}"]
                for it in preview["items"]:
                    if it["total_amount"] > 0:
                        lines.append(f"  - {it['title']}: {format_currency(it['total_amount'])} ({it['reason']})")
                lbl_preview.configure(text="\n".join(lines), text_color=config.COLOR_DANGER)
            else:
                lbl_preview.configure(
                    text="Trả đúng hạn, sách nguyên vẹn — Không phát sinh tiền phạt.",
                    text_color=config.COLOR_SUCCESS,
                )

        for idx, d in enumerate(details):
            row_f = ctk.CTkFrame(scroll, fg_color=config.COLOR_SURFACE, corner_radius=config.RADIUS_SM)
            row_f.grid(row=idx, column=0, sticky="ew", padx=6, pady=4)
            row_f.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                row_f,
                text=f"{d.title}  ({d.isbn})  —  Giá bìa: {format_currency(d.price)}",
                font=config.FONT_BODY,
                text_color=config.COLOR_TEXT,
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=10, pady=8)

            var = ctk.StringVar(value="Bình thường")
            cond_vars[d.detail_id] = var
            cb = ctk.CTkComboBox(
                row_f,
                values=list(self.CONDITION_LABELS.keys()),
                variable=var,
                width=130,
                height=30,
                corner_radius=config.RADIUS_SM,
                border_color=config.COLOR_BORDER,
                fg_color=config.COLOR_SURFACE,
                button_color=config.COLOR_PRIMARY,
                command=update_fine_preview,
            )
            cb.grid(row=0, column=1, padx=10, pady=8)

        # Ghi chú trả sách
        note_row = ctk.CTkFrame(body, fg_color="transparent")
        note_row.grid(row=4, column=0, sticky="ew", pady=(0, 12))
        note_row.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(note_row, text="Ghi chú:", font=config.FONT_SMALL_BOLD).grid(row=0, column=0, padx=(0, 8))
        ent_note = ctk.CTkEntry(
            note_row,
            placeholder_text="Ghi chú tình trạng sách khi trả (không bắt buộc)...",
            height=32,
            corner_radius=config.RADIUS_SM,
            border_color=config.COLOR_BORDER,
        )
        ent_note.grid(row=0, column=1, sticky="ew")

        update_fine_preview()

        btn_bar = ctk.CTkFrame(body, fg_color="transparent")
        btn_bar.grid(row=5, column=0, sticky="e")

        def on_confirm_return():
            cond_map = {did: self.CONDITION_LABELS[var.get()] for did, var in cond_vars.items()}
            ok, msg = BorrowService.process_return(bid, cond_map, note=ent_note.get())
            if ok:
                messagebox.showinfo("Hoàn tất trả sách", msg, parent=dialog)
                dialog.destroy()
                self.refresh()
            else:
                messagebox.showerror("Lỗi", msg, parent=dialog)

        ctk.CTkButton(
            btn_bar, text="Hủy", width=85, height=34, corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_NEUTRAL_BTN, hover_color=config.COLOR_NEUTRAL_BTN_HOVER,
            text_color=config.COLOR_TEXT, command=dialog.destroy,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            btn_bar, text="Xác nhận trả sách", width=150, height=34, corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_ACCENT, hover_color=config.COLOR_ACCENT_HOVER,
            font=config.FONT_SMALL_BOLD, command=on_confirm_return,
        ).pack(side="left")

    # ==================== TAB 2: LẬP PHIẾU MƯỢN MỚI ====================
    def _build_create_panel(self):
        p = self.tab_create
        p.grid_rowconfigure(0, weight=1)
        p.grid_columnconfigure(0, weight=4)
        p.grid_columnconfigure(1, weight=6)

        # --- Cột trái: Thông tin độc giả & hạn trả ---
        left = ctk.CTkFrame(
            p,
            fg_color=config.COLOR_ROW_ALT,
            corner_radius=config.RADIUS_MD,
            border_width=1,
            border_color=config.COLOR_BORDER,
        )
        left.grid(row=0, column=0, sticky="nsew", padx=(12, 8), pady=12)
        left.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(left, text="1. Thông tin độc giả & Thời hạn", font=config.FONT_H2, text_color=config.COLOR_PRIMARY).grid(
            row=0, column=0, sticky="w", padx=16, pady=(14, 10)
        )

        ctk.CTkLabel(left, text="Tìm độc giả (mã thẻ hoặc họ tên):", font=config.FONT_SMALL_BOLD).grid(
            row=1, column=0, sticky="w", padx=16, pady=(0, 4)
        )
        self.ent_reader = ctk.CTkEntry(
            left,
            placeholder_text="Gõ mã thẻ (VD: DG001) hoặc tên độc giả...",
            height=34,
            corner_radius=config.RADIUS_SM,
            border_color=config.COLOR_BORDER,
            fg_color=config.COLOR_SURFACE,
        )
        self.ent_reader.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 10))

        self.reader_ac = AutocompleteManager(
            self.ent_reader,
            search_fn=lambda q: ReaderService.get_all_readers(query=q),
            format_fn=lambda r: f"{r.card_code} - {r.full_name}  ({r.card_state_label} | Đang mượn: {r.borrowing_count})",
            on_select_callback=self._select_reader,
        )

        # Khung hiển thị thông tin thẻ độc giả đã chọn
        self.reader_info_box = ctk.CTkFrame(
            left,
            fg_color=config.COLOR_SURFACE,
            corner_radius=config.RADIUS_SM,
            border_width=1,
            border_color=config.COLOR_BORDER,
        )
        self.reader_info_box.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 14))
        self.lbl_reader_info = ctk.CTkLabel(
            self.reader_info_box,
            text="Chưa chọn độc giả.\nHãy tìm và chọn từ danh sách gợi ý ở trên.",
            font=config.FONT_SMALL,
            text_color=config.COLOR_TEXT_MUTED,
            justify="left",
            anchor="w",
        )
        self.lbl_reader_info.pack(fill="x", padx=12, pady=10)

        # Ngày hẹn trả
        ctk.CTkLabel(left, text="Ngày hẹn trả (DD/MM/YYYY):", font=config.FONT_SMALL_BOLD).grid(
            row=4, column=0, sticky="w", padx=16, pady=(0, 4)
        )
        self.ent_due_date = ctk.CTkEntry(
            left,
            height=34,
            corner_radius=config.RADIUS_SM,
            border_color=config.COLOR_BORDER,
            fg_color=config.COLOR_SURFACE,
        )
        self.ent_due_date.grid(row=5, column=0, sticky="ew", padx=16, pady=(0, 10))

        ctk.CTkLabel(left, text="Ghi chú phiếu mượn:", font=config.FONT_SMALL_BOLD).grid(
            row=6, column=0, sticky="w", padx=16, pady=(0, 4)
        )
        self.ent_borrow_note = ctk.CTkEntry(
            left,
            placeholder_text="Ghi chú thêm (nếu có)...",
            height=34,
            corner_radius=config.RADIUS_SM,
            border_color=config.COLOR_BORDER,
            fg_color=config.COLOR_SURFACE,
        )
        self.ent_borrow_note.grid(row=7, column=0, sticky="ew", padx=16, pady=(0, 16))

        # --- Cột phải: Chọn sách mượn ---
        right = ctk.CTkFrame(
            p,
            fg_color=config.COLOR_ROW_ALT,
            corner_radius=config.RADIUS_MD,
            border_width=1,
            border_color=config.COLOR_BORDER,
        )
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 12), pady=12)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(3, weight=1)

        ctk.CTkLabel(right, text="2. Chọn sách cho mượn", font=config.FONT_H2, text_color=config.COLOR_PRIMARY).grid(
            row=0, column=0, sticky="w", padx=16, pady=(14, 10)
        )

        ctk.CTkLabel(right, text="Tìm sách (tên sách, tác giả, NXB hoặc ISBN):", font=config.FONT_SMALL_BOLD).grid(
            row=1, column=0, sticky="w", padx=16, pady=(0, 4)
        )
        self.ent_book_search = ctk.CTkEntry(
            right,
            placeholder_text="Gõ tên sách hoặc mã ISBN để thêm vào phiếu...",
            height=34,
            corner_radius=config.RADIUS_SM,
            border_color=config.COLOR_BORDER,
            fg_color=config.COLOR_SURFACE,
        )
        self.ent_book_search.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 10))

        self.book_ac = AutocompleteManager(
            self.ent_book_search,
            search_fn=lambda q: BookService.search_books(query=q),
            format_fn=lambda b: f"{b.title}  |  {b.author}  |  Còn: {b.available_quantity}/{b.total_quantity}",
            on_select_callback=self._add_book_to_cart,
        )

        # Bảng sách sẽ mượn
        table_holder = ctk.CTkFrame(right, fg_color=config.COLOR_SURFACE, corner_radius=config.RADIUS_SM)
        table_holder.grid(row=3, column=0, sticky="nsew", padx=16, pady=(0, 10))
        table_holder.grid_columnconfigure(0, weight=1)
        table_holder.grid_rowconfigure(0, weight=1)

        cols = ("isbn", "title", "author", "location", "avail")
        self.tree_cart = ttk.Treeview(table_holder, columns=cols, show="headings")
        for cid, text, w, anchor in [
            ("isbn", "ISBN", 110, "w"),
            ("title", "Tên sách", 200, "w"),
            ("author", "Tác giả", 120, "w"),
            ("location", "Vị trí kệ", 80, "center"),
            ("avail", "Còn lại", 65, "center"),
        ]:
            self.tree_cart.heading(cid, text=text)
            self.tree_cart.column(cid, width=w, anchor=anchor)
        self.tree_cart.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        apply_striped_rows(self.tree_cart)

        # Thanh nút xác nhận
        actions = ctk.CTkFrame(right, fg_color="transparent")
        actions.grid(row=4, column=0, sticky="ew", padx=16, pady=(0, 14))
        actions.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(
            actions,
            text="Xóa sách đã chọn",
            width=125,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_NEUTRAL_BTN,
            hover_color=config.COLOR_NEUTRAL_BTN_HOVER,
            text_color=config.COLOR_TEXT,
            font=config.FONT_SMALL_BOLD,
            command=self._remove_from_cart,
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            actions,
            text="Xác nhận lập phiếu mượn",
            width=190,
            height=36,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_PRIMARY,
            hover_color=config.COLOR_PRIMARY_HOVER,
            font=config.FONT_BODY_BOLD,
            command=self._submit_borrow,
        ).grid(row=0, column=2, sticky="e")

        self._reset_create_form()

    def _select_reader(self, reader):
        self.selected_reader = ReaderService.get_by_id(reader.reader_id) or reader
        self.ent_reader.delete(0, "end")
        self.ent_reader.insert(0, f"{self.selected_reader.card_code} - {self.selected_reader.full_name}")

        r = self.selected_reader
        info_text = (
            f"Mã thẻ: {r.card_code}   |   Họ tên: {r.full_name}\n"
            f"Hạn thẻ: {format_date_vn(r.expiry_date)} ({r.card_state_label})\n"
            f"Đang mượn: {r.borrowing_count} cuốn   |   Nợ phạt: {format_currency(r.unpaid_fine)}"
        )
        color = config.COLOR_DANGER if r.card_state in ("expired", "locked") else (
            config.COLOR_WARNING if r.card_state == "expiring" else config.COLOR_TEXT
        )
        self.lbl_reader_info.configure(text=info_text, text_color=color)

    def _add_book_to_cart(self, book):
        self.ent_book_search.delete(0, "end")
        if book.available_quantity <= 0:
            messagebox.showwarning("Hết sách", f"Sách '{book.title}' hiện không còn bản sao nào trên kệ.")
            return
        if any(b.isbn == book.isbn for b in self.borrow_cart):
            messagebox.showwarning("Trùng sách", f"Sách '{book.title}' đã có trong danh sách mượn.")
            return
        self.borrow_cart.append(book)
        self._refresh_cart()

    def _remove_from_cart(self):
        sel = self.tree_cart.selection()
        if not sel:
            return
        isbn = str(self.tree_cart.item(sel[0])["values"][0])
        self.borrow_cart = [b for b in self.borrow_cart if b.isbn != isbn]
        self._refresh_cart()

    def _refresh_cart(self):
        for item in self.tree_cart.get_children():
            self.tree_cart.delete(item)
        for i, b in enumerate(self.borrow_cart):
            tag = "evenrow" if i % 2 == 0 else "oddrow"
            self.tree_cart.insert(
                "",
                "end",
                values=(b.isbn, b.title, b.author, b.shelf_location or "—", b.available_quantity),
                tags=(tag,),
            )

    def _reset_create_form(self):
        self.selected_reader = None
        self.borrow_cart = []
        self.ent_reader.delete(0, "end")
        self.ent_book_search.delete(0, "end")
        self.ent_borrow_note.delete(0, "end")
        self.lbl_reader_info.configure(
            text="Chưa chọn độc giả.\nHãy tìm và chọn từ danh sách gợi ý ở trên.",
            text_color=config.COLOR_TEXT_MUTED,
        )
        default_days = SettingsService.get_all()["max_borrow_days"]
        default_due = (date.today() + timedelta(days=default_days)).strftime("%d/%m/%Y")
        self.ent_due_date.delete(0, "end")
        self.ent_due_date.insert(0, default_due)
        self._refresh_cart()

    def _submit_borrow(self):
        if not self.selected_reader:
            messagebox.showwarning("Thiếu độc giả", "Vui lòng chọn độc giả từ ô tìm kiếm.")
            return
        if not self.borrow_cart:
            messagebox.showwarning("Chưa chọn sách", "Vui lòng thêm ít nhất một cuốn sách vào phiếu mượn.")
            return

        user_id = self.current_user.user_id if self.current_user else None
        isbns = [b.isbn for b in self.borrow_cart]
        ok, msg = BorrowService.create_borrow(
            reader_id=self.selected_reader.reader_id,
            user_id=user_id,
            isbn_list=isbns,
            due_date_str=self.ent_due_date.get(),
            note=self.ent_borrow_note.get(),
        )
        if ok:
            messagebox.showinfo("Thành công", msg)
            self._reset_create_form()
            self._load_borrows()
            self.tabview.set("Danh sách Phiếu mượn & Trả sách")
        else:
            messagebox.showerror("Không thể lập phiếu mượn", msg)

    def refresh(self):
        self._load_borrows()
