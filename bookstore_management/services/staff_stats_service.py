"""
Service thống kê doanh số bán hàng của nhân viên theo tháng.
Dùng cho biểu đồ Dashboard.
"""
from database.db_helper import get_connection


class StaffStatsService:
    @staticmethod
    def get_staff_monthly_stats(year=None):
        """
        Trả về thống kê số sách bán + doanh thu của từng nhân viên theo từng tháng.
        Returns: list of dict {'staff_name', 'month', 'books_sold', 'revenue'}
        """
        conn = get_connection()
        cursor = conn.cursor()
        try:
            if year is None:
                # Lấy năm hiện tại
                import datetime
                year = datetime.datetime.now().year

            cursor.execute("""
                SELECT 
                    u.full_name AS staff_name,
                    CAST(strftime('%m', i.invoice_date) AS INTEGER) AS month,
                    SUM(d.quantity) AS books_sold,
                    SUM(d.quantity * d.price) AS revenue
                FROM invoices i
                JOIN invoice_details d ON i.invoice_id = d.invoice_id
                JOIN users u ON i.user_id = u.user_id
                WHERE strftime('%Y', i.invoice_date) = ?
                GROUP BY u.full_name, strftime('%m', i.invoice_date)
                ORDER BY month, u.full_name
            """, (str(year),))

            rows = cursor.fetchall()
            results = []
            for row in rows:
                results.append({
                    'staff_name': row[0],
                    'month': row[1],
                    'books_sold': row[2],
                    'revenue': row[3]
                })
            return results
        except Exception:
            return []
        finally:
            conn.close()

    @staticmethod
    def get_available_years():
        """
        Trả về danh sách các năm có dữ liệu bán hàng.
        """
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT DISTINCT strftime('%Y', invoice_date) AS year
                FROM invoices
                ORDER BY year DESC
            """)
            rows = cursor.fetchall()
            years = [int(row[0]) for row in rows if row[0]]
            if not years:
                import datetime
                years = [datetime.datetime.now().year]
            return years
        except Exception:
            import datetime
            return [datetime.datetime.now().year]
        finally:
            conn.close()
