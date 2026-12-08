"""Tests for metrics_engine.py and heatmap_builder.py."""

from __future__ import annotations

from src.core.heatmap_builder import DAY_NAMES
from src.core.metrics_engine import compute_bus_factor
from src.models.git_models import AuthorStats, RepoMetrics


def test_summary_churn_and_growth(demo_repo_metrics: RepoMetrics) -> None:
    m = demo_repo_metrics
    assert m.total_commits == 13
    assert m.unique_authors == 4
    assert m.total_insertions > 0
    assert m.total_deletions > 0
    assert m.gross_churn == m.total_insertions + m.total_deletions
    assert m.net_growth == m.total_insertions - m.total_deletions
    assert m.merge_commits == 1
    assert m.bugfix_commits >= 4
    assert m.longest_streak_days >= 3
    assert m.avg_commits_per_week > 0


def test_bus_factor_calculation(demo_repo_metrics: RepoMetrics) -> None:
    # Alice authored 7 of 13 commits (>50%), so bus factor should be 1
    assert demo_repo_metrics.bus_factor == 1
    assert demo_repo_metrics.bus_factor_authors == ["Alice Mercer"]

    # Synthetic balanced 4-author team -> bus factor 2 for 50%
    balanced = [
        AuthorStats(author_name=f"Dev {i}", author_email=f"dev{i}@x.com", commits=10)
        for i in range(4)
    ]
    bf, names = compute_bus_factor(balanced, total_commits=40, threshold=0.50)
    assert bf == 2
    assert len(names) == 2


def test_file_hotspots_ranking(demo_repo_metrics: RepoMetrics) -> None:
    hotspots = demo_repo_metrics.hotspots
    assert len(hotspots) >= 5

    # src/checkout.py is touched 6 times with high churn & bugfixes -> should be top hotspot
    top = hotspots[0]
    assert top.path == "src/checkout.py"
    assert top.touch_count == 6
    assert top.risk_score == top.touch_count * top.churn
    assert top.bugfix_touches >= 3
    assert top.bugfix_ratio_pct >= 50.0


def test_heatmap_matrix_and_weekly_buckets(demo_repo_metrics: RepoMetrics) -> None:
    hm = demo_repo_metrics.heatmap
    assert len(hm.matrix) == 7
    assert all(len(row) == 24 for row in hm.matrix)
    assert sum(sum(row) for row in hm.matrix) == demo_repo_metrics.total_commits
    assert sum(hm.day_totals.values()) == demo_repo_metrics.total_commits
    assert sum(hm.hour_totals) == demo_repo_metrics.total_commits
    assert hm.peak_day in DAY_NAMES
    assert 0 <= hm.peak_hour <= 23
    assert len(hm.timeline_52w) == 52 * 7

    # Weekly buckets should sum back to total commits
    assert len(demo_repo_metrics.weekly_buckets) >= 4
    assert sum(b.commits for b in demo_repo_metrics.weekly_buckets) == demo_repo_metrics.total_commits
