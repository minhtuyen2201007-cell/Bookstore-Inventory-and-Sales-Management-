from database.db_helper import get_connection
from models.fine import Fine
from utils.validators import today_str


class FineService:
    @staticmethod
    def get_fines(status_filter: str = "all", query: str = ""):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            sql = """
                SELECT f.fine_id, f.borrow_id, f.reader_id, r.card_code, r.full_name,
                       COALESCE(f.isbn, ''), COALESCE(b.title, ''),
                       f.overdue_days, f.overdue_amount, f.damage_amount, f.total_amount,
                       f.reason, f.created_date, f.status, f.paid_date
                FROM fines f
                JOIN readers r ON r.reader_id = f.reader_id
                LEFT JOIN books b ON b.isbn = f.isbn
                WHERE 1=1
            """
            params = []
            if status_filter in ("unpaid", "paid"):
                sql += " AND f.status = ?"
                params.append(status_filter)
            if query and query.strip():
                q = f"%{query.strip()}%"
                sql += " AND (r.card_code LIKE ? OR r.full_name LIKE ? OR b.title LIKE ? OR f.reason LIKE ?)"
                params.extend([q, q, q, q])
            sql += " ORDER BY CASE WHEN f.status = 'unpaid' THEN 0 ELSE 1 END, f.fine_id DESC"
            cursor.execute(sql, params)
            return [Fine(*row) for row in cursor.fetchall()]
        except Exception:
            return []
        finally:
            conn.close()

    @staticmethod
    def mark_paid(fine_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT status FROM fines WHERE fine_id = ?", (fine_id,))
            row = cursor.fetchone()
            if not row:
                return False, "Không tìm thấy khoản phạt."
            if row[0] == "paid":
                return False, "Khoản phạt này đã được thanh toán trước đó."
            cursor.execute(
                "UPDATE fines SET status = 'paid', paid_date = ? WHERE fine_id = ?",
                (today_str(), fine_id),
            )
            conn.commit()
            return True, "Đã xác nhận thu tiền phạt thành công."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def get_summary() -> dict:
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                SELECT
                    COALESCE(SUM(CASE WHEN status = 'paid' THEN total_amount ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN status = 'unpaid' THEN total_amount ELSE 0 END), 0),
                    COALESCE(SUM(total_amount), 0),
                    COALESCE(SUM(CASE WHEN status = 'paid' THEN 1 ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN status = 'unpaid' THEN 1 ELSE 0 END), 0)
                FROM fines
                """
            )
            row = cursor.fetchone()
            return {
                "total_paid": float(row[0] or 0),
                "total_unpaid": float(row[1] or 0),
                "total_all": float(row[2] or 0),
                "paid_count": int(row[3] or 0),
                "unpaid_count": int(row[4] or 0),
            }
        except Exception:
            return {
                "total_paid": 0.0,
                "total_unpaid": 0.0,
                "total_all": 0.0,
                "paid_count": 0,
                "unpaid_count": 0,
            }
        finally:
            conn.close()
