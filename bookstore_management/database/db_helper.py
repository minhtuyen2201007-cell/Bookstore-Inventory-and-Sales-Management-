import os
import sys
import sqlite3
from datetime import date, timedelta
from utils.security import hash_password


def get_db_path() -> str:
    """
    Trả về đường dẫn file SQLite bền vững cho cả chế độ chạy mã nguồn
    lẫn khi đóng gói thành file .exe độc lập (PyInstaller).
    """
    if getattr(sys, "frozen", False):
        base_dir = os.path.dirname(sys.executable)
        data_dir = os.path.join(base_dir, "data")
        os.makedirs(data_dir, exist_ok=True)
        return os.path.join(data_dir, "library.db")
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_dir, "library.db")


DB_PATH = get_db_path()


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # 1. Bảng tài khoản (Quản trị viên & Thủ thư)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'librarian',
            status INTEGER NOT NULL DEFAULT 1
        )
    """)

    # 2. Bảng thể loại sách
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT DEFAULT ''
        )
    """)

    # 3. Bảng sách
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS books (
            isbn TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            publisher TEXT NOT NULL DEFAULT '',
            publish_year INTEGER,
            category_id INTEGER NOT NULL,
            price REAL NOT NULL DEFAULT 0,
            total_quantity INTEGER NOT NULL DEFAULT 0,
            available_quantity INTEGER NOT NULL DEFAULT 0,
            shelf_location TEXT DEFAULT '',
            FOREIGN KEY (category_id) REFERENCES categories(category_id) ON DELETE RESTRICT
        )
    """)

    # 4. Bảng độc giả & thẻ thư viện
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS readers (
            reader_id INTEGER PRIMARY KEY AUTOINCREMENT,
            card_code TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            phone TEXT DEFAULT '',
            email TEXT DEFAULT '',
            address TEXT DEFAULT '',
            issue_date TEXT NOT NULL,
            expiry_date TEXT NOT NULL,
            status INTEGER NOT NULL DEFAULT 1
        )
    """)

    # 5. Bảng phiếu mượn
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS borrow_records (
            borrow_id INTEGER PRIMARY KEY AUTOINCREMENT,
            reader_id INTEGER NOT NULL,
            user_id INTEGER,
            borrow_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            return_date TEXT,
            status TEXT NOT NULL DEFAULT 'borrowing',
            note TEXT DEFAULT '',
            FOREIGN KEY (reader_id) REFERENCES readers(reader_id) ON DELETE RESTRICT,
            FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL
        )
    """)

    # 6. Bảng chi tiết phiếu mượn
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS borrow_details (
            detail_id INTEGER PRIMARY KEY AUTOINCREMENT,
            borrow_id INTEGER NOT NULL,
            isbn TEXT NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            return_status TEXT NOT NULL DEFAULT 'borrowing',
            return_date TEXT,
            FOREIGN KEY (borrow_id) REFERENCES borrow_records(borrow_id) ON DELETE CASCADE,
            FOREIGN KEY (isbn) REFERENCES books(isbn) ON DELETE RESTRICT
        )
    """)

    # 7. Bảng tiền phạt
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fines (
            fine_id INTEGER PRIMARY KEY AUTOINCREMENT,
            borrow_id INTEGER NOT NULL,
            reader_id INTEGER NOT NULL,
            isbn TEXT,
            overdue_days INTEGER NOT NULL DEFAULT 0,
            overdue_amount REAL NOT NULL DEFAULT 0,
            damage_amount REAL NOT NULL DEFAULT 0,
            total_amount REAL NOT NULL DEFAULT 0,
            reason TEXT NOT NULL,
            created_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'unpaid',
            paid_date TEXT,
            FOREIGN KEY (borrow_id) REFERENCES borrow_records(borrow_id) ON DELETE RESTRICT,
            FOREIGN KEY (reader_id) REFERENCES readers(reader_id) ON DELETE RESTRICT,
            FOREIGN KEY (isbn) REFERENCES books(isbn) ON DELETE SET NULL
        )
    """)

    # 8. Bảng cấu hình quy định thư viện
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)

    default_settings = [
        ("max_borrow_days", "14"),
        ("max_books_per_reader", "5"),
        ("fine_per_day", "5000"),
        ("damage_fine_rate", "0.5"),
        ("lost_fine_rate", "1.0"),
    ]
    cursor.executemany(
        "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
        default_settings,
    )

    _seed_initial_data(cursor)

    conn.commit()
    conn.close()


def _seed_initial_data(cursor):
    """Khởi tạo dữ liệu mẫu thực tế để sẵn sàng sử dụng và demo."""
    # 1. Tài khoản mẫu
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        users = [
            ("admin", hash_password("admin123"), "Quản trị viên Thư viện", "admin", 1),
            ("thuthu", hash_password("thuthu123"), "Nguyễn Thị Mai", "librarian", 1),
            ("thuthu2", hash_password("thuthu123"), "Trần Minh Khoa", "librarian", 1),
        ]
        cursor.executemany(
            "INSERT INTO users (username, password, full_name, role, status) VALUES (?, ?, ?, ?, ?)",
            users,
        )

    # 2. Thể loại mẫu
    cursor.execute("SELECT COUNT(*) FROM categories")
    if cursor.fetchone()[0] == 0:
        categories = [
            ("Công nghệ thông tin", "Lập trình, khoa học máy tính, kỹ thuật phần mềm"),
            ("Văn học", "Tiểu thuyết, truyện ngắn, văn học Việt Nam và nước ngoài"),
            ("Kinh tế", "Quản trị kinh doanh, tài chính, khởi nghiệp"),
            ("Kỹ năng sống", "Phát triển bản thân, quản lý thời gian, giao tiếp"),
            ("Tâm lý học", "Tâm lý học hành vi, nhận thức và ứng dụng"),
            ("Khoa học", "Khoa học tự nhiên, vũ trụ, sinh học phổ thông"),
            ("Lịch sử", "Lịch sử Việt Nam, lịch sử thế giới, khảo cổ học"),
        ]
        cursor.executemany(
            "INSERT INTO categories (name, description) VALUES (?, ?)",
            categories,
        )

    # Map tên thể loại -> category_id
    cursor.execute("SELECT category_id, name FROM categories")
    cat_map = {name: cid for cid, name in cursor.fetchall()}

    # 3. Sách mẫu (20 đầu sách)
    cursor.execute("SELECT COUNT(*) FROM books")
    if cursor.fetchone()[0] == 0:
        sample_books = [
            ("9780132350884", "Clean Code", "Robert C. Martin", "Prentice Hall", 2008, cat_map["Công nghệ thông tin"], 320000, 8, 8, "Kệ A1-01"),
            ("9781491912058", "Learning Python", "Mark Lutz", "O'Reilly Media", 2013, cat_map["Công nghệ thông tin"], 450000, 5, 5, "Kệ A1-02"),
            ("9781492056300", "Fluent Python", "Luciano Ramalho", "O'Reilly Media", 2022, cat_map["Công nghệ thông tin"], 490000, 4, 4, "Kệ A1-03"),
            ("9780131103627", "The C Programming Language", "Brian W. Kernighan", "Prentice Hall", 1988, cat_map["Công nghệ thông tin"], 240000, 6, 6, "Kệ A1-04"),
            ("9786049231218", "Nhập Môn Lập Trình Python", "Nguyễn Văn An", "NXB Giáo Dục", 2023, cat_map["Công nghệ thông tin"], 85000, 10, 10, "Kệ A2-01"),
            ("9786042144780", "Mắt Biếc", "Nguyễn Nhật Ánh", "NXB Trẻ", 2019, cat_map["Văn học"], 110000, 12, 12, "Kệ B1-01"),
            ("9786045660081", "Cho Tôi Xin Một Vé Đi Tuổi Thơ", "Nguyễn Nhật Ánh", "NXB Trẻ", 2018, cat_map["Văn học"], 95000, 10, 10, "Kệ B1-02"),
            ("9780743273565", "Nhà Giả Kim", "Paulo Coelho", "NXB Hội Nhà Văn", 2020, cat_map["Văn học"], 89000, 9, 9, "Kệ B1-03"),
            ("9786043592887", "Cây Cam Ngọt Của Tôi", "José Mauro de Vasconcelos", "NXB Hội Nhà Văn", 2020, cat_map["Văn học"], 108000, 7, 7, "Kệ B1-04"),
            ("9780451524935", "1984", "George Orwell", "NXB Văn Học", 2019, cat_map["Văn học"], 145000, 6, 6, "Kệ B2-01"),
            ("9781612680194", "Rich Dad Poor Dad", "Robert Kiyosaki", "NXB Trẻ", 2021, cat_map["Kinh tế"], 135000, 8, 8, "Kệ C1-01"),
            ("9786049229048", "Khởi Nghiệp Tinh Gọn", "Eric Ries", "NXB Tổng Hợp TP.HCM", 2020, cat_map["Kinh tế"], 145000, 6, 6, "Kệ C1-02"),
            ("9781501124020", "Principles - Những Nguyên Lý", "Ray Dalio", "NXB Thế Giới", 2021, cat_map["Kinh tế"], 295000, 5, 5, "Kệ C1-03"),
            ("9780061241895", "Đắc Nhân Tâm", "Dale Carnegie", "NXB Tổng Hợp TP.HCM", 2021, cat_map["Kỹ năng sống"], 95000, 15, 15, "Kệ D1-01"),
            ("9780593419052", "Atomic Habits", "James Clear", "NXB Thế Giới", 2022, cat_map["Kỹ năng sống"], 189000, 10, 10, "Kệ D1-02"),
            ("9786041014848", "Tuổi Trẻ Đáng Giá Bao Nhiêu", "Rosie Nguyễn", "NXB Hội Nhà Văn", 2018, cat_map["Kỹ năng sống"], 80000, 12, 12, "Kệ D1-03"),
            ("9786043774825", "Tư Duy Nhanh Và Chậm", "Daniel Kahneman", "NXB Thế Giới", 2021, cat_map["Tâm lý học"], 195000, 6, 6, "Kệ E1-01"),
            ("9786048455323", "Hiểu Về Trái Tim", "Thích Minh Niệm", "NXB Tổng Hợp TP.HCM", 2020, cat_map["Tâm lý học"], 115000, 9, 9, "Kệ E1-02"),
            ("9786043658514", "Nhà Tự Nhiên Học Kể Chuyện", "David Attenborough", "NXB Dân Trí", 2021, cat_map["Khoa học"], 210000, 4, 4, "Kệ F1-01"),
            ("9786041189447", "Sapiens: Lược Sử Loài Người", "Yuval Noah Harari", "NXB Tri Thức", 2021, cat_map["Lịch sử"], 240000, 7, 7, "Kệ G1-01"),
        ]
        cursor.executemany(
            """
            INSERT INTO books (isbn, title, author, publisher, publish_year, category_id, price, total_quantity, available_quantity, shelf_location)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            sample_books,
        )

    # 4. Độc giả mẫu (8 độc giả với đầy đủ trạng thái thẻ)
    today = date.today()
    cursor.execute("SELECT COUNT(*) FROM readers")
    if cursor.fetchone()[0] == 0:
        sample_readers = [
            ("DG001", "Nguyễn Văn Hùng", "0912345678", "hung.nv@email.com", "12 Lê Lợi, Q.1, TP.HCM", (today - timedelta(days=120)).isoformat(), (today + timedelta(days=245)).isoformat(), 1),
            ("DG002", "Trần Thị Lan Anh", "0987654321", "lananh.tt@email.com", "45 Nguyễn Huệ, Q.1, TP.HCM", (today - timedelta(days=90)).isoformat(), (today + timedelta(days=275)).isoformat(), 1),
            ("DG003", "Lê Hoàng Nam", "0903112233", "nam.lh@email.com", "88 Võ Văn Tần, Q.3, TP.HCM", (today - timedelta(days=200)).isoformat(), (today + timedelta(days=165)).isoformat(), 1),
            ("DG004", "Phạm Minh Châu", "0934556677", "chau.pm@email.com", "23 Điện Biên Phủ, Bình Thạnh", (today - timedelta(days=355)).isoformat(), (today + timedelta(days=10)).isoformat(), 1),  # Sắp hết hạn
            ("DG005", "Võ Quốc Bảo", "0978998877", "bao.vq@email.com", "105 Cách Mạng Tháng 8, Q.10", (today - timedelta(days=400)).isoformat(), (today - timedelta(days=35)).isoformat(), 1),  # Đã hết hạn
            ("DG006", "Đặng Thu Hà", "0918223344", "ha.dt@email.com", "19 Hai Bà Trưng, Q.1, TP.HCM", (today - timedelta(days=60)).isoformat(), (today + timedelta(days=305)).isoformat(), 1),
            ("DG007", "Bùi Đức Thắng", "0965443322", "thang.bd@email.com", "67 Phan Xích Long, Phú Nhuận", (today - timedelta(days=150)).isoformat(), (today + timedelta(days=215)).isoformat(), 1),
            ("DG008", "Hoàng Ngọc Bích", "0941778899", "bich.hn@email.com", "34 Nguyễn Thị Minh Khai, Q.3", (today - timedelta(days=180)).isoformat(), (today + timedelta(days=185)).isoformat(), 0),  # Thẻ bị khóa
        ]
        cursor.executemany(
            """
            INSERT INTO readers (card_code, full_name, phone, email, address, issue_date, expiry_date, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            sample_readers,
        )

    # 5. Phiếu mượn & tiền phạt mẫu
    cursor.execute("SELECT COUNT(*) FROM borrow_records")
    if cursor.fetchone()[0] == 0:
        cursor.execute("SELECT reader_id, card_code FROM readers")
        reader_map = {code: rid for rid, code in cursor.fetchall()}
        cursor.execute("SELECT user_id FROM users WHERE role = 'librarian' LIMIT 1")
        row_u = cursor.fetchone()
        librarian_id = row_u[0] if row_u else 1

        # Phiếu 1: Đã trả đúng hạn (tháng trước)
        b1_date = (today - timedelta(days=45)).isoformat()
        b1_due = (today - timedelta(days=31)).isoformat()
        b1_ret = (today - timedelta(days=33)).isoformat()
        cursor.execute(
            "INSERT INTO borrow_records (reader_id, user_id, borrow_date, due_date, return_date, status, note) VALUES (?, ?, ?, ?, ?, 'returned', ?)",
            (reader_map["DG001"], librarian_id, b1_date, b1_due, b1_ret, "Trả đầy đủ, sách nguyên vẹn"),
        )
        b1_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO borrow_details (borrow_id, isbn, quantity, return_status, return_date) VALUES (?, ?, 1, 'normal', ?)",
            (b1_id, "9780132350884", b1_ret),
        )
        cursor.execute(
            "INSERT INTO borrow_details (borrow_id, isbn, quantity, return_status, return_date) VALUES (?, ?, 1, 'normal', ?)",
            (b1_id, "9780593419052", b1_ret),
        )

        # Phiếu 2: Đã trả trễ 4 ngày -> có tiền phạt ĐÃ thanh toán
        b2_date = (today - timedelta(days=38)).isoformat()
        b2_due = (today - timedelta(days=24)).isoformat()
        b2_ret = (today - timedelta(days=20)).isoformat()
        cursor.execute(
            "INSERT INTO borrow_records (reader_id, user_id, borrow_date, due_date, return_date, status, note) VALUES (?, ?, ?, ?, ?, 'returned', ?)",
            (reader_map["DG002"], librarian_id, b2_date, b2_due, b2_ret, "Trả trễ 4 ngày"),
        )
        b2_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO borrow_details (borrow_id, isbn, quantity, return_status, return_date) VALUES (?, ?, 1, 'normal', ?)",
            (b2_id, "9786042144780", b2_ret),
        )
        cursor.execute(
            """
            INSERT INTO fines (borrow_id, reader_id, isbn, overdue_days, overdue_amount, damage_amount, total_amount, reason, created_date, status, paid_date)
            VALUES (?, ?, ?, 4, 20000, 0, 20000, 'Trễ hạn 4 ngày', ?, 'paid', ?)
            """,
            (b2_id, reader_map["DG002"], "9786042144780", b2_ret, b2_ret),
        )

        # Phiếu 3: Đã trả trễ 3 ngày + làm hỏng sách -> tiền phạt CHƯA thanh toán
        b3_date = (today - timedelta(days=28)).isoformat()
        b3_due = (today - timedelta(days=14)).isoformat()
        b3_ret = (today - timedelta(days=11)).isoformat()
        cursor.execute(
            "INSERT INTO borrow_records (reader_id, user_id, borrow_date, due_date, return_date, status, note) VALUES (?, ?, ?, ?, ?, 'returned', ?)",
            (reader_map["DG003"], librarian_id, b3_date, b3_due, b3_ret, "Sách rách bìa, trễ 3 ngày"),
        )
        b3_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO borrow_details (borrow_id, isbn, quantity, return_status, return_date) VALUES (?, ?, 1, 'damaged', ?)",
            (b3_id, "9780743273565", b3_ret),
        )
        cursor.execute(
            """
            INSERT INTO fines (borrow_id, reader_id, isbn, overdue_days, overdue_amount, damage_amount, total_amount, reason, created_date, status, paid_date)
            VALUES (?, ?, ?, 3, 15000, 44500, 59500, 'Trễ hạn 3 ngày; Hư hỏng sách (50% giá bìa)', ?, 'unpaid', NULL)
            """,
            (b3_id, reader_map["DG003"], "9780743273565", b3_ret),
        )

        # Phiếu 4: ĐANG MƯỢN & QUÁ HẠN 6 ngày
        b4_date = (today - timedelta(days=20)).isoformat()
        b4_due = (today - timedelta(days=6)).isoformat()
        cursor.execute(
            "INSERT INTO borrow_records (reader_id, user_id, borrow_date, due_date, return_date, status, note) VALUES (?, ?, ?, ?, NULL, 'borrowing', '')",
            (reader_map["DG004"], librarian_id, b4_date, b4_due),
        )
        b4_id = cursor.lastrowid
        for isbn in ("9781491912058", "9786043774825"):
            cursor.execute(
                "INSERT INTO borrow_details (borrow_id, isbn, quantity, return_status) VALUES (?, ?, 1, 'borrowing')",
                (b4_id, isbn),
            )
            cursor.execute("UPDATE books SET available_quantity = available_quantity - 1 WHERE isbn = ?", (isbn,))

        # Phiếu 5: ĐANG MƯỢN & QUÁ HẠN 2 ngày
        b5_date = (today - timedelta(days=16)).isoformat()
        b5_due = (today - timedelta(days=2)).isoformat()
        cursor.execute(
            "INSERT INTO borrow_records (reader_id, user_id, borrow_date, due_date, return_date, status, note) VALUES (?, ?, ?, ?, NULL, 'borrowing', '')",
            (reader_map["DG006"], librarian_id, b5_date, b5_due),
        )
        b5_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO borrow_details (borrow_id, isbn, quantity, return_status) VALUES (?, ?, 1, 'borrowing')",
            (b5_id, "9786041189447"),
        )
        cursor.execute("UPDATE books SET available_quantity = available_quantity - 1 WHERE isbn = ?", ("9786041189447",))

        # Phiếu 6: ĐANG MƯỢN (còn hạn)
        b6_date = (today - timedelta(days=3)).isoformat()
        b6_due = (today + timedelta(days=11)).isoformat()
        cursor.execute(
            "INSERT INTO borrow_records (reader_id, user_id, borrow_date, due_date, return_date, status, note) VALUES (?, ?, ?, ?, NULL, 'borrowing', '')",
            (reader_map["DG007"], librarian_id, b6_date, b6_due),
        )
        b6_id = cursor.lastrowid
        for isbn in ("9780132350884", "9781612680194"):
            cursor.execute(
                "INSERT INTO borrow_details (borrow_id, isbn, quantity, return_status) VALUES (?, ?, 1, 'borrowing')",
                (b6_id, isbn),
            )
            cursor.execute("UPDATE books SET available_quantity = available_quantity - 1 WHERE isbn = ?", (isbn,))


if __name__ == "__main__":
    init_db()
    print(f"Library database initialized successfully at: {DB_PATH}")
