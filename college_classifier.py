#!/usr/bin/env python3
"""Launcher compatível para o classificador de colleges."""

from pathlib import Path
import sys


_SRC = Path(__file__).resolve().parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from spark_portfolio.college_classifier import main


if __name__ == "__main__":
    sys.exit(main())
