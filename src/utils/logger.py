"""Rotating file logger and thread-safe UI status dispatcher."""

from __future__ import annotations

import logging
import queue
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Callable


class StatusDispatcher:
    """Thread-safe FIFO queue for dispatching status updates from worker threads to Tkinter UI."""

    def __init__(self) -> None:
        self._queue: queue.Queue[tuple[str, str]] = queue.Queue()

    def post(self, message: str, level: str = "info") -> None:
        """Enqueue a status message from any thread."""
        self._queue.put((level, message))

    def drain(self, callback: Callable[[str, str], None]) -> int:
        """Drain all queued status messages on the UI thread."""
        count = 0
        while True:
            try:
                level, message = self._queue.get_nowait()
            except queue.Empty:
                break
            callback(level, message)
            count += 1
        return count


def setup_logger(
    name: str = "git_commit_analyzer",
    log_dir: Path | None = None,
    level: str = "INFO",
) -> logging.Logger:
    """Configure and return a rotating file logger (safe against duplicate handlers)."""
    logger = logging.getLogger(name)
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(numeric_level)

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    if log_dir is not None:
        try:
            log_dir.mkdir(parents=True, exist_ok=True)
            file_handler = RotatingFileHandler(
                log_dir / "analyzer.log",
                maxBytes=2 * 1024 * 1024,
                backupCount=3,
                encoding="utf-8",
            )
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        except OSError:
            pass

    if not logger.handlers:
        null_handler = logging.NullHandler()
        logger.addHandler(null_handler)

    return logger
