"""Environment configuration loader and recent repositories manager."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any


def _load_dotenv_file(env_path: Path) -> None:
    """Load key=value pairs from .env without overriding existing environment vars."""
    try:
        from dotenv import load_dotenv  # type: ignore[import-not-found]

        load_dotenv(dotenv_path=env_path, override=False)
        return
    except ImportError:
        pass

    if not env_path.is_file():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


@dataclass(slots=True)
class AppConfig:
    """Runtime configuration populated from environment variables and .env."""

    default_since_days: int = 90
    hotspot_high_risk_threshold: int = 500
    hotspot_medium_risk_threshold: int = 150
    bus_factor_threshold: float = 0.50
    max_commits: int = 0
    window_width: int = 1420
    window_height: int = 880
    recent_repos_limit: int = 10
    log_level: str = "INFO"
    app_data_dir: Path = Path.home() / ".git_commit_analyzer"

    @property
    def recent_repos_file(self) -> Path:
        return self.app_data_dir / "recent_repos.json"

    @property
    def logs_dir(self) -> Path:
        return self.app_data_dir / "logs"

    @property
    def demo_repo_dir(self) -> Path:
        return self.app_data_dir / "demo_repo"

    def ensure_dirs(self) -> None:
        try:
            self.app_data_dir.mkdir(parents=True, exist_ok=True)
            self.logs_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            self.app_data_dir = Path(tempfile.gettempdir()) / "git_commit_analyzer"
            self.app_data_dir.mkdir(parents=True, exist_ok=True)
            self.logs_dir.mkdir(parents=True, exist_ok=True)


def load_config(project_root: Path | None = None, app_data_dir: Path | None = None) -> AppConfig:
    """Load application configuration from .env and process environment."""
    root = project_root or Path(__file__).resolve().parents[2]
    _load_dotenv_file(root / ".env")

    data_dir = app_data_dir or Path(os.environ.get("GCA_DATA_DIR", str(Path.home() / ".git_commit_analyzer")))
    cfg = AppConfig(
        default_since_days=_env_int("GCA_DEFAULT_SINCE_DAYS", 90),
        hotspot_high_risk_threshold=_env_int("GCA_HOTSPOT_HIGH_RISK_THRESHOLD", 500),
        hotspot_medium_risk_threshold=_env_int("GCA_HOTSPOT_MEDIUM_RISK_THRESHOLD", 150),
        bus_factor_threshold=_env_float("GCA_BUS_FACTOR_THRESHOLD", 0.50),
        max_commits=_env_int("GCA_MAX_COMMITS", 0),
        window_width=_env_int("GCA_WINDOW_WIDTH", 1420),
        window_height=_env_int("GCA_WINDOW_HEIGHT", 880),
        recent_repos_limit=_env_int("GCA_RECENT_REPOS_LIMIT", 10),
        log_level=os.environ.get("GCA_LOG_LEVEL", "INFO").strip().upper() or "INFO",
        app_data_dir=data_dir,
    )
    cfg.ensure_dirs()
    return cfg


def load_recent_repos(config: AppConfig) -> list[str]:
    """Return list of recently opened repository paths that still exist."""
    path = config.recent_repos_file
    if not path.is_file():
        return []
    try:
        raw: Any = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            return []
        existing = [str(p) for p in raw if isinstance(p, str) and Path(p).exists()]
        return existing[: config.recent_repos_limit]
    except (OSError, json.JSONDecodeError):
        return []


def save_recent_repo(config: AppConfig, repo_path: str | Path) -> list[str]:
    """Prepend a repository path to the recent repos history and persist it."""
    config.ensure_dirs()
    normalized = str(Path(repo_path).resolve())
    recent = [p for p in load_recent_repos(config) if os.path.normcase(p) != os.path.normcase(normalized)]
    recent.insert(0, normalized)
    recent = recent[: config.recent_repos_limit]
    try:
        config.recent_repos_file.write_text(json.dumps(recent, indent=2), encoding="utf-8")
    except OSError:
        pass
    return recent
