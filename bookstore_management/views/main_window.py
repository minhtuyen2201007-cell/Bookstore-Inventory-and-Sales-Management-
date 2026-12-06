import traceback
from tkinter import messagebox
import customtkinter as ctk
import config
from views.login_view import LoginView
from views.library_app_view import LibraryAppView


class MainWindow:
    def __init__(self, root):
        self.root = root
        self.root.title(config.WINDOW_TITLE)
        self.root.geometry(config.WINDOW_GEOMETRY)
        self.root.minsize(config.WINDOW_MIN_WIDTH, config.WINDOW_MIN_HEIGHT)

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.current_view = None
        self.show_login()

    def clear_view(self):
        if self.current_view is not None:
            self.current_view.destroy()
            self.current_view = None

    def show_login(self):
        self.clear_view()
        self.current_view = LoginView(self.root, on_login_success=self.handle_login_success)
        self.current_view.pack(fill="both", expand=True)

    def handle_login_success(self, user):
        self.clear_view()
        try:
            self.current_view = LibraryAppView(self.root, current_user=user, on_logout=self.show_login)
            self.current_view.pack(fill="both", expand=True)
        except Exception as e:
            err_detail = traceback.format_exc()
            print(err_detail)
            messagebox.showerror("Lỗi khởi tạo giao diện", f"Không thể mở màn hình chính:\n{e}")
            self.show_login()
