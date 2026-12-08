"""5-Card Engineering KPI Strip: Commits, Code Churn (+/-), Authors, Bus Factor, Peak Cadence."""

from __future__ import annotations

import tkinter as tk

from src.gui.styles import FONTS, PALETTE
from src.models.git_models import RepoMetrics


class _KpiCard(tk.Frame):
    """Elevated Steel-Navy KPI card with colored top accent strip."""

    def __init__(self, parent: tk.Widget, title: str, accent_color: str) -> None:
        super().__init__(
            parent,
            bg=PALETTE["bg_surface"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
        )
        self._accent_bar = tk.Frame(self, bg=accent_color, height=3)
        self._accent_bar.pack(fill="x", side="top")

        body = tk.Frame(self, bg=PALETTE["bg_surface"], padx=14, pady=10)
        body.pack(fill="both", expand=True)

        self.title_lbl = tk.Label(
            body,
            text=title.upper(),
            bg=PALETTE["bg_surface"],
            fg=PALETTE["text_muted"],
            font=FONTS["kpi_label"],
            anchor="w",
        )
        self.title_lbl.pack(fill="x")

        self.value_lbl = tk.Label(
            body,
            text="—",
            bg=PALETTE["bg_surface"],
            fg=PALETTE["text_primary"],
            font=FONTS["kpi_value"],
            anchor="w",
        )
        self.value_lbl.pack(fill="x", pady=(4, 2))

        self.sub_lbl = tk.Label(
            body,
            text="Waiting for repository...",
            bg=PALETTE["bg_surface"],
            fg=PALETTE["text_secondary"],
            font=FONTS["kpi_sub"],
            anchor="w",
        )
        self.sub_lbl.pack(fill="x")

    def update_card(
        self,
        value: str,
        subtitle: str,
        *,
        value_color: str | None = None,
        accent_color: str | None = None,
    ) -> None:
        self.value_lbl.configure(text=value)
        if value_color:
            self.value_lbl.configure(fg=value_color)
        if accent_color:
            self._accent_bar.configure(bg=accent_color)
        self.sub_lbl.configure(text=subtitle)


class KpiStrip(tk.Frame):
    """Horizontal 5-card KPI header bar."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=PALETTE["bg_canvas"])
        for col in range(5):
            self.columnconfigure(col, weight=1, uniform="kpi")

        self.card_commits = _KpiCard(self, "Total Commits", PALETTE["primary"])
        self.card_churn = _KpiCard(self, "Insertions / Deletions", PALETTE["emerald"])
        self.card_authors = _KpiCard(self, "Contributors", PALETTE["primary"])
        self.card_bus = _KpiCard(self, "Bus Factor (>=50%)", PALETTE["amber"])
        self.card_peak = _KpiCard(self, "Peak Coding Slot", PALETTE["amber"])

        cards = [
            self.card_commits,
            self.card_churn,
            self.card_authors,
            self.card_bus,
            self.card_peak,
        ]
        for idx, card in enumerate(cards):
            pad_r = 10 if idx < 4 else 0
            card.grid(row=0, column=idx, sticky="nsew", padx=(0, pad_r))

    def update_metrics(self, metrics: RepoMetrics) -> None:
        if metrics.total_commits == 0:
            self.card_commits.update_card("0", "No commits in active filter")
            self.card_churn.update_card("+0 / -0", "Net: 0 | Churn: 0")
            self.card_authors.update_card("0", "0 active days")
            self.card_bus.update_card("0", "No contributor data")
            self.card_peak.update_card("N/A", "No activity recorded")
            return

        # 1. Total Commits
        self.card_commits.update_card(
            f"{metrics.total_commits:,}",
            f"{metrics.avg_commits_per_week:.1f}/wk  •  Bugfixes: {metrics.bugfix_ratio_pct:.0f}%",
            value_color=PALETTE["text_primary"],
        )

        # 2. Insertions / Deletions
        net_sign = "+" if metrics.net_growth >= 0 else ""
        churn_color = PALETTE["emerald"] if metrics.net_growth >= 0 else PALETTE["crimson"]
        self.card_churn.update_card(
            f"+{metrics.total_insertions:,} / -{metrics.total_deletions:,}",
            f"Churn: {metrics.gross_churn:,}  •  Net: {net_sign}{metrics.net_growth:,}",
            value_color=churn_color,
            accent_color=churn_color,
        )

        # 3. Contributors
        self.card_authors.update_card(
            f"{metrics.unique_authors:,}",
            f"{metrics.active_days:,} active days  •  Max streak: {metrics.longest_streak_days}d",
            value_color=PALETTE["text_primary"],
        )

        # 4. Bus Factor
        bus_color = PALETTE["crimson"] if metrics.bus_factor <= 1 else (
            PALETTE["amber"] if metrics.bus_factor == 2 else PALETTE["emerald"]
        )
        key_names = ", ".join(metrics.bus_factor_authors[:2])
        if len(metrics.bus_factor_authors) > 2:
            key_names += f" +{len(metrics.bus_factor_authors) - 2}"
        self.card_bus.update_card(
            f"{metrics.bus_factor}",
            f"Key: {key_names or 'N/A'}",
            value_color=bus_color,
            accent_color=bus_color,
        )

        # 5. Peak Cadence
        peak_val = f"{metrics.peak_day} {metrics.peak_hour:02d}:00"
        self.card_peak.update_card(
            peak_val,
            f"Peak slot: {metrics.heatmap.peak_count} commits  •  Merges: {metrics.merge_commits}",
            value_color=PALETTE["amber"],
        )
