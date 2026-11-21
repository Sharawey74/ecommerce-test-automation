"""Suite logging: every ``vv.*`` logger writes to reports/run.log."""

from __future__ import annotations

import logging
from pathlib import Path

from vv import config

_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"


def setup_logging(path: Path = config.RUN_LOG, level: int = logging.INFO) -> None:
    """Attach one file handler to the ``vv`` logger; calling it again does nothing."""
    root = logging.getLogger("vv")
    if any(isinstance(h, logging.FileHandler) for h in root.handlers):
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(path, encoding="utf-8")
    handler.setFormatter(logging.Formatter(_FORMAT))
    root.addHandler(handler)
    root.setLevel(level)


def get_logger(name: str) -> logging.Logger:
    """A child of the ``vv`` logger, e.g. ``get_logger(__name__)``."""
    return logging.getLogger(name if name.startswith("vv") else f"vv.{name}")
