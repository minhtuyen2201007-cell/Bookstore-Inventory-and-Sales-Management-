import os
import sys

# Đảm bảo đường dẫn import hoạt động ổn định cả khi chạy source lẫn đóng gói .exe
BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import customtkinter as ctk
from database.db_helper import init_db
from views.main_window import MainWindow


def main():
    init_db()
    app = ctk.CTk()
    MainWindow(app)
    app.mainloop()


if __name__ == "__main__":
    main()
