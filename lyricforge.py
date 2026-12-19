"""LyricForge desktop entry point."""

import argparse
from pathlib import Path
from tkinter import Tk

from tools.studio_ui import Studio


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", type=Path)
    parser.add_argument("--lyrics", type=Path)
    parser.add_argument("--beats", type=Path)
    parser.add_argument("--background", type=Path, action="append", default=[])
    parser.add_argument("--font", type=Path)
    parser.add_argument("--family", default="DejaVu Sans")
    parser.add_argument("--smoke", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    root = Tk()
    Studio(root, args)
    if args.smoke:
        root.after(350, root.destroy)
    root.mainloop()


if __name__ == "__main__":
    main()
