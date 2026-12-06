import os
import sys

APP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bookstore_management")
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

import customtkinter as ctk
from database.db_helper import init_db
from views.main_window import MainWindow


if __name__ == "__main__":
    init_db()
    app = ctk.CTk()
    MainWindow(app)
    app.mainloop()
