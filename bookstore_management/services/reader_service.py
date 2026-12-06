import sqlite3
from datetime import date, datetime, timedelta
from database.db_helper import get_connection
from models.reader import Reader
from utils.validators import (
    validate_non_empty,
    validate_phone,
    validate_email,
    to_db_date,
)


class ReaderService:
    BASE_SELECT = """
        SELECT r.reader_id, r.card_code, r.full_name, r.phone, r.email, r.address,
               r.issue_date, r.expiry_date, r.status,
               COALESCE((
                   SELECT SUM(bd.quantity)
                   FROM borrow_records br
                   JOIN borrow_details bd ON bd.borrow_id = br.borrow_id
                   WHERE br.reader_id = r.reader_id AND bd.return_status = 'borrowing'
               ), 0) AS borrowing_count,
               COALESCE((
                   SELECT SUM(f.total_amount)
                   FROM fines f
                   WHERE f.reader_id = r.reader_id AND f.status = 'unpaid'
               ), 0) AS unpaid_fine
        FROM readers r
    """

    @staticmethod
    def generate_next_card_code() -> str:
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT card_code FROM readers WHERE card_code LIKE 'DG%'")
            max_num = 0
            for (code,) in cursor.fetchall():
                suffix = code[2:]
                if suffix.isdigit():
                    max_num = max(max_num, int(suffix))
            return f"DG{max_num + 1:03d}"
        except Exception:
            return "DG001"
        finally:
            conn.close()

    @staticmethod
    def get_all_readers(query: str = "", state_filter: str = "all"):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            sql = ReaderService.BASE_SELECT
            params = []
            if query and query.strip():
                q = f"%{query.strip()}%"
                sql += " WHERE (r.card_code LIKE ? OR r.full_name LIKE ? OR r.phone LIKE ? OR r.email LIKE ?)"
                params.extend([q, q, q, q])
            sql += " ORDER BY r.reader_id DESC"
            cursor.execute(sql, params)
            readers = [Reader(*row) for row in cursor.fetchall()]
            if state_filter and state_filter != "all":
                readers = [r for r in readers if r.card_state == state_filter]
            return readers
        except Exception:
            return []
        finally:
            conn.close()

    @staticmethod
    def get_by_id(reader_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(ReaderService.BASE_SELECT + " WHERE r.reader_id = ?", (reader_id,))
            row = cursor.fetchone()
            return Reader(*row) if row else None
        except Exception:
            return None
        finally:
            conn.close()

    @staticmethod
    def _validate_reader(card_code, full_name, phone, email, issue_date_str, expiry_date_str):
        for val, label in [(card_code, "Mã thẻ độc giả"), (full_name, "Họ tên độc giả")]:
            ok, err = validate_non_empty(val, label)
            if not ok:
                return None, err

        ok, err = validate_phone(phone)
        if not ok:
            return None, err

        ok, err = validate_email(email)
        if not ok:
            return None, err

        issue_db, err = to_db_date(issue_date_str)
        if err:
            return None, f"Ngày cấp thẻ: {err}"

        expiry_db, err = to_db_date(expiry_date_str)
        if err:
            return None, f"Ngày hết hạn: {err}"

        if expiry_db <= issue_db:
            return None, "Ngày hết hạn thẻ phải sau ngày cấp thẻ."

        return {
            "card_code": card_code.strip().upper(),
            "full_name": full_name.strip(),
            "phone": (phone or "").strip(),
            "email": (email or "").strip(),
            "issue_date": issue_db,
            "expiry_date": expiry_db,
        }, None

    @staticmethod
    def add_reader(card_code, full_name, phone, email, address, issue_date_str, expiry_date_str):
        data, err = ReaderService._validate_reader(
            card_code, full_name, phone, email, issue_date_str, expiry_date_str
        )
        if err:
            return False, err

        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO readers (card_code, full_name, phone, email, address, issue_date, expiry_date, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    data["card_code"],
                    data["full_name"],
                    data["phone"],
                    data["email"],
                    (address or "").strip(),
                    data["issue_date"],
                    data["expiry_date"],
                ),
            )
            conn.commit()
            return True, "Thêm độc giả thành công."
        except sqlite3.IntegrityError:
            return False, f"Mã thẻ '{data['card_code']}' đã tồn tại."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def update_reader(reader_id, card_code, full_name, phone, email, address, issue_date_str, expiry_date_str):
        data, err = ReaderService._validate_reader(
            card_code, full_name, phone, email, issue_date_str, expiry_date_str
        )
        if err:
            return False, err

        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                UPDATE readers
                SET card_code = ?, full_name = ?, phone = ?, email = ?,
                    address = ?, issue_date = ?, expiry_date = ?
                WHERE reader_id = ?
                """,
                (
                    data["card_code"],
                    data["full_name"],
                    data["phone"],
                    data["email"],
                    (address or "").strip(),
                    data["issue_date"],
                    data["expiry_date"],
                    reader_id,
                ),
            )
            conn.commit()
            if cursor.rowcount == 0:
                return False, "Không tìm thấy độc giả cần cập nhật."
            return True, "Cập nhật thông tin độc giả thành công."
        except sqlite3.IntegrityError:
            return False, f"Mã thẻ '{data['card_code']}' đã tồn tại."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def renew_card(reader_id: int, months: int = 6):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT expiry_date FROM readers WHERE reader_id = ?", (reader_id,))
            row = cursor.fetchone()
            if not row:
                return False, "Không tìm thấy độc giả."
            try:
                current_exp = datetime.strptime(row[0][:10], "%Y-%m-%d").date()
            except Exception:
                current_exp = date.today()
            base_date = max(current_exp, date.today())
            new_exp = base_date + timedelta(days=months * 30)
            cursor.execute(
                "UPDATE readers SET expiry_date = ?, status = 1 WHERE reader_id = ?",
                (new_exp.isoformat(), reader_id),
            )
            conn.commit()
            return True, f"Đã gia hạn thẻ đến ngày {new_exp.strftime('%d/%m/%Y')}."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def toggle_status(reader_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE readers SET status = CASE WHEN status = 1 THEN 0 ELSE 1 END WHERE reader_id = ?",
                (reader_id,),
            )
            conn.commit()
            if cursor.rowcount == 0:
                return False, "Không tìm thấy độc giả."
            cursor.execute("SELECT status FROM readers WHERE reader_id = ?", (reader_id,))
            st = cursor.fetchone()[0]
            return True, "Đã mở khóa thẻ độc giả." if st == 1 else "Đã khóa thẻ độc giả."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def delete_reader(reader_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                SELECT COUNT(*) FROM borrow_records
                WHERE reader_id = ? AND status != 'returned'
                """,
                (reader_id,),
            )
            if cursor.fetchone()[0] > 0:
                return False, "Không thể xóa độc giả đang có sách mượn chưa trả."

            cursor.execute(
                "SELECT COUNT(*) FROM fines WHERE reader_id = ? AND status = 'unpaid'",
                (reader_id,),
            )
            if cursor.fetchone()[0] > 0:
                return False, "Không thể xóa độc giả còn nợ tiền phạt chưa thanh toán."

            cursor.execute("SELECT COUNT(*) FROM borrow_records WHERE reader_id = ?", (reader_id,))
            if cursor.fetchone()[0] > 0:
                return False, "Không thể xóa độc giả đã có lịch sử mượn sách. Hãy dùng chức năng Khóa thẻ thay thế."

            cursor.execute("DELETE FROM readers WHERE reader_id = ?", (reader_id,))
            conn.commit()
            if cursor.rowcount == 0:
                return False, "Không tìm thấy độc giả cần xóa."
            return True, "Xóa độc giả thành công."
        except sqlite3.IntegrityError:
            return False, "Không thể xóa độc giả vì đang liên kết với dữ liệu mượn/phạt."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()
