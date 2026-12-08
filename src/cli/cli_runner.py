"""Headless CLI runner producing ASCII analytics tables and JSON/CSV/Markdown exports."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TextIO

from src.core.git_parser import GitParserError, parse_git_commits
from src.core.metrics_engine import compute_repo_metrics
from src.core.report_exporter import (
    export_contributors_csv,
    export_hotspots_csv,
    export_markdown_report,
    export_metrics_json,
)
from src.models.git_models import RepoMetrics
from src.utils.config import AppConfig, load_config


def _format_table(headers: list[str], rows: list[list[str]], alignments: list[str] | None = None) -> str:
    """Render a clean ASCII box-bordered table."""
    aligns = alignments or ["<"] * len(headers)
    widths = [len(h) for h in headers]
    for row in rows:
        for idx, cell in enumerate(row):
            if idx < len(widths):
                widths[idx] = max(widths[idx], len(cell))

    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    header_line = "| " + " | ".join(f"{h:{aligns[i]}{widths[i]}}" for i, h in enumerate(headers)) + " |"

    out = [sep, header_line, sep]
    for row in rows:
        padded = [
            f"{(row[i] if i < len(row) else ''):{aligns[i]}{widths[i]}}"
            for i in range(len(headers))
        ]
        out.append("| " + " | ".join(padded) + " |")
    out.append(sep)
    return "\n".join(out)


def render_cli_summary(metrics: RepoMetrics, *, top_n: int = 10) -> str:
    """Format a complete terminal analytics report for RepoMetrics."""
    lines: list[str] = []
    title = f"LOCAL GIT COMMIT ANALYZER  |  {metrics.metadata.repo_name}"
    bar = "=" * max(len(title) + 4, 72)
    lines.append(bar)
    lines.append(f"  {title}")
    lines.append(f"  Path: {metrics.metadata.repo_path}  |  Branch: {metrics.metadata.current_branch}")
    lines.append(bar)
    lines.append("")

    bus_list = ", ".join(metrics.bus_factor_authors) if metrics.bus_factor_authors else "N/A"
    peak_label = f"{metrics.peak_day} @ {metrics.peak_hour:02d}:00" if metrics.total_commits else "N/A"

    kpi_rows = [
        ["Total Commits", f"{metrics.total_commits:,}", "Unique Authors", f"{metrics.unique_authors:,}"],
        ["Insertions (+)", f"+{metrics.total_insertions:,}", "Bus Factor (>=50%)", f"{metrics.bus_factor} ({bus_list})"],
        ["Deletions (-)", f"-{metrics.total_deletions:,}", "Bug-Fix Ratio", f"{metrics.bugfix_ratio_pct:.1f}% ({metrics.bugfix_commits})"],
        ["Gross Churn", f"{metrics.gross_churn:,}", "Active Days / Streak", f"{metrics.active_days}d / {metrics.longest_streak_days}d max"],
        ["Net Growth", f"{metrics.net_growth:+,}", "Peak Cadence", peak_label],
        ["Avg Velocity", f"{metrics.avg_commits_per_week:.1f}/wk", "Merge Commits", f"{metrics.merge_commits:,}"],
    ]
    lines.append("[ ENGINEERING KPI SUMMARY ]")
    lines.append(_format_table(["Metric", "Value", "Metric", "Value"], kpi_rows, ["<", ">", "<", ">"]))
    lines.append("")

    if metrics.authors:
        lines.append(f"[ TOP {min(top_n, len(metrics.authors))} CONTRIBUTORS ]")
        author_rows = [
            [
                str(idx),
                a.author_name[:28],
                f"{a.commits:,}",
                f"{a.commit_share_pct:.1f}%",
                f"+{a.insertions:,}",
                f"-{a.deletions:,}",
                f"{a.churn:,}",
                f"{a.net_growth:+,}",
            ]
            for idx, a in enumerate(metrics.authors[:top_n], start=1)
        ]
        lines.append(
            _format_table(
                ["#", "Author", "Commits", "Share", "+Add", "-Del", "Churn", "Net"],
                author_rows,
                [">", "<", ">", ">", ">", ">", ">", ">"],
            )
        )
        lines.append("")

    if metrics.hotspots:
        lines.append(f"[ TOP {min(top_n, len(metrics.hotspots))} FILE HOTSPOTS ]")
        hotspot_rows = [
            [
                str(idx),
                h.path[-42:] if len(h.path) > 42 else h.path,
                h.risk_level.upper(),
                f"{h.risk_score:,}",
                f"{h.touch_count:,}",
                f"{h.churn:,}",
                f"{h.bugfix_ratio_pct:.0f}%",
            ]
            for idx, h in enumerate(metrics.hotspots[:top_n], start=1)
        ]
        lines.append(
            _format_table(
                ["#", "File Path", "Risk", "Score", "Touches", "Churn", "Fix%"],
                hotspot_rows,
                [">", "<", "^", ">", ">", ">", ">"],
            )
        )
        lines.append("")

    return "\n".join(lines)


def run_cli(
    repo_path: str | Path,
    *,
    since: str | None = None,
    until: str | None = None,
    author: str | None = None,
    branch: str | None = None,
    max_commits: int = 0,
    include_merges: bool = True,
    json_out: str | None = None,
    csv_out: str | None = None,
    hotspots_csv_out: str | None = None,
    md_out: str | None = None,
    top_n: int = 10,
    config: AppConfig | None = None,
    stream: TextIO | None = None,
) -> int:
    """Execute headless CLI analysis, print formatted report, and write requested exports."""
    out = stream or sys.stdout
    cfg = config or load_config()

    try:
        metadata, commits = parse_git_commits(
            repo_path,
            since=since,
            until=until,
            author=author,
            branch=branch,
            max_commits=max_commits or cfg.max_commits,
            include_merges=include_merges,
        )
    except GitParserError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    metrics = compute_repo_metrics(
        metadata,
        commits,
        high_risk_threshold=cfg.hotspot_high_risk_threshold,
        medium_risk_threshold=cfg.hotspot_medium_risk_threshold,
        bus_factor_threshold=cfg.bus_factor_threshold,
    )

    print(render_cli_summary(metrics, top_n=top_n), file=out)

    if json_out:
        saved = export_metrics_json(metrics, json_out, include_commits=True)
        print(f"[EXPORT] JSON report saved to: {saved}", file=out)

    if csv_out:
        saved = export_contributors_csv(metrics, csv_out)
        print(f"[EXPORT] Contributors CSV saved to: {saved}", file=out)

    if hotspots_csv_out:
        saved = export_hotspots_csv(metrics, hotspots_csv_out)
        print(f"[EXPORT] File Hotspots CSV saved to: {saved}", file=out)

    if md_out:
        saved = export_markdown_report(metrics, md_out, top_n=top_n)
        print(f"[EXPORT] Executive Markdown report saved to: {saved}", file=out)

    return 0
