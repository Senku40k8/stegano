"""Lanceur sans installation : python src/main.py <commande> ...

Équivalent de la commande `stegano` installée via `pip install ./src`.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from steglsb.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
