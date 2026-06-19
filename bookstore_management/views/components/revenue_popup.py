import customtkinter as ctk
from tkinter import ttk
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import config
from services.sales_service import SalesService
from views.ui_utils import style_treeview, apply_striped_rows

class RevenuePopup(ctk.CTkToplevel):
    def __init__(self, master):
        super().__init__(master)
        
        self.title("Bảng chi tiết doanh thu")
        self.geometry("850x600")
        self.configure(fg_color=config.COLOR_BG)
        
        # Center the window
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (850 // 2)
        y = (self.winfo_screenheight() // 2) - (600 // 2)
        self.geometry(f"+{x}+{y}")
        
        self.transient(master)
        self.grab_set()

        # Load filter options from database
        self.filter_options = SalesService.get_revenue_filter_options()
        
        self._build_ui()
        self._load_data()

    def _build_ui(self):
        # Header
        lbl_title = ctk.CTkLabel(self, text="Chi tiết Doanh Thu", font=config.FONT_H2, text_color=config.COLOR_TEXT)
        lbl_title.pack(pady=(20, 10))

        # Filters Frame
        filter_frame = ctk.CTkFrame(self, fg_color=config.COLOR_SURFACE, corner_radius=10)
        filter_frame.pack(fill="x", padx=20, pady=10)

        # 1. Staff Filter
        lbl_staff = ctk.CTkLabel(filter_frame, text="Nhân viên:", font=config.FONT_BODY)
        lbl_staff.grid(row=0, column=0, padx=(20, 5), pady=15, sticky="w")
        
        staffs = ["Tất cả"] + self.filter_options.get('staffs', [])
        self.cb_staff = ctk.CTkComboBox(filter_frame, values=staffs, width=150)
        self.cb_staff.set("Tất cả")
        self.cb_staff.grid(row=0, column=1, padx=5, pady=15, sticky="w")

        # 2. Time Type Filter
        lbl_time = ctk.CTkLabel(filter_frame, text="Lọc theo:", font=config.FONT_BODY)
        lbl_time.grid(row=0, column=2, padx=(20, 5), pady=15, sticky="w")
        
        self.cb_time_type = ctk.CTkComboBox(filter_frame, values=["Tất cả", "Ngày", "Tháng", "Năm"], width=120, command=self._on_time_type_change)
        self.cb_time_type.set("Tất cả")
        self.cb_time_type.grid(row=0, column=3, padx=5, pady=15, sticky="w")

        # 3. Dynamic Time Value Filter
        self.cb_time_value = ctk.CTkComboBox(filter_frame, values=[""], width=120)
        self.cb_time_value.grid(row=0, column=4, padx=5, pady=15, sticky="w")
        self.cb_time_value.configure(state="disabled") # Disabled initially because time_type is "Tất cả"

        # 4. Filter Button
        btn_filter = ctk.CTkButton(
            filter_frame, 
            text="Lọc dữ liệu", 
            fg_color=config.COLOR_PRIMARY,
            hover_color="#1D4ED8",
            width=100,
            command=self._load_data
        )
        btn_filter.grid(row=0, column=5, padx=(20, 20), pady=15, sticky="w")

        # Table Frame
        table_frame = ctk.CTkFrame(self, fg_color=config.COLOR_SURFACE, corner_radius=10)
        table_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        style_treeview()
        
        columns = ('time', 'staff', 'books_sold', 'revenue')
        self.tree = ttk.Treeview(table_frame, columns=columns, show='headings')
        
        self.tree.heading('time', text='Thời gian')
        self.tree.heading('staff', text='Nhân viên')
        self.tree.heading('books_sold', text='Số sách bán')
        self.tree.heading('revenue', text='Doanh thu (VND)')
        
        self.tree.column('time', width=150, anchor='center')
        self.tree.column('staff', width=250, anchor='w')
        self.tree.column('books_sold', width=120, anchor='center')
        self.tree.column('revenue', width=200, anchor='e')
        
        self.tree.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side="right", fill="y", pady=10)
        self.tree.configure(yscrollcommand=scrollbar.set)

    def _on_time_type_change(self, choice):
        # Update options for the time value combobox based on selected time type
        if choice == "Ngày":
            values = self.filter_options.get('days', [])
            self.cb_time_value.configure(state="normal", values=values)
            if values: self.cb_time_value.set(values[0])
            else: self.cb_time_value.set("")
        elif choice == "Tháng":
            values = self.filter_options.get('months', [])
            self.cb_time_value.configure(state="normal", values=values)
            if values: self.cb_time_value.set(values[0])
            else: self.cb_time_value.set("")
        elif choice == "Năm":
            values = self.filter_options.get('years', [])
            self.cb_time_value.configure(state="normal", values=values)
            if values: self.cb_time_value.set(values[0])
            else: self.cb_time_value.set("")
        else:
            self.cb_time_value.configure(values=[""], state="disabled")
            self.cb_time_value.set("")

    def _load_data(self):
        # Clear current tree
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        staff_name = self.cb_staff.get()
        time_type = self.cb_time_type.get()
        time_value = self.cb_time_value.get() if time_type != "Tất cả" else ""

        results = SalesService.get_detailed_revenue(staff_name, time_type, time_value)
        
        for i, row in enumerate(results):
            time_display, staff, books_sold, revenue = row
            tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            
            # Format revenue as money
            revenue_str = f"{revenue:,.0f} đ" if revenue else "0 đ"
            
            self.tree.insert('', 'end', values=(
                time_display, 
                staff, 
                books_sold, 
                revenue_str
            ), tags=(tag,))
            
        apply_striped_rows(self.tree)
