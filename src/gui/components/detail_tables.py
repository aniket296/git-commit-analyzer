"""Tabbed Engineering Detail Inspector: Contributor Leaderboard, File Hotspots & Commit Log."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from src.gui.styles import FONTS, PALETTE
from src.models.git_models import CommitRecord, RepoMetrics


def _attach_sort(tree: ttk.Treeview, col: str, numeric: bool = False) -> None:
    """Bind click-to-sort header behavior on a Treeview column."""
    reverse = False

    def _sort() -> None:
        nonlocal reverse
        items = [(tree.set(k, col), k) for k in tree.get_children("")]
        if numeric:
            def _parse_num(val: str) -> float:
                cleaned = val.replace(",", "").replace("+", "").replace("%", "").replace("d", "").strip()
                try:
                    return float(cleaned)
                except ValueError:
                    return 0.0

            items.sort(key=lambda t: _parse_num(t[0]), reverse=reverse)
        else:
            items.sort(key=lambda t: t[0].lower(), reverse=reverse)

        for idx, (_, item_id) in enumerate(items):
            tree.move(item_id, "", idx)
        reverse = not reverse

    tree.heading(col, command=_sort)


class DetailTablesNotebook(tk.Frame):
    """Tabbed inspector for Contributors, File Hotspots, and Searchable Commit History."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(
            parent,
            bg=PALETTE["bg_surface"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
        )
        self._all_commits: list[CommitRecord] = []

        self.notebook = ttk.Notebook(self, style="Studio.TNotebook")
        self.notebook.pack(fill="both", expand=True)

        self._build_contributors_tab()
        self._build_hotspots_tab()
        self._build_commits_tab()

    def _create_tree(
        self,
        parent: tk.Widget,
        columns: list[tuple[str, str, int, str, bool]],
    ) -> ttk.Treeview:
        container = tk.Frame(parent, bg=PALETTE["bg_surface"])
        container.pack(fill="both", expand=True)

        col_ids = [c[0] for c in columns]
        tree = ttk.Treeview(
            container,
            columns=col_ids,
            show="headings",
            style="Studio.Treeview",
            selectmode="browse",
        )
        vsb = ttk.Scrollbar(container, orient="vertical", command=tree.yview, style="Studio.Vertical.TScrollbar")
        tree.configure(yscrollcommand=vsb.set)

        tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        for col_id, heading, width, anchor, is_numeric in columns:
            tree.heading(col_id, text=heading, anchor=anchor)
            tree.column(col_id, width=width, minwidth=max(50, width // 2), anchor=anchor, stretch=(col_id in {"path", "subject", "author"}))
            _attach_sort(tree, col_id, numeric=is_numeric)

        tree.tag_configure("odd", background=PALETTE["bg_surface_alt"])
        tree.tag_configure("even", background=PALETTE["bg_surface"])
        tree.tag_configure("risk_high", background="#2B1620", foreground=PALETTE["crimson"])
        tree.tag_configure("risk_medium", background="#2B2214", foreground=PALETTE["amber"])
        tree.tag_configure("risk_low", background=PALETTE["bg_surface"], foreground=PALETTE["text_primary"])
        tree.tag_configure("merge_row", foreground=PALETTE["text_muted"])
        tree.tag_configure("bugfix_row", foreground=PALETTE["amber"])
        return tree

    def _build_contributors_tab(self) -> None:
        tab = tk.Frame(self.notebook, bg=PALETTE["bg_surface"])
        self.notebook.add(tab, text="  Contributor Leaderboard  ")

        cols = [
            ("author", "AUTHOR", 180, "w", False),
            ("email", "EMAIL", 210, "w", False),
            ("commits", "COMMITS", 80, "e", True),
            ("share", "SHARE %", 80, "e", True),
            ("insertions", "+ADDED", 90, "e", True),
            ("deletions", "-DELETED", 90, "e", True),
            ("churn", "CHURN", 90, "e", True),
            ("net", "NET", 90, "e", True),
            ("bugfixes", "BUGFIXES", 80, "e", True),
            ("streak", "STREAK", 75, "e", True),
        ]
        self.contributors_tree = self._create_tree(tab, cols)

    def _build_hotspots_tab(self) -> None:
        tab = tk.Frame(self.notebook, bg=PALETTE["bg_surface"])
        self.notebook.add(tab, text="  File Hotspots (Risk)  ")

        cols = [
            ("risk", "RISK", 80, "center", False),
            ("score", "SCORE", 90, "e", True),
            ("path", "FILE PATH", 360, "w", False),
            ("touches", "TOUCHES", 80, "e", True),
            ("churn", "CHURN", 90, "e", True),
            ("insertions", "+ADDED", 80, "e", True),
            ("deletions", "-DELETED", 80, "e", True),
            ("bugfix_pct", "BUGFIX %", 85, "e", True),
            ("authors", "AUTHORS", 80, "e", True),
            ("modified", "LAST MODIFIED", 120, "center", False),
        ]
        self.hotspots_tree = self._create_tree(tab, cols)

    def _build_commits_tab(self) -> None:
        tab = tk.Frame(self.notebook, bg=PALETTE["bg_surface"])
        self.notebook.add(tab, text="  Commit History Log  ")

        search_bar = tk.Frame(tab, bg=PALETTE["bg_surface"], padx=10, pady=6)
        search_bar.pack(fill="x")

        tk.Label(
            search_bar,
            text="FILTER COMMITS:",
            bg=PALETTE["bg_surface"],
            fg=PALETTE["text_muted"],
            font=FONTS["kpi_label"],
        ).pack(side="left", padx=(0, 8))

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_args: self._render_commits())
        search_entry = ttk.Entry(
            search_bar,
            textvariable=self.search_var,
            width=40,
            style="Studio.TEntry",
        )
        search_entry.pack(side="left")

        self.commit_count_lbl = tk.Label(
            search_bar,
            text="0 commits shown",
            bg=PALETTE["bg_surface"],
            fg=PALETTE["text_muted"],
            font=FONTS["kpi_sub"],
        )
        self.commit_count_lbl.pack(side="right")

        cols = [
            ("hash", "HASH", 85, "center", False),
            ("date", "DATE", 140, "center", False),
            ("author", "AUTHOR", 150, "w", False),
            ("files", "FILES", 60, "e", True),
            ("insertions", "+ADD", 75, "e", True),
            ("deletions", "-DEL", 75, "e", True),
            ("flags", "TAGS / FLAGS", 110, "center", False),
            ("subject", "COMMIT SUBJECT", 420, "w", False),
        ]
        self.commits_tree = self._create_tree(tab, cols)

    def update_metrics(self, metrics: RepoMetrics) -> None:
        # 1. Contributors
        self.contributors_tree.delete(*self.contributors_tree.get_children())
        for idx, author in enumerate(metrics.authors):
            tag = "even" if idx % 2 == 0 else "odd"
            self.contributors_tree.insert(
                "",
                "end",
                tags=(tag,),
                values=(
                    author.author_name,
                    author.author_email,
                    f"{author.commits:,}",
                    f"{author.commit_share_pct:.1f}%",
                    f"+{author.insertions:,}",
                    f"-{author.deletions:,}",
                    f"{author.churn:,}",
                    f"{author.net_growth:+,}",
                    f"{author.bugfix_commits:,}",
                    f"{author.longest_streak_days}d",
                ),
            )

        # 2. File Hotspots
        self.hotspots_tree.delete(*self.hotspots_tree.get_children())
        for hs in metrics.hotspots:
            tag = f"risk_{hs.risk_level.lower()}"
            mod_str = hs.last_modified.strftime("%Y-%m-%d") if hs.last_modified else "—"
            self.hotspots_tree.insert(
                "",
                "end",
                tags=(tag,),
                values=(
                    hs.risk_level.upper(),
                    f"{hs.risk_score:,}",
                    hs.path,
                    f"{hs.touch_count:,}",
                    f"{hs.churn:,}",
                    f"+{hs.insertions:,}",
                    f"-{hs.deletions:,}",
                    f"{hs.bugfix_ratio_pct:.1f}%",
                    f"{hs.unique_authors}",
                    mod_str,
                ),
            )

        # 3. Commits
        self._all_commits = metrics.commits
        self._render_commits()

        # Update tab counts
        self.notebook.tab(0, text=f"  Contributor Leaderboard ({len(metrics.authors)})  ")
        self.notebook.tab(1, text=f"  File Hotspots ({len(metrics.hotspots)})  ")
        self.notebook.tab(2, text=f"  Commit History ({len(metrics.commits)})  ")

    def _render_commits(self) -> None:
        query = self.search_var.get().strip().lower()
        self.commits_tree.delete(*self.commits_tree.get_children())

        shown = 0
        # Cap rendered rows at 2000 for instant UI responsiveness
        limit = 2000
        for idx, commit in enumerate(self._all_commits):
            if query:
                haystack = f"{commit.short_hash} {commit.author_name} {commit.subject}".lower()
                if query not in haystack:
                    continue
            if shown >= limit:
                break

            flags: list[str] = []
            if commit.is_merge:
                flags.append("MERGE")
            if commit.is_bugfix:
                flags.append("FIX")
            if commit.refs:
                flags.append(commit.refs[0][:16])

            tag = "merge_row" if commit.is_merge else ("bugfix_row" if commit.is_bugfix else ("even" if idx % 2 == 0 else "odd"))
            self.commits_tree.insert(
                "",
                "end",
                tags=(tag,),
                values=(
                    commit.short_hash,
                    commit.timestamp.strftime("%Y-%m-%d %H:%M"),
                    commit.author_name,
                    f"{commit.files_changed}",
                    f"+{commit.insertions:,}",
                    f"-{commit.deletions:,}",
                    " | ".join(flags) if flags else "—",
                    commit.subject,
                ),
            )
            shown += 1

        total = len(self._all_commits)
        suffix = f" (capped at {limit:,})" if shown >= limit and total > limit else ""
        self.commit_count_lbl.configure(text=f"{shown:,} of {total:,} commits shown{suffix}")
