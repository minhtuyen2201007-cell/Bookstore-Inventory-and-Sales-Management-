from datetime import date, datetime, timedelta
from database.db_helper import get_connection
from models.borrow import BorrowRecord, BorrowDetail
from services.settings_service import SettingsService
from utils.validators import to_db_date, today_str, format_currency


class BorrowService:
    @staticmethod
    def get_borrows(filter_status: str = "all", query: str = ""):
        """
        filter_status: 'all', 'borrowing', 'overdue', 'returned'
        """
        conn = get_connection()
        cursor = conn.cursor()
        try:
            sql = """
                SELECT br.borrow_id, br.reader_id, r.card_code, r.full_name,
                       br.user_id, COALESCE(u.full_name, 'Hệ thống'),
                       br.borrow_date, br.due_date, br.return_date, br.status, br.note,
                       COALESCE(SUM(bd.quantity), 0) AS book_count,
                       GROUP_CONCAT(b.title, ', ') AS book_titles
                FROM borrow_records br
                JOIN readers r ON r.reader_id = br.reader_id
                LEFT JOIN users u ON u.user_id = br.user_id
                LEFT JOIN borrow_details bd ON bd.borrow_id = br.borrow_id
                LEFT JOIN books b ON b.isbn = bd.isbn
                WHERE 1=1
            """
            params = []
            if query and query.strip():
                q = f"%{query.strip()}%"
                sql += " AND (CAST(br.borrow_id AS TEXT) LIKE ? OR r.card_code LIKE ? OR r.full_name LIKE ? OR b.title LIKE ? OR b.isbn LIKE ?)"
                params.extend([q, q, q, q, q])
            sql += " GROUP BY br.borrow_id ORDER BY br.borrow_id DESC"
            cursor.execute(sql, params)
            records = [BorrowRecord(*row) for row in cursor.fetchall()]

            if filter_status == "borrowing":
                records = [r for r in records if r.effective_status == "borrowing"]
            elif filter_status == "overdue":
                records = [r for r in records if r.effective_status == "overdue"]
            elif filter_status == "returned":
                records = [r for r in records if r.effective_status == "returned"]
            return records
        except Exception:
            return []
        finally:
            conn.close()

    @staticmethod
    def get_borrow_details(borrow_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                SELECT bd.detail_id, bd.borrow_id, bd.isbn, b.title, b.author, b.price,
                       bd.quantity, bd.return_status, bd.return_date
                FROM borrow_details bd
                JOIN books b ON b.isbn = bd.isbn
                WHERE bd.borrow_id = ?
                ORDER BY bd.detail_id
                """,
                (borrow_id,),
            )
            return [BorrowDetail(*row) for row in cursor.fetchall()]
        except Exception:
            return []
        finally:
            conn.close()

    @staticmethod
    def create_borrow(reader_id: int, user_id: int, isbn_list: list, due_date_str: str = None, note: str = ""):
        if not reader_id:
            return False, "Vui lòng chọn độc giả."
        if not isbn_list:
            return False, "Vui lòng chọn ít nhất một cuốn sách để mượn."

        # Chống trùng ISBN trong cùng phiếu
        unique_isbns = list(dict.fromkeys(isbn_list))
        if len(unique_isbns) != len(isbn_list):
            return False, "Không thể mượn trùng cùng một đầu sách trong một phiếu."

        settings = SettingsService.get_all()
        max_books = settings["max_books_per_reader"]
        default_days = settings["max_borrow_days"]

        borrow_date = date.today()
        if due_date_str and due_date_str.strip():
            due_db, err = to_db_date(due_date_str)
            if err:
                return False, f"Ngày hẹn trả: {err}"
            due_dt = datetime.strptime(due_db, "%Y-%m-%d").date()
            if due_dt <= borrow_date:
                return False, "Ngày hẹn trả phải lớn hơn ngày mượn hôm nay."
        else:
            due_dt = borrow_date + timedelta(days=default_days)
            due_db = due_dt.isoformat()

        conn = get_connection()
        cursor = conn.cursor()
        try:
            conn.execute("BEGIN TRANSACTION")

            # 1. Kiểm tra độc giả & thời hạn thẻ
            cursor.execute(
                "SELECT full_name, expiry_date, status FROM readers WHERE reader_id = ?",
                (reader_id,),
            )
            reader_row = cursor.fetchone()
            if not reader_row:
                raise ValueError("Không tìm thấy độc giả.")
            r_name, r_expiry, r_status = reader_row
            if r_status != 1:
                raise ValueError(f"Thẻ độc giả '{r_name}' đang bị khóa, không thể mượn sách.")
            if r_expiry[:10] < borrow_date.isoformat():
                raise ValueError(f"Thẻ độc giả '{r_name}' đã hết hạn ({r_expiry[:10]}). Vui lòng gia hạn thẻ trước khi mượn.")

            # 2. Kiểm tra độc giả có phiếu quá hạn chưa trả không
            cursor.execute(
                """
                SELECT COUNT(*) FROM borrow_records
                WHERE reader_id = ? AND status != 'returned' AND due_date < ?
                """,
                (reader_id, borrow_date.isoformat()),
            )
            if cursor.fetchone()[0] > 0:
                raise ValueError(f"Độc giả '{r_name}' đang có sách quá hạn chưa trả. Vui lòng hoàn trả trước khi mượn mới.")

            # 3. Kiểm tra giới hạn số sách đang mượn
            cursor.execute(
                """
                SELECT COALESCE(SUM(bd.quantity), 0)
                FROM borrow_records br
                JOIN borrow_details bd ON bd.borrow_id = br.borrow_id
                WHERE br.reader_id = ? AND bd.return_status = 'borrowing'
                """,
                (reader_id,),
            )
            current_borrowed = cursor.fetchone()[0]
            if current_borrowed + len(unique_isbns) > max_books:
                raise ValueError(
                    f"Vượt quá giới hạn mượn ({max_books} cuốn). Độc giả đang mượn {current_borrowed} cuốn."
                )

            # 4. Kiểm tra từng sách: có đang mượn cuốn đó chưa & còn số lượng trong kho không
            for isbn in unique_isbns:
                cursor.execute(
                    """
                    SELECT COUNT(*) FROM borrow_records br
                    JOIN borrow_details bd ON bd.borrow_id = br.borrow_id
                    WHERE br.reader_id = ? AND bd.isbn = ? AND bd.return_status = 'borrowing'
                    """,
                    (reader_id, isbn),
                )
                if cursor.fetchone()[0] > 0:
                    raise ValueError(f"Độc giả đang mượn sách mã {isbn} chưa trả.")

                cursor.execute("SELECT title, available_quantity FROM books WHERE isbn = ?", (isbn,))
                book_row = cursor.fetchone()
                if not book_row:
                    raise ValueError(f"Không tìm thấy sách mã {isbn}.")
                if book_row[1] <= 0:
                    raise ValueError(f"Sách '{book_row[0]}' hiện đã hết bản sao trong kho.")

            # 5. Tạo phiếu mượn
            cursor.execute(
                """
                INSERT INTO borrow_records (reader_id, user_id, borrow_date, due_date, status, note)
                VALUES (?, ?, ?, ?, 'borrowing', ?)
                """,
                (reader_id, user_id, borrow_date.isoformat(), due_db, (note or "").strip()),
            )
            borrow_id = cursor.lastrowid

            # 6. Lưu chi tiết & tự động trừ số lượng sách còn lại trong kho
            for isbn in unique_isbns:
                cursor.execute(
                    """
                    INSERT INTO borrow_details (borrow_id, isbn, quantity, return_status)
                    VALUES (?, ?, 1, 'borrowing')
                    """,
                    (borrow_id, isbn),
                )
                cursor.execute(
                    "UPDATE books SET available_quantity = available_quantity - 1 WHERE isbn = ?",
                    (isbn,),
                )

            conn.commit()
            return True, f"Lập phiếu mượn #{borrow_id} thành công ({len(unique_isbns)} cuốn)."
        except ValueError as ve:
            conn.rollback()
            return False, str(ve)
        except Exception as e:
            conn.rollback()
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def preview_return_fines(borrow_id: int, item_conditions: dict, return_date_str: str = None):
        """
        Tính trước chi tiết tiền phạt cho giao diện lập phiếu trả.
        item_conditions: {detail_id: 'normal' | 'damaged' | 'lost'}
        """
        settings = SettingsService.get_all()
        fine_per_day = settings["fine_per_day"]
        damage_rate = settings["damage_fine_rate"]
        lost_rate = settings["lost_fine_rate"]

        if return_date_str:
            ret_db, err = to_db_date(return_date_str)
            if err:
                ret_dt = date.today()
            else:
                ret_dt = datetime.strptime(ret_db, "%Y-%m-%d").date()
        else:
            ret_dt = date.today()

        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT due_date FROM borrow_records WHERE borrow_id = ?", (borrow_id,))
            row = cursor.fetchone()
            if not row:
                return {"overdue_days": 0, "items": [], "total_fine": 0.0}

            due_dt = datetime.strptime(row[0][:10], "%Y-%m-%d").date()
            overdue_days = max(0, (ret_dt - due_dt).days)

            details = BorrowService.get_borrow_details(borrow_id)
            items = []
            total_fine = 0.0

            for d in details:
                cond = item_conditions.get(d.detail_id, "normal")
                overdue_amt = overdue_days * fine_per_day * d.quantity
                damage_amt = 0.0
                reasons = []
                if overdue_days > 0:
                    reasons.append(f"Trễ hạn {overdue_days} ngày")
                if cond == "damaged":
                    damage_amt = round(d.price * damage_rate * d.quantity)
                    reasons.append(f"Hư hỏng sách ({int(damage_rate * 100)}% giá bìa)")
                elif cond == "lost":
                    damage_amt = round(d.price * lost_rate * d.quantity)
                    reasons.append(f"Mất sách ({int(lost_rate * 100)}% giá bìa)")

                line_total = overdue_amt + damage_amt
                total_fine += line_total
                items.append({
                    "detail_id": d.detail_id,
                    "isbn": d.isbn,
                    "title": d.title,
                    "condition": cond,
                    "overdue_days": overdue_days,
                    "overdue_amount": overdue_amt,
                    "damage_amount": damage_amt,
                    "total_amount": line_total,
                    "reason": "; ".join(reasons),
                })

            return {
                "overdue_days": overdue_days,
                "items": items,
                "total_fine": total_fine,
            }
        finally:
            conn.close()

    @staticmethod
    def process_return(borrow_id: int, item_conditions: dict, return_date_str: str = None, note: str = ""):
        """
        Xử lý trả sách trong transaction:
        - Cập nhật trạng thái chi tiết & phiếu mượn
        - Tự động cộng lại số lượng sách trong kho (trừ trường hợp mất sách -> giảm tổng số lượng)
        - Tự động ghi nhận tiền phạt vào bảng fines nếu có trễ hạn hoặc hỏng/mất
        """
        if return_date_str and return_date_str.strip():
            ret_db, err = to_db_date(return_date_str)
            if err:
                return False, f"Ngày trả: {err}"
        else:
            ret_db = today_str()

        preview = BorrowService.preview_return_fines(borrow_id, item_conditions, ret_db)

        conn = get_connection()
        cursor = conn.cursor()
        try:
            conn.execute("BEGIN TRANSACTION")

            cursor.execute("SELECT reader_id, status FROM borrow_records WHERE borrow_id = ?", (borrow_id,))
            rec = cursor.fetchone()
            if not rec:
                raise ValueError("Không tìm thấy phiếu mượn.")
            reader_id, status = rec
            if status == "returned":
                raise ValueError("Phiếu mượn này đã được trả trước đó.")

            for item in preview["items"]:
                cond = item["condition"]
                detail_id = item["detail_id"]
                isbn = item["isbn"]

                cursor.execute(
                    "UPDATE borrow_details SET return_status = ?, return_date = ? WHERE detail_id = ?",
                    (cond, ret_db, detail_id),
                )

                # Cập nhật tồn kho theo tình trạng sách trả
                if cond in ("normal", "damaged"):
                    cursor.execute(
                        "UPDATE books SET available_quantity = MIN(total_quantity, available_quantity + 1) WHERE isbn = ?",
                        (isbn,),
                    )
                elif cond == "lost":
                    cursor.execute(
                        "UPDATE books SET total_quantity = MAX(0, total_quantity - 1) WHERE isbn = ?",
                        (isbn,),
                    )

                # Tự động tạo bản ghi tiền phạt nếu phát sinh
                if item["total_amount"] > 0:
                    cursor.execute(
                        """
                        INSERT INTO fines (
                            borrow_id, reader_id, isbn, overdue_days,
                            overdue_amount, damage_amount, total_amount,
                            reason, created_date, status
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'unpaid')
                        """,
                        (
                            borrow_id,
                            reader_id,
                            isbn,
                            item["overdue_days"],
                            item["overdue_amount"],
                            item["damage_amount"],
                            item["total_amount"],
                            item["reason"],
                            ret_db,
                        ),
                    )

            cursor.execute(
                """
                UPDATE borrow_records
                SET status = 'returned', return_date = ?,
                    note = CASE WHEN ? != '' THEN ? ELSE note END
                WHERE borrow_id = ?
                """,
                (ret_db, (note or "").strip(), (note or "").strip(), borrow_id),
            )

            conn.commit()
            if preview["total_fine"] > 0:
                return True, f"Trả sách thành công! Phát sinh tiền phạt: {format_currency(preview['total_fine'])}."
            return True, "Trả sách thành công! Không phát sinh tiền phạt."
        except ValueError as ve:
            conn.rollback()
            return False, str(ve)
        except Exception as e:
            conn.rollback()
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def extend_borrow(borrow_id: int, extra_days: int = 7):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT due_date, status FROM borrow_records WHERE borrow_id = ?", (borrow_id,))
            row = cursor.fetchone()
            if not row:
                return False, "Không tìm thấy phiếu mượn."
            due_str, status = row
            if status == "returned":
                return False, "Phiếu đã trả, không thể gia hạn."
            due_dt = datetime.strptime(due_str[:10], "%Y-%m-%d").date()
            if due_dt < date.today():
                return False, "Phiếu đã quá hạn, không thể gia hạn. Vui lòng lập phiếu trả."
            new_due = due_dt + timedelta(days=extra_days)
            cursor.execute(
                "UPDATE borrow_records SET due_date = ? WHERE borrow_id = ?",
                (new_due.isoformat(), borrow_id),
            )
            conn.commit()
            return True, f"Đã gia hạn phiếu #{borrow_id} đến ngày {new_due.strftime('%d/%m/%Y')}."
        except Exception as e:
            return False, f"Lỗi hệ thống: {str(e)}"
        finally:
            conn.close()
