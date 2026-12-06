import customtkinter as ctk
from tkinter import ttk, messagebox
import config
from services.book_service import BookService
from services.category_service import CategoryService
from views.ui_utils import style_treeview, apply_striped_rows, center_window
from utils.validators import format_currency


class BooksTab(ctk.CTkFrame):
    """Màn hình Quản lý Sách & Thể loại (bảng toàn chiều ngang + Modal thêm/sửa)."""

    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(header, text="Quản lý Sách & Thể loại", font=config.FONT_H1, text_color=config.COLOR_TEXT).grid(
            row=0, column=0, sticky="w"
        )

        # Tabview chuyển giữa Danh mục Sách & Danh mục Thể loại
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
        self.tab_books = self.tabview.add("Danh mục Sách")
        self.tab_cats = self.tabview.add("Quản lý Thể loại")

        self._categories_cache = []
        self._build_books_panel()
        self._build_categories_panel()
        self.refresh()

    def focus_search(self):
        self.tabview.set("Danh mục Sách")
        self.ent_search.focus()

    # ==================== DANH MỤC SÁCH ====================
    def _build_books_panel(self):
        p = self.tab_books
        p.grid_columnconfigure(0, weight=1)
        p.grid_rowconfigure(1, weight=1)

        # Toolbar trên cùng
        toolbar = ctk.CTkFrame(p, fg_color="transparent")
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=12, pady=(8, 10))
        toolbar.grid_columnconfigure(0, weight=1)

        left_bar = ctk.CTkFrame(toolbar, fg_color="transparent")
        left_bar.grid(row=0, column=0, sticky="w")

        self.ent_search = ctk.CTkEntry(
            left_bar,
            placeholder_text="Tìm theo tên sách, tác giả, nhà xuất bản, ISBN, vị trí kệ...",
            width=360,
            height=34,
            corner_radius=config.RADIUS_SM,
            border_width=1,
            border_color=config.COLOR_BORDER,
            fg_color=config.COLOR_INPUT_BG,
            font=config.FONT_BODY,
        )
        self.ent_search.pack(side="left", padx=(0, 8))
        self.ent_search.bind("<KeyRelease>", lambda _e: self._load_books())

        self.cat_filter_var = ctk.StringVar(value="Tất cả thể loại")
        self.cb_cat_filter = ctk.CTkComboBox(
            left_bar,
            values=["Tất cả thể loại"],
            variable=self.cat_filter_var,
            width=180,
            height=34,
            corner_radius=config.RADIUS_SM,
            border_color=config.COLOR_BORDER,
            fg_color=config.COLOR_SURFACE,
            button_color=config.COLOR_PRIMARY,
            command=lambda _v: self._load_books(),
        )
        self.cb_cat_filter.pack(side="left")

        right_bar = ctk.CTkFrame(toolbar, fg_color="transparent")
        right_bar.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            right_bar,
            text="+ Thêm sách",
            width=105,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_PRIMARY,
            hover_color=config.COLOR_PRIMARY_HOVER,
            font=config.FONT_SMALL_BOLD,
            command=lambda: self._open_book_dialog(None),
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            right_bar,
            text="Sửa",
            width=70,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_NEUTRAL_BTN,
            hover_color=config.COLOR_NEUTRAL_BTN_HOVER,
            text_color=config.COLOR_TEXT,
            font=config.FONT_SMALL_BOLD,
            command=self._edit_selected_book,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            right_bar,
            text="Xóa",
            width=70,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_DANGER,
            hover_color=config.COLOR_DANGER_HOVER,
            font=config.FONT_SMALL_BOLD,
            command=self._delete_selected_book,
        ).pack(side="left")

        # Bảng sách toàn chiều ngang
        style_treeview()
        cols = ("isbn", "title", "author", "publisher", "category", "location", "price", "stock")
        self.tree_books = ttk.Treeview(p, columns=cols, show="headings")
        col_defs = [
            ("isbn", "Mã / ISBN", 115, "w"),
            ("title", "Tên sách", 230, "w"),
            ("author", "Tác giả", 145, "w"),
            ("publisher", "Nhà xuất bản", 135, "w"),
            ("category", "Thể loại", 125, "w"),
            ("location", "Vị trí kệ", 85, "center"),
            ("price", "Giá bìa", 95, "e"),
            ("stock", "Còn / Tổng", 85, "center"),
        ]
        for cid, text, w, anchor in col_defs:
            self.tree_books.heading(cid, text=text)
            self.tree_books.column(cid, width=w, anchor=anchor)

        self.tree_books.grid(row=1, column=0, sticky="nsew", padx=(12, 0), pady=(0, 12))
        self.tree_books.bind("<Double-1>", lambda _e: self._edit_selected_book())

        sb = ttk.Scrollbar(p, orient="vertical", command=self.tree_books.yview)
        sb.grid(row=1, column=1, sticky="ns", padx=(0, 8), pady=(0, 12))
        self.tree_books.configure(yscrollcommand=sb.set)
        apply_striped_rows(self.tree_books)

        self.lbl_book_footer = ctk.CTkLabel(
            p, text="", font=config.FONT_SMALL, text_color=config.COLOR_TEXT_MUTED, anchor="w"
        )
        self.lbl_book_footer.grid(row=2, column=0, columnspan=2, sticky="ew", padx=14, pady=(0, 8))

    def _load_books(self):
        for item in self.tree_books.get_children():
            self.tree_books.delete(item)

        query = self.ent_search.get().strip()
        selected_cat_name = self.cat_filter_var.get()
        cat_id = None
        if selected_cat_name != "Tất cả thể loại":
            for c in self._categories_cache:
                if c.name == selected_cat_name:
                    cat_id = c.category_id
                    break

        books = BookService.search_books(query=query, category_id=cat_id)
        for i, b in enumerate(books):
            if b.available_quantity == 0:
                tag = "status_overdue"
            elif b.available_quantity <= 2:
                tag = "status_warning"
            else:
                tag = "evenrow" if i % 2 == 0 else "oddrow"
            self.tree_books.insert(
                "",
                "end",
                values=(
                    b.isbn,
                    b.title,
                    b.author,
                    b.publisher or "—",
                    b.category_name,
                    b.shelf_location or "—",
                    format_currency(b.price),
                    f"{b.available_quantity} / {b.total_quantity}",
                ),
                tags=(tag,),
            )

        total_copies = sum(b.total_quantity for b in books)
        avail_copies = sum(b.available_quantity for b in books)
        self.lbl_book_footer.configure(
            text=f"Hiển thị {len(books)} đầu sách  |  Tổng bản sao: {total_copies}  |  Sẵn sàng trên kệ: {avail_copies}"
        )

    def _edit_selected_book(self):
        sel = self.tree_books.selection()
        if not sel:
            messagebox.showwarning("Chưa chọn sách", "Vui lòng chọn một cuốn sách trong bảng.")
            return
        isbn = str(self.tree_books.item(sel[0])["values"][0])
        book = BookService.get_by_isbn(isbn)
        if book:
            self._open_book_dialog(book)

    def _delete_selected_book(self):
        sel = self.tree_books.selection()
        if not sel:
            messagebox.showwarning("Chưa chọn sách", "Vui lòng chọn một cuốn sách cần xóa.")
            return
        vals = self.tree_books.item(sel[0])["values"]
        isbn, title = str(vals[0]), str(vals[1])
        if messagebox.askyesno("Xác nhận xóa", f"Bạn có chắc muốn xóa sách:\n'{title}' (ISBN: {isbn})?"):
            ok, msg = BookService.delete_book(isbn)
            if ok:
                messagebox.showinfo("Thành công", msg)
                self.refresh()
            else:
                messagebox.showerror("Không thể xóa", msg)

    def _open_book_dialog(self, book=None):
        categories = CategoryService.get_all()
        if not categories:
            messagebox.showwarning("Thiếu thể loại", "Vui lòng thêm ít nhất một thể loại trước khi thêm sách.")
            return

        is_edit = book is not None
        dialog = ctk.CTkToplevel(self)
        dialog.title("Cập nhật thông tin sách" if is_edit else "Thêm sách mới")
        dialog.configure(fg_color=config.COLOR_SURFACE)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        center_window(dialog, 520, 520)

        body = ctk.CTkFrame(dialog, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=24, pady=18)
        body.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            body,
            text="Cập nhật thông tin sách" if is_edit else "Thêm sách mới vào thư viện",
            font=config.FONT_H2,
            text_color=config.COLOR_PRIMARY,
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 14))

        cat_names = [c.name for c in categories]
        cat_name_to_id = {c.name: c.category_id for c in categories}

        fields_spec = [
            ("isbn", "Mã sách / ISBN *", book.isbn if is_edit else ""),
            ("title", "Tên sách *", book.title if is_edit else ""),
            ("author", "Tác giả *", book.author if is_edit else ""),
            ("publisher", "Nhà xuất bản", book.publisher if is_edit else ""),
            ("publish_year", "Năm xuất bản", str(book.publish_year) if (is_edit and book.publish_year) else ""),
            ("price", "Giá bìa (VND) *", str(int(book.price)) if is_edit else "0"),
            ("total_quantity", "Tổng số lượng *", str(book.total_quantity) if is_edit else "1"),
            ("shelf_location", "Vị trí kệ", book.shelf_location if is_edit else ""),
        ]

        entries = {}
        row_idx = 1
        for key, label, init_val in fields_spec:
            ctk.CTkLabel(body, text=label, font=config.FONT_SMALL_BOLD, text_color=config.COLOR_TEXT).grid(
                row=row_idx, column=0, sticky="w", pady=5, padx=(0, 12)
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
            if key == "isbn" and is_edit:
                ent.configure(state="disabled", fg_color=config.COLOR_ROW_ALT)
            ent.grid(row=row_idx, column=1, sticky="ew", pady=5)
            entries[key] = ent
            row_idx += 1

        ctk.CTkLabel(body, text="Thể loại *", font=config.FONT_SMALL_BOLD, text_color=config.COLOR_TEXT).grid(
            row=row_idx, column=0, sticky="w", pady=5, padx=(0, 12)
        )
        default_cat = book.category_name if (is_edit and book.category_name in cat_names) else cat_names[0]
        cb_cat = ctk.CTkComboBox(
            body,
            values=cat_names,
            height=34,
            corner_radius=config.RADIUS_SM,
            border_color=config.COLOR_BORDER,
            fg_color=config.COLOR_SURFACE,
            button_color=config.COLOR_PRIMARY,
        )
        cb_cat.set(default_cat)
        cb_cat.grid(row=row_idx, column=1, sticky="ew", pady=5)
        row_idx += 1

        btn_bar = ctk.CTkFrame(body, fg_color="transparent")
        btn_bar.grid(row=row_idx, column=0, columnspan=2, sticky="e", pady=(18, 0))

        def on_save():
            isbn = book.isbn if is_edit else entries["isbn"].get().strip()
            cat_id = cat_name_to_id.get(cb_cat.get())
            if is_edit:
                ok, msg = BookService.update_book(
                    isbn,
                    entries["title"].get(),
                    entries["author"].get(),
                    entries["publisher"].get(),
                    entries["publish_year"].get(),
                    cat_id,
                    entries["price"].get(),
                    entries["total_quantity"].get(),
                    entries["shelf_location"].get(),
                )
            else:
                ok, msg = BookService.add_book(
                    isbn,
                    entries["title"].get(),
                    entries["author"].get(),
                    entries["publisher"].get(),
                    entries["publish_year"].get(),
                    cat_id,
                    entries["price"].get(),
                    entries["total_quantity"].get(),
                    entries["shelf_location"].get(),
                )
            if ok:
                messagebox.showinfo("Thành công", msg, parent=dialog)
                dialog.destroy()
                self.refresh()
            else:
                messagebox.showerror("Dữ liệu không hợp lệ", msg, parent=dialog)

        ctk.CTkButton(
            btn_bar,
            text="Hủy",
            width=85,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_NEUTRAL_BTN,
            hover_color=config.COLOR_NEUTRAL_BTN_HOVER,
            text_color=config.COLOR_TEXT,
            command=dialog.destroy,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_bar,
            text="Lưu thông tin",
            width=120,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_PRIMARY,
            hover_color=config.COLOR_PRIMARY_HOVER,
            font=config.FONT_SMALL_BOLD,
            command=on_save,
        ).pack(side="left")

    # ==================== QUẢN LÝ THỂ LOẠI ====================
    def _build_categories_panel(self):
        p = self.tab_cats
        p.grid_columnconfigure(0, weight=1)
        p.grid_rowconfigure(1, weight=1)

        toolbar = ctk.CTkFrame(p, fg_color="transparent")
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=12, pady=(8, 10))
        toolbar.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            toolbar,
            text="Danh mục thể loại sách trong thư viện",
            font=config.FONT_BODY_BOLD,
            text_color=config.COLOR_TEXT_MUTED,
        ).grid(row=0, column=0, sticky="w")

        btns = ctk.CTkFrame(toolbar, fg_color="transparent")
        btns.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            btns,
            text="+ Thêm thể loại",
            width=120,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_PRIMARY,
            hover_color=config.COLOR_PRIMARY_HOVER,
            font=config.FONT_SMALL_BOLD,
            command=lambda: self._open_category_dialog(None),
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btns,
            text="Sửa",
            width=70,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_NEUTRAL_BTN,
            hover_color=config.COLOR_NEUTRAL_BTN_HOVER,
            text_color=config.COLOR_TEXT,
            font=config.FONT_SMALL_BOLD,
            command=self._edit_selected_category,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btns,
            text="Xóa",
            width=70,
            height=34,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_DANGER,
            hover_color=config.COLOR_DANGER_HOVER,
            font=config.FONT_SMALL_BOLD,
            command=self._delete_selected_category,
        ).pack(side="left")

        cols = ("id", "name", "description", "count")
        self.tree_cats = ttk.Treeview(p, columns=cols, show="headings")
        for cid, text, w, anchor in [
            ("id", "Mã", 60, "center"),
            ("name", "Tên thể loại", 220, "w"),
            ("description", "Mô tả", 420, "w"),
            ("count", "Số đầu sách", 110, "center"),
        ]:
            self.tree_cats.heading(cid, text=text)
            self.tree_cats.column(cid, width=w, anchor=anchor)
        self.tree_cats.grid(row=1, column=0, sticky="nsew", padx=(12, 0), pady=(0, 12))
        self.tree_cats.bind("<Double-1>", lambda _e: self._edit_selected_category())

        sb = ttk.Scrollbar(p, orient="vertical", command=self.tree_cats.yview)
        sb.grid(row=1, column=1, sticky="ns", padx=(0, 8), pady=(0, 12))
        self.tree_cats.configure(yscrollcommand=sb.set)
        apply_striped_rows(self.tree_cats)

    def _load_categories(self):
        self._categories_cache = CategoryService.get_all()

        # Cập nhật dropdown lọc thể loại ở tab Sách
        cat_values = ["Tất cả thể loại"] + [c.name for c in self._categories_cache]
        self.cb_cat_filter.configure(values=cat_values)
        if self.cat_filter_var.get() not in cat_values:
            self.cat_filter_var.set("Tất cả thể loại")

        for item in self.tree_cats.get_children():
            self.tree_cats.delete(item)
        for i, c in enumerate(self._categories_cache):
            tag = "evenrow" if i % 2 == 0 else "oddrow"
            self.tree_cats.insert(
                "",
                "end",
                values=(c.category_id, c.name, c.description or "—", c.book_count),
                tags=(tag,),
            )

    def _edit_selected_category(self):
        sel = self.tree_cats.selection()
        if not sel:
            messagebox.showwarning("Chưa chọn", "Vui lòng chọn một thể loại.")
            return
        vals = self.tree_cats.item(sel[0])["values"]
        cat_id = int(vals[0])
        cat = next((c for c in self._categories_cache if c.category_id == cat_id), None)
        if cat:
            self._open_category_dialog(cat)

    def _delete_selected_category(self):
        sel = self.tree_cats.selection()
        if not sel:
            messagebox.showwarning("Chưa chọn", "Vui lòng chọn thể loại cần xóa.")
            return
        vals = self.tree_cats.item(sel[0])["values"]
        cat_id, name = int(vals[0]), str(vals[1])
        if messagebox.askyesno("Xác nhận xóa", f"Xóa thể loại '{name}'?"):
            ok, msg = CategoryService.delete_category(cat_id)
            if ok:
                messagebox.showinfo("Thành công", msg)
                self.refresh()
            else:
                messagebox.showerror("Không thể xóa", msg)

    def _open_category_dialog(self, category=None):
        is_edit = category is not None
        dialog = ctk.CTkToplevel(self)
        dialog.title("Cập nhật thể loại" if is_edit else "Thêm thể loại mới")
        dialog.configure(fg_color=config.COLOR_SURFACE)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        center_window(dialog, 420, 260)

        body = ctk.CTkFrame(dialog, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=24, pady=18)
        body.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            body,
            text="Cập nhật thể loại" if is_edit else "Thêm thể loại mới",
            font=config.FONT_H2,
            text_color=config.COLOR_PRIMARY,
        ).grid(row=0, column=0, sticky="w", pady=(0, 12))

        ctk.CTkLabel(body, text="Tên thể loại *", font=config.FONT_SMALL_BOLD).grid(row=1, column=0, sticky="w", pady=(0, 4))
        ent_name = ctk.CTkEntry(body, height=34, corner_radius=config.RADIUS_SM, border_color=config.COLOR_BORDER)
        if is_edit:
            ent_name.insert(0, category.name)
        ent_name.grid(row=2, column=0, sticky="ew", pady=(0, 10))

        ctk.CTkLabel(body, text="Mô tả", font=config.FONT_SMALL_BOLD).grid(row=3, column=0, sticky="w", pady=(0, 4))
        ent_desc = ctk.CTkEntry(body, height=34, corner_radius=config.RADIUS_SM, border_color=config.COLOR_BORDER)
        if is_edit:
            ent_desc.insert(0, category.description)
        ent_desc.grid(row=4, column=0, sticky="ew", pady=(0, 16))

        btn_bar = ctk.CTkFrame(body, fg_color="transparent")
        btn_bar.grid(row=5, column=0, sticky="e")

        def on_save():
            if is_edit:
                ok, msg = CategoryService.update_category(category.category_id, ent_name.get(), ent_desc.get())
            else:
                ok, msg = CategoryService.add_category(ent_name.get(), ent_desc.get())
            if ok:
                messagebox.showinfo("Thành công", msg, parent=dialog)
                dialog.destroy()
                self.refresh()
            else:
                messagebox.showerror("Lỗi", msg, parent=dialog)

        ctk.CTkButton(
            btn_bar, text="Hủy", width=80, height=32, corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_NEUTRAL_BTN, hover_color=config.COLOR_NEUTRAL_BTN_HOVER,
            text_color=config.COLOR_TEXT, command=dialog.destroy,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            btn_bar, text="Lưu", width=90, height=32, corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_PRIMARY, hover_color=config.COLOR_PRIMARY_HOVER,
            font=config.FONT_SMALL_BOLD, command=on_save,
        ).pack(side="left")

    def refresh(self):
        self._load_categories()
        self._load_books()
