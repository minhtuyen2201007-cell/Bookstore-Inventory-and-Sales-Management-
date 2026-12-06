from database.db_helper import get_connection
from models.user import User
from utils.security import verify_password


class AuthService:
    @staticmethod
    def login(username: str, password: str):
        username = (username or "").strip()
        if not username or not password:
            return None, "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu."

        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT user_id, username, password, full_name, role, status FROM users WHERE username = ?",
                (username,),
            )
            row = cursor.fetchone()
            if not row or not verify_password(password, row[2]):
                return None, "Sai tên đăng nhập hoặc mật khẩu."

            user = User(row[0], row[1], row[2], row[3], row[4], row[5])
            if user.status != 1:
                return None, "Tài khoản đã bị vô hiệu hóa."
            return user, "Đăng nhập thành công."
        except Exception as e:
            return None, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()
