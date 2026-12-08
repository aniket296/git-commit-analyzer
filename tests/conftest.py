"""Pytest fixtures providing isolated synthetic Git repositories for verification."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from src.core.git_parser import parse_git_commits
from src.core.metrics_engine import compute_repo_metrics
from src.models.git_models import RepoMetrics
from src.utils.repo_seeder import seed_demo_repository


@pytest.fixture(scope="session")
def demo_repo_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Create a deterministic multi-author synthetic Git repository once per test session."""
    base = tmp_path_factory.mktemp("synthetic_git_repo")
    anchor = datetime(2026, 6, 15, 12, 0, 0, tzinfo=timezone.utc)
    return seed_demo_repository(base / "nova-checkout", overwrite=True, anchor_dt=anchor)


@pytest.fixture(scope="session")
def demo_repo_metrics(demo_repo_path: Path) -> RepoMetrics:
    """Pre-computed RepoMetrics for the synthetic session repository."""
    metadata, commits = parse_git_commits(demo_repo_path)
    return compute_repo_metrics(metadata, commits)
