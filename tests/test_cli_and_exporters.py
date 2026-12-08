"""Tests for headless CLI runner and CSV/JSON/Markdown report exporters."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from src.cli.cli_runner import run_cli
from src.core.report_exporter import (
    export_contributors_csv,
    export_hotspots_csv,
    export_markdown_report,
    export_metrics_json,
)
from src.models.git_models import RepoMetrics


def test_exporters_write_valid_artifacts(demo_repo_metrics: RepoMetrics, tmp_path: Path) -> None:
    contrib_csv = export_contributors_csv(demo_repo_metrics, tmp_path / "contributors.csv")
    hotspots_csv = export_hotspots_csv(demo_repo_metrics, tmp_path / "hotspots.csv")
    metrics_json = export_metrics_json(demo_repo_metrics, tmp_path / "metrics.json", include_commits=True)
    report_md = export_markdown_report(demo_repo_metrics, tmp_path / "report.md")

    # Verify Contributors CSV
    with contrib_csv.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 4
    assert rows[0]["author_name"] == "Alice Mercer"

    # Verify Hotspots CSV
    with hotspots_csv.open(encoding="utf-8") as fh:
        h_rows = list(csv.DictReader(fh))
    assert len(h_rows) >= 5
    assert h_rows[0]["path"] == "src/checkout.py"

    # Verify JSON
    payload = json.loads(metrics_json.read_text(encoding="utf-8"))
    assert payload["summary"]["total_commits"] == 13
    assert payload["summary"]["bus_factor"] == 1
    assert len(payload["commits"]) == 13

    # Verify Markdown Report
    md_text = report_md.read_text(encoding="utf-8")
    assert "# Git Commit Analytics Report: `nova-checkout`" in md_text
    assert "## Contributor Leaderboard" in md_text
    assert "## Top File Hotspots" in md_text
    assert "`src/checkout.py`" in md_text


def test_headless_cli_runner_success_and_exports(demo_repo_path: Path, tmp_path: Path) -> None:
    buf = io.StringIO()
    json_path = tmp_path / "cli_out.json"
    csv_path = tmp_path / "cli_authors.csv"
    hotspots_path = tmp_path / "cli_hotspots.csv"
    md_path = tmp_path / "cli_report.md"

    code = run_cli(
        demo_repo_path,
        json_out=str(json_path),
        csv_out=str(csv_path),
        hotspots_csv_out=str(hotspots_path),
        md_out=str(md_path),
        stream=buf,
    )

    output = buf.getvalue()
    assert code == 0
    assert "LOCAL GIT COMMIT ANALYZER" in output
    assert "ENGINEERING KPI SUMMARY" in output
    assert "Alice Mercer" in output
    assert "src/checkout.py" in output
    assert json_path.is_file()
    assert csv_path.is_file()
    assert hotspots_path.is_file()
    assert md_path.is_file()


def test_headless_cli_runner_invalid_repo_returns_nonzero(tmp_path: Path) -> None:
    buf = io.StringIO()
    code = run_cli(tmp_path / "not_a_repo", stream=buf)
    assert code == 2
