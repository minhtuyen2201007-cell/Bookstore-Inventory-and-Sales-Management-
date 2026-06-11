"""
Popup hiển thị chi tiết sách sắp hết hàng.
"""
import customtkinter as ctk
from tkinter import ttk
import sys, os

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import config
from views.ui_utils import style_treeview, apply_striped_rows
from services.inventory_service import InventoryService


class LowStockPopup:
    def __init__(self, master, threshold=10):
        self.dialog = ctk.CTkToplevel(master)
        self.dialog.title("Sách sắp hết hàng")
        self.dialog.geometry("750x500")
        self.dialog.grab_set()
        self.dialog.configure(fg_color=config.COLOR_BG)

        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - 375
        y = (self.dialog.winfo_screenheight() // 2) - 250
        self.dialog.geometry(f"750x500+{x}+{y}")

        header = ctk.CTkFrame(self.dialog, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(20, 10))
        ctk.CTkLabel(header, text=f"Danh sách sách có số lượng dưới {threshold} quyển",
                     font=config.FONT_H3, text_color=config.COLOR_WARNING).pack(side="left")
        ctk.CTkButton(header, text="Đóng", width=80, height=30,
                      fg_color=config.COLOR_DANGER, hover_color="#DC2626",
                      command=self.dialog.destroy).pack(side="right")

        table_frame = ctk.CTkFrame(self.dialog, fg_color=config.COLOR_SURFACE, corner_radius=10)
        table_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        style_treeview()
        columns = ('isbn', 'title', 'author', 'category', 'stock')
        self.tree = ttk.Treeview(table_frame, columns=columns, show='headings')
        self.tree.heading('isbn', text='ISBN')
        self.tree.heading('title', text='Tên sách')
        self.tree.heading('author', text='Tác giả')
        self.tree.heading('category', text='Thể loại')
        self.tree.heading('stock', text='Còn lại')
        self.tree.column('isbn', width=120)
        self.tree.column('title', width=220)
        self.tree.column('author', width=150)
        self.tree.column('category', width=100)
        self.tree.column('stock', width=80, anchor='center')
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)

        self.tree.tag_configure('critical', background='#3B1515', foreground='#FF6B6B')
        self.tree.tag_configure('warning', background='#3B3015', foreground='#FFD93D')
        apply_striped_rows(self.tree)

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side="right", fill="y", pady=10)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.footer = ctk.CTkLabel(self.dialog, text="", font=config.FONT_BODY,
                                   text_color=config.COLOR_TEXT_MUTED)
        self.footer.pack(pady=(0, 15))
        self._load_data(threshold)

    def _load_data(self, threshold):
        books = InventoryService.get_low_stock_alerts(threshold=threshold)
        books.sort(key=lambda b: b.stock)
        critical_count = 0
        for book in books:
            tag = 'critical' if book.stock < 5 else 'warning'
            if book.stock < 5:
                critical_count += 1
            self.tree.insert('', 'end', values=(
                book.isbn, book.title, book.author, book.category, book.stock
            ), tags=(tag,))
        self.footer.configure(
            text=f"Tổng: {len(books)} sách sắp hết  |  {critical_count} sách dưới 5 quyển cần nhập gấp"
        )
