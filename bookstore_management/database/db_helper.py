import sqlite3
import os

# Thay đổi tên file DB để tránh xung đột với DB cũ
DB_PATH = os.path.join(os.path.dirname(__file__), "inventory.db")

def get_connection():
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Bảng users
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            full_name TEXT,
            role TEXT NOT NULL,
            status INTEGER NOT NULL DEFAULT 1
        )
    ''')
    
    # Bảng books
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS books (
            isbn TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            author TEXT,
            category TEXT,
            import_price REAL,
            selling_price REAL NOT NULL,
            stock INTEGER NOT NULL DEFAULT 0
        )
    ''')
    
    # Bảng invoices
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS invoices (
            invoice_id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            total_amount REAL NOT NULL,
            user_id INTEGER,
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        )
    ''')
    
    # Bảng invoice_details
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS invoice_details (
            detail_id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER,
            isbn TEXT,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY(invoice_id) REFERENCES invoices(invoice_id),
            FOREIGN KEY(isbn) REFERENCES books(isbn)
        )
    ''')
    
    # Khởi tạo dữ liệu mẫu nếu bảng users trống
    cursor.execute('SELECT COUNT(*) FROM users')
    if cursor.fetchone()[0] == 0:
        cursor.execute('''
            INSERT INTO users (username, password, full_name, role, status)
            VALUES (?, ?, ?, ?, ?)
        ''', ('admin', 'admin123', 'Quản trị viên', 'admin', 1))
        
        cursor.execute('''
            INSERT INTO users (username, password, full_name, role, status)
            VALUES (?, ?, ?, ?, ?)
        ''', ('staff', 'staff123', 'Nhân viên bán hàng', 'staff', 1))
        
    # Khởi tạo dữ liệu sách mẫu nếu bảng books trống
    cursor.execute('SELECT COUNT(*) FROM books')
    if cursor.fetchone()[0] == 0:
        sample_books = [
            ('9780132350884', 'Clean Code', 'Robert C. Martin', 'CNTT', 250000.0, 320000.0, 15),
            ('9781491912058', 'Learning Python', 'Mark Lutz', 'CNTT', 350000.0, 450000.0, 4),
            ('9786041014848', 'Tuổi Trẻ Đáng Giá Bao Nhiêu', 'Rosie Nguyễn', 'Kỹ năng', 50000.0, 80000.0, 50),
            ('9786042144780', 'Mắt Biếc', 'Nguyễn Nhật Ánh', 'Văn học', 70000.0, 110000.0, 25),
            ('9781612680194', 'Rich Dad Poor Dad', 'Robert Kiyosaki', 'Kinh tế', 90000.0, 135000.0, 18),
            ('9780061241895', 'Đắc Nhân Tâm', 'Dale Carnegie', 'Kỹ năng', 60000.0, 95000.0, 30),
            ('9780743273565', 'Nhà Giả Kim', 'Paulo Coelho', 'Văn học', 55000.0, 89000.0, 8),
            ('9780307463746', 'Tuần Làm Việc 4 Giờ', 'Timothy Ferriss', 'Kinh tế', 110000.0, 160000.0, 12),
            ('9786049231218', 'Nhập Môn Lập Trình Python', 'Nguyễn Văn An', 'CNTT', 45000.0, 70000.0, 3),
            ('9780451524935', '1984', 'George Orwell', 'Văn học', 120000.0, 175000.0, 20),
            ('9786045660081', 'Cho Tôi Xin Một Vé Đi Tuổi Thơ', 'Nguyễn Nhật Ánh', 'Văn học', 60000.0, 95000.0, 40),
            ('9780131103627', 'The C Programming Language', 'Brian W. Kernighan', 'CNTT', 180000.0, 240000.0, 5),
            ('9786043658514', 'Nhà Tự Nhiên Học Kể Chuyện', 'David Attenborough', 'Khoa học', 150000.0, 210000.0, 12),
            ('9781119328285', 'Data Science For Dummies', 'Lillian Pierson', 'CNTT', 280000.0, 380000.0, 7),
            ('9786043592887', 'Cây Cam Ngọt Của Tôi', 'J. M. de Vasconcelos', 'Văn học', 65000.0, 100000.0, 35),
            ('9780071358064', 'Option Volatility and Pricing', 'Sheldon Natenberg', 'Kinh tế', 450000.0, 580000.0, 6),
            ('9786043353525', 'Tâm Lý Học Tội Phạm', 'Stanton E. Samenow', 'Tâm lý', 110000.0, 165000.0, 14),
            ('9781501144318', 'It Ends with Us', 'Colleen Hoover', 'Văn học', 130000.0, 190000.0, 22),
            ('9786041189447', 'Sapiens: Lược Sử Loài Người', 'Yuval Noah Harari', 'Lịch sử', 160000.0, 240000.0, 18),
            ('9781492056300', 'Fluent Python', 'Luciano Ramalho', 'CNTT', 380000.0, 490000.0, 9),
            ('9786049229048', 'Khởi Nghiệp Tinh Gọn', 'Eric Ries', 'Kinh tế', 95000.0, 145000.0, 25),
            ('9781612680019', 'Sói Già Phố Wall', 'Jordan Belfort', 'Kinh tế', 120000.0, 180000.0, 11),
            ('9786048455323', 'Hiểu Về Trái Tim', 'Thích Minh Niệm', 'Tâm lý', 75000.0, 115000.0, 45),
            ('9780593419052', 'Atomic Habits', 'James Clear', 'Kỹ năng', 140000.0, 200000.0, 55),
            ('9786043774825', 'Tư Duy Nhanh Và Chậm', 'Daniel Kahneman', 'Tâm lý', 135000.0, 195000.0, 8),
            ('9781593279509', 'Automate the Boring Stuff with Python', 'Al Sweigart', 'CNTT', 220000.0, 295000.0, 15),
            ('9786041043848', 'Chiến Thắng Con Quỷ Trong Bạn', 'Napoleon Hill', 'Kỹ năng', 70000.0, 110000.0, 20),
            ('9780316769488', 'The Catcher in the Rye', 'J.D. Salinger', 'Văn học', 95000.0, 140000.0, 13),
            ('9786047781110', 'Người Giàu Có Nhất Thành Babylon', 'George S. Clason', 'Kinh tế', 50000.0, 78000.0, 32),
            ('9781501124020', 'Principles', 'Ray Dalio', 'Kinh tế', 260000.0, 350000.0, 10),
        ]
        cursor.executemany('''
            INSERT INTO books (isbn, title, author, category, import_price, selling_price, stock)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', sample_books)

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
