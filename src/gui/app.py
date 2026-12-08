"""Main Windows Tkinter Analytics Studio, background repo scanner, and export coordinator."""

from __future__ import annotations

import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

from src import __app_name__, __version__
from src.core.git_parser import GitParserError, parse_git_commits
from src.core.metrics_engine import compute_repo_metrics
from src.core.report_exporter import (
    export_contributors_csv,
    export_hotspots_csv,
    export_markdown_report,
    export_metrics_json,
)
from src.gui.components.charts_canvas import ChartsPanel
from src.gui.components.detail_tables import DetailTablesNotebook
from src.gui.components.kpi_strip import KpiStrip
from src.gui.components.toolbar import StudioToolbar
from src.gui.styles import (
    FONTS,
    PALETTE,
    apply_studio_theme,
    apply_windows_dark_titlebar,
    enable_windows_dpi_awareness,
)
from src.models.git_models import RepoMetrics
from src.utils.config import AppConfig, load_config, load_recent_repos, save_recent_repo
from src.utils.logger import StatusDispatcher, setup_logger
from src.utils.repo_seeder import seed_demo_repository


def _resolve_asset_path(relative_path: str) -> Path:
    """Resolve bundled asset paths both in dev mode and inside PyInstaller _MEIPASS."""
    if hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS")) / relative_path
    return Path(__file__).resolve().parents[2] / relative_path


