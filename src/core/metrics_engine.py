"""Pure-Python engineering metrics, bus-factor, streak, and file hotspot scoring engine."""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Any

from src.core.heatmap_builder import build_heatmap, build_weekly_buckets
from src.models.git_models import (
    AuthorStats,
    CommitRecord,
    FileHotspot,
    RepoMetadata,
    RepoMetrics,
)


def _compute_streaks(commit_dates: set[date]) -> tuple[int, int]:
    """Return (longest_streak_days, current_streak_days) from a set of active commit dates."""
    if not commit_dates:
        return 0, 0

    ordered = sorted(commit_dates)
    longest = 1
    running = 1
    for idx in range(1, len(ordered)):
        if ordered[idx] - ordered[idx - 1] == timedelta(days=1):
            running += 1
            if running > longest:
                longest = running
        else:
            running = 1

    # Current streak anchored at the latest commit date in the dataset
    current = 1
    for idx in range(len(ordered) - 1, 0, -1):
        if ordered[idx] - ordered[idx - 1] == timedelta(days=1):
            current += 1
        else:
            break

    return longest, current


def _classify_hotspot_risk(
    risk_score: int,
    high_threshold: int,
    medium_threshold: int,
) -> str:
    if risk_score >= high_threshold:
        return "High"
    if risk_score >= medium_threshold:
        return "Medium"
    return "Low"


def compute_bus_factor(
    authors: list[AuthorStats],
    total_commits: int,
    threshold: float = 0.50,
) -> tuple[int, list[str]]:
    """Compute minimum contributors accounting for >= threshold (default 50%) of commits."""
    if not authors or total_commits <= 0:
        return 0, []

    target = math.ceil(total_commits * threshold)
    sorted_authors = sorted(authors, key=lambda a: (a.commits, a.churn), reverse=True)
    cumulative = 0
    selected: list[str] = []

    for author in sorted_authors:
        cumulative += author.commits
        selected.append(author.author_name)
        if cumulative >= target:
            break

    return len(selected), selected


