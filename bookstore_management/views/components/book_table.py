import tkinter as tk
from tkinter import ttk
import customtkinter as ctk

class BookTable(ctk.CTkFrame):
    def __init__(self, master, columns, headings, **kwargs):
        super().__init__(master, **kwargs)
        
        # Configure style for Treeview to match dark theme
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", background="#2b2b2b", foreground="white", fieldbackground="#2b2b2b", borderwidth=0)
        style.map('Treeview', background=[('selected', '#3A7EBF')])
        style.configure("Treeview.Heading", background="#565b5e", foreground="white", relief="flat")
        
        self.tree = ttk.Treeview(self, columns=columns, show="headings")
        
        for col, heading in zip(columns, headings):
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=100)
            
        scrollbar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
    def insert_row(self, values):
        self.tree.insert("", tk.END, values=values)
        
    def clear_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
            
    def get_selected(self):
        selected_item = self.tree.selection()
        if selected_item:
            return self.tree.item(selected_item[0])['values']
        return None
