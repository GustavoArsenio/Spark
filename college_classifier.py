#!/usr/bin/env python3
"""Launcher compatível para o classificador de colleges."""

from pathlib import Path
import sys


_SRC = Path(__file__).resolve().parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from spark_portfolio import college_classifier as _implementation

__all__ = [name for name in vars(_implementation) if not name.startswith("_")]


def __getattr__(name):
    return getattr(_implementation, name)


def __dir__():
    return sorted(set(globals()) | set(dir(_implementation)))


if __name__ == "__main__":
    sys.exit(_implementation.main())
