"""Top Studio Toolbar: Open Repo, Date Range, Branch/Author Filter, Demo Repo & Export."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable

from src.gui.styles import FONTS, PALETTE

DATE_RANGE_OPTIONS = [
    ("All Time", "all"),
    ("Last 7 Days", "7d"),
    ("Last 30 Days", "30d"),
    ("Last 90 Days", "90d"),
    ("Last 180 Days", "180d"),
    ("Last 1 Year", "1y"),
]
DATE_LABEL_TO_CODE = dict(DATE_RANGE_OPTIONS)


class StudioToolbar(tk.Frame):
    """Top command and filter bar for the Git Commit Analyzer studio."""

    def __init__(
        self,
        parent: tk.Widget,
        *,
        on_open_repo: Callable[[], None],
        on_demo_repo: Callable[[], None],
        on_filter_changed: Callable[[], None],
        on_export_contributors: Callable[[], None],
        on_export_hotspots: Callable[[], None],
        on_export_markdown: Callable[[], None],
        on_export_json: Callable[[], None],
    ) -> None:
        super().__init__(
            parent,
            bg=PALETTE["bg_surface"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
            padx=14,
            pady=10,
        )
        self._on_filter_changed = on_filter_changed

        # Row 1: Brand + Active Repo Path + Primary Actions
        top_row = tk.Frame(self, bg=PALETTE["bg_surface"])
        top_row.pack(fill="x")

        brand_frame = tk.Frame(top_row, bg=PALETTE["bg_surface"])
        brand_frame.pack(side="left")

        tk.Label(
            brand_frame,
            text="GIT COMMIT ANALYZER",
            bg=PALETTE["bg_surface"],
            fg=PALETTE["primary"],
            font=FONTS["title"],
        ).pack(side="left")

        tk.Label(
            brand_frame,
            text="  |  ",
            bg=PALETTE["bg_surface"],
            fg=PALETTE["border"],
            font=FONTS["title"],
        ).pack(side="left")

        self.repo_label = tk.Label(
            brand_frame,
            text="No repository loaded",
            bg=PALETTE["bg_surface"],
            fg=PALETTE["text_secondary"],
            font=FONTS["mono"],
        )
        self.repo_label.pack(side="left")

        actions_frame = tk.Frame(top_row, bg=PALETTE["bg_surface"])
        actions_frame.pack(side="right")

        self.open_btn = ttk.Button(
            actions_frame,
            text="Open Repository",
            style="Primary.TButton",
            command=on_open_repo,
        )
        self.open_btn.pack(side="left", padx=(0, 8))

        self.demo_btn = ttk.Button(
            actions_frame,
            text="Demo Repo",
            style="Amber.TButton",
            command=on_demo_repo,
        )
        self.demo_btn.pack(side="left", padx=(0, 8))

        # Export Menubutton
        self.export_btn = ttk.Button(
            actions_frame,
            text="Export Report ▾",
            style="Secondary.TButton",
            command=self._show_export_menu,
        )
        self.export_btn.pack(side="left")

        self._export_menu = tk.Menu(
            self,
            tearoff=0,
            bg=PALETTE["bg_surface"],
            fg=PALETTE["text_primary"],
            activebackground=PALETTE["primary"],
            activeforeground=PALETTE["text_primary"],
            borderwidth=1,
        )
        self._export_menu.add_command(label="Executive Markdown Report (.md)", command=on_export_markdown)
        self._export_menu.add_command(label="Contributor Leaderboard (.csv)", command=on_export_contributors)
        self._export_menu.add_command(label="File Hotspots Risk Table (.csv)", command=on_export_hotspots)
        self._export_menu.add_separator()
        self._export_menu.add_command(label="Full Analytics Snapshot (.json)", command=on_export_json)

        # Row 2: Live Filter Strip
        filter_row = tk.Frame(self, bg=PALETTE["bg_surface"])
        filter_row.pack(fill="x", pady=(10, 0))

        self.date_var = tk.StringVar(value="All Time")
        self.branch_var = tk.StringVar(value="Current Branch")
        self.author_var = tk.StringVar(value="All Authors")
        self.include_merges_var = tk.BooleanVar(value=True)

        self._add_filter_combo(
            filter_row,
            label="DATE WINDOW",
            variable=self.date_var,
            values=[label for label, _ in DATE_RANGE_OPTIONS],
            width=15,
        )
        self._branch_combo = self._add_filter_combo(
            filter_row,
            label="BRANCH",
            variable=self.branch_var,
            values=["Current Branch", "All Branches"],
            width=22,
        )
        self._author_combo = self._add_filter_combo(
            filter_row,
            label="AUTHOR",
            variable=self.author_var,
            values=["All Authors"],
            width=24,
        )

        ttk.Checkbutton(
            filter_row,
            text="Include Merges",
            variable=self.include_merges_var,
            style="Studio.TCheckbutton",
            command=self._on_filter_changed,
        ).pack(side="left", padx=(14, 12))

        self.refresh_btn = ttk.Button(
            filter_row,
            text="Refresh",
            style="Secondary.TButton",
            command=self._on_filter_changed,
        )
        self.refresh_btn.pack(side="right")

    def _add_filter_combo(
        self,
        parent: tk.Widget,
        *,
        label: str,
        variable: tk.StringVar,
        values: list[str],
        width: int,
    ) -> ttk.Combobox:
        wrapper = tk.Frame(parent, bg=PALETTE["bg_surface"])
        wrapper.pack(side="left", padx=(0, 14))
        tk.Label(
            wrapper,
            text=label,
            bg=PALETTE["bg_surface"],
            fg=PALETTE["text_muted"],
            font=FONTS["kpi_label"],
        ).pack(side="left", padx=(0, 6))
        combo = ttk.Combobox(
            wrapper,
            textvariable=variable,
            values=values,
            state="readonly",
            width=width,
            style="Studio.TCombobox",
        )
        combo.pack(side="left")
        combo.bind("<<ComboboxSelected>>", lambda _e: self._on_filter_changed())
        return combo

    def _show_export_menu(self) -> None:
        x = self.export_btn.winfo_rootx()
        y = self.export_btn.winfo_rooty() + self.export_btn.winfo_height()
        self._export_menu.tk_popup(x, y)

    def set_repo_info(self, repo_name: str, repo_path: str, current_branch: str) -> None:
        display = f"{repo_name} ({current_branch})  —  {repo_path}"
        if len(display) > 90:
            display = f"{repo_name} ({current_branch})  —  ...{repo_path[-55:]}"
        self.repo_label.configure(text=display, fg=PALETTE["text_primary"])

    def update_branches(self, branches: list[str]) -> None:
        values = ["Current Branch", "All Branches", *branches]
        self._branch_combo.configure(values=values)
        if self.branch_var.get() not in values:
            self.branch_var.set("Current Branch")

    def update_authors(self, author_names: list[str]) -> None:
        values = ["All Authors", *author_names]
        self._author_combo.configure(values=values)
        if self.author_var.get() not in values:
            self.author_var.set("All Authors")

    def get_filters(self) -> dict[str, object]:
        since = DATE_LABEL_TO_CODE.get(self.date_var.get(), "all")
        branch_raw = self.branch_var.get()
        branch: str | None = None
        if branch_raw == "All Branches":
            branch = "all"
        elif branch_raw != "Current Branch":
            branch = branch_raw

        author_raw = self.author_var.get()
        author = None if author_raw == "All Authors" else author_raw

        return {
            "since": None if since == "all" else since,
            "branch": branch,
            "author": author,
            "include_merges": bool(self.include_merges_var.get()),
        }

    def set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        self.open_btn.configure(state=state)
        self.demo_btn.configure(state=state)
        self.refresh_btn.configure(state=state)
        self.export_btn.configure(state=state)
