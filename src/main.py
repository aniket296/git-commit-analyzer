"""Dual CLI / GUI entry point for Local Git Commit Analyzer & Metrics Tool."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src import __app_name__, __version__
from src.cli.cli_runner import run_cli
from src.utils.config import load_config
from src.utils.repo_seeder import seed_demo_repository


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="git-commit-analyzer",
        description=f"{__app_name__} v{__version__} — Offline Git Engineering Metrics Studio & CLI",
    )
    parser.add_argument(
        "--repo",
        type=str,
        default=None,
        help="Path to a local Git repository (defaults to current directory in --cli mode).",
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Run in headless terminal mode (prints ASCII KPI tables and writes requested exports).",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Generate and analyze the built-in synthetic multi-author demo Git repository.",
    )
    parser.add_argument(
        "--since",
        type=str,
        default=None,
        help="Lookback window (e.g., 7d, 30d, 90d, 1y, or YYYY-MM-DD).",
    )
    parser.add_argument(
        "--until",
        type=str,
        default=None,
        help="Upper date bound (e.g., 2026-12-31).",
    )
    parser.add_argument(
        "--author",
        type=str,
        default=None,
        help="Filter commits by author name or email substring.",
    )
    parser.add_argument(
        "--branch",
        type=str,
        default=None,
        help="Target Git branch name, or 'all' for all branches.",
    )
    parser.add_argument(
        "--no-merges",
        action="store_true",
        help="Exclude merge commits from analytics.",
    )
    parser.add_argument(
        "--max-commits",
        type=int,
        default=0,
        help="Maximum number of commits to scan (0 = unlimited).",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="Number of top contributors and hotspots to display in CLI/Markdown output (default: 10).",
    )
    parser.add_argument(
        "--json",
        dest="json_out",
        type=str,
        default=None,
        help="Write full analytics snapshot to JSON file.",
    )
    parser.add_argument(
        "--csv",
        dest="csv_out",
        type=str,
        default=None,
        help="Write Contributor Leaderboard to CSV file.",
    )
    parser.add_argument(
        "--hotspots-csv",
        dest="hotspots_csv_out",
        type=str,
        default=None,
        help="Write File Hotspots risk table to CSV file.",
    )
    parser.add_argument(
        "--md",
        dest="md_out",
        type=str,
        default=None,
        help="Write Executive Markdown Report to .md file.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    config = load_config()

    target_repo: Path | None = Path(args.repo) if args.repo else None
    if args.demo:
        target_repo = seed_demo_repository(config.demo_repo_dir, overwrite=True)

    if args.cli:
        cli_repo = target_repo or Path.cwd()
        return run_cli(
            cli_repo,
            since=args.since,
            until=args.until,
            author=args.author,
            branch=args.branch,
            max_commits=args.max_commits,
            include_merges=not args.no_merges,
            json_out=args.json_out,
            csv_out=args.csv_out,
            hotspots_csv_out=args.hotspots_csv_out,
            md_out=args.md_out,
            top_n=args.top,
            config=config,
        )

    from src.gui.app import launch_gui

    return launch_gui(initial_repo=target_repo, config=config)


if __name__ == "__main__":
    raise SystemExit(main())
