import sqlite3
from database.db_helper import get_connection
from models.user import User

class AuthService:
    @staticmethod
    def login(username, password):
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("SELECT user_id, username, password, full_name, role, status FROM users WHERE username = ? AND password = ?", (username, password))
            row = cursor.fetchone()
            
            if row:
                user = User(row[0], row[1], row[2], row[3], row[4], row[5])
                if user.status != 1:
                    return None, "Tài khoản đã bị vô hiệu hóa."
                return user, "Đăng nhập thành công."
            return None, "Sai tên đăng nhập hoặc mật khẩu."
        except Exception as e:
            return None, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()
