import customtkinter as ctk
from views.main_window import MainWindow
from database.db_helper import init_db

def main():
    # Khởi tạo CSDL
    init_db()
    
    app = ctk.CTk()
    MainWindow(app)
    app.mainloop()

if __name__ == "__main__":
    main()
