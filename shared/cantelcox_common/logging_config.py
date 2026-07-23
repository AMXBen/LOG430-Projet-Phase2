"""Logging structuré JSON."""

from __future__ import annotations

import logging
import sys


def setup_logging(service_name: str, level: str = "INFO") -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format=(
            '{"timestamp":"%(asctime)s","level":"%(levelname)s",'
            f'"service":"{service_name}","message":"%(message)s"}}'
        ),
        stream=sys.stdout,
    )
