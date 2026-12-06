import customtkinter as ctk
import config
from views.tabs.dashboard_tab import DashboardTab
from views.tabs.books_tab import BooksTab
from views.tabs.readers_tab import ReadersTab
from views.tabs.borrow_tab import BorrowTab
from views.tabs.fines_tab import FinesTab
from views.tabs.reports_tab import ReportsTab
from views.tabs.admin_settings_tab import AdminSettingsTab


class LibraryAppView(ctk.CTkFrame):
    """Khung giao diện thống nhất cho toàn bộ Hệ thống Quản lý Thư viện."""

    def __init__(self, master, current_user=None, on_logout=None):
        super().__init__(master, fg_color=config.COLOR_BG)
        self.current_user = current_user
        self.on_logout = on_logout
        self.active_key = None

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=0)  # Sidebar cố định 220px
        self.grid_columnconfigure(1, weight=1)  # Vùng làm việc chính

        self.nav_buttons = {}
        self.nav_indicators = {}
        self.tabs = {}

        self._build_sidebar()
        self._build_workspace()

        # Phím tắt thao tác nhanh cho thủ thư
        self._bind_shortcuts()
        self.select_tab("dashboard")

    def _build_sidebar(self):
        sidebar = ctk.CTkFrame(self, width=220, fg_color=config.COLOR_SIDEBAR, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)

        # Thương hiệu thư viện
        brand_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand_frame.grid(row=0, column=0, sticky="ew", padx=18, pady=(20, 14))
        ctk.CTkLabel(
            brand_frame,
            text="QUẢN LÝ THƯ VIỆN",
            font=(config.FONT_FAMILY, 15, "bold"),
            text_color="#FFFFFF",
            anchor="w",
        ).pack(fill="x")

        role_text = "Quản trị viên" if (self.current_user and self.current_user.role == "admin") else "Thủ thư"
        user_name = self.current_user.full_name if self.current_user else role_text
        ctk.CTkLabel(
            brand_frame,
            text=f"{role_text}: {user_name}",
            font=(config.FONT_FAMILY, 11),
            text_color=config.COLOR_SIDEBAR_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(3, 0))

        # Đường kẻ mảnh phân cách
        ctk.CTkFrame(sidebar, height=1, fg_color="#334155").grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 10))

        # Danh sách menu điều hướng
        nav_items = [
            ("dashboard", "Tổng quan"),
            ("books", "Sách & Thể loại"),
            ("readers", "Độc giả & Thẻ"),
            ("borrow", "Mượn / Trả sách"),
            ("fines", "Tiền phạt"),
            ("reports", "Báo cáo & Xuất file"),
        ]
        if self.current_user and self.current_user.role == "admin":
            nav_items.append(("admin", "Quản trị & Cấu hình"))

        row_idx = 2
        for key, label in nav_items:
            row_container = ctk.CTkFrame(sidebar, fg_color="transparent")
            row_container.grid(row=row_idx, column=0, sticky="ew", padx=10, pady=2)
            row_container.grid_columnconfigure(1, weight=1)

            indicator = ctk.CTkFrame(row_container, width=3, height=24, fg_color="transparent", corner_radius=2)
            indicator.grid(row=0, column=0, padx=(0, 6), pady=6)

            btn = ctk.CTkButton(
                row_container,
                text=label,
                fg_color="transparent",
                hover_color=config.COLOR_SIDEBAR_HOVER,
                text_color=config.COLOR_SIDEBAR_TEXT,
                anchor="w",
                font=config.FONT_BODY,
                height=36,
                corner_radius=config.RADIUS_SM,
                command=lambda k=key: self.select_tab(k),
            )
            btn.grid(row=0, column=1, sticky="ew")

            self.nav_buttons[key] = btn
            self.nav_indicators[key] = indicator
            row_idx += 1

        # Đẩy nút đăng xuất xuống cuối
        sidebar.grid_rowconfigure(row_idx, weight=1)

        ctk.CTkFrame(sidebar, height=1, fg_color="#334155").grid(
            row=row_idx + 1, column=0, sticky="ew", padx=16, pady=(8, 8)
        )
        ctk.CTkButton(
            sidebar,
            text="Đăng xuất",
            fg_color="transparent",
            hover_color="#3B1D24",
            text_color="#FCA5A5",
            anchor="w",
            font=config.FONT_BODY_BOLD,
            height=36,
            corner_radius=config.RADIUS_SM,
            command=self._handle_logout,
        ).grid(row=row_idx + 2, column=0, sticky="ew", padx=14, pady=(0, 16))

    def _build_workspace(self):
        self.workspace = ctk.CTkFrame(self, fg_color=config.COLOR_BG, corner_radius=0)
        self.workspace.grid(row=0, column=1, sticky="nsew", padx=20, pady=18)
        self.workspace.grid_rowconfigure(0, weight=1)
        self.workspace.grid_columnconfigure(0, weight=1)

        self.tabs["dashboard"] = DashboardTab(self.workspace, on_navigate=self.select_tab)
        self.tabs["books"] = BooksTab(self.workspace)
        self.tabs["readers"] = ReadersTab(self.workspace)
        self.tabs["borrow"] = BorrowTab(self.workspace, current_user=self.current_user)
        self.tabs["fines"] = FinesTab(self.workspace)
        self.tabs["reports"] = ReportsTab(self.workspace)
        if self.current_user and self.current_user.role == "admin":
            self.tabs["admin"] = AdminSettingsTab(self.workspace)

    def select_tab(self, key: str):
        if key not in self.tabs:
            return
        self.active_key = key

        for k, btn in self.nav_buttons.items():
            if k == key:
                btn.configure(fg_color=config.COLOR_SIDEBAR_ACTIVE, text_color="#FFFFFF", font=config.FONT_BODY_BOLD)
                self.nav_indicators[k].configure(fg_color=config.COLOR_SIDEBAR_ACCENT)
            else:
                btn.configure(fg_color="transparent", text_color=config.COLOR_SIDEBAR_TEXT, font=config.FONT_BODY)
                self.nav_indicators[k].configure(fg_color="transparent")

        for tab in self.tabs.values():
            tab.grid_forget()

        active_tab = self.tabs[key]
        active_tab.grid(row=0, column=0, sticky="nsew")
        if hasattr(active_tab, "refresh"):
            active_tab.refresh()

    def _bind_shortcuts(self):
        root = self.winfo_toplevel()
        root.bind("<Control-f>", self._on_ctrl_f)
        root.bind("<Control-F>", self._on_ctrl_f)
        root.bind("<F5>", self._on_f5)

    def _unbind_shortcuts(self):
        try:
            root = self.winfo_toplevel()
            root.unbind("<Control-f>")
            root.unbind("<Control-F>")
            root.unbind("<F5>")
        except Exception:
            pass

    def _on_ctrl_f(self, _event=None):
        tab = self.tabs.get(self.active_key)
        if tab and hasattr(tab, "focus_search"):
            tab.focus_search()

    def _on_f5(self, _event=None):
        tab = self.tabs.get(self.active_key)
        if tab and hasattr(tab, "refresh"):
            tab.refresh()

    def _handle_logout(self):
        self._unbind_shortcuts()
        if self.on_logout:
            self.on_logout()

    def destroy(self):
        self._unbind_shortcuts()
        super().destroy()
