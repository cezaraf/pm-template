#!/usr/bin/env python3
"""Lançador fino do pmctl (Python 3.9+ stdlib puro, zero dependências externas)."""
from __future__ import annotations

import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from pmctl_lib.cli import main  # noqa: E402


if __name__ == "__main__":
    sys.exit(main())
