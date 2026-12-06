from datetime import date, datetime
from database.db_helper import get_connection
from services.settings_service import SettingsService


class ReportService:
    @staticmethod
    def get_dashboard_stats() -> dict:
        today = date.today().isoformat()
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*), COALESCE(SUM(total_quantity), 0), COALESCE(SUM(available_quantity), 0) FROM books")
            total_titles, total_copies, avail_copies = cursor.fetchone()

            cursor.execute("SELECT COALESCE(SUM(quantity), 0) FROM borrow_details WHERE return_status = 'borrowing'")
            borrowing_books = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM borrow_records WHERE status != 'returned'")
            active_borrows = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM borrow_records WHERE status != 'returned' AND due_date < ?", (today,))
            overdue_borrows = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM readers WHERE status = 1 AND expiry_date < ?", (today,))
            expired_readers = cursor.fetchone()[0]

            cursor.execute("SELECT COALESCE(SUM(total_amount), 0) FROM fines WHERE status = 'paid'")
            paid_fines = cursor.fetchone()[0]

            cursor.execute("SELECT COALESCE(SUM(total_amount), 0) FROM fines WHERE status = 'unpaid'")
            unpaid_fines = cursor.fetchone()[0]

            return {
                "total_titles": int(total_titles or 0),
                "total_copies": int(total_copies or 0),
                "available_copies": int(avail_copies or 0),
                "borrowing_books": int(borrowing_books or 0),
                "active_borrows": int(active_borrows or 0),
                "overdue_borrows": int(overdue_borrows or 0),
                "expired_readers": int(expired_readers or 0),
                "paid_fines": float(paid_fines or 0),
                "unpaid_fines": float(unpaid_fines or 0),
            }
        finally:
            conn.close()

    @staticmethod
    def get_borrowing_books_report():
        """Danh sách chi tiết sách đang cho mượn."""
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                SELECT br.borrow_id, r.card_code, r.full_name, b.isbn, b.title,
                       br.borrow_date, br.due_date
                FROM borrow_details bd
                JOIN borrow_records br ON br.borrow_id = bd.borrow_id
                JOIN readers r ON r.reader_id = br.reader_id
                JOIN books b ON b.isbn = bd.isbn
                WHERE bd.return_status = 'borrowing'
                ORDER BY br.due_date ASC
                """
            )
            today = date.today()
            results = []
            for row in cursor.fetchall():
                borrow_id, card, rname, isbn, title, bdate, ddate = row
                due_dt = datetime.strptime(ddate[:10], "%Y-%m-%d").date()
                overdue = max(0, (today - due_dt).days)
                status = f"Quá hạn {overdue} ngày" if overdue > 0 else "Đang mượn"
                results.append((borrow_id, card, rname, isbn, title, bdate, ddate, status))
            return results
        finally:
            conn.close()

    @staticmethod
    def get_overdue_books_report():
        """Danh sách sách đang quá hạn kèm tiền phạt dự kiến."""
        today = date.today()
        fine_per_day = SettingsService.get_all()["fine_per_day"]
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                SELECT br.borrow_id, r.card_code, r.full_name, r.phone,
                       b.isbn, b.title, br.borrow_date, br.due_date
                FROM borrow_details bd
                JOIN borrow_records br ON br.borrow_id = bd.borrow_id
                JOIN readers r ON r.reader_id = br.reader_id
                JOIN books b ON b.isbn = bd.isbn
                WHERE bd.return_status = 'borrowing' AND br.due_date < ?
                ORDER BY br.due_date ASC
                """,
                (today.isoformat(),),
            )
            results = []
            for row in cursor.fetchall():
                borrow_id, card, rname, phone, isbn, title, bdate, ddate = row
                due_dt = datetime.strptime(ddate[:10], "%Y-%m-%d").date()
                overdue = max(1, (today - due_dt).days)
                est_fine = overdue * fine_per_day
                results.append((borrow_id, card, rname, phone, isbn, title, ddate, overdue, est_fine))
            return results
        finally:
            conn.close()

    @staticmethod
    def get_monthly_stats(year: int = None):
        """Thống kê số lượt mượn & doanh thu tiền phạt theo 12 tháng."""
        if year is None:
            year = date.today().year
        conn = get_connection()
        cursor = conn.cursor()
        borrows_by_month = [0] * 12
        fines_by_month = [0.0] * 12
        try:
            cursor.execute(
                """
                SELECT CAST(strftime('%m', borrow_date) AS INTEGER), COUNT(*)
                FROM borrow_records
                WHERE strftime('%Y', borrow_date) = ?
                GROUP BY strftime('%m', borrow_date)
                """,
                (str(year),),
            )
            for m, cnt in cursor.fetchall():
                if m and 1 <= m <= 12:
                    borrows_by_month[m - 1] = int(cnt)

            cursor.execute(
                """
                SELECT CAST(strftime('%m', COALESCE(paid_date, created_date)) AS INTEGER), SUM(total_amount)
                FROM fines
                WHERE status = 'paid' AND strftime('%Y', COALESCE(paid_date, created_date)) = ?
                GROUP BY strftime('%m', COALESCE(paid_date, created_date))
                """,
                (str(year),),
            )
            for m, amt in cursor.fetchall():
                if m and 1 <= m <= 12:
                    fines_by_month[m - 1] = float(amt or 0)
            return borrows_by_month, fines_by_month
        finally:
            conn.close()

    @staticmethod
    def get_available_years():
        conn = get_connection()
        cursor = conn.cursor()
        years = {date.today().year}
        try:
            for table, col in [("borrow_records", "borrow_date"), ("fines", "created_date")]:
                cursor.execute(f"SELECT DISTINCT strftime('%Y', {col}) FROM {table}")
                for (y,) in cursor.fetchall():
                    if y and str(y).isdigit():
                        years.add(int(y))
        except Exception:
            pass
        finally:
            conn.close()
        return sorted(years, reverse=True)
