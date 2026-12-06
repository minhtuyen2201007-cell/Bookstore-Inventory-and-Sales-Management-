from tkinter import ttk
import customtkinter as ctk
import config


def style_treeview():
    """Thiết lập giao diện sáng, gọn gàng, mật độ cao cho ttk.Treeview."""
    style = ttk.Style()
    style.theme_use("default")

    style.configure(
        "Treeview",
        background=config.COLOR_SURFACE,
        foreground=config.COLOR_TEXT,
        fieldbackground=config.COLOR_SURFACE,
        borderwidth=0,
        rowheight=32,
        font=(config.FONT_FAMILY, 10),
    )

    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])

    style.map(
        "Treeview",
        background=[("selected", "#DBEAFE")],
        foreground=[("selected", "#1E3A8A")],
    )

    style.configure(
        "Treeview.Heading",
        background=config.COLOR_HEADER_BG,
        foreground=config.COLOR_TEXT,
        relief="flat",
        font=(config.FONT_FAMILY, 10, "bold"),
        borderwidth=0,
        padding=(8, 8),
    )

    style.map(
        "Treeview.Heading",
        background=[("active", "#E2E8F0")],
    )
    return style


def apply_striped_rows(tree):
    """Cấu hình tag màu dòng xen kẽ và màu trạng thái nghiệp vụ thư viện."""
    tree.tag_configure("evenrow", background=config.COLOR_SURFACE, foreground=config.COLOR_TEXT)
    tree.tag_configure("oddrow", background=config.COLOR_ROW_ALT, foreground=config.COLOR_TEXT)
    tree.tag_configure("status_borrowing", background="#F0F9FF", foreground=config.BADGE_INFO_FG)
    tree.tag_configure("status_returned", background="#F0FDF4", foreground=config.BADGE_SUCCESS_FG)
    tree.tag_configure("status_overdue", background="#FEF2F2", foreground=config.BADGE_DANGER_FG)
    tree.tag_configure("status_warning", background="#FFFBEB", foreground=config.BADGE_WARNING_FG)
    tree.tag_configure("status_locked", background="#F1F5F9", foreground=config.BADGE_NEUTRAL_FG)
    tree.tag_configure("status_unpaid", background="#FEF2F2", foreground=config.BADGE_DANGER_FG)
    tree.tag_configure("status_paid", background="#F0FDF4", foreground=config.BADGE_SUCCESS_FG)


def center_window(win, width: int, height: int):
    win.update_idletasks()
    x = max(0, (win.winfo_screenwidth() // 2) - (width // 2))
    y = max(0, (win.winfo_screenheight() // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{x}+{y}")


def create_kpi_card(parent, title: str, value: str, accent_color: str, subtitle: str = ""):
    """Tạo thẻ KPI gọn gàng có viền nhấn bên trái."""
    card = ctk.CTkFrame(
        parent,
        fg_color=config.COLOR_SURFACE,
        corner_radius=config.RADIUS_MD,
        border_width=1,
        border_color=config.COLOR_BORDER,
    )
    card.grid_columnconfigure(1, weight=1)

    accent = ctk.CTkFrame(card, width=4, fg_color=accent_color, corner_radius=2)
    accent.grid(row=0, column=0, rowspan=3, sticky="ns", padx=(10, 12), pady=12)

    lbl_title = ctk.CTkLabel(
        card,
        text=title,
        font=config.FONT_SMALL,
        text_color=config.COLOR_TEXT_MUTED,
        anchor="w",
    )
    lbl_title.grid(row=0, column=1, sticky="ew", padx=(0, 14), pady=(12, 2))

    lbl_value = ctk.CTkLabel(
        card,
        text=value,
        font=config.FONT_KPI,
        text_color=config.COLOR_TEXT,
        anchor="w",
    )
    lbl_value.grid(row=1, column=1, sticky="ew", padx=(0, 14), pady=(0, 2))

    lbl_sub = ctk.CTkLabel(
        card,
        text=subtitle,
        font=(config.FONT_FAMILY, 11),
        text_color=accent_color,
        anchor="w",
    )
    lbl_sub.grid(row=2, column=1, sticky="ew", padx=(0, 14), pady=(0, 12))

    return card, lbl_value, lbl_sub
