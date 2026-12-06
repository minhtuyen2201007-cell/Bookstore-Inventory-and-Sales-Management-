import sqlite3
from datetime import date
from database.db_helper import get_connection
from models.book import Book
from utils.validators import validate_non_empty, validate_int, validate_float


class BookService:
    BASE_SELECT = """
        SELECT b.isbn, b.title, b.author, b.publisher, b.publish_year,
               b.category_id, COALESCE(c.name, ''), b.price,
               b.total_quantity, b.available_quantity, b.shelf_location
        FROM books b
        LEFT JOIN categories c ON b.category_id = c.category_id
    """

    @staticmethod
    def _validate_book_fields(isbn, title, author, publisher, publish_year, category_id, price, total_quantity):
        for val, label in [(isbn, "Mã sách / ISBN"), (title, "Tên sách"), (author, "Tác giả")]:
            ok, err = validate_non_empty(val, label)
            if not ok:
                return None, err

        if not category_id:
            return None, "Vui lòng chọn thể loại sách."

        year_val = None
        if publish_year is not None and str(publish_year).strip() != "":
            year_val, err = validate_int(publish_year, "Năm xuất bản", min_val=1500, max_val=date.today().year + 1)
            if err:
                return None, err

        price_val, err = validate_float(price, "Giá bìa", min_val=0.0)
        if err:
            return None, err

        qty_val, err = validate_int(total_quantity, "Tổng số lượng", min_val=0)
        if err:
            return None, err

        return {
            "isbn": isbn.strip(),
            "title": title.strip(),
            "author": author.strip(),
            "publisher": (publisher or "").strip(),
            "publish_year": year_val,
            "category_id": int(category_id),
            "price": price_val,
            "total_quantity": qty_val,
        }, None

    @staticmethod
    def get_all_books(category_id=None):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            if category_id:
                cursor.execute(BookService.BASE_SELECT + " WHERE b.category_id = ? ORDER BY b.title COLLATE NOCASE", (category_id,))
            else:
                cursor.execute(BookService.BASE_SELECT + " ORDER BY b.title COLLATE NOCASE")
            return [Book(*row) for row in cursor.fetchall()]
        except Exception:
            return []
        finally:
            conn.close()

    @staticmethod
    def get_by_isbn(isbn: str):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(BookService.BASE_SELECT + " WHERE b.isbn = ?", (isbn.strip(),))
            row = cursor.fetchone()
            return Book(*row) if row else None
        except Exception:
            return None
        finally:
            conn.close()

    @staticmethod
    def search_books(query: str = "", category_id=None, only_available: bool = False):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            sql = BookService.BASE_SELECT + " WHERE 1=1"
            params = []
            if query and query.strip():
                q = f"%{query.strip()}%"
                sql += " AND (b.isbn LIKE ? OR b.title LIKE ? OR b.author LIKE ? OR b.publisher LIKE ? OR c.name LIKE ? OR b.shelf_location LIKE ?)"
                params.extend([q, q, q, q, q, q])
            if category_id:
                sql += " AND b.category_id = ?"
                params.append(int(category_id))
            if only_available:
                sql += " AND b.available_quantity > 0"
            sql += " ORDER BY b.title COLLATE NOCASE"
            cursor.execute(sql, params)
            return [Book(*row) for row in cursor.fetchall()]
        except Exception:
            return []
        finally:
            conn.close()

    @staticmethod
    def add_book(isbn, title, author, publisher, publish_year, category_id, price, total_quantity, shelf_location=""):
        data, err = BookService._validate_book_fields(
            isbn, title, author, publisher, publish_year, category_id, price, total_quantity
        )
        if err:
            return False, err

        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO books (isbn, title, author, publisher, publish_year, category_id, price, total_quantity, available_quantity, shelf_location)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["isbn"],
                    data["title"],
                    data["author"],
                    data["publisher"],
                    data["publish_year"],
                    data["category_id"],
                    data["price"],
                    data["total_quantity"],
                    data["total_quantity"],
                    (shelf_location or "").strip(),
                ),
            )
            conn.commit()
            return True, "Thêm sách thành công."
        except sqlite3.IntegrityError:
            return False, f"Mã sách / ISBN '{data['isbn']}' đã tồn tại."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def update_book(isbn, title, author, publisher, publish_year, category_id, price, total_quantity, shelf_location=""):
        data, err = BookService._validate_book_fields(
            isbn, title, author, publisher, publish_year, category_id, price, total_quantity
        )
        if err:
            return False, err

        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT total_quantity, available_quantity FROM books WHERE isbn = ?", (data["isbn"],))
            row = cursor.fetchone()
            if not row:
                return False, f"Không tìm thấy sách với mã '{data['isbn']}'."

            old_total, old_avail = row
            currently_borrowed = max(0, old_total - old_avail)
            if data["total_quantity"] < currently_borrowed:
                return False, f"Tổng số lượng không thể nhỏ hơn số sách đang được mượn ({currently_borrowed} cuốn)."

            new_avail = data["total_quantity"] - currently_borrowed

            cursor.execute(
                """
                UPDATE books
                SET title = ?, author = ?, publisher = ?, publish_year = ?,
                    category_id = ?, price = ?, total_quantity = ?,
                    available_quantity = ?, shelf_location = ?
                WHERE isbn = ?
                """,
                (
                    data["title"],
                    data["author"],
                    data["publisher"],
                    data["publish_year"],
                    data["category_id"],
                    data["price"],
                    data["total_quantity"],
                    new_avail,
                    (shelf_location or "").strip(),
                    data["isbn"],
                ),
            )
            conn.commit()
            if cursor.rowcount == 0:
                return False, "Không có bản ghi nào được cập nhật."
            return True, "Cập nhật thông tin sách thành công."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def delete_book(isbn: str):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            # Kiểm tra sách đang được mượn
            cursor.execute(
                "SELECT COUNT(*) FROM borrow_details WHERE isbn = ? AND return_status = 'borrowing'",
                (isbn,),
            )
            if cursor.fetchone()[0] > 0:
                return False, "Không thể xóa sách đang có độc giả mượn chưa trả."

            # Kiểm tra lịch sử phiếu mượn
            cursor.execute("SELECT COUNT(*) FROM borrow_details WHERE isbn = ?", (isbn,))
            if cursor.fetchone()[0] > 0:
                return False, "Không thể xóa sách đã có trong lịch sử phiếu mượn (để bảo toàn dữ liệu báo cáo)."

            cursor.execute("DELETE FROM books WHERE isbn = ?", (isbn,))
            conn.commit()
            if cursor.rowcount == 0:
                return False, "Không tìm thấy sách cần xóa."
            return True, "Xóa sách thành công."
        except sqlite3.IntegrityError:
            return False, "Không thể xóa sách vì đang liên kết với phiếu mượn."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()
