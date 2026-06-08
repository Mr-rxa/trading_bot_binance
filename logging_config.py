"""
Logging configuration for the trading bot.
Sets up structured file + console logging.
"""

import logging
import logging.handlers
import os
from pathlib import Path


LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
LOG_FILE = LOG_DIR / "trading_bot.log"


def setup_logging(log_level: str = "INFO") -> logging.Logger:
    """
    Configure root logger with:
    - RotatingFileHandler → logs/trading_bot.log  (DEBUG+)
    - StreamHandler       → stdout                (INFO+, concise)
    """
    LOG_DIR.mkdir(exist_ok=True)

    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)

    # ── File handler (full detail) ──────────────────────────────────────────
    file_fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    fh = logging.handlers.RotatingFileHandler(
        LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(file_fmt)

    # ── Console handler (clean output) ─────────────────────────────────────
    console_fmt = logging.Formatter(fmt="%(levelname)-8s %(message)s")
    ch = logging.StreamHandler()
    ch.setLevel(numeric_level)
    ch.setFormatter(console_fmt)

    # Avoid duplicate handlers if called multiple times
    if not root.handlers:
        root.addHandler(fh)
        root.addHandler(ch)

    return logging.getLogger("trading_bot")
