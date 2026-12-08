"""Pure-Python 7x24 Day-of-Week x Hour-of-Day cadence heatmap & weekly bucket builder."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from typing import Any

from src.models.git_models import CommitRecord, HeatmapData, WeeklyChurnBucket

DAY_NAMES: tuple[str, ...] = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def build_heatmap(commits: list[CommitRecord], *, reference_date: date | None = None) -> HeatmapData:
    """Build a 7x24 Day-of-Week x Hour-of-Day commit matrix and 52-week contribution timeline."""
    matrix: list[list[int]] = [[0] * 24 for _ in range(7)]
    day_totals: dict[str, int] = {day: 0 for day in DAY_NAMES}
    hour_totals: list[int] = [0] * 24
    daily_counts: dict[date, int] = defaultdict(int)

    for commit in commits:
        dt = commit.timestamp
        dow = dt.weekday()  # 0=Monday .. 6=Sunday
        hour = dt.hour
        matrix[dow][hour] += 1
        day_totals[DAY_NAMES[dow]] += 1
        hour_totals[hour] += 1
        daily_counts[dt.date()] += 1

    max_cell = 0
    peak_day = "N/A"
    peak_hour = 0
    peak_count = 0

    if commits:
        for dow in range(7):
            for hour in range(24):
                val = matrix[dow][hour]
                if val > max_cell:
                    max_cell = val
                    peak_day = DAY_NAMES[dow]
                    peak_hour = hour
                    peak_count = val

        # Also check overall busiest day if tie-breaking needed
        if peak_count == 0:
            peak_day = max(day_totals, key=lambda d: day_totals[d])

    # Build 52-week daily contribution timeline ending at reference_date or latest commit date
    end_date = reference_date or (max(daily_counts.keys()) if daily_counts else date.today())
    start_date = end_date - timedelta(days=52 * 7 - 1)
    timeline_52w: list[dict[str, Any]] = []
    cursor = start_date
    while cursor <= end_date:
        timeline_52w.append(
            {
                "date": cursor.isoformat(),
                "commits": daily_counts.get(cursor, 0),
                "weekday": cursor.weekday(),
            }
        )
        cursor += timedelta(days=1)

    return HeatmapData(
        matrix=matrix,
        max_cell_value=max_cell,
        peak_day=peak_day,
        peak_hour=peak_hour,
        peak_count=peak_count,
        day_totals=day_totals,
        hour_totals=hour_totals,
        timeline_52w=timeline_52w,
    )


def build_weekly_buckets(commits: list[CommitRecord]) -> list[WeeklyChurnBucket]:
    """Aggregate commits into chronological ISO-week buckets with churn & net growth."""
    if not commits:
        return []

    buckets: dict[tuple[int, int], dict[str, Any]] = {}
    for commit in commits:
        commit_date = commit.timestamp.date()
        iso_year, iso_week, _ = commit_date.isocalendar()
        key = (iso_year, iso_week)
        if key not in buckets:
            monday = commit_date - timedelta(days=commit_date.weekday())
            buckets[key] = {
                "week_label": f"{iso_year}-W{iso_week:02d}",
                "week_start_date": monday.isoformat(),
                "commits": 0,
                "insertions": 0,
                "deletions": 0,
                "authors": set(),
            }
        entry = buckets[key]
        entry["commits"] += 1
        entry["insertions"] += commit.insertions
        entry["deletions"] += commit.deletions
        entry["authors"].add(commit.author_email or commit.author_name.lower())

    ordered_keys = sorted(buckets.keys())
    return [
        WeeklyChurnBucket(
            week_label=buckets[k]["week_label"],
            week_start_date=buckets[k]["week_start_date"],
            commits=buckets[k]["commits"],
            insertions=buckets[k]["insertions"],
            deletions=buckets[k]["deletions"],
            authors=len(buckets[k]["authors"]),
        )
        for k in ordered_keys
    ]
