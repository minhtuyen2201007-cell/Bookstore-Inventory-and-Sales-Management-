import customtkinter as ctk
import sys
import os
from tkinter import ttk, messagebox

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from views.ui_utils import style_treeview, apply_striped_rows
from services.inventory_service import InventoryService
from services.sales_service import SalesService
from models.book import Book
from views.components.chart_widget import ChartWidget
from views.components.low_stock_popup import LowStockPopup
from views.components.revenue_popup import RevenuePopup
from views.components.staff_management_tab import StaffManagementTab

class AdminView(ctk.CTkFrame):
    def __init__(self, master, current_user=None, on_logout=None):
        super().__init__(master, fg_color=config.COLOR_BG)
        self.current_user = current_user
        self.on_logout = on_logout
        
        # Grid layout 2:8 (approx 1:4 with weights 1 and 4)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1) # Sidebar
        self.grid_columnconfigure(1, weight=4) # Main workspace
        
        self._build_sidebar()
        self._build_main_workspace()
        
        # Set default tab
        self.select_tab("Dashboard")

    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, fg_color=config.COLOR_SURFACE, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(5, weight=1) # Push logout to bottom
        
        # Logo / App Name
        self.lbl_logo = ctk.CTkLabel(
            self.sidebar, 
            text="BOOKSTORE", 
            font=config.FONT_H2, 
            text_color=config.COLOR_PRIMARY
        )
        self.lbl_logo.grid(row=0, column=0, padx=20, pady=(30, 10), sticky="w")
        
        # User Avatar/Info
        user_name = self.current_user.full_name if self.current_user else "Admin"
        self.lbl_user = ctk.CTkLabel(
            self.sidebar, 
            text=f"Admin: {user_name}", 
            font=config.FONT_BODY,
            text_color=config.COLOR_TEXT_MUTED
        )
        self.lbl_user.grid(row=1, column=0, padx=20, pady=(0, 30), sticky="w")
        
        # Menu Buttons
        self.btn_dashboard = self._create_menu_btn("Dashboard", 2)
        self.btn_inventory = self._create_menu_btn("Quản lý kho", 3)
        self.btn_staff = self._create_menu_btn("Quản lý nhân viên", 4)
        
        # Logout Button
        self.btn_logout = ctk.CTkButton(
            self.sidebar, 
            text="Đăng xuất", 
            fg_color="transparent", 
            text_color=config.COLOR_DANGER,
            hover_color="#331515",
            anchor="w",
            font=config.FONT_BODY_BOLD,
            command=self._on_logout
        )
        self.btn_logout.grid(row=6, column=0, padx=20, pady=20, sticky="ew")

    def _create_menu_btn(self, text, row):
        btn = ctk.CTkButton(
            self.sidebar,
            text=text,
            fg_color="transparent",
            text_color=config.COLOR_TEXT,
            hover_color="#3A3A3A",
            anchor="w",
            font=config.FONT_BODY,
            height=40,
            corner_radius=8,
            command=lambda t=text: self.select_tab(t)
        )
        btn.grid(row=row, column=0, padx=15, pady=5, sticky="ew")
        return btn

    def _build_main_workspace(self):
        self.main_area = ctk.CTkFrame(self, fg_color=config.COLOR_BG, corner_radius=0)
        self.main_area.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.main_area.grid_rowconfigure(0, weight=1)
        self.main_area.grid_columnconfigure(0, weight=1)
        
        # Initialize tabs dictionary
        self.tabs = {}
        
        # Build individual tabs
        self._build_dashboard_tab()
        self._build_inventory_tab()
        self._build_staff_tab()

    def select_tab(self, tab_name):
        # Reset button colors
        for btn in [self.btn_dashboard, self.btn_inventory, self.btn_staff]:
            btn.configure(fg_color="transparent")
            
        # Highlight selected button
        if tab_name == "Dashboard":
            self.btn_dashboard.configure(fg_color=config.COLOR_PRIMARY)
        elif tab_name == "Quản lý kho":
            self.btn_inventory.configure(fg_color=config.COLOR_PRIMARY)
        elif tab_name == "Quản lý nhân viên":
            self.btn_staff.configure(fg_color=config.COLOR_PRIMARY)
            
        # Hide all tabs
        for tab in self.tabs.values():
            tab.grid_forget()
            
        # Show selected tab
        if tab_name in self.tabs:
            self.tabs[tab_name].grid(row=0, column=0, sticky="nsew")
        
        # Refresh data when switching tabs
        if tab_name == "Dashboard":
            self._refresh_dashboard()
        elif tab_name == "Quản lý kho":
            self._load_inventory()

    # ======================== DASHBOARD ========================
    def _build_dashboard_tab(self):
        tab = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.tabs["Dashboard"] = tab
        tab.grid_columnconfigure(0, weight=1)
        
        lbl_title = ctk.CTkLabel(tab, text="Tổng quan", font=config.FONT_H2)
        lbl_title.grid(row=0, column=0, sticky="w", pady=(0, 20))
        
        # Cards Container
        cards_frame = ctk.CTkFrame(tab, fg_color="transparent")
        cards_frame.grid(row=1, column=0, sticky="ew")
        cards_frame.grid_columnconfigure((0, 1, 2), weight=1)
        
        # Create Summary Cards (store labels for dynamic update)
        self.lbl_revenue_val = self._create_summary_card(cards_frame, "Tổng doanh thu", "0 đ", config.COLOR_PRIMARY, 0)
        self.lbl_sold_val = self._create_summary_card(cards_frame, "Tổng sách trong kho", "0", config.COLOR_SUCCESS, 1)
        self.lbl_low_val = self._create_summary_card(cards_frame, "Sắp hết hàng (<10)", "0", config.COLOR_WARNING, 2)
        
        # Bind click event cho card "Tổng doanh thu" để mở popup chi tiết
        revenue_card = self.lbl_revenue_val.master
        revenue_card.configure(cursor="hand2")
        revenue_card.bind("<Button-1>", lambda e: self._show_revenue_popup())
        self.lbl_revenue_val.configure(cursor="hand2")
        self.lbl_revenue_val.bind("<Button-1>", lambda e: self._show_revenue_popup())

        # Bind click event cho card "Sắp hết hàng" để mở popup chi tiết
        low_card = self.lbl_low_val.master  # Lấy frame cha (card)
        low_card.configure(cursor="hand2")
        low_card.bind("<Button-1>", lambda e: self._show_low_stock_popup())
        self.lbl_low_val.configure(cursor="hand2")
        self.lbl_low_val.bind("<Button-1>", lambda e: self._show_low_stock_popup())
        
        # Biểu đồ thống kê nhân viên
        tab.grid_rowconfigure(2, weight=1)
        self.chart_widget = ChartWidget(tab)
        self.chart_widget.grid(row=2, column=0, sticky="nsew", pady=(10, 0))
        
        self._refresh_dashboard()

    def _create_summary_card(self, parent, title, value, color, column):
        card = ctk.CTkFrame(parent, fg_color=config.COLOR_SURFACE, corner_radius=15)
        card.grid(row=0, column=column, sticky="ew", padx=(0 if column==0 else 10, 10 if column<2 else 0))
        
        lbl_title = ctk.CTkLabel(card, text=title, font=config.FONT_BODY, text_color=config.COLOR_TEXT_MUTED)
        lbl_title.pack(anchor="w", padx=20, pady=(20, 5))
        
        lbl_value = ctk.CTkLabel(card, text=value, font=("Segoe UI", 40, "bold"), text_color=color)
        lbl_value.pack(anchor="w", padx=20, pady=(0, 20))
        return lbl_value
    
    def _refresh_dashboard(self):
        # Revenue
        revenue = SalesService.get_revenue_report()
        self.lbl_revenue_val.configure(text=f"{revenue:,.0f} đ")
        
        # Total books in stock
        books = InventoryService.get_all_books()
        total_stock = sum(b.stock for b in books)
        self.lbl_sold_val.configure(text=str(total_stock))
        
        # Low stock alerts
        low_stock = InventoryService.get_low_stock_alerts(threshold=10)
        self.lbl_low_val.configure(text=str(len(low_stock)))
        
        # Refresh biểu đồ
        if hasattr(self, 'chart_widget'):
            self.chart_widget.refresh()

    def _show_low_stock_popup(self):
        """Mở popup hiển thị chi tiết sách sắp hết hàng."""
        LowStockPopup(self, threshold=10)
        
    def _show_revenue_popup(self):
        """Mở popup hiển thị chi tiết doanh thu."""
        RevenuePopup(self)

    # ======================== INVENTORY ========================
    def _build_inventory_tab(self):
        tab = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.tabs["Quản lý kho"] = tab
        tab.grid_rowconfigure(1, weight=1)
        tab.grid_columnconfigure(0, weight=1)
        
        lbl_title = ctk.CTkLabel(tab, text="Quản lý kho", font=config.FONT_H2)
        lbl_title.grid(row=0, column=0, sticky="w", pady=(0, 20))
        
        content_frame = ctk.CTkFrame(tab, fg_color="transparent")
        content_frame.grid(row=1, column=0, sticky="nsew")
        content_frame.grid_columnconfigure(1, weight=1)
        content_frame.grid_rowconfigure(0, weight=1)
        
        # --- Left Form Frame ---
        form_frame = ctk.CTkFrame(content_frame, fg_color=config.COLOR_SURFACE, corner_radius=10, border_width=1, border_color=config.COLOR_BORDER)
        form_frame.grid(row=0, column=0, sticky="ns", padx=(0, 20))
        
        ctk.CTkLabel(form_frame, text="Thông tin sách", font=config.FONT_H3).grid(row=0, column=0, columnspan=2, pady=15, padx=10)
        
        fields = [("ISBN:", 1), ("Tên sách:", 2), ("Tác giả:", 3), ("Thể loại:", 4), ("Giá nhập:", 5), ("Giá bán:", 6), ("Số lượng:", 7)]
        self.inv_entries = {}
        for text, row in fields:
            ctk.CTkLabel(form_frame, text=text, font=config.FONT_BODY).grid(row=row, column=0, sticky="w", padx=10, pady=8)
            ent = ctk.CTkEntry(form_frame, width=200, height=35, corner_radius=5)
            ent.grid(row=row, column=1, padx=10, pady=8)
            self.inv_entries[text] = ent
            
        # Action Buttons
        btn_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        btn_frame.grid(row=8, column=0, columnspan=2, pady=15)
        
        ctk.CTkButton(btn_frame, text="Thêm", fg_color=config.COLOR_SUCCESS, hover_color="#059669", width=80, command=self._add_book).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Sửa", fg_color=config.COLOR_WARNING, hover_color="#D97706", width=80, command=self._update_book).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Xóa", fg_color=config.COLOR_DANGER, hover_color="#DC2626", width=80, command=self._delete_book).pack(side="left", padx=5)
        
        # Clear button
        ctk.CTkButton(form_frame, text="Làm mới", fg_color="#555555", hover_color="#666666", width=260, command=self._clear_form).grid(row=9, column=0, columnspan=2, pady=(0,15))

        # --- Right Table Frame ---
        table_frame = ctk.CTkFrame(content_frame, fg_color=config.COLOR_SURFACE, corner_radius=10)
        table_frame.grid(row=0, column=1, sticky="nsew")
        table_frame.grid_rowconfigure(1, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        # Search bar inside table frame
        search_frame = ctk.CTkFrame(table_frame, fg_color="transparent")
        search_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=(10,0))
        
        self.inv_search = ctk.CTkEntry(search_frame, placeholder_text="Tìm kiếm sách...", height=35, corner_radius=18, border_width=0, fg_color="#1E1E1E")
        self.inv_search.pack(side="left", fill="x", expand=True, padx=(0,10))
        self.inv_search.bind("<KeyRelease>", lambda e: self._search_inventory())
        
        ctk.CTkButton(search_frame, text="Tìm", width=60, command=self._search_inventory).pack(side="left")
        
        style_treeview() # Apply custom styling
        
        columns = ('isbn', 'name', 'author', 'category', 'import_price', 'price', 'quantity')
        self.tree_inv = ttk.Treeview(table_frame, columns=columns, show='headings')
        
        self.tree_inv.heading('isbn', text='ISBN')
        self.tree_inv.heading('name', text='Tên sách')
        self.tree_inv.heading('author', text='Tác giả')
        self.tree_inv.heading('category', text='Thể loại')
        self.tree_inv.heading('import_price', text='Giá nhập')
        self.tree_inv.heading('price', text='Giá bán')
        self.tree_inv.heading('quantity', text='SL')
        
        self.tree_inv.column('isbn', width=120)
        self.tree_inv.column('name', width=180)
        self.tree_inv.column('author', width=130)
        self.tree_inv.column('category', width=80)
        self.tree_inv.column('import_price', width=90, anchor='e')
        self.tree_inv.column('price', width=90, anchor='e')
        self.tree_inv.column('quantity', width=50, anchor='center')
        
        self.tree_inv.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree_inv.yview)
        scrollbar.grid(row=1, column=1, sticky="ns", pady=10)
        self.tree_inv.configure(yscrollcommand=scrollbar.set)
        
        # Bind row selection
        self.tree_inv.bind("<<TreeviewSelect>>", self._on_tree_select)
        
        apply_striped_rows(self.tree_inv)
        self._load_inventory()

    def _load_inventory(self):
        # Clear treeview
        for item in self.tree_inv.get_children():
            self.tree_inv.delete(item)
        
        books = InventoryService.get_all_books()
        for i, book in enumerate(books):
            tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            self.tree_inv.insert('', 'end', values=(
                book.isbn, book.title, book.author, book.category,
                f"{book.import_price:,.0f}", f"{book.selling_price:,.0f}", book.stock
            ), tags=(tag,))
    
    def _search_inventory(self):
        query = self.inv_search.get().strip()
        for item in self.tree_inv.get_children():
            self.tree_inv.delete(item)
        
        if query:
            books = InventoryService.search_books(query)
        else:
            books = InventoryService.get_all_books()
        
        for i, book in enumerate(books):
            tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            self.tree_inv.insert('', 'end', values=(
                book.isbn, book.title, book.author, book.category,
                f"{book.import_price:,.0f}", f"{book.selling_price:,.0f}", book.stock
            ), tags=(tag,))

    def _on_tree_select(self, event):
        selected = self.tree_inv.selection()
        if not selected:
            return
        values = self.tree_inv.item(selected[0])['values']
        # Fill form
        entries_list = list(self.inv_entries.values())
        for i, ent in enumerate(entries_list):
            ent.delete(0, 'end')
            val = str(values[i]).replace(',', '') if i >= 4 else str(values[i])
            ent.insert(0, val)

    def _get_book_from_form(self):
        try:
            isbn = self.inv_entries["ISBN:"].get().strip()
            title = self.inv_entries["Tên sách:"].get().strip()
            author = self.inv_entries["Tác giả:"].get().strip()
            category = self.inv_entries["Thể loại:"].get().strip()
            import_price = float(self.inv_entries["Giá nhập:"].get().strip())
            selling_price = float(self.inv_entries["Giá bán:"].get().strip())
            stock = int(self.inv_entries["Số lượng:"].get().strip())
            
            if not isbn or not title:
                messagebox.showwarning("Cảnh báo", "ISBN và Tên sách không được để trống.")
                return None
            return Book(isbn, title, author, category, import_price, selling_price, stock)
        except ValueError:
            messagebox.showerror("Lỗi", "Giá và Số lượng phải là số hợp lệ.")
            return None

    def _add_book(self):
        book = self._get_book_from_form()
        if book:
            success, msg = InventoryService.add_book(book)
            if success:
                messagebox.showinfo("Thành công", msg)
                self._load_inventory()
                self._clear_form()
            else:
                messagebox.showerror("Lỗi", msg)
    
    def _update_book(self):
        book = self._get_book_from_form()
        if book:
            success, msg = InventoryService.update_book(book)
            if success:
                messagebox.showinfo("Thành công", msg)
                self._load_inventory()
                self._clear_form()
            else:
                messagebox.showerror("Lỗi", msg)

    def _delete_book(self):
        isbn = self.inv_entries["ISBN:"].get().strip()
        if not isbn:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn sách cần xóa.")
            return
        if messagebox.askyesno("Xác nhận", f"Bạn có chắc muốn xóa sách ISBN: {isbn}?"):
            success, msg = InventoryService.delete_book(isbn)
            if success:
                messagebox.showinfo("Thành công", msg)
                self._load_inventory()
                self._clear_form()
            else:
                messagebox.showerror("Lỗi", msg)
    
    def _clear_form(self):
        for ent in self.inv_entries.values():
            ent.delete(0, 'end')

    # ======================== STAFF TAB ========================
    def _build_staff_tab(self):
        tab = StaffManagementTab(self.main_area)
        self.tabs["Quản lý nhân viên"] = tab

    def _on_logout(self):
        if self.on_logout:
            self.on_logout()
