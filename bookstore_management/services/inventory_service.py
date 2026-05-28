import sqlite3
from database.db_helper import get_connection
from models.book import Book

class InventoryService:
    @staticmethod
    def add_book(book):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO books (isbn, title, author, category, import_price, selling_price, stock)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (book.isbn, book.title, book.author, book.category, book.import_price, book.selling_price, book.stock))
            conn.commit()
            return True, "Thêm sách thành công."
        except sqlite3.IntegrityError:
            return False, "Mã ISBN đã tồn tại."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def update_book(book):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                UPDATE books
                SET title = ?, author = ?, category = ?, import_price = ?, selling_price = ?, stock = ?
                WHERE isbn = ?
            """, (book.title, book.author, book.category, book.import_price, book.selling_price, book.stock, book.isbn))
            conn.commit()
            return True, "Cập nhật thành công."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def delete_book(isbn):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM books WHERE isbn = ?", (isbn,))
            conn.commit()
            return True, "Xóa sách thành công."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def get_all_books():
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT isbn, title, author, category, import_price, selling_price, stock FROM books")
            rows = cursor.fetchall()
            return [Book(*row) for row in rows]
        except Exception:
            return []
        finally:
            conn.close()

    @staticmethod
    def search_books(query):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            search_query = f"%{query}%"
            cursor.execute("""
                SELECT isbn, title, author, category, import_price, selling_price, stock FROM books
                WHERE isbn LIKE ? OR title LIKE ? OR author LIKE ? OR category LIKE ?
            """, (search_query, search_query, search_query, search_query))
            rows = cursor.fetchall()
            return [Book(*row) for row in rows]
        except Exception:
            return []
        finally:
            conn.close()

    @staticmethod
    def get_low_stock_alerts(threshold=10):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT isbn, title, author, category, import_price, selling_price, stock FROM books WHERE stock < ?", (threshold,))
            rows = cursor.fetchall()
            return [Book(*row) for row in rows]
        except Exception:
            return []
        finally:
            conn.close()
