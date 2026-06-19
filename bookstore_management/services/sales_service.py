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

    @staticmethod
    def get_revenue_filter_options():
        """
        Lấy danh sách các nhân viên, ngày, tháng, năm có phát sinh doanh thu từ database.
        """
        conn = get_connection()
        cursor = conn.cursor()
        try:
            # Lấy danh sách nhân viên
            cursor.execute("""
                SELECT DISTINCT u.full_name 
                FROM invoices i
                JOIN users u ON i.user_id = u.user_id
                WHERE u.full_name IS NOT NULL
                ORDER BY u.full_name
            """)
            staffs = [row[0] for row in cursor.fetchall()]

            # Lấy danh sách ngày (DD/MM/YYYY)
            cursor.execute("""
                SELECT DISTINCT strftime('%d/%m/%Y', invoice_date)
                FROM invoices
                ORDER BY invoice_date DESC
            """)
            days = [row[0] for row in cursor.fetchall() if row[0]]

            # Lấy danh sách tháng (MM/YYYY)
            cursor.execute("""
                SELECT DISTINCT strftime('%m/%Y', invoice_date)
                FROM invoices
                ORDER BY invoice_date DESC
            """)
            months = [row[0] for row in cursor.fetchall() if row[0]]

            # Lấy danh sách năm (YYYY)
            cursor.execute("""
                SELECT DISTINCT strftime('%Y', invoice_date)
                FROM invoices
                ORDER BY invoice_date DESC
            """)
            years = [row[0] for row in cursor.fetchall() if row[0]]

            return {
                'staffs': staffs,
                'days': days,
                'months': months,
                'years': years
            }
        except Exception:
            return {'staffs': [], 'days': [], 'months': [], 'years': []}
        finally:
            conn.close()

    @staticmethod
    def get_detailed_revenue(staff_name="Tất cả", time_type="Tất cả", time_value=""):
        """
        Lấy chi tiết doanh thu dựa trên bộ lọc.
        Returns: list of tuples (Thời gian, Nhân viên, Số sách bán, Doanh thu)
        """
        conn = get_connection()
        cursor = conn.cursor()
        try:
            query = """
                SELECT 
                    i.invoice_date,
                    u.full_name,
                    SUM(d.quantity) AS books_sold,
                    SUM(d.quantity * d.price) AS revenue
                FROM invoices i
                JOIN invoice_details d ON i.invoice_id = d.invoice_id
                JOIN users u ON i.user_id = u.user_id
                WHERE 1=1
            """
            params = []

            if staff_name != "Tất cả":
                query += " AND u.full_name = ?"
                params.append(staff_name)

            if time_type == "Ngày" and time_value:
                query += " AND strftime('%d/%m/%Y', i.invoice_date) = ?"
                params.append(time_value)
            elif time_type == "Tháng" and time_value:
                query += " AND strftime('%m/%Y', i.invoice_date) = ?"
                params.append(time_value)
            elif time_type == "Năm" and time_value:
                query += " AND strftime('%Y', i.invoice_date) = ?"
                params.append(time_value)

            # Phân nhóm dựa trên loại thời gian
            if time_type == "Ngày":
                group_by = "strftime('%d/%m/%Y', i.invoice_date)"
            elif time_type == "Tháng":
                group_by = "strftime('%m/%Y', i.invoice_date)"
            elif time_type == "Năm":
                group_by = "strftime('%Y', i.invoice_date)"
            else:
                # Nếu "Tất cả", gom theo từng ngày
                group_by = "strftime('%d/%m/%Y', i.invoice_date)"

            query += f" GROUP BY {group_by}, u.full_name ORDER BY i.invoice_date DESC, u.full_name ASC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            results = []
            for row in rows:
                # row: (invoice_date, full_name, books_sold, revenue)
                raw_date = row[0]
                
                # Format lại ngày hiển thị dựa theo time_type
                if time_type == "Tháng":
                    # raw_date có dạng YYYY-MM-DD HH:MM:SS -> lấy MM/YYYY
                    display_time = f"{raw_date[5:7]}/{raw_date[0:4]}" if raw_date else ""
                elif time_type == "Năm":
                    display_time = f"{raw_date[0:4]}" if raw_date else ""
                else:
                    # Ngày hoặc Tất cả -> DD/MM/YYYY
                    display_time = f"{raw_date[8:10]}/{raw_date[5:7]}/{raw_date[0:4]}" if raw_date else ""
                
                results.append((display_time, row[1], row[2], row[3]))
            
            return results
        except Exception as e:
            print(f"Error get_detailed_revenue: {e}")
            return []
        finally:
            conn.close()
