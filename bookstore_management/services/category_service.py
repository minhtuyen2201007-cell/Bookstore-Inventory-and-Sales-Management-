import sqlite3
from database.db_helper import get_connection
from models.category import Category
from utils.validators import validate_non_empty


class CategoryService:
    @staticmethod
    def get_all():
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                SELECT c.category_id, c.name, c.description, COUNT(b.isbn) AS book_count
                FROM categories c
                LEFT JOIN books b ON b.category_id = c.category_id
                GROUP BY c.category_id
                ORDER BY c.name COLLATE NOCASE
                """
            )
            return [Category(*row) for row in cursor.fetchall()]
        except Exception:
            return []
        finally:
            conn.close()

    @staticmethod
    def add_category(name: str, description: str = ""):
        ok, err = validate_non_empty(name, "Tên thể loại")
        if not ok:
            return False, err

        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO categories (name, description) VALUES (?, ?)",
                (name.strip(), (description or "").strip()),
            )
            conn.commit()
            return True, "Thêm thể loại thành công."
        except sqlite3.IntegrityError:
            return False, "Tên thể loại đã tồn tại."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def update_category(category_id: int, name: str, description: str = ""):
        ok, err = validate_non_empty(name, "Tên thể loại")
        if not ok:
            return False, err

        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE categories SET name = ?, description = ? WHERE category_id = ?",
                (name.strip(), (description or "").strip(), category_id),
            )
            conn.commit()
            if cursor.rowcount == 0:
                return False, "Không tìm thấy thể loại cần cập nhật."
            return True, "Cập nhật thể loại thành công."
        except sqlite3.IntegrityError:
            return False, "Tên thể loại đã tồn tại."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def delete_category(category_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) FROM books WHERE category_id = ?", (category_id,))
            count = cursor.fetchone()[0]
            if count > 0:
                return False, f"Không thể xóa: đang có {count} đầu sách thuộc thể loại này."

            cursor.execute("DELETE FROM categories WHERE category_id = ?", (category_id,))
            conn.commit()
            if cursor.rowcount == 0:
                return False, "Không tìm thấy thể loại cần xóa."
            return True, "Xóa thể loại thành công."
        except sqlite3.IntegrityError:
            return False, "Không thể xóa thể loại đang được sử dụng."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()
