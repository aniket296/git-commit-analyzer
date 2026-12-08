"""Dual CSV, JSON, and Executive Markdown report exporters for RepoMetrics."""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

from src.models.git_models import RepoMetrics


def export_contributors_csv(metrics: RepoMetrics, output_path: str | Path) -> Path:
    """Export contributor leaderboard metrics to CSV."""
    target = Path(output_path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "author_name",
        "author_email",
        "commits",
        "commit_share_pct",
        "insertions",
        "deletions",
        "churn",
        "net_growth",
        "avg_commit_size",
        "files_touched",
        "merge_commits",
        "bugfix_commits",
        "active_days",
        "longest_streak_days",
        "first_commit",
        "last_commit",
    ]
    with target.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for author in metrics.authors:
            writer.writerow(author.to_dict())
    return target


def export_hotspots_csv(metrics: RepoMetrics, output_path: str | Path) -> Path:
    """Export risk-scored file hotspots to CSV."""
    target = Path(output_path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "path",
        "risk_level",
        "risk_score",
        "touch_count",
        "insertions",
        "deletions",
        "churn",
        "net_growth",
        "bugfix_touches",
        "bugfix_ratio_pct",
        "unique_authors",
        "last_modified",
    ]
    with target.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for hotspot in metrics.hotspots:
            writer.writerow(hotspot.to_dict())
    return target


def export_metrics_json(
    metrics: RepoMetrics,
    output_path: str | Path,
    *,
    include_commits: bool = False,
) -> Path:
    """Export complete metrics snapshot to formatted JSON."""
    target = Path(output_path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = metrics.to_dict(include_commits=include_commits)
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return target


def export_markdown_report(
    metrics: RepoMetrics,
    output_path: str | Path,
    *,
    top_n: int = 15,
) -> Path:
    """Generate an Executive Engineering Markdown Report."""
    target = Path(output_path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)

    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    bus_names = ", ".join(metrics.bus_factor_authors) if metrics.bus_factor_authors else "N/A"
    peak_str = f"{metrics.peak_day} @ {metrics.peak_hour:02d}:00" if metrics.total_commits else "N/A"
    date_span = (
        f"{metrics.first_commit_date.strftime('%Y-%m-%d')} to {metrics.last_commit_date.strftime('%Y-%m-%d')}"
        if metrics.first_commit_date and metrics.last_commit_date
        else "N/A"
    )

    lines: list[str] = [
        f"# Git Commit Analytics Report: `{metrics.metadata.repo_name}`",
        "",
        f"> Generated on `{generated_at}` | Branch: `{metrics.metadata.current_branch}` | Window: `{date_span}`",
        "",
        "## Executive KPI Summary",
        "",
        "| Metric | Value |",
        "| :--- | ---: |",
        f"| **Total Commits** | {metrics.total_commits:,} |",
        f"| **Insertions (+)** | +{metrics.total_insertions:,} |",
        f"| **Deletions (-)** | -{metrics.total_deletions:,} |",
        f"| **Gross Code Churn** | {metrics.gross_churn:,} |",
        f"| **Net Code Growth** | {metrics.net_growth:+,} |",
        f"| **Unique Contributors** | {metrics.unique_authors:,} |",
        f"| **Bus Factor (>=50% commits)** | {metrics.bus_factor} ({bus_names}) |",
        f"| **Bug-Fix Commit Ratio** | {metrics.bugfix_ratio_pct:.1f}% ({metrics.bugfix_commits:,}) |",
        f"| **Active Coding Days** | {metrics.active_days:,} (Longest Streak: {metrics.longest_streak_days}d) |",
        f"| **Average Velocity** | {metrics.avg_commits_per_week:.1f}/wk ({metrics.avg_commits_per_month:.1f}/mo) |",
        f"| **Peak Cadence Slot** | {peak_str} |",
        "",
        "## Contributor Leaderboard",
        "",
        "| Rank | Author | Commits | Share | +Added | -Removed | Churn | Net | Bugfixes | Streak |",
        "| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for idx, author in enumerate(metrics.authors[:top_n], start=1):
        lines.append(
            f"| {idx} | {author.author_name} | {author.commits:,} | {author.commit_share_pct:.1f}% "
            f"| +{author.insertions:,} | -{author.deletions:,} | {author.churn:,} "
            f"| {author.net_growth:+,} | {author.bugfix_commits:,} | {author.longest_streak_days}d |"
        )

    lines.extend(
        [
            "",
            "## Top File Hotspots (Risk = Touches x Churn)",
            "",
            "| Rank | File Path | Risk | Score | Touches | Churn | Bugfix % | Authors |",
            "| ---: | :--- | :---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )

    for idx, hs in enumerate(metrics.hotspots[:top_n], start=1):
        lines.append(
            f"| {idx} | `{hs.path}` | **{hs.risk_level}** | {hs.risk_score:,} "
            f"| {hs.touch_count:,} | {hs.churn:,} | {hs.bugfix_ratio_pct:.1f}% | {hs.unique_authors} |"
        )

    if metrics.weekly_buckets:
        lines.extend(
            [
                "",
                "## Recent Weekly Code Churn",
                "",
                "| ISO Week | Start Date | Commits | +Added | -Removed | Churn | Net Growth | Authors |",
                "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for bucket in metrics.weekly_buckets[-12:]:
            lines.append(
                f"| {bucket.week_label} | {bucket.week_start_date} | {bucket.commits:,} "
                f"| +{bucket.insertions:,} | -{bucket.deletions:,} | {bucket.churn:,} "
                f"| {bucket.net_growth:+,} | {bucket.authors} |"
            )

    lines.append("")
    target.write_text("\n".join(lines), encoding="utf-8")
    return target
