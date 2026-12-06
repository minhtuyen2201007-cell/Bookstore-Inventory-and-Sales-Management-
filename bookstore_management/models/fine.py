class Fine:
    def __init__(
        self,
        fine_id,
        borrow_id,
        reader_id,
        card_code="",
        reader_name="",
        isbn="",
        book_title="",
        overdue_days=0,
        overdue_amount=0.0,
        damage_amount=0.0,
        total_amount=0.0,
        reason="",
        created_date="",
        status="unpaid",
        paid_date=None,
    ):
        self.fine_id = fine_id
        self.borrow_id = borrow_id
        self.reader_id = reader_id
        self.card_code = card_code or ""
        self.reader_name = reader_name or ""
        self.isbn = isbn or ""
        self.book_title = book_title or ""
        self.overdue_days = int(overdue_days or 0)
        self.overdue_amount = float(overdue_amount or 0)
        self.damage_amount = float(damage_amount or 0)
        self.total_amount = float(total_amount or 0)
        self.reason = reason or ""
        self.created_date = created_date or ""
        self.status = status or "unpaid"
        self.paid_date = paid_date

    @property
    def status_label(self) -> str:
        return "Đã thanh toán" if self.status == "paid" else "Chưa thanh toán"
