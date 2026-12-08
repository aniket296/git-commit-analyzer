# Local Git Commit Analyzer & Metrics Tool

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3B82F6?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Platform Windows 10/11](https://img.shields.io/badge/Windows-10%20%2F%2011%20x64-0F172A?style=for-the-badge&logo=windows&logoColor=3B82F6)](https://www.microsoft.com/windows)
[![100% Offline](https://img.shields.io/badge/Mode-100%25%20Offline-10B981?style=for-the-badge)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-F59E0B?style=for-the-badge)](#)

A native Windows desktop analytics studio & headless CLI hybrid tool for inspecting local Git repositories—computing code churn, net growth, **Bus Factor**, active coding streaks, **File Hotspot Risk Scores**, and a **7×24 Day-of-Week × Hour-of-Day Work-Cadence Heatmap** completely offline with zero external Git Python library overhead.

---

## Key Capabilities

* **Zero-Dependency Local Git Engine (`src/core/git_parser.py`):** High-speed `subprocess` wrapper over `git log --numstat` using ASCII control delimiters (`\x1e` / `\x1f`) to extract commit hashes, author metadata, ISO-8601 timestamps, branch/tag refs, insertions, deletions, binary file markers, and merge flags.
* **Engineering Metrics & File Hotspots (`src/core/metrics_engine.py`):**
  * Weekly & monthly commit velocity, gross churn (`insertions + deletions`) vs. net growth (`insertions - deletions`).
  * **Bus Factor:** Minimum contributors accounting for `>= 50%` of commits (configurable via `.env`).
  * **File Hotspot Risk Scores:** `Touch Count × Churn Lines`, paired with bug-fix commit ratio (`Fix %`) and risk tiers (`High` / `Medium` / `Low`).
  * Active coding days and longest / current commit streaks.
* **7×24 Work-Cadence Heatmap (`src/core/heatmap_builder.py`):** Day-of-Week × Hour-of-Day matrix with peak slot detection plus a 52-week daily contribution timeline.
* **Native Windows Desktop Studio (`src/gui/`):** Styled in the **Deep Steel-Navy & Electric Cobalt-Amber** palette (`#0F172A`, `#1E293B`, `#3B82F6`, `#F59E0B`, `#10B981`, `#EF4444`) with High-DPI awareness, background threaded scanning, pure-Tkinter Canvas charts with hover tooltips, and a one-click **Demo Repo** generator.
* **Headless CLI & Exporters (`src/cli/cli_runner.py`, `src/core/report_exporter.py`):** Formatted ASCII summary tables plus exports to **Contributors CSV**, **File Hotspots CSV**, **Executive Markdown Report (`.md`)**, and **Full Analytics JSON (`.json`)**.

---

## Quickstart

### 1. One-Click Windows Launch (GUI Studio)

Double-click `run_local.bat` (or run it from Command Prompt / PowerShell):

```bat
run_local.bat
```

`run_local.bat` automatically creates `.venv`, installs dependencies from `requirements.txt`, generates `assets/app_icon.ico`, and launches the desktop studio. Click **Demo Repo** in the top toolbar to immediately explore a synthetic multi-author repository, or click **Open Repository** to analyze any local Git project.

### 2. Headless CLI Mode

Run directly from Python or pass CLI flags through `run_local.bat`:

```powershell
# Analyze the current repository in terminal mode
python -m src.main --cli --repo .

# Filter to last 30 days, specific author, and export all report formats
python -m src.main --cli --repo C:\path\to\repo --since 30d --author "Alice" `
  --json reports\metrics.json `
  --csv reports\contributors.csv `
  --hotspots-csv reports\hotspots.csv `
  --md reports\executive_summary.md

# Generate and analyze the built-in synthetic demo repository
python -m src.main --cli --demo
```

---

## CLI Flags Reference

| Flag | Description | Example |
| :--- | :--- | :--- |
| `--repo <path>` | Path to a local Git repository (defaults to CWD in `--cli` mode) | `--repo D:\projects\my-app` |
| `--cli` | Run in headless terminal mode instead of launching the Tkinter GUI | `--cli` |
| `--demo` | Seed and analyze the built-in synthetic multi-author Git repository | `--demo` |
| `--since <spec>` | Lookback window (`7d`, `30d`, `90d`, `1y`, or `YYYY-MM-DD`) | `--since 90d` |
| `--until <spec>` | Upper date bound (`YYYY-MM-DD`) | `--until 2026-12-31` |
| `--author <name>` | Filter commits by author name or email substring | `--author "Alice"` |
| `--branch <name>` | Target branch name, or `all` for all local branches | `--branch main` |
| `--no-merges` | Exclude merge commits from analytics | `--no-merges` |
| `--max-commits <N>` | Limit number of commits scanned (`0` = unlimited) | `--max-commits 5000` |
| `--top <N>` | Rows to display in CLI/Markdown leaderboards (default: `10`) | `--top 15` |
| `--json <file>` | Export full analytics snapshot (including commits) to JSON | `--json out.json` |
| `--csv <file>` | Export Contributor Leaderboard to CSV | `--csv authors.csv` |
| `--hotspots-csv <file>` | Export File Hotspots risk table to CSV | `--hotspots-csv hotspots.csv` |
| `--md <file>` | Export Executive Markdown Report | `--md report.md` |

---

## Configuration (`.env`)

Copy `.env.example` to `.env` to customize thresholds and defaults:

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `GCA_DEFAULT_SINCE_DAYS` | `90` | Default lookback window in days (`0` = all time) |
| `GCA_HOTSPOT_HIGH_RISK_THRESHOLD` | `500` | Score (`touches × churn`) classified as **High** risk |
| `GCA_HOTSPOT_MEDIUM_RISK_THRESHOLD` | `150` | Score classified as **Medium** risk |
| `GCA_BUS_FACTOR_THRESHOLD` | `0.50` | Cumulative commit share for Bus Factor calculation |
| `GCA_MAX_COMMITS` | `0` | Global commit scan cap (`0` = unlimited) |
| `GCA_WINDOW_WIDTH` / `GCA_WINDOW_HEIGHT` | `1420` / `880` | Initial studio window dimensions |
| `GCA_LOG_LEVEL` | `INFO` | Rotating log file verbosity (`~/.git_commit_analyzer/logs/`) |

---

## Testing & Windows Packaging

### Run Automated Verification Suite

```powershell
python -m pytest
```

### Build Standalone Windows `.exe`

```bat
scripts\build_exe.bat
```

Outputs `dist\GitCommitAnalyzer.exe` (runs `pytest` first and bundles `assets\app_icon.ico`).

### Build Windows Setup Installer (Inno Setup 6)

```bat
scripts\build_installer.bat
```

Compiles `installer\output\GitCommitAnalyzer-Setup-1.0.0.exe` when `ISCC.exe` is installed, or falls back gracefully to the standalone `dist\GitCommitAnalyzer.exe`.

---

## Project Architecture

```text
git-commit-analyzer/
├── assets/app_icon.ico                 # Generated Steel-Navy/Cobalt-Amber icon
├── installer/setup.iss                 # Inno Setup 6 Windows Installer script
├── scripts/
│   ├── generate_icon.py                # Pillow programmatic .ico generator
│   ├── build_exe.bat                   # Pytest + PyInstaller standalone .exe builder
│   └── build_installer.bat             # Full installer builder with ISCC fallback
├── src/
│   ├── main.py                         # Dual CLI / GUI entry point
│   ├── cli/cli_runner.py               # Headless ASCII tables & export dispatcher
│   ├── core/
│   │   ├── git_parser.py               # Subprocess git log --numstat extractor
│   │   ├── metrics_engine.py           # Churn, net growth, bus factor & hotspots
│   │   ├── heatmap_builder.py          # 7x24 cadence matrix & weekly buckets
│   │   └── report_exporter.py          # CSV, JSON & Executive Markdown exporters
│   ├── gui/
│   │   ├── app.py                      # Main Tkinter studio & threaded scanner
│   │   ├── styles.py                   # Deep Steel-Navy & Cobalt-Amber TTK theme
│   │   └── components/                 # toolbar, kpi_strip, charts_canvas, detail_tables
│   ├── models/git_models.py            # Strongly-typed domain dataclasses
│   └── utils/                          # config, repo_seeder, rotating logger
└── tests/                              # Pytest suite with isolated synthetic Git repo
```
