import customtkinter as ctk
from tkinter import messagebox
import config
from services.auth_service import AuthService


class LoginView(ctk.CTkFrame):
    def __init__(self, master, on_login_success=None):
        super().__init__(master, fg_color=config.COLOR_BG)
        self.on_login_success = on_login_success

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Card đăng nhập gọn gàng, tối giản
        card = ctk.CTkFrame(
            self,
            fg_color=config.COLOR_SURFACE,
            corner_radius=config.RADIUS_MD,
            border_width=1,
            border_color=config.COLOR_BORDER,
            width=400,
        )
        card.grid(row=0, column=0, padx=20, pady=20)
        card.grid_columnconfigure(0, weight=1)

        # Thanh nhấn màu xanh navy phía trên
        top_bar = ctk.CTkFrame(card, height=5, fg_color=config.COLOR_PRIMARY, corner_radius=0)
        top_bar.grid(row=0, column=0, sticky="ew")

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.grid(row=1, column=0, padx=32, pady=28, sticky="ew")
        inner.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            inner,
            text="HỆ THỐNG QUẢN LÝ THƯ VIỆN",
            font=(config.FONT_FAMILY, 16, "bold"),
            text_color=config.COLOR_PRIMARY,
        ).grid(row=0, column=0, sticky="w", pady=(0, 4))

        ctk.CTkLabel(
            inner,
            text="Đăng nhập bằng tài khoản Quản trị viên hoặc Thủ thư",
            font=config.FONT_SMALL,
            text_color=config.COLOR_TEXT_MUTED,
        ).grid(row=1, column=0, sticky="w", pady=(0, 22))

        ctk.CTkLabel(inner, text="Tên đăng nhập", font=config.FONT_SMALL_BOLD, text_color=config.COLOR_TEXT).grid(
            row=2, column=0, sticky="w", pady=(0, 4)
        )
        self.ent_username = ctk.CTkEntry(
            inner,
            placeholder_text="Nhập tên đăng nhập...",
            height=38,
            width=336,
            corner_radius=config.RADIUS_SM,
            border_width=1,
            border_color=config.COLOR_BORDER,
            fg_color=config.COLOR_INPUT_BG,
            text_color=config.COLOR_TEXT,
            font=config.FONT_BODY,
        )
        self.ent_username.grid(row=3, column=0, sticky="ew", pady=(0, 14))

        ctk.CTkLabel(inner, text="Mật khẩu", font=config.FONT_SMALL_BOLD, text_color=config.COLOR_TEXT).grid(
            row=4, column=0, sticky="w", pady=(0, 4)
        )
        self.ent_password = ctk.CTkEntry(
            inner,
            placeholder_text="Nhập mật khẩu...",
            show="*",
            height=38,
            width=336,
            corner_radius=config.RADIUS_SM,
            border_width=1,
            border_color=config.COLOR_BORDER,
            fg_color=config.COLOR_INPUT_BG,
            text_color=config.COLOR_TEXT,
            font=config.FONT_BODY,
        )
        self.ent_password.grid(row=5, column=0, sticky="ew", pady=(0, 20))

        self.btn_login = ctk.CTkButton(
            inner,
            text="Đăng nhập",
            height=40,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_PRIMARY,
            hover_color=config.COLOR_PRIMARY_HOVER,
            font=config.FONT_BODY_BOLD,
            command=self._on_login_click,
        )
        self.btn_login.grid(row=6, column=0, sticky="ew", pady=(0, 16))

        # Gợi ý tài khoản mẫu (hữu ích khi demo đồ án)
        hint_box = ctk.CTkFrame(
            inner,
            fg_color=config.COLOR_ROW_ALT,
            corner_radius=config.RADIUS_SM,
            border_width=1,
            border_color=config.COLOR_BORDER,
        )
        hint_box.grid(row=7, column=0, sticky="ew")
        ctk.CTkLabel(
            hint_box,
            text="Tài khoản mặc định:  admin / admin123   |   thuthu / thuthu123",
            font=(config.FONT_FAMILY, 11),
            text_color=config.COLOR_TEXT_MUTED,
        ).pack(padx=10, pady=8)

        self.ent_username.bind("<Return>", lambda _e: self.ent_password.focus())
        self.ent_password.bind("<Return>", lambda _e: self._on_login_click())
        self.after(100, self.ent_username.focus)

    def _on_login_click(self):
        username = self.ent_username.get().strip()
        password = self.ent_password.get()
        if not username or not password:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.")
            return

        user, message = AuthService.login(username, password)
        if user:
            if self.on_login_success:
                self.on_login_success(user)
        else:
            messagebox.showerror("Đăng nhập thất bại", message)
