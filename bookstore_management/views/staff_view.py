import customtkinter as ctk
import sys
import os
from tkinter import ttk, messagebox

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from views.ui_utils import style_treeview, apply_striped_rows
from services.inventory_service import InventoryService
from services.sales_service import SalesService
from views.components.autocomplete_entry import AutocompleteManager

class StaffView(ctk.CTkFrame):
    def __init__(self, master, current_user=None, on_logout=None):
        super().__init__(master, fg_color=config.COLOR_BG)
        self.current_user = current_user
        self.on_logout = on_logout
        self.cart = []  # List of dicts: {'isbn', 'title', 'price', 'quantity'}
        
        # Header
        self._build_header()
        
        # Main Layout (Left: POS items, Right: Payment)
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=7) # Left POS
        self.grid_columnconfigure(1, weight=3) # Right Payment
        
        self._build_pos_area()
        self._build_payment_area()
        
        # Bind F9 for checkout
        self.master.bind("<F9>", lambda e: self._checkout())

    def _build_header(self):
        header = ctk.CTkFrame(self, height=60, fg_color=config.COLOR_SURFACE, corner_radius=0)
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(1, weight=1)
        
        # App Name
        lbl_logo = ctk.CTkLabel(
            header, 
            text="BOOKSTORE POS", 
            font=config.FONT_H2, 
            text_color=config.COLOR_PRIMARY
        )
        lbl_logo.grid(row=0, column=0, padx=20, pady=15, sticky="w")
        
        # Search Entry
        self.ent_search = ctk.CTkEntry(
            header, 
            placeholder_text="Nhập ISBN hoặc tên sách rồi nhấn Enter...", 
            width=400, 
            height=35,
            corner_radius=18,
            border_width=0,
            fg_color="#1E1E1E"
        )
        self.ent_search.grid(row=0, column=1, padx=20, pady=12, sticky="w")
        self.ent_search.bind("<Return>", lambda e: self._search_and_add())
        
        # Autocomplete - hiển thị đề cử khi gõ từng ký tự
        self.autocomplete = AutocompleteManager(self.ent_search, self._add_to_cart)
        
        # User & Logout
        user_frame = ctk.CTkFrame(header, fg_color="transparent")
        user_frame.grid(row=0, column=2, padx=20, sticky="e")
        
        user_name = self.current_user.full_name if self.current_user else "Staff"
        ctk.CTkLabel(user_frame, text=f"NV: {user_name}", font=config.FONT_BODY).pack(side="left", padx=10)
        btn_logout = ctk.CTkButton(
            user_frame, 
            text="Đăng xuất", 
            width=80, 
            fg_color=config.COLOR_DANGER,
            hover_color="#DC2626",
            command=self._on_logout
        )
        btn_logout.pack(side="left")

    def _build_pos_area(self):
        pos_frame = ctk.CTkFrame(self, fg_color=config.COLOR_BG, corner_radius=0)
        pos_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        pos_frame.grid_rowconfigure(0, weight=1)
        pos_frame.grid_columnconfigure(0, weight=1)
        
        # Treeview for items in cart
        table_frame = ctk.CTkFrame(pos_frame, fg_color=config.COLOR_SURFACE, corner_radius=10)
        table_frame.grid(row=0, column=0, sticky="nsew")
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        style_treeview()
        
        columns = ('isbn', 'name', 'price', 'qty', 'total')
        self.tree_cart = ttk.Treeview(table_frame, columns=columns, show='headings')
        
        self.tree_cart.heading('isbn', text='ISBN')
        self.tree_cart.heading('name', text='Tên sách')
        self.tree_cart.heading('price', text='Đơn giá')
        self.tree_cart.heading('qty', text='SL')
        self.tree_cart.heading('total', text='Thành tiền')
        
        self.tree_cart.column('isbn', width=120)
        self.tree_cart.column('name', width=250)
        self.tree_cart.column('qty', width=60, anchor='center')
        self.tree_cart.column('price', width=120, anchor='e')
        self.tree_cart.column('total', width=120, anchor='e')
        
        self.tree_cart.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        apply_striped_rows(self.tree_cart)
        
        # Cart action buttons
        cart_btn_frame = ctk.CTkFrame(pos_frame, fg_color="transparent")
        cart_btn_frame.grid(row=1, column=0, sticky="ew", pady=(0, 5))
        
        ctk.CTkButton(cart_btn_frame, text="Xóa dòng đã chọn", fg_color=config.COLOR_DANGER, hover_color="#DC2626", width=150, command=self._remove_cart_item).pack(side="left", padx=5)
        ctk.CTkButton(cart_btn_frame, text="Xóa toàn bộ giỏ", fg_color="#555555", hover_color="#666666", width=150, command=self._clear_cart).pack(side="left", padx=5)

    def _build_payment_area(self):
        # Distinct background for payment area
        self.payment_frame = ctk.CTkFrame(self, fg_color="#1E1E1E", corner_radius=15, border_width=1, border_color=config.COLOR_PRIMARY)
        self.payment_frame.grid(row=1, column=1, sticky="nsew", padx=10, pady=10)
        
        self.payment_frame.grid_rowconfigure(5, weight=1) # Push total and button to bottom
        self.payment_frame.grid_columnconfigure(0, weight=1)
        self.payment_frame.grid_columnconfigure(1, weight=1)
        
        # Title
        ctk.CTkLabel(self.payment_frame, text="THÔNG TIN THANH TOÁN", font=config.FONT_H3, text_color=config.COLOR_PRIMARY).grid(row=0, column=0, columnspan=2, pady=20)
        
        # Details (dynamic labels)
        ctk.CTkLabel(self.payment_frame, text="Tổng số lượng:", font=config.FONT_BODY, text_color=config.COLOR_TEXT_MUTED).grid(row=1, column=0, sticky="w", padx=20, pady=10)
        self.lbl_total_qty = ctk.CTkLabel(self.payment_frame, text="0", font=config.FONT_BODY_BOLD)
        self.lbl_total_qty.grid(row=1, column=1, sticky="e", padx=20, pady=10)
        
        ctk.CTkLabel(self.payment_frame, text="Tạm tính:", font=config.FONT_BODY, text_color=config.COLOR_TEXT_MUTED).grid(row=2, column=0, sticky="w", padx=20, pady=10)
        self.lbl_subtotal = ctk.CTkLabel(self.payment_frame, text="0 đ", font=config.FONT_BODY_BOLD)
        self.lbl_subtotal.grid(row=2, column=1, sticky="e", padx=20, pady=10)
        
        # Customer Cash Input
        ctk.CTkLabel(self.payment_frame, text="Tiền khách đưa:", font=config.FONT_BODY, text_color=config.COLOR_TEXT_MUTED).grid(row=3, column=0, sticky="w", padx=20, pady=10)
        self.ent_cash = ctk.CTkEntry(self.payment_frame, height=35, corner_radius=5, font=config.FONT_BODY_BOLD, justify="right")
        self.ent_cash.grid(row=3, column=1, sticky="ew", padx=20, pady=10)
        self.ent_cash.bind("<KeyRelease>", lambda e: self._calc_change())
        
        # Change
        ctk.CTkLabel(self.payment_frame, text="Tiền thừa:", font=config.FONT_BODY, text_color=config.COLOR_TEXT_MUTED).grid(row=4, column=0, sticky="w", padx=20, pady=10)
        self.lbl_change = ctk.CTkLabel(self.payment_frame, text="0 đ", font=config.FONT_BODY_BOLD, text_color=config.COLOR_SUCCESS)
        self.lbl_change.grid(row=4, column=1, sticky="e", padx=20, pady=10)
        
        # Total Amount - VERY LARGE and NEON COLOR
        total_frame = ctk.CTkFrame(self.payment_frame, fg_color="transparent")
        total_frame.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(0, 10), padx=20)
        total_frame.grid_columnconfigure(0, weight=1)
        
        ctk.CTkLabel(total_frame, text="TỔNG TIỀN", font=config.FONT_BODY).grid(row=0, column=0, sticky="w")
        self.lbl_total = ctk.CTkLabel(
            total_frame, 
            text="0 đ", 
            font=("Segoe UI", 48, "bold"), 
            text_color="#00FF9D" # Neon Green
        )
        self.lbl_total.grid(row=1, column=0, sticky="e")
        
        # Checkout Button - Large and prominent
        btn_checkout = ctk.CTkButton(
            self.payment_frame,
            text="THANH TOÁN (F9)",
            height=60,
            corner_radius=10,
            fg_color=config.COLOR_PRIMARY,
            hover_color="#2563EB",
            font=("Segoe UI", 20, "bold"),
            command=self._checkout
        )
        btn_checkout.grid(row=7, column=0, columnspan=2, sticky="ew", padx=20, pady=20)

    # ======================== CART LOGIC ========================
    def _search_and_add(self):
        query = self.ent_search.get().strip()
        if not query:
            return
        
        results = InventoryService.search_books(query)
        if not results:
            messagebox.showwarning("Không tìm thấy", f"Không tìm thấy sách: '{query}'")
            return
        
        if len(results) == 1:
            self._add_to_cart(results[0])
        else:
            # Show selection dialog
            self._show_search_results(results)
        
        self.ent_search.delete(0, 'end')
    
    def _show_search_results(self, books):
        """Show a popup to let user pick from multiple search results."""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Chọn sách")
        dialog.geometry("600x400")
        dialog.grab_set()
        dialog.configure(fg_color=config.COLOR_BG)
        
        ctk.CTkLabel(dialog, text="Chọn sách cần thêm vào giỏ:", font=config.FONT_H3).pack(pady=10)
        
        # Scrollable frame
        scroll = ctk.CTkScrollableFrame(dialog, fg_color=config.COLOR_SURFACE)
        scroll.pack(fill="both", expand=True, padx=10, pady=10)
        
        for book in books:
            item_frame = ctk.CTkFrame(scroll, fg_color="transparent")
            item_frame.pack(fill="x", pady=2)
            
            text = f"{book.title}  |  {book.author}  |  {book.selling_price:,.0f} đ  |  SL: {book.stock}"
            ctk.CTkLabel(item_frame, text=text, font=config.FONT_BODY, anchor="w").pack(side="left", fill="x", expand=True)
            ctk.CTkButton(
                item_frame, text="Thêm", width=60, 
                fg_color=config.COLOR_SUCCESS, hover_color="#059669",
                command=lambda b=book, d=dialog: (self._add_to_cart(b), d.destroy())
            ).pack(side="right", padx=5)

    def _add_to_cart(self, book):
        if book.stock <= 0:
            messagebox.showwarning("Hết hàng", f"Sách '{book.title}' đã hết hàng.")
            return
        
        # Check if already in cart
        for item in self.cart:
            if item['isbn'] == book.isbn:
                if item['quantity'] >= book.stock:
                    messagebox.showwarning("Không đủ hàng", f"Chỉ còn {book.stock} quyển trong kho.")
                    return
                item['quantity'] += 1
                self._refresh_cart_display()
                return
        
        # Add new item
        self.cart.append({
            'isbn': book.isbn,
            'title': book.title,
            'price': book.selling_price,
            'quantity': 1
        })
        self._refresh_cart_display()
    
    def _remove_cart_item(self):
        selected = self.tree_cart.selection()
        if not selected:
            messagebox.showwarning("Chưa chọn", "Vui lòng chọn dòng cần xóa.")
            return
        values = self.tree_cart.item(selected[0])['values']
        isbn = str(values[0])
        self.cart = [item for item in self.cart if item['isbn'] != isbn]
        self._refresh_cart_display()
    
    def _clear_cart(self):
        if self.cart and messagebox.askyesno("Xác nhận", "Xóa toàn bộ giỏ hàng?"):
            self.cart.clear()
            self._refresh_cart_display()
    
    def _refresh_cart_display(self):
        # Clear treeview
        for item in self.tree_cart.get_children():
            self.tree_cart.delete(item)
        
        total_qty = 0
        total_amount = 0.0
        
        for i, item in enumerate(self.cart):
            line_total = item['price'] * item['quantity']
            total_qty += item['quantity']
            total_amount += line_total
            tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            self.tree_cart.insert('', 'end', values=(
                item['isbn'],
                item['title'],
                f"{item['price']:,.0f}",
                item['quantity'],
                f"{line_total:,.0f}"
            ), tags=(tag,))
        
        # Update payment labels
        self.lbl_total_qty.configure(text=str(total_qty))
        self.lbl_subtotal.configure(text=f"{total_amount:,.0f} đ")
        self.lbl_total.configure(text=f"{total_amount:,.0f} đ")
        self._calc_change()
    
    def _calc_change(self):
        total = sum(item['price'] * item['quantity'] for item in self.cart)
        cash_text = self.ent_cash.get().strip().replace(',', '')
        try:
            cash = float(cash_text)
            change = cash - total
            if change >= 0:
                self.lbl_change.configure(text=f"{change:,.0f} đ", text_color=config.COLOR_SUCCESS)
            else:
                self.lbl_change.configure(text=f"{change:,.0f} đ", text_color=config.COLOR_DANGER)
        except ValueError:
            self.lbl_change.configure(text="0 đ", text_color=config.COLOR_TEXT_MUTED)

    # ======================== CHECKOUT ========================
    def _checkout(self):
        if not self.cart:
            messagebox.showwarning("Giỏ trống", "Chưa có sách nào trong giỏ hàng.")
            return
        
        total = sum(item['price'] * item['quantity'] for item in self.cart)
        
        # Validate cash
        cash_text = self.ent_cash.get().strip().replace(',', '')
        try:
            cash = float(cash_text)
        except ValueError:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập số tiền khách đưa.")
            self.ent_cash.focus()
            return
        
        if cash < total:
            messagebox.showwarning("Không đủ tiền", f"Khách đưa {cash:,.0f} đ, cần {total:,.0f} đ.")
            return
        
        # Build cart items for SalesService
        cart_items = [{'isbn': item['isbn'], 'quantity': item['quantity'], 'price': item['price']} for item in self.cart]
        
        user_id = self.current_user.user_id if self.current_user else 0
        success, msg = SalesService.create_invoice(user_id, cart_items)
        
        if success:
            change = cash - total
            messagebox.showinfo("Thanh toán thành công", 
                f"Tổng: {total:,.0f} đ\nKhách đưa: {cash:,.0f} đ\nTiền thừa: {change:,.0f} đ\n\n{msg}")
            # Clear cart and reset
            self.cart.clear()
            self._refresh_cart_display()
            self.ent_cash.delete(0, 'end')
            self.lbl_change.configure(text="0 đ")
        else:
            messagebox.showerror("Lỗi thanh toán", msg)

    def _on_logout(self):
        if self.on_logout:
            self.on_logout()
