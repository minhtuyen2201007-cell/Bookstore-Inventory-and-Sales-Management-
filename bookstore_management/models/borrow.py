from datetime import date, datetime


class BorrowDetail:
    def __init__(
        self,
        detail_id,
        borrow_id,
        isbn,
        title="",
        author="",
        price=0.0,
        quantity=1,
        return_status="borrowing",
        return_date=None,
    ):
        self.detail_id = detail_id
        self.borrow_id = borrow_id
        self.isbn = isbn
        self.title = title or ""
        self.author = author or ""
        self.price = float(price or 0)
        self.quantity = int(quantity or 1)
        self.return_status = return_status or "borrowing"
        self.return_date = return_date


class BorrowRecord:
    def __init__(
        self,
        borrow_id,
        reader_id,
        card_code="",
        reader_name="",
        user_id=None,
        librarian_name="",
        borrow_date="",
        due_date="",
        return_date=None,
        status="borrowing",
        note="",
        book_count=0,
        book_titles="",
    ):
        self.borrow_id = borrow_id
        self.reader_id = reader_id
        self.card_code = card_code or ""
        self.reader_name = reader_name or ""
        self.user_id = user_id
        self.librarian_name = librarian_name or ""
        self.borrow_date = borrow_date or ""
        self.due_date = due_date or ""
        self.return_date = return_date
        self.status = status or "borrowing"
        self.note = note or ""
        self.book_count = int(book_count or 0)
        self.book_titles = book_titles or ""

    @property
    def overdue_days(self) -> int:
        if not self.due_date:
            return 0
        try:
            due = datetime.strptime(self.due_date[:10], "%Y-%m-%d").date()
            if self.status == "returned" and self.return_date:
                ref = datetime.strptime(self.return_date[:10], "%Y-%m-%d").date()
            else:
                ref = date.today()
            return max(0, (ref - due).days)
        except Exception:
            return 0

    @property
    def effective_status(self) -> str:
        if self.status == "returned":
            return "returned"
        if self.overdue_days > 0:
            return "overdue"
        return "borrowing"

    @property
    def status_label(self) -> str:
        eff = self.effective_status
        if eff == "returned":
            return "Đã trả"
        if eff == "overdue":
            return f"Quá hạn ({self.overdue_days} ngày)"
        return "Đang mượn"
