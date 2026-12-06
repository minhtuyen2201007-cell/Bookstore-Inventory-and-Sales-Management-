import customtkinter as ctk
import config

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False

from services.report_service import ReportService


class LibraryChartWidget(ctk.CTkFrame):
    """Biểu đồ thống kê lượt mượn & tiền phạt theo tháng (Light Mode sạch sẽ)."""

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            fg_color=config.COLOR_SURFACE,
            corner_radius=config.RADIUS_MD,
            border_width=1,
            border_color=config.COLOR_BORDER,
            **kwargs,
        )
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.canvas = None
        self.fig = None
        self.year_combo = None
        self.year_var = None

        if not MATPLOTLIB_AVAILABLE:
            ctk.CTkLabel(
                self,
                text="Cần cài đặt thư viện matplotlib để hiển thị biểu đồ (pip install matplotlib).",
                font=config.FONT_BODY,
                text_color=config.COLOR_WARNING,
            ).grid(row=0, column=0, padx=16, pady=20)
            return

        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Thống kê hoạt động mượn sách và tiền phạt theo tháng",
            font=config.FONT_H2,
            text_color=config.COLOR_TEXT,
        ).grid(row=0, column=0, sticky="w")

        year_box = ctk.CTkFrame(header, fg_color="transparent")
        year_box.grid(row=0, column=1, sticky="e")

        ctk.CTkLabel(year_box, text="Năm:", font=config.FONT_SMALL, text_color=config.COLOR_TEXT_MUTED).pack(
            side="left", padx=(0, 6)
        )
        years = ReportService.get_available_years()
        self.year_var = ctk.StringVar(value=str(years[0]))
        self.year_combo = ctk.CTkComboBox(
            year_box,
            values=[str(y) for y in years],
            variable=self.year_var,
            width=90,
            height=28,
            corner_radius=config.RADIUS_SM,
            border_color=config.COLOR_BORDER,
            fg_color=config.COLOR_SURFACE,
            button_color=config.COLOR_PRIMARY,
            button_hover_color=config.COLOR_PRIMARY_HOVER,
            command=lambda _v: self._draw_charts(),
        )
        self.year_combo.pack(side="left")

        self.chart_holder = ctk.CTkFrame(self, fg_color=config.COLOR_SURFACE)
        self.chart_holder.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.chart_holder.grid_rowconfigure(0, weight=1)
        self.chart_holder.grid_columnconfigure(0, weight=1)

        self._draw_charts()

    def refresh(self):
        if not MATPLOTLIB_AVAILABLE or self.year_combo is None:
            return
        years = ReportService.get_available_years()
        self.year_combo.configure(values=[str(y) for y in years])
        if self.year_var.get() not in [str(y) for y in years]:
            self.year_var.set(str(years[0]))
        self._draw_charts()

    def _draw_charts(self):
        if not MATPLOTLIB_AVAILABLE:
            return
        try:
            if self.canvas:
                self.canvas.get_tk_widget().destroy()
                self.canvas = None
            if self.fig:
                plt.close(self.fig)
                self.fig = None

            year = int(self.year_var.get())
            borrows, fines = ReportService.get_monthly_stats(year)
            x = list(range(12))
            months = [f"T{i}" for i in range(1, 13)]

            self.fig = Figure(figsize=(9, 3.2), dpi=92, facecolor=config.COLOR_SURFACE)

            # Biểu đồ 1: Số phiếu mượn theo tháng
            ax1 = self.fig.add_subplot(121)
            ax1.set_facecolor(config.COLOR_SURFACE)
            bars = ax1.bar(x, borrows, color=config.COLOR_PRIMARY, width=0.55, zorder=3)
            ax1.set_xticks(x)
            ax1.set_xticklabels(months)
            ax1.set_title(f"Lượt mượn sách năm {year}", fontsize=10.5, fontweight="bold", color=config.COLOR_TEXT, pad=8)
            ax1.set_ylabel("Số phiếu", fontsize=9, color=config.COLOR_TEXT_MUTED)
            ax1.grid(axis="y", color="#E2E8F0", linestyle="--", linewidth=0.8, zorder=0)
            ax1.spines["top"].set_visible(False)
            ax1.spines["right"].set_visible(False)
            ax1.spines["left"].set_color("#CBD5E1")
            ax1.spines["bottom"].set_color("#CBD5E1")
            ax1.tick_params(colors=config.COLOR_TEXT_MUTED, labelsize=8.5)
            for bar, val in zip(bars, borrows):
                if val > 0:
                    ax1.text(
                        bar.get_x() + bar.get_width() / 2,
                        bar.get_height() + 0.15,
                        str(val),
                        ha="center",
                        va="bottom",
                        fontsize=8,
                        color=config.COLOR_TEXT,
                    )

            # Biểu đồ 2: Doanh thu tiền phạt đã thu theo tháng (nghìn đồng)
            ax2 = self.fig.add_subplot(122)
            ax2.set_facecolor(config.COLOR_SURFACE)
            fines_k = [v / 1000.0 for v in fines]
            ax2.plot(x, fines_k, color=config.COLOR_ACCENT, marker="o", linewidth=2, markersize=5, zorder=3)
            ax2.fill_between(x, fines_k, color=config.COLOR_ACCENT, alpha=0.08, zorder=2)
            ax2.set_xticks(x)
            ax2.set_xticklabels(months)
            ax2.set_title(f"Tiền phạt đã thu năm {year}", fontsize=10.5, fontweight="bold", color=config.COLOR_TEXT, pad=8)
            ax2.set_ylabel("Nghìn đồng (k)", fontsize=9, color=config.COLOR_TEXT_MUTED)
            ax2.grid(axis="y", color="#E2E8F0", linestyle="--", linewidth=0.8, zorder=0)
            ax2.spines["top"].set_visible(False)
            ax2.spines["right"].set_visible(False)
            ax2.spines["left"].set_color("#CBD5E1")
            ax2.spines["bottom"].set_color("#CBD5E1")
            ax2.tick_params(colors=config.COLOR_TEXT_MUTED, labelsize=8.5)
            for idx, val in enumerate(fines_k):
                if val > 0:
                    ax2.annotate(
                        f"{val:.0f}k",
                        (idx, val),
                        textcoords="offset points",
                        xytext=(0, 6),
                        ha="center",
                        fontsize=8,
                        color=config.COLOR_ACCENT,
                    )

            self.fig.tight_layout(pad=1.6)
            self.canvas = FigureCanvasTkAgg(self.fig, master=self.chart_holder)
            self.canvas.draw()
            self.canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")
        except Exception as e:
            print(f"[LibraryChartWidget] Lỗi vẽ biểu đồ: {e}")
