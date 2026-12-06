import sqlite3
from database.db_helper import get_connection
from models.user import User
from utils.security import hash_password


class StaffService:
    @staticmethod
    def get_all_staff():
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                SELECT user_id, username, password, full_name, role, status
                FROM users
                WHERE role != 'admin'
                ORDER BY user_id
                """
            )
            return [User(*row) for row in cursor.fetchall()]
        except Exception:
            return []
        finally:
            conn.close()

    @staticmethod
    def search_staff(query: str):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            q = f"%{query.strip()}%"
            cursor.execute(
                """
                SELECT user_id, username, password, full_name, role, status
                FROM users
                WHERE role != 'admin' AND (username LIKE ? OR full_name LIKE ?)
                ORDER BY user_id
                """,
                (q, q),
            )
            return [User(*row) for row in cursor.fetchall()]
        except Exception:
            return []
        finally:
            conn.close()

    @staticmethod
    def add_staff(username: str, password: str, full_name: str):
        username = (username or "").strip()
        full_name = (full_name or "").strip()
        if not username or not password or not full_name:
            return False, "Vui lòng nhập đầy đủ Tên đăng nhập, Mật khẩu và Họ tên."
        if len(password) < 4:
            return False, "Mật khẩu phải có ít nhất 4 ký tự."

        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO users (username, password, full_name, role, status)
                VALUES (?, ?, ?, 'librarian', 1)
                """,
                (username, hash_password(password), full_name),
            )
            conn.commit()
            return True, "Thêm tài khoản thủ thư thành công."
        except sqlite3.IntegrityError:
            return False, "Tên đăng nhập đã tồn tại."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def update_staff(user_id: int, username: str, password: str, full_name: str, status=None):
        username = (username or "").strip()
        full_name = (full_name or "").strip()
        if not username or not full_name:
            return False, "Tên đăng nhập và Họ tên không được để trống."
        if password and len(password) < 4:
            return False, "Mật khẩu mới phải có ít nhất 4 ký tự."

        conn = get_connection()
        cursor = conn.cursor()
        try:
            # Giữ nguyên trạng thái hiện tại nếu không truyền status (vá lỗi tự mở khóa tài khoản)
            if status is None:
                cursor.execute("SELECT status FROM users WHERE user_id = ? AND role != 'admin'", (user_id,))
                row = cursor.fetchone()
                if not row:
                    return False, "Không tìm thấy tài khoản thủ thư."
                status = row[0]

            if password:
                cursor.execute(
                    """
                    UPDATE users SET username = ?, password = ?, full_name = ?, status = ?
                    WHERE user_id = ? AND role != 'admin'
                    """,
                    (username, hash_password(password), full_name, status, user_id),
                )
            else:
                cursor.execute(
                    """
                    UPDATE users SET username = ?, full_name = ?, status = ?
                    WHERE user_id = ? AND role != 'admin'
                    """,
                    (username, full_name, status, user_id),
                )
            conn.commit()
            if cursor.rowcount == 0:
                return False, "Không tìm thấy tài khoản hoặc không thể sửa Quản trị viên."
            return True, "Cập nhật thông tin thủ thư thành công."
        except sqlite3.IntegrityError:
            return False, "Tên đăng nhập đã tồn tại."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def delete_staff(user_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM users WHERE user_id = ? AND role != 'admin'", (user_id,))
            conn.commit()
            if cursor.rowcount == 0:
                return False, "Không tìm thấy tài khoản hoặc không thể xóa Quản trị viên."
            return True, "Xóa tài khoản thủ thư thành công."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def toggle_staff_status(user_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                UPDATE users SET status = CASE WHEN status = 1 THEN 0 ELSE 1 END
                WHERE user_id = ? AND role != 'admin'
                """,
                (user_id,),
            )
            conn.commit()
            if cursor.rowcount == 0:
                return False, "Không tìm thấy tài khoản thủ thư."
            cursor.execute("SELECT status FROM users WHERE user_id = ?", (user_id,))
            new_status = cursor.fetchone()[0]
            label = "kích hoạt" if new_status == 1 else "vô hiệu hóa"
            return True, f"Đã {label} tài khoản thủ thư."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()
