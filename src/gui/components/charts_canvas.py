"""Pure-Tkinter Canvas visualizations: Weekly Code Churn Bar Chart & 7x24 Activity Heatmap."""

from __future__ import annotations

import tkinter as tk
from typing import Any

from src.core.heatmap_builder import DAY_NAMES
from src.gui.styles import FONTS, PALETTE
from src.models.git_models import HeatmapData, RepoMetrics, WeeklyChurnBucket


class _CanvasTooltip:
    """Lightweight floating tooltip attached to a Tkinter Canvas."""

    def __init__(self, widget: tk.Widget) -> None:
        self._widget = widget
        self._win: tk.Toplevel | None = None
        self._label: tk.Label | None = None

    def show(self, x_root: int, y_root: int, text: str) -> None:
        if self._win is None:
            self._win = tk.Toplevel(self._widget)
            self._win.wm_overrideredirect(True)
            self._win.attributes("-topmost", True)
            self._win.configure(bg=PALETTE["border"], padx=1, pady=1)
            self._label = tk.Label(
                self._win,
                text=text,
                bg=PALETTE["bg_canvas"],
                fg=PALETTE["text_primary"],
                font=FONTS["mono_small"],
                justify="left",
                padx=8,
                pady=5,
            )
            self._label.pack()
        elif self._label is not None:
            self._label.configure(text=text)

        self._win.wm_geometry(f"+{x_root + 14}+{y_root + 14}")
        self._win.deiconify()

    def hide(self) -> None:
        if self._win is not None:
            self._win.withdraw()


