"""
Component UI hoàn chỉnh cho tab Quản lý Nhân viên.
"""
import customtkinter as ctk
from tkinter import ttk, messagebox
import sys, os

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import config
from views.ui_utils import style_treeview, apply_striped_rows
from services.staff_service import StaffService


class StaffManagementTab(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self, text="Quản lý nhân viên", font=config.FONT_H2).grid(
            row=0, column=0, sticky="w", pady=(0, 20))

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew")
        content.grid_columnconfigure(1, weight=1)
        content.grid_rowconfigure(0, weight=1)

        self._build_form(content)
        self._build_table(content)
        self._load_staff()

    def _build_form(self, parent):
        form = ctk.CTkFrame(parent, fg_color=config.COLOR_SURFACE, corner_radius=10,
                            border_width=1, border_color=config.COLOR_BORDER)
        form.grid(row=0, column=0, sticky="ns", padx=(0, 20))

        ctk.CTkLabel(form, text="Thông tin nhân viên", font=config.FONT_H3).grid(
            row=0, column=0, columnspan=2, pady=15, padx=10)

        self.entries = {}
        fields = [("Username:", 1), ("Mật khẩu:", 2), ("Họ tên:", 3)]
        for text, row in fields:
            ctk.CTkLabel(form, text=text, font=config.FONT_BODY).grid(
                row=row, column=0, sticky="w", padx=10, pady=8)
            ent = ctk.CTkEntry(form, width=200, height=35, corner_radius=5)
            if text == "Mật khẩu:":
                ent.configure(show="*")
            ent.grid(row=row, column=1, padx=10, pady=8)
            self.entries[text] = ent

        # Status label (read-only)
        ctk.CTkLabel(form, text="Trạng thái:", font=config.FONT_BODY).grid(
            row=4, column=0, sticky="w", padx=10, pady=8)
        self.lbl_status = ctk.CTkLabel(form, text="—", font=config.FONT_BODY_BOLD,
                                       text_color=config.COLOR_TEXT_MUTED)
        self.lbl_status.grid(row=4, column=1, sticky="w", padx=10, pady=8)

        self.selected_user_id = None

        # Action buttons
        btn_frame = ctk.CTkFrame(form, fg_color="transparent")
        btn_frame.grid(row=5, column=0, columnspan=2, pady=15)

        ctk.CTkButton(btn_frame, text="Thêm", fg_color=config.COLOR_SUCCESS,
                      hover_color="#059669", width=80, command=self._add).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Sửa", fg_color=config.COLOR_WARNING,
                      hover_color="#D97706", width=80, command=self._update).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Xóa", fg_color=config.COLOR_DANGER,
                      hover_color="#DC2626", width=80, command=self._delete).pack(side="left", padx=5)

        # Toggle status + Clear
        ctk.CTkButton(form, text="Kích hoạt/Vô hiệu hóa", fg_color="#7C3AED",
                      hover_color="#6D28D9", width=260, command=self._toggle_status).grid(
            row=6, column=0, columnspan=2, pady=(0, 5))
        ctk.CTkButton(form, text="Làm mới", fg_color="#555555", hover_color="#666666",
                      width=260, command=self._clear_form).grid(
            row=7, column=0, columnspan=2, pady=(0, 15))

    def _build_table(self, parent):
        table_frame = ctk.CTkFrame(parent, fg_color=config.COLOR_SURFACE, corner_radius=10)
        table_frame.grid(row=0, column=1, sticky="nsew")
        table_frame.grid_rowconfigure(1, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        # Search
        search_frame = ctk.CTkFrame(table_frame, fg_color="transparent")
        search_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 0))

        self.search_entry = ctk.CTkEntry(search_frame, placeholder_text="Tìm kiếm nhân viên...",
                                         height=35, corner_radius=18, border_width=0,
                                         fg_color="#1E1E1E")
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.search_entry.bind("<KeyRelease>", lambda e: self._search())

        ctk.CTkButton(search_frame, text="Tìm", width=60, command=self._search).pack(side="left")

        style_treeview()
        columns = ('id', 'username', 'fullname', 'status')
        self.tree = ttk.Treeview(table_frame, columns=columns, show='headings')
        self.tree.heading('id', text='ID')
        self.tree.heading('username', text='Username')
        self.tree.heading('fullname', text='Họ tên')
        self.tree.heading('status', text='Trạng thái')
        self.tree.column('id', width=50, anchor='center')
        self.tree.column('username', width=130)
        self.tree.column('fullname', width=180)
        self.tree.column('status', width=100, anchor='center')
        self.tree.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=1, column=1, sticky="ns", pady=10)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        apply_striped_rows(self.tree)

    def _load_staff(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        staff_list = StaffService.get_all_staff()
        for i, user in enumerate(staff_list):
            tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            status_text = "Hoạt động" if user.status == 1 else "Vô hiệu"
            self.tree.insert('', 'end', values=(
                user.user_id, user.username, user.full_name, status_text
            ), tags=(tag,))

    def _search(self):
        query = self.search_entry.get().strip()
        for item in self.tree.get_children():
            self.tree.delete(item)
        staff_list = StaffService.search_staff(query) if query else StaffService.get_all_staff()
        for i, user in enumerate(staff_list):
            tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            status_text = "Hoạt động" if user.status == 1 else "Vô hiệu"
            self.tree.insert('', 'end', values=(
                user.user_id, user.username, user.full_name, status_text
            ), tags=(tag,))

    def _on_select(self, event):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0])['values']
        self.selected_user_id = values[0]

        self.entries["Username:"].delete(0, 'end')
        self.entries["Username:"].insert(0, str(values[1]))
        self.entries["Mật khẩu:"].delete(0, 'end')  # Để trống, không hiển thị password
        self.entries["Họ tên:"].delete(0, 'end')
        self.entries["Họ tên:"].insert(0, str(values[2]))

        status_text = str(values[3])
        color = config.COLOR_SUCCESS if status_text == "Hoạt động" else config.COLOR_DANGER
        self.lbl_status.configure(text=status_text, text_color=color)

    def _add(self):
        username = self.entries["Username:"].get().strip()
        password = self.entries["Mật khẩu:"].get().strip()
        full_name = self.entries["Họ tên:"].get().strip()
        success, msg = StaffService.add_staff(username, password, full_name)
        if success:
            messagebox.showinfo("Thành công", msg)
            self._load_staff()
            self._clear_form()
        else:
            messagebox.showerror("Lỗi", msg)

    def _update(self):
        if not self.selected_user_id:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn nhân viên cần sửa.")
            return
        username = self.entries["Username:"].get().strip()
        password = self.entries["Mật khẩu:"].get().strip()
        full_name = self.entries["Họ tên:"].get().strip()
        success, msg = StaffService.update_staff(self.selected_user_id, username, password, full_name)
        if success:
            messagebox.showinfo("Thành công", msg)
            self._load_staff()
            self._clear_form()
        else:
            messagebox.showerror("Lỗi", msg)

    def _delete(self):
        if not self.selected_user_id:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn nhân viên cần xóa.")
            return
        if messagebox.askyesno("Xác nhận", f"Bạn có chắc muốn xóa nhân viên ID: {self.selected_user_id}?"):
            success, msg = StaffService.delete_staff(self.selected_user_id)
            if success:
                messagebox.showinfo("Thành công", msg)
                self._load_staff()
                self._clear_form()
            else:
                messagebox.showerror("Lỗi", msg)

    def _toggle_status(self):
        if not self.selected_user_id:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn nhân viên.")
            return
        success, msg = StaffService.toggle_staff_status(self.selected_user_id)
        if success:
            messagebox.showinfo("Thành công", msg)
            self._load_staff()
            self._clear_form()
        else:
            messagebox.showerror("Lỗi", msg)

    def _clear_form(self):
        for ent in self.entries.values():
            ent.delete(0, 'end')
        self.selected_user_id = None
        self.lbl_status.configure(text="—", text_color=config.COLOR_TEXT_MUTED)