class GitCommitAnalyzerApp(tk.Tk):
    """Native Windows Desktop Studio for Local Git Commit Analytics."""

    def __init__(self, *, initial_repo: str | Path | None = None, config: AppConfig | None = None) -> None:
        super().__init__()
        self.config_data = config or load_config()
        self.logger = setup_logger(log_dir=self.config_data.logs_dir, level=self.config_data.log_level)
        self.status_bus = StatusDispatcher()
        self._result_queue: queue.Queue[tuple[str, object]] = queue.Queue()

        self._current_repo: Path | None = None
        self._current_metrics: RepoMetrics | None = None
        self._known_authors: list[str] = []
        self._scan_generation: int = 0

        self.title(f"{__app_name__} v{__version__}")
        self.geometry(f"{self.config_data.window_width}x{self.config_data.window_height}")
        self.minsize(1120, 720)

        self._apply_icon()
        apply_studio_theme(self)
        apply_windows_dark_titlebar(self)

        self._build_layout()
        self.after(80, self._poll_background_queues)

        # Auto-load initial repo or most recent repo if available
        if initial_repo:
            self.after(150, lambda: self.open_repository(Path(initial_repo)))
        else:
            recent = load_recent_repos(self.config_data)
            if recent:
                self.after(150, lambda: self.open_repository(Path(recent[0])))

    def _apply_icon(self) -> None:
        icon_path = _resolve_asset_path("assets/app_icon.ico")
        if icon_path.is_file():
            try:
                self.iconbitmap(default=str(icon_path))
            except tk.TclError:
                pass

    def _build_layout(self) -> None:
        container = tk.Frame(self, bg=PALETTE["bg_canvas"], padx=14, pady=12)
        container.pack(fill="both", expand=True)

        # 1. Top Toolbar
        self.toolbar = StudioToolbar(
            container,
            on_open_repo=self._on_browse_repo,
            on_demo_repo=self._on_load_demo_repo,
            on_filter_changed=self._on_filter_changed,
            on_export_contributors=self._on_export_contributors,
            on_export_hotspots=self._on_export_hotspots,
            on_export_markdown=self._on_export_markdown,
            on_export_json=self._on_export_json,
        )
        self.toolbar.pack(fill="x", pady=(0, 12))

        # 2. 5-Card KPI Strip
        self.kpi_strip = KpiStrip(container)
        self.kpi_strip.pack(fill="x", pady=(0, 12))

        # 3. Pure-Tkinter Charts Row (Weekly Churn + 7x24 Heatmap)
        self.charts_panel = ChartsPanel(container)
        self.charts_panel.pack(fill="x", pady=(0, 12))

        # 4. Tabbed Detail Tables (Contributors, File Hotspots, Commit History)
        self.detail_tables = DetailTablesNotebook(container)
        self.detail_tables.pack(fill="both", expand=True)

        # 5. Bottom Status Bar
        status_bar = tk.Frame(
            self,
            bg=PALETTE["bg_surface"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
            padx=14,
            pady=5,
        )
        status_bar.pack(fill="x", side="bottom")

        self.status_lbl = tk.Label(
            status_bar,
            text="Ready — Open a local Git repository or click Demo Repo to begin.",
            bg=PALETTE["bg_surface"],
            fg=PALETTE["text_secondary"],
            font=FONTS["subtitle"],
            anchor="w",
        )
        self.status_lbl.pack(side="left", fill="x", expand=True)

        tk.Label(
            status_bar,
            text=f"Offline Git Engine  •  v{__version__}",
            bg=PALETTE["bg_surface"],
            fg=PALETTE["text_muted"],
            font=FONTS["mono_small"],
        ).pack(side="right")

    def _set_status(self, message: str, level: str = "info") -> None:
        color = {
            "info": PALETTE["text_secondary"],
            "success": PALETTE["emerald"],
            "warning": PALETTE["amber"],
            "error": PALETTE["crimson"],
        }.get(level, PALETTE["text_secondary"])
        self.status_lbl.configure(text=message, fg=color)

    def _on_browse_repo(self) -> None:
        selected = filedialog.askdirectory(title="Select Local Git Repository")
        if selected:
            self.open_repository(Path(selected))

    def _on_load_demo_repo(self) -> None:
        self.toolbar.set_busy(True)
        self._set_status("Generating synthetic multi-author demo Git repository...", "warning")

        def _worker() -> None:
            try:
                demo_path = seed_demo_repository(self.config_data.demo_repo_dir, overwrite=True)
                self._result_queue.put(("demo_ready", demo_path))
            except Exception as exc:
                self.logger.exception("Demo repo generation failed")
                self._result_queue.put(("error", f"Failed to create demo repository: {exc}"))

        threading.Thread(target=_worker, daemon=True).start()

    def open_repository(self, repo_path: Path) -> None:
        self._current_repo = repo_path.resolve()
        # Reset branch & author selectors when opening a new repository
        self.toolbar.branch_var.set("Current Branch")
        self.toolbar.author_var.set("All Authors")
        self._known_authors = []
        self._trigger_scan(refresh_authors=True)

    def _on_filter_changed(self) -> None:
        if self._current_repo is not None:
            self._trigger_scan(refresh_authors=False)

    def _trigger_scan(self, *, refresh_authors: bool) -> None:
        if self._current_repo is None:
            return

        self._scan_generation += 1
        gen = self._scan_generation
        repo_path = self._current_repo
        filters = self.toolbar.get_filters()

        self.toolbar.set_busy(True)
        self.status_bus.post(f"Scanning {repo_path.name} with git log --numstat...", "warning")

        def _worker() -> None:
            try:
                metadata, commits = parse_git_commits(
                    repo_path,
                    since=filters["since"],  # type: ignore[arg-type]
                    author=filters["author"],  # type: ignore[arg-type]
                    branch=filters["branch"],  # type: ignore[arg-type]
                    max_commits=self.config_data.max_commits,
                    include_merges=bool(filters["include_merges"]),
                )
                metrics = compute_repo_metrics(
                    metadata,
                    commits,
                    high_risk_threshold=self.config_data.hotspot_high_risk_threshold,
                    medium_risk_threshold=self.config_data.hotspot_medium_risk_threshold,
                    bus_factor_threshold=self.config_data.bus_factor_threshold,
                )
                save_recent_repo(self.config_data, metadata.repo_path)
                self._result_queue.put(("metrics", (gen, metrics, refresh_authors)))
            except GitParserError as exc:
                self._result_queue.put(("error", str(exc)))
            except Exception as exc:
                self.logger.exception("Unexpected error during repository scan")
                self._result_queue.put(("error", f"Scan failed: {exc}"))

        threading.Thread(target=_worker, daemon=True).start()

    def _poll_background_queues(self) -> None:
        self.status_bus.drain(lambda lvl, msg: self._set_status(msg, lvl))

        while True:
            try:
                kind, payload = self._result_queue.get_nowait()
            except queue.Empty:
                break

            if kind == "demo_ready":
                demo_path = payload
                assert isinstance(demo_path, Path)
                self.open_repository(demo_path)
            elif kind == "metrics":
                gen, metrics, refresh_authors = payload  # type: ignore[misc]
                if gen == self._scan_generation:
                    self._apply_metrics(metrics, refresh_authors=refresh_authors)
                    self.toolbar.set_busy(False)
            elif kind == "error":
                self.toolbar.set_busy(False)
                err_msg = str(payload)
                self._set_status(err_msg, "error")
                messagebox.showerror("Repository Error", err_msg, parent=self)

        self.after(80, self._poll_background_queues)

    def _apply_metrics(self, metrics: RepoMetrics, *, refresh_authors: bool) -> None:
        self._current_metrics = metrics
        self.toolbar.set_repo_info(
            metrics.metadata.repo_name,
            metrics.metadata.repo_path,
            metrics.metadata.current_branch,
        )
        self.toolbar.update_branches(metrics.metadata.branches)
        if refresh_authors or not self._known_authors:
            self._known_authors = [a.author_name for a in metrics.authors]
            self.toolbar.update_authors(self._known_authors)

        self.kpi_strip.update_metrics(metrics)
        self.charts_panel.update_metrics(metrics)
        self.detail_tables.update_metrics(metrics)

        self._set_status(
            f"Loaded {metrics.metadata.repo_name}: {metrics.total_commits:,} commits, "
            f"{metrics.unique_authors:,} authors, {len(metrics.hotspots):,} files analyzed.",
            "success",
        )

    def _require_metrics(self) -> RepoMetrics | None:
        if self._current_metrics is None:
            messagebox.showinfo(
                "No Data Loaded",
                "Open a local Git repository or click Demo Repo before exporting.",
                parent=self,
            )
            return None
        return self._current_metrics

    def _on_export_contributors(self) -> None:
        metrics = self._require_metrics()
        if not metrics:
            return
        path = filedialog.asksaveasfilename(
            title="Export Contributor Leaderboard CSV",
            defaultextension=".csv",
            initialfile=f"{metrics.metadata.repo_name}_contributors.csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if path:
            saved = export_contributors_csv(metrics, path)
            self._set_status(f"Exported Contributors CSV to {saved}", "success")

    def _on_export_hotspots(self) -> None:
        metrics = self._require_metrics()
        if not metrics:
            return
        path = filedialog.asksaveasfilename(
            title="Export File Hotspots CSV",
            defaultextension=".csv",
            initialfile=f"{metrics.metadata.repo_name}_hotspots.csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if path:
            saved = export_hotspots_csv(metrics, path)
            self._set_status(f"Exported File Hotspots CSV to {saved}", "success")

    def _on_export_markdown(self) -> None:
        metrics = self._require_metrics()
        if not metrics:
            return
        path = filedialog.asksaveasfilename(
            title="Export Executive Markdown Report",
            defaultextension=".md",
            initialfile=f"{metrics.metadata.repo_name}_report.md",
            filetypes=[("Markdown files", "*.md"), ("All files", "*.*")],
        )
        if path:
            saved = export_markdown_report(metrics, path)
            self._set_status(f"Exported Executive Markdown report to {saved}", "success")

    def _on_export_json(self) -> None:
        metrics = self._require_metrics()
        if not metrics:
            return
        path = filedialog.asksaveasfilename(
            title="Export Full Analytics JSON",
            defaultextension=".json",
            initialfile=f"{metrics.metadata.repo_name}_metrics.json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if path:
            saved = export_metrics_json(metrics, path, include_commits=True)
            self._set_status(f"Exported JSON snapshot to {saved}", "success")


def launch_gui(*, initial_repo: str | Path | None = None, config: AppConfig | None = None) -> int:
    """Launch the High-DPI Windows Tkinter Analytics Studio."""
    enable_windows_dpi_awareness()
    app = GitCommitAnalyzerApp(initial_repo=initial_repo, config=config)
    app.mainloop()
    return 0
