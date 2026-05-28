import customtkinter as ctk
import sys
import os
from tkinter import messagebox

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from services.auth_service import AuthService

class LoginView(ctk.CTkFrame):
    def __init__(self, master, on_login_success=None):
        # Full screen frame with dark background
        super().__init__(master, fg_color=config.COLOR_BG)
        self.on_login_success = on_login_success
        
        # Center the grid
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # Login Card (Surface)
        self.card = ctk.CTkFrame(
            self, 
            fg_color=config.COLOR_SURFACE,
            corner_radius=15,
            border_width=1,
            border_color=config.COLOR_BORDER,
            width=400,
            height=500
        )
        self.card.grid(row=0, column=0)
        self.card.grid_propagate(False) # Keep fixed size
        
        # Inner padding for card
        self.card.grid_rowconfigure(0, weight=1)
        self.card.grid_rowconfigure(6, weight=1)
        self.card.grid_columnconfigure(0, weight=1)
        
        # Logo / Title
        self.lbl_title = ctk.CTkLabel(
            self.card, 
            text="ĐĂNG NHẬP", 
            font=config.FONT_H1,
            text_color=config.COLOR_TEXT
        )
        self.lbl_title.grid(row=1, column=0, pady=(0, 40))
        
        # Username Entry
        self.ent_username = ctk.CTkEntry(
            self.card,
            placeholder_text="Tên đăng nhập",
            height=45,
            corner_radius=8,
            border_width=0,
            fg_color="#1E1E1E", # Slightly darker than surface for depth
            text_color=config.COLOR_TEXT,
            font=config.FONT_BODY,
            width=300
        )
        self.ent_username.grid(row=2, column=0, pady=(0, 20))
        
        # Password Entry
        self.ent_password = ctk.CTkEntry(
            self.card,
            placeholder_text="Mật khẩu",
            show="*",
            height=45,
            corner_radius=8,
            border_width=0,
            fg_color="#1E1E1E",
            text_color=config.COLOR_TEXT,
            font=config.FONT_BODY,
            width=300
        )
        self.ent_password.grid(row=3, column=0, pady=(0, 30))
        
        # Login Button
        self.btn_login = ctk.CTkButton(
            self.card,
            text="ĐĂNG NHẬP",
            height=45,
            corner_radius=8,
            fg_color=config.COLOR_PRIMARY,
            hover_color="#2563EB", # Darker blue on hover
            font=config.FONT_BODY_BOLD,
            width=300,
            command=self._on_login_click
        )
        self.btn_login.grid(row=4, column=0, pady=(0, 20))
        
        # Bind Enter key to login
        self.ent_password.bind("<Return>", lambda e: self._on_login_click())
        self.ent_username.bind("<Return>", lambda e: self.ent_password.focus())
        
    def _on_login_click(self):
        username = self.ent_username.get()
        password = self.ent_password.get()
        
        if not username or not password:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập đầy đủ thông tin.")
            return
            
        user, message = AuthService.login(username, password)
        if user:
            if self.on_login_success:
                self.on_login_success(user)
        else:
            messagebox.showerror("Lỗi đăng nhập", message)
