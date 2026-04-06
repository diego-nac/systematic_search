"""Centralised logging configuration for the systematic-search project.

Usage in any module:
    from src.logger import get_logger
    logger = get_logger(__name__)
"""
from __future__ import annotations

import logging
import sys

_FMT = "%(asctime)s [%(levelname)s] %(name)s — %(message)s"
_DATE_FMT = "%H:%M:%S"

# Configure the root logger once so all child loggers inherit the handler.
_root = logging.getLogger("src")
if not _root.handlers:
    _handler = logging.StreamHandler(sys.stdout)
    _handler.setFormatter(logging.Formatter(fmt=_FMT, datefmt=_DATE_FMT))
    _root.addHandler(_handler)
_root.setLevel(logging.DEBUG)


def get_logger(name: str) -> logging.Logger:
    """Return a logger namespaced under 'src.*'."""
    return logging.getLogger(name)
