from database.db_helper import get_connection


class SettingsService:
    DEFAULTS = {
        "max_borrow_days": 14,
        "max_books_per_reader": 5,
        "fine_per_day": 5000.0,
        "damage_fine_rate": 0.5,
        "lost_fine_rate": 1.0,
    }

    @staticmethod
    def get_all() -> dict:
        conn = get_connection()
        cursor = conn.cursor()
        result = dict(SettingsService.DEFAULTS)
        try:
            cursor.execute("SELECT key, value FROM settings")
            for k, v in cursor.fetchall():
                if k in ("max_borrow_days", "max_books_per_reader"):
                    result[k] = int(float(v))
                elif k in ("fine_per_day", "damage_fine_rate", "lost_fine_rate"):
                    result[k] = float(v)
                else:
                    result[k] = v
        except Exception:
            pass
        finally:
            conn.close()
        return result

    @staticmethod
    def update_settings(values: dict):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            for k, v in values.items():
                cursor.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                    (k, str(v)),
                )
            conn.commit()
            return True, "Đã lưu cấu hình quy định thư viện."
        except Exception as e:
            return False, f"Lỗi khi lưu cấu hình: {str(e)}"
        finally:
            conn.close()
