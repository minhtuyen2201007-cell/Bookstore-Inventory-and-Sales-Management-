from database.db_helper import get_connection
import sqlite3

class SalesService:
    @staticmethod
    def create_invoice(user_id, cart_items):
        """
        cart_items is a list of dicts: [{'isbn': '...', 'quantity': x, 'price': y}, ...]
        Thực hiện Database Transaction để đảm bảo tính toàn vẹn dữ liệu.
        """
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            # Bắt đầu transaction
            conn.execute("BEGIN TRANSACTION")
            
            total_amount = sum(item['quantity'] * item['price'] for item in cart_items)
            
            # 1. Lưu Hóa đơn
            cursor.execute("INSERT INTO invoices (total_amount, user_id) VALUES (?, ?)", (total_amount, user_id))
            invoice_id = cursor.lastrowid
            
            # 2. Lưu Chi tiết hóa đơn & Cập nhật trừ số lượng tồn kho
            for item in cart_items:
                # Kiểm tra số lượng tồn kho hiện tại để chống lỗi bán quá số lượng
                cursor.execute("SELECT stock FROM books WHERE isbn = ?", (item['isbn'],))
                stock_row = cursor.fetchone()
                if not stock_row or stock_row[0] < item['quantity']:
                    raise ValueError(f"Sách {item['isbn']} không đủ số lượng tồn kho!")
                
                cursor.execute("""
                    INSERT INTO invoice_details (invoice_id, isbn, quantity, price)
                    VALUES (?, ?, ?, ?)
                """, (invoice_id, item['isbn'], item['quantity'], item['price']))
                
                cursor.execute("""
                    UPDATE books SET stock = stock - ? WHERE isbn = ?
                """, (item['quantity'], item['isbn']))
                
            # Commit transaction nếu mọi thứ ổn định
            conn.commit()
            return True, "Thanh toán thành công!"
        except ValueError as ve:
            conn.rollback() # Rollback nếu vi phạm logic nghiệp vụ
            return False, str(ve)
        except Exception as e:
            conn.rollback() # Rollback nếu có lỗi hệ thống (Cơ sở dữ liệu)
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def get_revenue_report():
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT SUM(total_amount) FROM invoices")
            total_revenue = cursor.fetchone()[0] or 0
            return total_revenue
        except Exception:
            return 0
        finally:
            conn.close()

    @staticmethod
    def get_top_selling_books(limit=5):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT b.title, SUM(d.quantity) as total_sold
                FROM invoice_details d
                JOIN books b ON d.isbn = b.isbn
                GROUP BY d.isbn
                ORDER BY total_sold DESC
                LIMIT ?
            """, (limit,))
            return cursor.fetchall()
        except Exception:
            return []
        finally:
            conn.close()
