"""
Widget Autocomplete cho ô tìm kiếm sách trong POS.
Hiển thị dropdown đề cử khi nhân viên gõ từng ký tự.
"""
import customtkinter as ctk
import tkinter as tk
import sys, os

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import config
from services.inventory_service import InventoryService


class AutocompleteManager:
    """
    Quản lý autocomplete cho một CTkEntry có sẵn.
    Gắn vào entry hiện tại mà không thay đổi entry gốc.
    """

    def __init__(self, entry_widget, on_select_callback):
        """
        entry_widget: CTkEntry hiện có (self.ent_search)
        on_select_callback: Hàm gọi khi chọn sách, nhận Book object
        """
        self.entry = entry_widget
        self.on_select = on_select_callback
        self.popup = None
        self.listbox = None
        self.suggestions = []
        self._after_id = None

        # Bind events
        self.entry.bind("<KeyRelease>", self._on_key_release, add="+")
        self.entry.bind("<Down>", self._on_arrow_down)
        self.entry.bind("<Escape>", self._hide_popup)
        self.entry.bind("<FocusOut>", self._on_focus_out)

    def _on_key_release(self, event):
        # Bỏ qua các phím điều hướng
        if event.keysym in ('Up', 'Down', 'Left', 'Right', 'Escape', 'Return',
                            'Shift_L', 'Shift_R', 'Control_L', 'Control_R', 'Alt_L', 'Alt_R'):
            return

        # Debounce: đợi 200ms sau lần gõ cuối
        if self._after_id:
            self.entry.after_cancel(self._after_id)
        self._after_id = self.entry.after(200, self._update_suggestions)

    def _update_suggestions(self):
        query = self.entry.get().strip()
        if len(query) < 1:
            self._hide_popup()
            return

        results = InventoryService.search_books(query)
        self.suggestions = results[:8]  # Giới hạn 8 đề cử

        if not self.suggestions:
            self._hide_popup()
            return

        self._show_popup()

    def _show_popup(self):
        if self.popup:
            self._hide_popup()

        self.popup = tk.Toplevel(self.entry.winfo_toplevel())
        self.popup.wm_overrideredirect(True)
        self.popup.configure(bg=config.COLOR_SURFACE)

        # Vị trí ngay dưới ô tìm kiếm
        x = self.entry.winfo_rootx()
        y = self.entry.winfo_rooty() + self.entry.winfo_height() + 2
        width = max(self.entry.winfo_width(), 500)

        self.popup.geometry(f"{width}x{min(len(self.suggestions) * 32 + 4, 260)}+{x}+{y}")

        # Listbox
        self.listbox = tk.Listbox(
            self.popup,
            bg=config.COLOR_SURFACE,
            fg=config.COLOR_TEXT,
            selectbackground=config.COLOR_PRIMARY,
            selectforeground=config.COLOR_TEXT,
            font=(config.FONT_FAMILY, 11),
            borderwidth=1,
            relief="solid",
            highlightthickness=0,
            activestyle='none'
        )
        self.listbox.pack(fill="both", expand=True)

        for book in self.suggestions:
            stock_color = "✓" if book.stock > 0 else "✗"
            text = f"  {book.title}  |  {book.author}  |  {book.selling_price:,.0f}đ  |  SL: {book.stock} {stock_color}"
            self.listbox.insert(tk.END, text)

        self.listbox.bind("<ButtonRelease-1>", self._on_listbox_click)
        self.listbox.bind("<Return>", self._on_listbox_click)
        self.listbox.bind("<Escape>", self._hide_popup)

        # Giữ popup trên đầu
        self.popup.lift()
        self.popup.attributes("-topmost", True)

    def _on_arrow_down(self, event):
        if self.listbox and self.popup:
            self.listbox.focus_set()
            if self.listbox.size() > 0:
                self.listbox.selection_set(0)
                self.listbox.activate(0)

    def _on_listbox_click(self, event=None):
        if not self.listbox:
            return
        selection = self.listbox.curselection()
        if selection:
            idx = selection[0]
            if idx < len(self.suggestions):
                book = self.suggestions[idx]
                self._hide_popup()
                self.entry.delete(0, 'end')
                self.on_select(book)

    def _on_focus_out(self, event):
        # Delay để cho phép click trên listbox
        self.entry.after(200, self._check_focus)

    def _check_focus(self):
        try:
            focused = self.entry.winfo_toplevel().focus_get()
            if self.listbox and focused == self.listbox:
                return
            self._hide_popup()
        except Exception:
            self._hide_popup()

    def _hide_popup(self, event=None):
        if self.popup:
            try:
                self.popup.destroy()
            except Exception:
                pass
            self.popup = None
            self.listbox = None
