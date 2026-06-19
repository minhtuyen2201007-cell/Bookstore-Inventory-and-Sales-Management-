"""
Component biểu đồ thống kê nhân viên bán hàng theo tháng.
Sử dụng matplotlib embedded trong CustomTkinter.
"""
import customtkinter as ctk
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import config

try:
    import matplotlib
    matplotlib.use('Agg')  # Use non-interactive backend first
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    MATPLOTLIB_AVAILABLE = True
except ImportError as e:
    print(f"[ChartWidget] Import matplotlib lỗi: {e}")
    MATPLOTLIB_AVAILABLE = False

from services.staff_stats_service import StaffStatsService


class ChartWidget(ctk.CTkFrame):
    """Widget biểu đồ thống kê nhân viên bán hàng theo tháng."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.grid_columnconfigure(0, weight=1)

        # Khởi tạo sẵn các thuộc tính để tránh AttributeError ở nơi khác gọi vào
        self.year_combo = None
        self.year_var = None
        self.charts_frame = None
        self.canvas = None
        self.fig = None

        if not MATPLOTLIB_AVAILABLE:
            lbl = ctk.CTkLabel(self, text="⚠ Cần cài matplotlib: pip install matplotlib",
                               font=config.FONT_BODY, text_color=config.COLOR_WARNING)
            lbl.grid(row=0, column=0, pady=20)
            return

        # Header with year selector
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", pady=(10, 5))
        header_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(header_frame, text="📊 Thống kê nhân viên theo tháng",
                     font=config.FONT_H3).grid(row=0, column=0, sticky="w")

        # Year selector
        year_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        year_frame.grid(row=0, column=1, sticky="e")

        ctk.CTkLabel(year_frame, text="Năm:", font=config.FONT_BODY).pack(side="left", padx=(0, 5))

        years = StaffStatsService.get_available_years()
        self.year_var = ctk.StringVar(value=str(years[0]))
        self.year_combo = ctk.CTkComboBox(
            year_frame,
            values=[str(y) for y in years],
            variable=self.year_var,
            width=100,
            height=30,
            command=self._on_year_change,
            fg_color=config.COLOR_SURFACE,
            border_color=config.COLOR_BORDER,
            button_color=config.COLOR_PRIMARY,
            dropdown_fg_color=config.COLOR_SURFACE
        )
        self.year_combo.pack(side="left")

        # Charts container
        self.charts_frame = ctk.CTkFrame(self, fg_color=config.COLOR_SURFACE, corner_radius=10)
        self.charts_frame.grid(row=1, column=0, sticky="nsew", pady=5)
        self.charts_frame.grid_columnconfigure(0, weight=1)
        self.charts_frame.grid_rowconfigure(0, weight=1)

        self._draw_charts()

    def _on_year_change(self, _event=None):
        self._draw_charts()

    def refresh(self):
        """Gọi để refresh dữ liệu biểu đồ."""
        if not MATPLOTLIB_AVAILABLE or self.year_combo is None:
            return
        # Cập nhật danh sách năm
        years = StaffStatsService.get_available_years()
        self.year_combo.configure(values=[str(y) for y in years])
        self._draw_charts()

    def _draw_charts(self):
        if not MATPLOTLIB_AVAILABLE:
            return

        # Xóa canvas cũ
        if self.canvas:
            self.canvas.get_tk_widget().destroy()
        if self.fig:
            plt.close(self.fig)

        year = int(self.year_var.get())
        data = StaffStatsService.get_staff_monthly_stats(year)

        # --- Setup matplotlib dark theme ---
        bg_color = '#2B2B2B'
        text_color = '#FFFFFF'
        grid_color = '#444444'

        self.fig = Figure(figsize=(10, 4), dpi=90, facecolor=bg_color)

        if not data:
            # Không có dữ liệu
            ax = self.fig.add_subplot(111)
            ax.set_facecolor(bg_color)
            ax.text(0.5, 0.5, f'Chưa có dữ liệu bán hàng năm {year}',
                    ha='center', va='center', fontsize=14, color=text_color,
                    transform=ax.transAxes)
            ax.set_xticks([])
            ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_visible(False)
        else:
            # Xử lý dữ liệu
            staff_names = sorted(set(d['staff_name'] for d in data))
            months = list(range(1, 13))
            month_labels = ['T1', 'T2', 'T3', 'T4', 'T5', 'T6',
                          'T7', 'T8', 'T9', 'T10', 'T11', 'T12']

            # Tạo matrix dữ liệu
            books_data = {}
            revenue_data = {}
            for name in staff_names:
                books_data[name] = [0] * 12
                revenue_data[name] = [0] * 12

            for d in data:
                idx = d['month'] - 1
                books_data[d['staff_name']][idx] = d['books_sold']
                revenue_data[d['staff_name']][idx] = d['revenue']

            # Color palette cho nhân viên
            colors = ['#3B82F6', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6',
                     '#EC4899', '#06B6D4', '#F97316']

            # --- Biểu đồ 1: Số sách bán (Bar Chart) ---
            ax1 = self.fig.add_subplot(121)
            ax1.set_facecolor(bg_color)
            ax1.set_title('Số sách bán theo tháng', color=text_color, fontsize=12, fontweight='bold', pad=10)

            import numpy as np
            x = np.arange(12)
            width = 0.8 / max(len(staff_names), 1)

            for i, name in enumerate(staff_names):
                offset = (i - len(staff_names) / 2 + 0.5) * width
                bars = ax1.bar(x + offset, books_data[name], width * 0.9,
                              label=name, color=colors[i % len(colors)], alpha=0.85,
                              edgecolor='none', zorder=3)
                # Thêm số trên đầu cột nếu > 0
                for bar, val in zip(bars, books_data[name]):
                    if val > 0:
                        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.2,
                                str(int(val)), ha='center', va='bottom',
                                fontsize=7, color=text_color)

            ax1.set_xticks(x)
            ax1.set_xticklabels(month_labels, color=text_color, fontsize=9)
            ax1.tick_params(axis='y', colors=text_color, labelsize=9)
            ax1.set_ylabel('Số sách (quyển)', color=text_color, fontsize=10)
            ax1.grid(axis='y', color=grid_color, alpha=0.3, zorder=0)
            for spine in ax1.spines.values():
                spine.set_color(grid_color)
            ax1.legend(fontsize=8, loc='upper left', facecolor=bg_color,
                      edgecolor=grid_color, labelcolor=text_color)

            # --- Biểu đồ 2: Doanh thu (Line Chart) ---
            ax2 = self.fig.add_subplot(122)
            ax2.set_facecolor(bg_color)
            ax2.set_title('Doanh thu theo tháng', color=text_color, fontsize=12, fontweight='bold', pad=10)

            for i, name in enumerate(staff_names):
                color = colors[i % len(colors)]
                ax2.plot(x, revenue_data[name], marker='o', markersize=5,
                        linewidth=2, label=name, color=color, alpha=0.9, zorder=3)
                # Highlight điểm có giá trị > 0
                for xi, val in zip(x, revenue_data[name]):
                    if val > 0:
                        ax2.annotate(f'{val / 1000:.0f}k', (xi, val),
                                   textcoords="offset points", xytext=(0, 8),
                                   ha='center', fontsize=7, color=color)

            ax2.set_xticks(x)
            ax2.set_xticklabels(month_labels, color=text_color, fontsize=9)
            ax2.tick_params(axis='y', colors=text_color, labelsize=9)
            ax2.set_ylabel('Doanh thu (đ)', color=text_color, fontsize=10)
            ax2.grid(axis='y', color=grid_color, alpha=0.3, zorder=0)
            for spine in ax2.spines.values():
                spine.set_color(grid_color)
            ax2.legend(fontsize=8, loc='upper left', facecolor=bg_color,
                      edgecolor=grid_color, labelcolor=text_color)

        self.fig.tight_layout(pad=2)

        # Embed vào Tkinter
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.charts_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew", padx=5, pady=5)