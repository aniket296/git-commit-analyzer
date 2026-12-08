"""Tests for git_parser.py and synthetic repo_seeder.py."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from src.core.git_parser import (
    GitParserError,
    extract_repo_metadata,
    normalize_since_spec,
    parse_git_commits,
)


def test_normalize_since_spec() -> None:
    assert normalize_since_spec("30d") == "30 days ago"
    assert normalize_since_spec("2w") == "2 weeks ago"
    assert normalize_since_spec("6m") == "6 months ago"
    assert normalize_since_spec("1y") == "1 years ago"
    assert normalize_since_spec("all") is None
    assert normalize_since_spec("0d") is None
    assert normalize_since_spec("2026-01-01") == "2026-01-01"


def test_extract_repo_metadata(demo_repo_path: Path) -> None:
    meta = extract_repo_metadata(demo_repo_path)
    assert meta.repo_name == "nova-checkout"
    assert meta.current_branch == "main"
    assert "main" in meta.branches
    assert "feature/fraud-shield" in meta.branches
    assert "v0.1.0" in meta.tags
    assert "v1.0.0" in meta.tags


def test_parse_git_commits_full_history(demo_repo_path: Path) -> None:
    metadata, commits = parse_git_commits(demo_repo_path)
    assert metadata.repo_name == "nova-checkout"
    assert len(commits) == 13

    # Verify merge commit detection
    merges = [c for c in commits if c.is_merge]
    assert len(merges) == 1
    assert "feature/fraud-shield" in merges[0].subject

    # Verify binary file parsing (assets/logo.bin)
    binary_files = [fc for c in commits for fc in c.files if fc.is_binary]
    assert len(binary_files) == 1
    assert binary_files[0].path == "assets/logo.bin"
    assert binary_files[0].insertions == 0
    assert binary_files[0].deletions == 0

    # Verify ref decorations include tags
    all_refs = [ref for c in commits for ref in c.refs]
    assert any("v1.0.0" in ref for ref in all_refs)


def test_parse_git_commits_filters(demo_repo_path: Path) -> None:
    _, alice_commits = parse_git_commits(demo_repo_path, author="Alice Mercer")
    assert len(alice_commits) >= 6
    assert all(c.author_name == "Alice Mercer" for c in alice_commits)

    _, no_merge_commits = parse_git_commits(demo_repo_path, include_merges=False)
    assert len(no_merge_commits) == 12
    assert all(not c.is_merge for c in no_merge_commits)

    _, limited = parse_git_commits(demo_repo_path, max_commits=5)
    assert len(limited) == 5

    _, feature_commits = parse_git_commits(demo_repo_path, branch="feature/fraud-shield")
    assert len(feature_commits) < 13
    assert any("fraud" in c.subject.lower() for c in feature_commits)


def test_invalid_repo_raises_error(tmp_path: Path) -> None:
    with pytest.raises(GitParserError):
        parse_git_commits(tmp_path)

    with pytest.raises(GitParserError):
        parse_git_commits(tmp_path / "does_not_exist")


def test_empty_repo_returns_empty_commits(tmp_path: Path) -> None:
    empty_repo = tmp_path / "empty_repo"
    empty_repo.mkdir()
    subprocess.run(["git", "init", "-b", "main"], cwd=str(empty_repo), check=True, capture_output=True)

    meta, commits = parse_git_commits(empty_repo)
    assert meta.repo_name == "empty_repo"
    assert commits == []
