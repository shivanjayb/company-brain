"""Application-wide logging configuration."""
import logging
import sys


def setup_logging(level=logging.INFO):
    fmt = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(fmt, datefmt="%H:%M:%S"))
    root = logging.getLogger("company_brain")
    root.setLevel(level)
    root.handlers.clear()
    root.addHandler(handler)
    return root
