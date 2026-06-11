"""
Service quản lý nhân viên (CRUD).
"""
import sqlite3
from database.db_helper import get_connection
from models.user import User


class StaffService:
    @staticmethod
    def get_all_staff():
        """Lấy tất cả nhân viên (role='staff')."""
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT user_id, username, password, full_name, role, status
                FROM users WHERE role = 'staff'
                ORDER BY user_id
            """)
            rows = cursor.fetchall()
            return [User(*row) for row in rows]
        except Exception:
            return []
        finally:
            conn.close()

    @staticmethod
    def search_staff(query):
        """Tìm kiếm nhân viên theo username hoặc họ tên."""
        conn = get_connection()
        cursor = conn.cursor()
        try:
            search_query = f"%{query}%"
            cursor.execute("""
                SELECT user_id, username, password, full_name, role, status
                FROM users
                WHERE role = 'staff' AND (username LIKE ? OR full_name LIKE ?)
                ORDER BY user_id
            """, (search_query, search_query))
            rows = cursor.fetchall()
            return [User(*row) for row in rows]
        except Exception:
            return []
        finally:
            conn.close()

    @staticmethod
    def add_staff(username, password, full_name):
        """Thêm nhân viên mới."""
        conn = get_connection()
        cursor = conn.cursor()
        try:
            if not username or not password or not full_name:
                return False, "Vui lòng nhập đầy đủ thông tin."
            cursor.execute("""
                INSERT INTO users (username, password, full_name, role, status)
                VALUES (?, ?, ?, 'staff', 1)
            """, (username, password, full_name))
            conn.commit()
            return True, "Thêm nhân viên thành công."
        except sqlite3.IntegrityError:
            return False, "Tên đăng nhập đã tồn tại."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def update_staff(user_id, username, password, full_name, status=1):
        """Cập nhật thông tin nhân viên."""
        conn = get_connection()
        cursor = conn.cursor()
        try:
            if not username or not full_name:
                return False, "Username và Họ tên không được để trống."
            # Nếu password trống thì giữ nguyên password cũ
            if password:
                cursor.execute("""
                    UPDATE users SET username = ?, password = ?, full_name = ?, status = ?
                    WHERE user_id = ? AND role = 'staff'
                """, (username, password, full_name, status, user_id))
            else:
                cursor.execute("""
                    UPDATE users SET username = ?, full_name = ?, status = ?
                    WHERE user_id = ? AND role = 'staff'
                """, (username, full_name, status, user_id))
            conn.commit()
            if cursor.rowcount == 0:
                return False, "Không tìm thấy nhân viên hoặc không thể sửa admin."
            return True, "Cập nhật nhân viên thành công."
        except sqlite3.IntegrityError:
            return False, "Tên đăng nhập đã tồn tại."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def delete_staff(user_id):
        """Xóa nhân viên."""
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM users WHERE user_id = ? AND role = 'staff'", (user_id,))
            conn.commit()
            if cursor.rowcount == 0:
                return False, "Không tìm thấy nhân viên hoặc không thể xóa admin."
            return True, "Xóa nhân viên thành công."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def toggle_staff_status(user_id):
        """Kích hoạt/Vô hiệu hóa tài khoản nhân viên."""
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                UPDATE users SET status = CASE WHEN status = 1 THEN 0 ELSE 1 END
                WHERE user_id = ? AND role = 'staff'
            """, (user_id,))
            conn.commit()
            if cursor.rowcount == 0:
                return False, "Không tìm thấy nhân viên."
            # Lấy trạng thái mới
            cursor.execute("SELECT status FROM users WHERE user_id = ?", (user_id,))
            new_status = cursor.fetchone()[0]
            status_text = "Kích hoạt" if new_status == 1 else "Vô hiệu hóa"
            return True, f"Đã {status_text} tài khoản nhân viên."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()
