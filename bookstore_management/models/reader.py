from datetime import date, datetime


class Reader:
    def __init__(
        self,
        reader_id,
        card_code,
        full_name,
        phone="",
        email="",
        address="",
        issue_date="",
        expiry_date="",
        status=1,
        borrowing_count=0,
        unpaid_fine=0.0,
    ):
        self.reader_id = reader_id
        self.card_code = card_code
        self.full_name = full_name
        self.phone = phone or ""
        self.email = email or ""
        self.address = address or ""
        self.issue_date = issue_date or ""
        self.expiry_date = expiry_date or ""
        self.status = int(status)
        self.borrowing_count = int(borrowing_count or 0)
        self.unpaid_fine = float(unpaid_fine or 0)

    def _parse_expiry(self):
        try:
            return datetime.strptime(self.expiry_date[:10], "%Y-%m-%d").date()
        except Exception:
            return None

    @property
    def days_until_expiry(self):
        exp = self._parse_expiry()
        if not exp:
            return None
        return (exp - date.today()).days

    @property
    def is_expired(self) -> bool:
        days = self.days_until_expiry
        return days is not None and days < 0

    @property
    def is_expiring_soon(self) -> bool:
        days = self.days_until_expiry
        return days is not None and 0 <= days <= 15

    @property
    def card_state(self) -> str:
        if self.status != 1:
            return "locked"
        if self.is_expired:
            return "expired"
        if self.is_expiring_soon:
            return "expiring"
        return "active"

    @property
    def card_state_label(self) -> str:
        mapping = {
            "locked": "Đã khóa",
            "expired": "Thẻ hết hạn",
            "expiring": "Sắp hết hạn",
            "active": "Còn hạn",
        }
        return mapping.get(self.card_state, "Còn hạn")
