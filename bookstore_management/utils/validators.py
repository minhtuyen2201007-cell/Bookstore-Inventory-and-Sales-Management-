from datetime import datetime, date
import re


DATE_FMT_DB = "%Y-%m-%d"
DATE_FMT_VN = "%d/%m/%Y"


def today_str() -> str:
    return date.today().strftime(DATE_FMT_DB)


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def format_date_vn(date_str: str) -> str:
    """Chuyển YYYY-MM-DD (hoặc YYYY-MM-DD HH:MM:SS) sang DD/MM/YYYY."""
    if not date_str:
        return "—"
    raw = str(date_str).strip()[:10]
    try:
        return datetime.strptime(raw, DATE_FMT_DB).strftime(DATE_FMT_VN)
    except ValueError:
        return str(date_str)


def parse_date_input(text: str):
    """
    Phân tích chuỗi ngày nhập từ người dùng (hỗ trợ DD/MM/YYYY hoặc YYYY-MM-DD).
    Trả về (date_obj, None) nếu hợp lệ, hoặc (None, thông báo lỗi).
    """
    if not text or not text.strip():
        return None, "Ngày không được để trống."
    raw = text.strip()
    for fmt in (DATE_FMT_VN, DATE_FMT_DB):
        try:
            return datetime.strptime(raw, fmt).date(), None
        except ValueError:
            continue
    return None, "Định dạng ngày không hợp lệ (dùng DD/MM/YYYY hoặc YYYY-MM-DD)."


def to_db_date(text: str):
    """Chuyển chuỗi ngày người dùng sang YYYY-MM-DD."""
    dt, err = parse_date_input(text)
    if err:
        return None, err
    return dt.strftime(DATE_FMT_DB), None


def validate_non_empty(value: str, field_name: str):
    if not value or not str(value).strip():
        return False, f"{field_name} không được để trống."
    return True, None


def validate_int(value, field_name: str, min_val: int = 0, max_val: int = None):
    try:
        num = int(str(value).strip())
    except (ValueError, TypeError):
        return None, f"{field_name} phải là số nguyên hợp lệ."
    if num < min_val:
        return None, f"{field_name} phải lớn hơn hoặc bằng {min_val}."
    if max_val is not None and num > max_val:
        return None, f"{field_name} không được vượt quá {max_val}."
    return num, None


def validate_float(value, field_name: str, min_val: float = 0.0):
    try:
        cleaned = str(value).strip().replace(",", "")
        num = float(cleaned)
    except (ValueError, TypeError):
        return None, f"{field_name} phải là số hợp lệ."
    if num < min_val:
        return None, f"{field_name} phải lớn hơn hoặc bằng {min_val:,.0f}."
    return num, None


def validate_phone(phone: str):
    if not phone or not phone.strip():
        return True, None
    cleaned = phone.strip().replace(" ", "").replace("-", "")
    if not re.match(r"^(0|\+84)\d{8,10}$", cleaned):
        return False, "Số điện thoại không hợp lệ (gồm 9-11 chữ số, bắt đầu bằng 0 hoặc +84)."
    return True, None


def validate_email(email: str):
    if not email or not email.strip():
        return True, None
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()):
        return False, "Địa chỉ email không hợp lệ."
    return True, None


def format_currency(amount) -> str:
    try:
        return f"{float(amount or 0):,.0f} đ"
    except (ValueError, TypeError):
        return "0 đ"
