"""
Bộ kiểm thử tự động các nghiệp vụ cốt lõi của Hệ thống Quản lý Thư viện.
Chạy độc lập bằng: python tests/test_library_system.py
"""
import os
import sys
import tempfile
from datetime import date, timedelta

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import database.db_helper as db_helper


def run_all_tests():
    # Dùng DB tạm thời để không ảnh hưởng dữ liệu thật
    tmp_dir = tempfile.mkdtemp(prefix="lib_test_")
    db_helper.DB_PATH = os.path.join(tmp_dir, "test_library.db")
    db_helper.init_db()

    from services.auth_service import AuthService
    from services.category_service import CategoryService
    from services.book_service import BookService
    from services.reader_service import ReaderService
    from services.borrow_service import BorrowService
    from services.fine_service import FineService
    from services.report_service import ReportService
    from services.export_service import ExportService

    # 1. Kiểm thử đăng nhập
    user, msg = AuthService.login("admin", "admin123")
    assert user is not None and user.role == "admin", f"Admin login failed: {msg}"
    bad_user, _ = AuthService.login("admin", "wrong")
    assert bad_user is None, "Wrong password should fail"

    # 2. Kiểm thử Thể loại & chặn xóa thể loại có sách
    cats = CategoryService.get_all()
    assert len(cats) >= 7, "Seed categories missing"
    ok, _ = CategoryService.delete_category(cats[0].category_id)
    assert not ok, "Must block deleting category that has books"
    ok, _ = CategoryService.add_category("Truyện tranh", "Manga & Comic")
    assert ok, "Add category failed"

    # 3. Kiểm thử Sách, Validation & Tìm theo NXB
    ok, _ = BookService.add_book("TEST01", "Sách âm", "Tác giả", "NXB Trẻ", 2024, cats[0].category_id, 50000, -5, "Kệ Z")
    assert not ok, "Must reject negative quantity"
    ok, _ = BookService.add_book("TEST01", "Sách kiểm thử", "Tác giả A", "NXB Kim Đồng", 2024, cats[0].category_id, 100000, 1, "Kệ Z1")
    assert ok, "Add valid book failed"
    found = BookService.search_books("Kim Đồng")
    assert any(b.isbn == "TEST01" for b in found), "Search by publisher failed"

    # 4. Kiểm thử Độc giả & Thẻ hết hạn
    today = date.today()
    ok, _ = ReaderService.add_reader(
        "DG901", "Độc giả hợp lệ", "0911223344", "ok@test.com", "HN",
        (today - timedelta(days=10)).strftime("%d/%m/%Y"),
        (today + timedelta(days=100)).strftime("%d/%m/%Y"),
    )
    assert ok, "Add valid reader failed"
    ok, _ = ReaderService.add_reader(
        "DG902", "Độc giả hết hạn", "0911223355", "exp@test.com", "HN",
        (today - timedelta(days=200)).strftime("%d/%m/%Y"),
        (today - timedelta(days=1)).strftime("%d/%m/%Y"),
    )
    assert ok, "Add expired reader failed"

    readers = ReaderService.get_all_readers()
    r_valid = next(r for r in readers if r.card_code == "DG901")
    r_expired = next(r for r in readers if r.card_code == "DG902")
    assert r_expired.is_expired, "Expired reader detection failed"

    # 5. Kiểm thử Mượn sách (chặn thẻ hết hạn, trừ kho, chặn hết kho)
    ok, msg = BorrowService.create_borrow(r_expired.reader_id, user.user_id, ["TEST01"])
    assert not ok and "hết hạn" in msg.lower(), f"Must block expired card: {msg}"

    ok, msg = BorrowService.create_borrow(r_valid.reader_id, user.user_id, ["TEST01"])
    assert ok, f"Valid borrow failed: {msg}"
    book_after_borrow = BookService.get_by_isbn("TEST01")
    assert book_after_borrow.available_quantity == 0, "Stock should be decremented to 0"

    # Chặn xóa sách đang mượn & chặn xóa độc giả đang mượn
    ok, _ = BookService.delete_book("TEST01")
    assert not ok, "Must block deleting currently borrowed book"
    ok, _ = ReaderService.delete_reader(r_valid.reader_id)
    assert not ok, "Must block deleting reader with unreturned books"

    # 6. Kiểm thử Trả sách trễ hạn + hư hỏng -> tự động cộng kho & tạo tiền phạt
    borrows = BorrowService.get_borrows(query="DG901")
    borrow_id = borrows[0].borrow_id
    details = BorrowService.get_borrow_details(borrow_id)
    late_return_date = (today + timedelta(days=18)).strftime("%d/%m/%Y")  # Hạn 14 ngày -> trễ 4 ngày
    ok, msg = BorrowService.process_return(borrow_id, {details[0].detail_id: "damaged"}, return_date_str=late_return_date)
    assert ok, f"Return failed: {msg}"

    book_after_return = BookService.get_by_isbn("TEST01")
    assert book_after_return.available_quantity == 1, "Stock should be restored to 1 after return"

    fines = FineService.get_fines(status_filter="unpaid", query="DG901")
    assert len(fines) == 1, "Expected 1 unpaid fine"
    # 4 ngày * 5000 = 20000 + 50% * 100000 = 50000 -> tổng 70000
    assert fines[0].total_amount == 70000, f"Expected 70000 fine, got {fines[0].total_amount}"

    ok, _ = FineService.mark_paid(fines[0].fine_id)
    assert ok, "Mark fine paid failed"

    # 7. Kiểm thử thống kê & xuất file
    stats = ReportService.get_dashboard_stats()
    assert stats["total_titles"] >= 20, "Dashboard stats failed"

    excel_path = os.path.join(tmp_dir, "report.xlsx")
    ok_xl, msg_xl = ExportService.export_to_excel(excel_path, "Test", ["Cột 1", "Cột 2"], [["A", 1000.0]])
    pdf_path = os.path.join(tmp_dir, "report.pdf")
    ok_pdf, msg_pdf = ExportService.export_to_pdf(pdf_path, "Báo cáo tiếng Việt", ["Cột 1", "Cột 2"], [["Sách A", 1000.0]])

    print("TAT CA BAI KIEM THU NGHIEP VU DA DAT (PASSED)!")
    print(f" - Export Excel: {'OK' if ok_xl else msg_xl}")
    print(f" - Export PDF:   {'OK' if ok_pdf else msg_pdf}")


if __name__ == "__main__":
    run_all_tests()
