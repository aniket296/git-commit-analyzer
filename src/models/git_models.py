"""Strongly-typed domain models for Local Git Commit Analyzer & Metrics Tool."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(frozen=True, slots=True)
class FileChange:
    """Single file modification entry parsed from `git log --numstat`."""

    path: str
    insertions: int
    deletions: int
    is_binary: bool = False

    @property
    def churn(self) -> int:
        """Total lines touched (insertions + deletions)."""
        return self.insertions + self.deletions

    @property
    def net_change(self) -> int:
        """Net lines added or removed (insertions - deletions)."""
        return self.insertions - self.deletions

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "insertions": self.insertions,
            "deletions": self.deletions,
            "churn": self.churn,
            "net_change": self.net_change,
            "is_binary": self.is_binary,
        }


@dataclass(frozen=True, slots=True)
class CommitRecord:
    """Normalized representation of a single Git commit with file-level stats."""

    commit_hash: str
    short_hash: str
    author_name: str
    author_email: str
    timestamp: datetime
    subject: str
    refs: tuple[str, ...] = field(default_factory=tuple)
    parent_hashes: tuple[str, ...] = field(default_factory=tuple)
    files: tuple[FileChange, ...] = field(default_factory=tuple)

    @property
    def is_merge(self) -> bool:
        """True when commit has two or more parents."""
        return len(self.parent_hashes) > 1

    @property
    def insertions(self) -> int:
        return sum(f.insertions for f in self.files)

    @property
    def deletions(self) -> int:
        return sum(f.deletions for f in self.files)

    @property
    def churn(self) -> int:
        return self.insertions + self.deletions

    @property
    def net_growth(self) -> int:
        return self.insertions - self.deletions

    @property
    def files_changed(self) -> int:
        return len(self.files)

    @property
    def is_bugfix(self) -> bool:
        """Heuristic check for bug-fix commits based on conventional/common subject keywords."""
        lower = self.subject.lower()
        keywords = ("fix", "bug", "hotfix", "patch", "revert", "crash", "defect", "issue", "broken")
        return any(k in lower for k in keywords)

    def to_dict(self) -> dict[str, Any]:
        return {
            "commit_hash": self.commit_hash,
            "short_hash": self.short_hash,
            "author_name": self.author_name,
            "author_email": self.author_email,
            "timestamp": self.timestamp.isoformat(),
            "subject": self.subject,
            "refs": list(self.refs),
            "is_merge": self.is_merge,
            "is_bugfix": self.is_bugfix,
            "insertions": self.insertions,
            "deletions": self.deletions,
            "churn": self.churn,
            "net_growth": self.net_growth,
            "files_changed": self.files_changed,
            "files": [f.to_dict() for f in self.files],
        }


@dataclass(slots=True)
class AuthorStats:
    """Aggregated engineering metrics for a single contributor."""

    author_name: str
    author_email: str
    commits: int = 0
    insertions: int = 0
    deletions: int = 0
    files_touched: int = 0
    merge_commits: int = 0
    bugfix_commits: int = 0
    first_commit: datetime | None = None
    last_commit: datetime | None = None
    commit_share_pct: float = 0.0
    active_days: int = 0
    longest_streak_days: int = 0

    @property
    def churn(self) -> int:
        return self.insertions + self.deletions

    @property
    def net_growth(self) -> int:
        return self.insertions - self.deletions

    @property
    def avg_commit_size(self) -> float:
        return round(self.churn / self.commits, 1) if self.commits else 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "author_name": self.author_name,
            "author_email": self.author_email,
            "commits": self.commits,
            "commit_share_pct": round(self.commit_share_pct, 2),
            "insertions": self.insertions,
            "deletions": self.deletions,
            "churn": self.churn,
            "net_growth": self.net_growth,
            "avg_commit_size": self.avg_commit_size,
            "files_touched": self.files_touched,
            "merge_commits": self.merge_commits,
            "bugfix_commits": self.bugfix_commits,
            "active_days": self.active_days,
            "longest_streak_days": self.longest_streak_days,
            "first_commit": self.first_commit.isoformat() if self.first_commit else None,
            "last_commit": self.last_commit.isoformat() if self.last_commit else None,
        }


@dataclass(slots=True)
class FileHotspot:
    """Risk-scored file hotspot combining touch frequency, churn, and bug-fix ratio."""

    path: str
    touch_count: int = 0
    insertions: int = 0
    deletions: int = 0
    bugfix_touches: int = 0
    unique_authors: int = 0
    last_modified: datetime | None = None
    risk_score: int = 0
    risk_level: str = "Low"  # Low | Medium | High

    @property
    def churn(self) -> int:
        return self.insertions + self.deletions

    @property
    def net_growth(self) -> int:
        return self.insertions - self.deletions

    @property
    def bugfix_ratio_pct(self) -> float:
        return round((self.bugfix_touches / self.touch_count) * 100.0, 1) if self.touch_count else 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "touch_count": self.touch_count,
            "insertions": self.insertions,
            "deletions": self.deletions,
            "churn": self.churn,
            "net_growth": self.net_growth,
            "bugfix_touches": self.bugfix_touches,
            "bugfix_ratio_pct": self.bugfix_ratio_pct,
            "unique_authors": self.unique_authors,
            "risk_score": self.risk_score,
            "risk_level": self.risk_level,
            "last_modified": self.last_modified.isoformat() if self.last_modified else None,
        }


@dataclass(slots=True)
class WeeklyChurnBucket:
    """Weekly aggregated velocity, churn, and net growth bucket."""

    week_label: str  # e.g., "2026-W12"
    week_start_date: str  # YYYY-MM-DD (Monday)
    commits: int = 0
    insertions: int = 0
    deletions: int = 0
    authors: int = 0

    @property
    def churn(self) -> int:
        return self.insertions + self.deletions

    @property
    def net_growth(self) -> int:
        return self.insertions - self.deletions

    def to_dict(self) -> dict[str, Any]:
        return {
            "week_label": self.week_label,
            "week_start_date": self.week_start_date,
            "commits": self.commits,
            "insertions": self.insertions,
            "deletions": self.deletions,
            "churn": self.churn,
            "net_growth": self.net_growth,
            "authors": self.authors,
        }


@dataclass(slots=True)
class RepoMetadata:
    """Repository-level Git metadata (branches, tags, current HEAD)."""

    repo_path: str
    repo_name: str
    current_branch: str = "HEAD"
    branches: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    remote_url: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "repo_path": self.repo_path,
            "repo_name": self.repo_name,
            "current_branch": self.current_branch,
            "branches": list(self.branches),
            "tags": list(self.tags),
            "remote_url": self.remote_url,
        }


@dataclass(slots=True)
class HeatmapData:
    """7x24 Day-of-Week x Hour-of-Day matrix and 52-week daily contribution timeline."""

    matrix: list[list[int]] = field(default_factory=lambda: [[0] * 24 for _ in range(7)])
    max_cell_value: int = 0
    peak_day: str = "N/A"
    peak_hour: int = 0
    peak_count: int = 0
    day_totals: dict[str, int] = field(default_factory=dict)
    hour_totals: list[int] = field(default_factory=lambda: [0] * 24)
    timeline_52w: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "matrix": self.matrix,
            "max_cell_value": self.max_cell_value,
            "peak_day": self.peak_day,
            "peak_hour": self.peak_hour,
            "peak_count": self.peak_count,
            "day_totals": self.day_totals,
            "hour_totals": self.hour_totals,
            "timeline_52w": self.timeline_52w,
        }


@dataclass(slots=True)
class RepoMetrics:
    """Complete computed analytics snapshot for a repository and active filter window."""

    metadata: RepoMetadata
    total_commits: int = 0
    total_insertions: int = 0
    total_deletions: int = 0
    total_files_touched: int = 0
    merge_commits: int = 0
    bugfix_commits: int = 0
    unique_authors: int = 0
    bus_factor: int = 0
    bus_factor_authors: list[str] = field(default_factory=list)
    active_days: int = 0
    longest_streak_days: int = 0
    current_streak_days: int = 0
    avg_commits_per_week: float = 0.0
    avg_commits_per_month: float = 0.0
    peak_day: str = "N/A"
    peak_hour: int = 0
    first_commit_date: datetime | None = None
    last_commit_date: datetime | None = None
    authors: list[AuthorStats] = field(default_factory=list)
    hotspots: list[FileHotspot] = field(default_factory=list)
    weekly_buckets: list[WeeklyChurnBucket] = field(default_factory=list)
    monthly_velocity: dict[str, int] = field(default_factory=dict)
    heatmap: HeatmapData = field(default_factory=HeatmapData)
    commits: list[CommitRecord] = field(default_factory=list)

    @property
    def gross_churn(self) -> int:
        return self.total_insertions + self.total_deletions

    @property
    def net_growth(self) -> int:
        return self.total_insertions - self.total_deletions

    @property
    def bugfix_ratio_pct(self) -> float:
        return round((self.bugfix_commits / self.total_commits) * 100.0, 1) if self.total_commits else 0.0

    def to_dict(self, include_commits: bool = False) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "metadata": self.metadata.to_dict(),
            "summary": {
                "total_commits": self.total_commits,
                "total_insertions": self.total_insertions,
                "total_deletions": self.total_deletions,
                "gross_churn": self.gross_churn,
                "net_growth": self.net_growth,
                "total_files_touched": self.total_files_touched,
                "merge_commits": self.merge_commits,
                "bugfix_commits": self.bugfix_commits,
                "bugfix_ratio_pct": self.bugfix_ratio_pct,
                "unique_authors": self.unique_authors,
                "bus_factor": self.bus_factor,
                "bus_factor_authors": self.bus_factor_authors,
                "active_days": self.active_days,
                "longest_streak_days": self.longest_streak_days,
                "current_streak_days": self.current_streak_days,
                "avg_commits_per_week": round(self.avg_commits_per_week, 2),
                "avg_commits_per_month": round(self.avg_commits_per_month, 2),
                "peak_day": self.peak_day,
                "peak_hour": self.peak_hour,
                "first_commit_date": self.first_commit_date.isoformat() if self.first_commit_date else None,
                "last_commit_date": self.last_commit_date.isoformat() if self.last_commit_date else None,
            },
            "authors": [a.to_dict() for a in self.authors],
            "hotspots": [h.to_dict() for h in self.hotspots],
            "weekly_buckets": [w.to_dict() for w in self.weekly_buckets],
            "monthly_velocity": self.monthly_velocity,
            "heatmap": self.heatmap.to_dict(),
        }
        if include_commits:
            payload["commits"] = [c.to_dict() for c in self.commits]
        return payload