def compute_repo_metrics(
    metadata: RepoMetadata,
    commits: list[CommitRecord],
    *,
    high_risk_threshold: int = 500,
    medium_risk_threshold: int = 150,
    bus_factor_threshold: float = 0.50,
) -> RepoMetrics:
    """Compute comprehensive repository engineering metrics from parsed CommitRecords."""
    heatmap = build_heatmap(commits)
    weekly_buckets = build_weekly_buckets(commits)

    if not commits:
        return RepoMetrics(
            metadata=metadata,
            heatmap=heatmap,
            weekly_buckets=weekly_buckets,
            commits=[],
        )

    total_commits = len(commits)
    total_insertions = 0
    total_deletions = 0
    total_files_touched = 0
    merge_commits = 0
    bugfix_commits = 0
    all_dates: set[date] = set()
    monthly_counts: dict[str, int] = defaultdict(int)

    # Author accumulators keyed by normalized email (or lowercase name)
    author_map: dict[str, AuthorStats] = {}
    author_dates: dict[str, set[date]] = defaultdict(set)

    # File hotspot accumulators keyed by path
    file_data: dict[str, dict[str, Any]] = {}

    first_dt: datetime | None = None
    last_dt: datetime | None = None

    for commit in commits:
        ts = commit.timestamp
        if first_dt is None or ts < first_dt:
            first_dt = ts
        if last_dt is None or ts > last_dt:
            last_dt = ts

        ins = commit.insertions
        dels = commit.deletions
        total_insertions += ins
        total_deletions += dels
        total_files_touched += commit.files_changed
        if commit.is_merge:
            merge_commits += 1
        if commit.is_bugfix:
            bugfix_commits += 1

        c_date = ts.date()
        all_dates.add(c_date)
        monthly_counts[f"{ts.year:04d}-{ts.month:02d}"] += 1

        # Author stats
        a_key = commit.author_email or commit.author_name.lower()
        if a_key not in author_map:
            author_map[a_key] = AuthorStats(
                author_name=commit.author_name,
                author_email=commit.author_email,
                first_commit=ts,
                last_commit=ts,
            )
        a_stat = author_map[a_key]
        a_stat.commits += 1
        a_stat.insertions += ins
        a_stat.deletions += dels
        a_stat.files_touched += commit.files_changed
        if commit.is_merge:
            a_stat.merge_commits += 1
        if commit.is_bugfix:
            a_stat.bugfix_commits += 1
        if a_stat.first_commit is None or ts < a_stat.first_commit:
            a_stat.first_commit = ts
        if a_stat.last_commit is None or ts > a_stat.last_commit:
            a_stat.last_commit = ts
        author_dates[a_key].add(c_date)

        # File hotspots
        for fc in commit.files:
            if fc.path not in file_data:
                file_data[fc.path] = {
                    "touch_count": 0,
                    "insertions": 0,
                    "deletions": 0,
                    "bugfix_touches": 0,
                    "authors": set(),
                    "last_modified": ts,
                }
            fd = file_data[fc.path]
            fd["touch_count"] += 1
            fd["insertions"] += fc.insertions
            fd["deletions"] += fc.deletions
            if commit.is_bugfix:
                fd["bugfix_touches"] += 1
            fd["authors"].add(a_key)
            if fd["last_modified"] is None or ts > fd["last_modified"]:
                fd["last_modified"] = ts

    # Finalize authors
    authors: list[AuthorStats] = []
    for a_key, stat in author_map.items():
        stat.commit_share_pct = round((stat.commits / total_commits) * 100.0, 2)
        stat.active_days = len(author_dates[a_key])
        longest_a, _ = _compute_streaks(author_dates[a_key])
        stat.longest_streak_days = longest_a
        authors.append(stat)
    authors.sort(key=lambda a: (a.commits, a.churn), reverse=True)

    # Finalize hotspots: Risk Score = Touch Count * Churn Lines
    hotspots: list[FileHotspot] = []
    for path, fd in file_data.items():
        churn = fd["insertions"] + fd["deletions"]
        risk_score = fd["touch_count"] * churn
        risk_level = _classify_hotspot_risk(risk_score, high_risk_threshold, medium_risk_threshold)
        hotspots.append(
            FileHotspot(
                path=path,
                touch_count=fd["touch_count"],
                insertions=fd["insertions"],
                deletions=fd["deletions"],
                bugfix_touches=fd["bugfix_touches"],
                unique_authors=len(fd["authors"]),
                last_modified=fd["last_modified"],
                risk_score=risk_score,
                risk_level=risk_level,
            )
        )
    hotspots.sort(key=lambda h: (h.risk_score, h.touch_count, h.churn), reverse=True)

    bus_factor, bus_authors = compute_bus_factor(authors, total_commits, bus_factor_threshold)
    longest_streak, current_streak = _compute_streaks(all_dates)

    # Velocity calculations
    span_days = max(1, (last_dt.date() - first_dt.date()).days + 1) if (first_dt and last_dt) else 1
    weeks_span = max(1.0, span_days / 7.0)
    months_span = max(1.0, span_days / 30.4375)
    avg_commits_per_week = round(total_commits / weeks_span, 2)
    avg_commits_per_month = round(total_commits / months_span, 2)

    ordered_monthly = dict(sorted(monthly_counts.items()))

    return RepoMetrics(
        metadata=metadata,
        total_commits=total_commits,
        total_insertions=total_insertions,
        total_deletions=total_deletions,
        total_files_touched=total_files_touched,
        merge_commits=merge_commits,
        bugfix_commits=bugfix_commits,
        unique_authors=len(authors),
        bus_factor=bus_factor,
        bus_factor_authors=bus_authors,
        active_days=len(all_dates),
        longest_streak_days=longest_streak,
        current_streak_days=current_streak,
        avg_commits_per_week=avg_commits_per_week,
        avg_commits_per_month=avg_commits_per_month,
        peak_day=heatmap.peak_day,
        peak_hour=heatmap.peak_hour,
        first_commit_date=first_dt,
        last_commit_date=last_dt,
        authors=authors,
        hotspots=hotspots,
        weekly_buckets=weekly_buckets,
        monthly_velocity=ordered_monthly,
        heatmap=heatmap,
        commits=commits,
    )
