import customtkinter as ctk
from views.login_view import LoginView
from views.admin_view import AdminView
from views.staff_view import StaffView
import config

class MainWindow:
    def __init__(self, root):
        self.root = root
        self.root.title(config.WINDOW_TITLE)
        self.root.geometry(config.WINDOW_GEOMETRY)
        
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        self.current_view = None
        self.show_login()

    def clear_view(self):
        if self.current_view is not None:
            self.current_view.destroy()

    def show_login(self):
        self.clear_view()
        self.current_view = LoginView(self.root, on_login_success=self.handle_login_success)
        self.current_view.pack(fill="both", expand=True)

    def handle_login_success(self, user):
        self.clear_view()
        if user.role == "admin":
            self.current_view = AdminView(self.root, current_user=user, on_logout=self.show_login)
        else:
            self.current_view = StaffView(self.root, current_user=user, on_logout=self.show_login)
        self.current_view.pack(fill="both", expand=True)
