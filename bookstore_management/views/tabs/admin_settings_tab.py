import customtkinter as ctk
from tkinter import ttk, messagebox
import config
from services.staff_service import StaffService
from services.settings_service import SettingsService
from views.ui_utils import style_treeview, apply_striped_rows, center_window
from utils.validators import validate_int, validate_float


class AdminSettingsTab(ctk.CTkFrame):
    """Màn hình Quản trị hệ thống (chỉ Admin): Tài khoản Thủ thư & Quy định Thư viện."""

    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ctk.CTkLabel(header, text="Quản trị & Cấu hình Thư viện", font=config.FONT_H1, text_color=config.COLOR_TEXT).pack(
            side="left"
        )

        self.tabview = ctk.CTkTabview(
            self,
            fg_color=config.COLOR_SURFACE,
            segmented_button_fg_color=config.COLOR_HEADER_BG,
            segmented_button_selected_color="#DBEAFE",
            segmented_button_selected_hover_color="#BFDBFE",
            segmented_button_unselected_color=config.COLOR_HEADER_BG,
            segmented_button_unselected_hover_color="#E2E8F0",
            text_color=config.COLOR_PRIMARY,
            corner_radius=config.RADIUS_MD,
            border_width=1,
            border_color=config.COLOR_BORDER,
        )
        self.tabview.grid(row=1, column=0, sticky="nsew")
        self.tab_staff = self.tabview.add("Tài khoản Thủ thư")
        self.tab_rules = self.tabview.add("Quy định Mượn & Phạt")

        self._staff_cache = []
        self._build_staff_panel()
        self._build_rules_panel()
        self.refresh()

    # ==================== TÀI KHOẢN THỦ THƯ ====================
    def _build_staff_panel(self):
        p = self.tab_staff
        p.grid_columnconfigure(0, weight=1)
        p.grid_rowconfigure(1, weight=1)

        toolbar = ctk.CTkFrame(p, fg_color="transparent")
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=12, pady=(8, 10))
        toolbar.grid_columnconfigure(0, weight=1)

        self.ent_staff_search = ctk.CTkEntry(
            toolbar,
            placeholder_text="Tìm thủ thư theo username hoặc họ tên...",
            width=300,
            height=34,
            corner_radius=config.RADIUS_SM,
            border_color=config.COLOR_BORDER,
        )
        self.ent_staff_search.grid(row=0, column=0, sticky="w")
        self.ent_staff_search.bind("<KeyRelease>", lambda _e: self._load_staff())

        btns = ctk.CTkFrame(toolbar, fg_color="transparent")
        btns.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            btns, text="+ Thêm thủ thư", width=115, height=34, corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_PRIMARY, hover_color=config.COLOR_PRIMARY_HOVER,
            font=config.FONT_SMALL_BOLD, command=lambda: self._open_staff_dialog(None),
        ).pack(side="left", padx=(0, 6))
        ctk.CTkButton(
            btns, text="Sửa", width=65, height=34, corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_NEUTRAL_BTN, hover_color=config.COLOR_NEUTRAL_BTN_HOVER,
            text_color=config.COLOR_TEXT, font=config.FONT_SMALL_BOLD, command=self._edit_staff,
        ).pack(side="left", padx=(0, 6))
        ctk.CTkButton(
            btns, text="Khóa/Mở", width=80, height=34, corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_NEUTRAL_BTN, hover_color=config.COLOR_NEUTRAL_BTN_HOVER,
            text_color=config.COLOR_TEXT, font=config.FONT_SMALL_BOLD, command=self._toggle_staff,
        ).pack(side="left", padx=(0, 6))
        ctk.CTkButton(
            btns, text="Xóa", width=65, height=34, corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_DANGER, hover_color=config.COLOR_DANGER_HOVER,
            font=config.FONT_SMALL_BOLD, command=self._delete_staff,
        ).pack(side="left")

        style_treeview()
        cols = ("id", "username", "fullname", "role", "status")
        self.tree_staff = ttk.Treeview(p, columns=cols, show="headings")
        for cid, text, w, anchor in [
            ("id", "ID", 60, "center"),
            ("username", "Tên đăng nhập", 160, "w"),
            ("fullname", "Họ và tên", 240, "w"),
            ("role", "Vai trò", 120, "center"),
            ("status", "Trạng thái", 130, "center"),
        ]:
            self.tree_staff.heading(cid, text=text)
            self.tree_staff.column(cid, width=w, anchor=anchor)
        self.tree_staff.grid(row=1, column=0, sticky="nsew", padx=(12, 0), pady=(0, 12))
        self.tree_staff.bind("<Double-1>", lambda _e: self._edit_staff())

        sb = ttk.Scrollbar(p, orient="vertical", command=self.tree_staff.yview)
        sb.grid(row=1, column=1, sticky="ns", padx=(0, 8), pady=(0, 12))
        self.tree_staff.configure(yscrollcommand=sb.set)
        apply_striped_rows(self.tree_staff)

    def _load_staff(self):
        for item in self.tree_staff.get_children():
            self.tree_staff.delete(item)
        q = self.ent_staff_search.get().strip()
        self._staff_cache = StaffService.search_staff(q) if q else StaffService.get_all_staff()
        for i, u in enumerate(self._staff_cache):
            tag = "status_locked" if u.status != 1 else ("evenrow" if i % 2 == 0 else "oddrow")
            self.tree_staff.insert(
                "",
                "end",
                values=(u.user_id, u.username, u.full_name, "Thủ thư", "Hoạt động" if u.status == 1 else "Vô hiệu hóa"),
                tags=(tag,),
            )

    def _get_selected_staff(self):
        sel = self.tree_staff.selection()
        if not sel:
            messagebox.showwarning("Chưa chọn", "Vui lòng chọn một tài khoản thủ thư.")
            return None
        uid = int(self.tree_staff.item(sel[0])["values"][0])
        return next((u for u in self._staff_cache if u.user_id == uid), None)

    def _edit_staff(self):
        u = self._get_selected_staff()
        if u:
            self._open_staff_dialog(u)

    def _toggle_staff(self):
        u = self._get_selected_staff()
        if not u:
            return
        ok, msg = StaffService.toggle_staff_status(u.user_id)
        if ok:
            messagebox.showinfo("Thành công", msg)
            self._load_staff()
        else:
            messagebox.showerror("Lỗi", msg)

    def _delete_staff(self):
        u = self._get_selected_staff()
        if not u:
            return
        if messagebox.askyesno("Xác nhận", f"Xóa tài khoản thủ thư '{u.full_name}' ({u.username})?"):
            ok, msg = StaffService.delete_staff(u.user_id)
            if ok:
                messagebox.showinfo("Thành công", msg)
                self._load_staff()
            else:
                messagebox.showerror("Lỗi", msg)

    def _open_staff_dialog(self, user=None):
        is_edit = user is not None
        dialog = ctk.CTkToplevel(self)
        dialog.title("Cập nhật thủ thư" if is_edit else "Thêm tài khoản thủ thư")
        dialog.configure(fg_color=config.COLOR_SURFACE)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        center_window(dialog, 420, 310)

        body = ctk.CTkFrame(dialog, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=24, pady=18)
        body.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            body,
            text="Cập nhật tài khoản thủ thư" if is_edit else "Thêm tài khoản thủ thư mới",
            font=config.FONT_H2,
            text_color=config.COLOR_PRIMARY,
        ).grid(row=0, column=0, sticky="w", pady=(0, 12))

        ctk.CTkLabel(body, text="Tên đăng nhập *", font=config.FONT_SMALL_BOLD).grid(row=1, column=0, sticky="w")
        ent_user = ctk.CTkEntry(body, height=34, corner_radius=config.RADIUS_SM, border_color=config.COLOR_BORDER)
        if is_edit:
            ent_user.insert(0, user.username)
        ent_user.grid(row=2, column=0, sticky="ew", pady=(3, 10))

        ctk.CTkLabel(
            body,
            text="Mật khẩu mới (để trống nếu không đổi):" if is_edit else "Mật khẩu *",
            font=config.FONT_SMALL_BOLD,
        ).grid(row=3, column=0, sticky="w")
        ent_pass = ctk.CTkEntry(body, show="*", height=34, corner_radius=config.RADIUS_SM, border_color=config.COLOR_BORDER)
        ent_pass.grid(row=4, column=0, sticky="ew", pady=(3, 10))

        ctk.CTkLabel(body, text="Họ và tên *", font=config.FONT_SMALL_BOLD).grid(row=5, column=0, sticky="w")
        ent_name = ctk.CTkEntry(body, height=34, corner_radius=config.RADIUS_SM, border_color=config.COLOR_BORDER)
        if is_edit:
            ent_name.insert(0, user.full_name)
        ent_name.grid(row=6, column=0, sticky="ew", pady=(3, 16))

        btn_bar = ctk.CTkFrame(body, fg_color="transparent")
        btn_bar.grid(row=7, column=0, sticky="e")

        def on_save():
            if is_edit:
                ok, msg = StaffService.update_staff(user.user_id, ent_user.get(), ent_pass.get(), ent_name.get())
            else:
                ok, msg = StaffService.add_staff(ent_user.get(), ent_pass.get(), ent_name.get())
            if ok:
                messagebox.showinfo("Thành công", msg, parent=dialog)
                dialog.destroy()
                self._load_staff()
            else:
                messagebox.showerror("Lỗi", msg, parent=dialog)

        ctk.CTkButton(
            btn_bar, text="Hủy", width=80, height=32, corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_NEUTRAL_BTN, hover_color=config.COLOR_NEUTRAL_BTN_HOVER,
            text_color=config.COLOR_TEXT, command=dialog.destroy,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            btn_bar, text="Lưu", width=95, height=32, corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_PRIMARY, hover_color=config.COLOR_PRIMARY_HOVER,
            font=config.FONT_SMALL_BOLD, command=on_save,
        ).pack(side="left")

    # ==================== QUY ĐỊNH MƯỢN & PHẠT ====================
    def _build_rules_panel(self):
        p = self.tab_rules
        p.grid_columnconfigure(0, weight=1)

        box = ctk.CTkFrame(
            p,
            fg_color=config.COLOR_ROW_ALT,
            corner_radius=config.RADIUS_MD,
            border_width=1,
            border_color=config.COLOR_BORDER,
        )
        box.grid(row=0, column=0, sticky="nw", padx=20, pady=16)
        box.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            box, text="Cấu hình tham số mượn trả & mức phạt mặc định", font=config.FONT_H2, text_color=config.COLOR_PRIMARY
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=20, pady=(16, 14))

        self.rule_entries = {}
        specs = [
            ("max_borrow_days", "Số ngày mượn mặc định (ngày):"),
            ("max_books_per_reader", "Số sách tối đa mỗi độc giả được mượn (cuốn):"),
            ("fine_per_day", "Mức phạt trễ hạn mỗi ngày / cuốn (VND):"),
            ("damage_fine_rate", "Tỷ lệ phạt sách hư hỏng (% giá bìa, VD: 50):"),
            ("lost_fine_rate", "Tỷ lệ phạt mất sách (% giá bìa, VD: 100):"),
        ]
        for idx, (key, label) in enumerate(specs, start=1):
            ctk.CTkLabel(box, text=label, font=config.FONT_BODY, text_color=config.COLOR_TEXT).grid(
                row=idx, column=0, sticky="w", padx=(20, 16), pady=8
            )
            ent = ctk.CTkEntry(
                box,
                width=140,
                height=34,
                corner_radius=config.RADIUS_SM,
                border_color=config.COLOR_BORDER,
                fg_color=config.COLOR_SURFACE,
                justify="right",
            )
            ent.grid(row=idx, column=1, sticky="e", padx=(0, 20), pady=8)
            self.rule_entries[key] = ent

        ctk.CTkButton(
            box,
            text="Lưu quy định",
            width=140,
            height=36,
            corner_radius=config.RADIUS_SM,
            fg_color=config.COLOR_PRIMARY,
            hover_color=config.COLOR_PRIMARY_HOVER,
            font=config.FONT_BODY_BOLD,
            command=self._save_rules,
        ).grid(row=len(specs) + 1, column=0, columnspan=2, sticky="e", padx=20, pady=(14, 18))

    def _load_rules(self):
        cfg = SettingsService.get_all()
        display_vals = {
            "max_borrow_days": str(cfg["max_borrow_days"]),
            "max_books_per_reader": str(cfg["max_books_per_reader"]),
            "fine_per_day": str(int(cfg["fine_per_day"])),
            "damage_fine_rate": str(int(cfg["damage_fine_rate"] * 100)),
            "lost_fine_rate": str(int(cfg["lost_fine_rate"] * 100)),
        }
        for k, val in display_vals.items():
            self.rule_entries[k].delete(0, "end")
            self.rule_entries[k].insert(0, val)

    def _save_rules(self):
        days, err = validate_int(self.rule_entries["max_borrow_days"].get(), "Số ngày mượn", min_val=1, max_val=365)
        if err:
            messagebox.showerror("Lỗi", err)
            return
        max_b, err = validate_int(self.rule_entries["max_books_per_reader"].get(), "Số sách tối đa", min_val=1, max_val=50)
        if err:
            messagebox.showerror("Lỗi", err)
            return
        fine_day, err = validate_float(self.rule_entries["fine_per_day"].get(), "Phạt trễ hạn", min_val=0)
        if err:
            messagebox.showerror("Lỗi", err)
            return
        dmg_pct, err = validate_float(self.rule_entries["damage_fine_rate"].get(), "Tỷ lệ phạt hỏng", min_val=0)
        if err:
            messagebox.showerror("Lỗi", err)
            return
        lost_pct, err = validate_float(self.rule_entries["lost_fine_rate"].get(), "Tỷ lệ phạt mất", min_val=0)
        if err:
            messagebox.showerror("Lỗi", err)
            return

        ok, msg = SettingsService.update_settings({
            "max_borrow_days": days,
            "max_books_per_reader": max_b,
            "fine_per_day": fine_day,
            "damage_fine_rate": dmg_pct / 100.0,
            "lost_fine_rate": lost_pct / 100.0,
        })
        if ok:
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showerror("Lỗi", msg)

    def refresh(self):
        self._load_staff()
        self._load_rules()
