import tkinter as tk
import config


class AutocompleteManager:
    """
    Dropdown gợi ý tìm kiếm real-time dùng chung cho Sách và Độc giả (Light Mode).
    """

    def __init__(self, entry_widget, search_fn, format_fn, on_select_callback, max_items=8):
        self.entry = entry_widget
        self.search_fn = search_fn
        self.format_fn = format_fn
        self.on_select = on_select_callback
        self.max_items = max_items
        self.popup = None
        self.listbox = None
        self.suggestions = []
        self._after_id = None

        self.entry.bind("<KeyRelease>", self._on_key_release, add="+")
        self.entry.bind("<Down>", self._on_arrow_down)
        self.entry.bind("<Escape>", self._hide_popup)
        self.entry.bind("<FocusOut>", self._on_focus_out)

    def _on_key_release(self, event):
        if event.keysym in (
            "Up", "Down", "Left", "Right", "Escape", "Return",
            "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
        ):
            return

        if self._after_id:
            self.entry.after_cancel(self._after_id)
        self._after_id = self.entry.after(180, self._update_suggestions)

    def _update_suggestions(self):
        query = self.entry.get().strip()
        if not query:
            self._hide_popup()
            return

        results = self.search_fn(query)
        self.suggestions = results[: self.max_items]
        if not self.suggestions:
            self._hide_popup()
            return

        self._show_popup()

    def _show_popup(self):
        self._hide_popup()

        self.popup = tk.Toplevel(self.entry.winfo_toplevel())
        self.popup.wm_overrideredirect(True)
        self.popup.configure(bg=config.COLOR_BORDER)

        x = self.entry.winfo_rootx()
        y = self.entry.winfo_rooty() + self.entry.winfo_height() + 2
        width = max(self.entry.winfo_width(), 440)
        height = min(len(self.suggestions) * 28 + 6, 240)
        self.popup.geometry(f"{width}x{height}+{x}+{y}")

        self.listbox = tk.Listbox(
            self.popup,
            bg=config.COLOR_SURFACE,
            fg=config.COLOR_TEXT,
            selectbackground="#DBEAFE",
            selectforeground="#1E3A8A",
            font=(config.FONT_FAMILY, 10),
            borderwidth=0,
            highlightthickness=0,
            activestyle="none",
        )
        self.listbox.pack(fill="both", expand=True, padx=1, pady=1)

        for item in self.suggestions:
            self.listbox.insert(tk.END, "  " + self.format_fn(item))

        self.listbox.bind("<ButtonRelease-1>", self._on_listbox_select)
        self.listbox.bind("<Return>", self._on_listbox_select)
        self.listbox.bind("<Escape>", self._hide_popup)

        self.popup.lift()

    def _on_arrow_down(self, _event):
        if self.listbox and self.popup:
            self.listbox.focus_set()
            if self.listbox.size() > 0:
                self.listbox.selection_set(0)
                self.listbox.activate(0)

    def _on_listbox_select(self, _event=None):
        if not self.listbox:
            return
        sel = self.listbox.curselection()
        if sel:
            idx = sel[0]
            if idx < len(self.suggestions):
                item = self.suggestions[idx]
                self._hide_popup()
                self.on_select(item)

    def _on_focus_out(self, _event):
        self.entry.after(180, self._check_focus)

    def _check_focus(self):
        try:
            focused = self.entry.winfo_toplevel().focus_get()
            if self.listbox and focused == self.listbox:
                return
            self._hide_popup()
        except Exception:
            self._hide_popup()

    def _hide_popup(self, _event=None):
        if self.popup:
            try:
                self.popup.destroy()
            except Exception:
                pass
            self.popup = None
            self.listbox = None