class WeeklyChurnChart(tk.Frame):
    """Pure-Tkinter Canvas rendering weekly insertions (+), deletions (-), and net growth."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(
            parent,
            bg=PALETTE["bg_surface"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
        )
        self._buckets: list[WeeklyChurnBucket] = []
        self._bar_hitboxes: list[tuple[float, float, float, float, WeeklyChurnBucket]] = []

        header = tk.Frame(self, bg=PALETTE["bg_surface"], padx=12, pady=8)
        header.pack(fill="x")

        tk.Label(
            header,
            text="WEEKLY CODE CHURN & NET GROWTH",
            bg=PALETTE["bg_surface"],
            fg=PALETTE["text_primary"],
            font=FONTS["section"],
        ).pack(side="left")

        legend = tk.Frame(header, bg=PALETTE["bg_surface"])
        legend.pack(side="right")
        self._legend_dot(legend, PALETTE["emerald"], "+Insertions")
        self._legend_dot(legend, PALETTE["crimson"], "-Deletions")
        self._legend_dot(legend, PALETTE["amber"], "Commits")

        self.canvas = tk.Canvas(
            self,
            bg=PALETTE["bg_surface"],
            highlightthickness=0,
            height=225,
        )
        self.canvas.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self._tooltip = _CanvasTooltip(self.canvas)

        self.canvas.bind("<Configure>", lambda _e: self._redraw())
        self.canvas.bind("<Motion>", self._on_motion)
        self.canvas.bind("<Leave>", lambda _e: self._tooltip.hide())

    def _legend_dot(self, parent: tk.Widget, color: str, label: str) -> None:
        box = tk.Frame(parent, bg=PALETTE["bg_surface"])
        box.pack(side="left", padx=(10, 0))
        tk.Frame(box, bg=color, width=9, height=9).pack(side="left", padx=(0, 4))
        tk.Label(
            box,
            text=label,
            bg=PALETTE["bg_surface"],
            fg=PALETTE["text_muted"],
            font=FONTS["kpi_sub"],
        ).pack(side="left")

    def set_data(self, buckets: list[WeeklyChurnBucket]) -> None:
        self._buckets = buckets[-16:]
        self._redraw()

    def _redraw(self) -> None:
        c = self.canvas
        c.delete("all")
        self._bar_hitboxes.clear()

        w = max(c.winfo_width(), 320)
        h = max(c.winfo_height(), 180)

        if not self._buckets:
            c.create_text(
                w / 2,
                h / 2,
                text="Open a Git repository or click Demo Repo to view weekly code churn.",
                fill=PALETTE["text_muted"],
                font=FONTS["body"],
            )
            return

        pad_l, pad_r, pad_t, pad_b = 54, 18, 18, 34
        plot_w = max(w - pad_l - pad_r, 60)
        plot_h = max(h - pad_t - pad_b, 60)

        max_churn = max((b.churn for b in self._buckets), default=1)
        max_churn = max(max_churn, 1)
        max_commits = max((b.commits for b in self._buckets), default=1)
        max_commits = max(max_commits, 1)

        # Horizontal grid lines & Y axis labels
        for step in range(5):
            frac = step / 4.0
            y = pad_t + plot_h * (1.0 - frac)
            c.create_line(pad_l, y, w - pad_r, y, fill=PALETTE["border"], dash=(2, 4))
            val = int(round(max_churn * frac))
            c.create_text(
                pad_l - 8,
                y,
                text=f"{val:,}",
                anchor="e",
                fill=PALETTE["text_muted"],
                font=FONTS["mono_small"],
            )

        n = len(self._buckets)
        slot_w = plot_w / n
        bar_w = max(8.0, min(28.0, slot_w * 0.56))
        commit_points: list[tuple[float, float]] = []

        for idx, bucket in enumerate(self._buckets):
            cx = pad_l + slot_w * (idx + 0.5)
            x0 = cx - bar_w / 2
            x1 = cx + bar_w / 2
            y_base = pad_t + plot_h

            ins_h = (bucket.insertions / max_churn) * plot_h
            del_h = (bucket.deletions / max_churn) * plot_h

            # Stacked bar: insertions on bottom (emerald), deletions above (crimson)
            if ins_h > 0:
                c.create_rectangle(
                    x0,
                    y_base - ins_h,
                    x1,
                    y_base,
                    fill=PALETTE["emerald"],
                    outline="",
                )
            if del_h > 0:
                c.create_rectangle(
                    x0,
                    y_base - ins_h - del_h,
                    x1,
                    y_base - ins_h,
                    fill=PALETTE["crimson"],
                    outline="",
                )

            # Commit velocity overlay point
            cy = pad_t + plot_h * (1.0 - (bucket.commits / max_commits) * 0.88)
            commit_points.append((cx, cy))

            # X-axis week label (skip every other label if dense)
            if n <= 8 or idx % 2 == 0 or idx == n - 1:
                short_lbl = bucket.week_label.split("-")[-1]
                c.create_text(
                    cx,
                    y_base + 14,
                    text=short_lbl,
                    fill=PALETTE["text_muted"],
                    font=FONTS["mono_small"],
                )

            self._bar_hitboxes.append((cx - slot_w / 2, pad_t, cx + slot_w / 2, y_base, bucket))

        # Overlay commit count polyline (Amber)
        if len(commit_points) >= 2:
            flat_coords = [coord for pt in commit_points for coord in pt]
            c.create_line(*flat_coords, fill=PALETTE["amber"], width=2, smooth=False)
        for cx, cy in commit_points:
            c.create_oval(
                cx - 3.5,
                cy - 3.5,
                cx + 3.5,
                cy + 3.5,
                fill=PALETTE["amber"],
                outline=PALETTE["bg_surface"],
                width=1,
            )

    def _on_motion(self, event: tk.Event[Any]) -> None:
        for x0, y0, x1, y1, bucket in self._bar_hitboxes:
            if x0 <= event.x <= x1 and y0 <= event.y <= y1:
                tip = (
                    f"{bucket.week_label} (week of {bucket.week_start_date})\n"
                    f"Commits: {bucket.commits:,}  |  Authors: {bucket.authors}\n"
                    f"+{bucket.insertions:,}  /  -{bucket.deletions:,}  (Net {bucket.net_growth:+,})"
                )
                self._tooltip.show(event.x_root, event.y_root, tip)
                return
        self._tooltip.hide()


class ActivityHeatmapCanvas(tk.Frame):
    """Pure-Tkinter Canvas rendering a 7x24 Day-of-Week x Hour-of-Day commit heatmap."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(
            parent,
            bg=PALETTE["bg_surface"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
        )
        self._heatmap: HeatmapData | None = None
        self._cell_hitboxes: list[tuple[float, float, float, float, int, int, int]] = []

        header = tk.Frame(self, bg=PALETTE["bg_surface"], padx=12, pady=8)
        header.pack(fill="x")

        tk.Label(
            header,
            text="7x24 WORK-CADENCE HEATMAP (DAY x HOUR)",
            bg=PALETTE["bg_surface"],
            fg=PALETTE["text_primary"],
            font=FONTS["section"],
        ).pack(side="left")

        legend = tk.Frame(header, bg=PALETTE["bg_surface"])
        legend.pack(side="right")
        tk.Label(
            legend,
            text="Less",
            bg=PALETTE["bg_surface"],
            fg=PALETTE["text_muted"],
            font=FONTS["kpi_sub"],
        ).pack(side="left", padx=(0, 4))
        for key in ("heat_0", "heat_1", "heat_2", "heat_3", "heat_4"):
            tk.Frame(legend, bg=PALETTE[key], width=10, height=10).pack(side="left", padx=1)
        tk.Label(
            legend,
            text="Peak",
            bg=PALETTE["bg_surface"],
            fg=PALETTE["text_muted"],
            font=FONTS["kpi_sub"],
        ).pack(side="left", padx=(4, 0))

        self.canvas = tk.Canvas(
            self,
            bg=PALETTE["bg_surface"],
            highlightthickness=0,
            height=225,
        )
        self.canvas.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self._tooltip = _CanvasTooltip(self.canvas)

        self.canvas.bind("<Configure>", lambda _e: self._redraw())
        self.canvas.bind("<Motion>", self._on_motion)
        self.canvas.bind("<Leave>", lambda _e: self._tooltip.hide())

    def set_data(self, heatmap: HeatmapData) -> None:
        self._heatmap = heatmap
        self._redraw()

    def _color_for_count(self, count: int, max_val: int) -> str:
        if count <= 0 or max_val <= 0:
            return PALETTE["heat_0"]
        ratio = count / max_val
        if ratio >= 0.85:
            return PALETTE["heat_4"]
        if ratio >= 0.55:
            return PALETTE["heat_3"]
        if ratio >= 0.25:
            return PALETTE["heat_2"]
        return PALETTE["heat_1"]

    def _redraw(self) -> None:
        c = self.canvas
        c.delete("all")
        self._cell_hitboxes.clear()

        w = max(c.winfo_width(), 340)
        h = max(c.winfo_height(), 180)

        if self._heatmap is None:
            c.create_text(
                w / 2,
                h / 2,
                text="Commit cadence heatmap will appear after scanning a repository.",
                fill=PALETTE["text_muted"],
                font=FONTS["body"],
            )
            return

        pad_l, pad_r, pad_t, pad_b = 42, 14, 14, 28
        grid_w = max(w - pad_l - pad_r, 120)
        grid_h = max(h - pad_t - pad_b, 90)
        cell_w = grid_w / 24.0
        cell_h = grid_h / 7.0
        gap = 2.0

        max_val = self._heatmap.max_cell_value

        for row in range(7):
            y_center = pad_t + (row + 0.5) * cell_h
            c.create_text(
                pad_l - 8,
                y_center,
                text=DAY_NAMES[row],
                anchor="e",
                fill=PALETTE["text_secondary"],
                font=FONTS["mono_small"],
            )
            for col in range(24):
                count = self._heatmap.matrix[row][col]
                x0 = pad_l + col * cell_w + gap
                y0 = pad_t + row * cell_h + gap
                x1 = pad_l + (col + 1) * cell_w - gap
                y1 = pad_t + (row + 1) * cell_h - gap
                fill = self._color_for_count(count, max_val)
                c.create_rectangle(x0, y0, x1, y1, fill=fill, outline=PALETTE["bg_canvas"], width=1)
                self._cell_hitboxes.append((x0, y0, x1, y1, row, col, count))

        # Hour axis ticks every 3 hours
        for hour in range(0, 24, 3):
            cx = pad_l + (hour + 0.5) * cell_w
            c.create_text(
                cx,
                pad_t + grid_h + 13,
                text=f"{hour:02d}h",
                fill=PALETTE["text_muted"],
                font=FONTS["mono_small"],
            )

    def _on_motion(self, event: tk.Event[Any]) -> None:
        for x0, y0, x1, y1, row, col, count in self._cell_hitboxes:
            if x0 <= event.x <= x1 and y0 <= event.y <= y1:
                plural = "commit" if count == 1 else "commits"
                tip = f"{DAY_NAMES[row]} @ {col:02d}:00 - {col:02d}:59\n{count:,} {plural}"
                self._tooltip.show(event.x_root, event.y_root, tip)
                return
        self._tooltip.hide()


class ChartsPanel(tk.Frame):
    """Side-by-side container holding Weekly Churn Bar Chart and 7x24 Activity Heatmap."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=PALETTE["bg_canvas"])
        self.columnconfigure(0, weight=1, uniform="charts")
        self.columnconfigure(1, weight=1, uniform="charts")
        self.rowconfigure(0, weight=1)

        self.churn_chart = WeeklyChurnChart(self)
        self.churn_chart.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        self.heatmap_canvas = ActivityHeatmapCanvas(self)
        self.heatmap_canvas.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

    def update_metrics(self, metrics: RepoMetrics) -> None:
        self.churn_chart.set_data(metrics.weekly_buckets)
        self.heatmap_canvas.set_data(metrics.heatmap)
