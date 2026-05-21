"""Structured logging — Hermes-compatible."""

from __future__ import annotations

import logging
import sys
from pathlib import Path


_LOGGERS: dict[str, logging.Logger] = {}

LOG_FORMAT = "%(asctime)s [%(name)-20s] %(levelname)-5s %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def get_logger(name: str, log_file: str | None = None) -> logging.Logger:
    """Get or create a logger with consistent formatting."""
    if name in _LOGGERS:
        return _LOGGERS[name]

    logger = logging.getLogger(f"phantom.{name}")
    logger.setLevel(logging.DEBUG)
    logger.propagate = False

    # Console handler
    if not any(isinstance(h, logging.StreamHandler) for h in logger.handlers):
        ch = logging.StreamHandler(sys.stdout)
        ch.setLevel(logging.INFO)
        ch.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
        logger.addHandler(ch)

    # File handler
    if log_file:
        path = Path(log_file)
        path.parent.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(str(path))
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
        logger.addHandler(fh)

    _LOGGERS[name] = logger
    return logger
