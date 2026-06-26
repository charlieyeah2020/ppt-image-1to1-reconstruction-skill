#!/usr/bin/env python3
"""Repack a PPTX and remove ZIP directory entries."""

from __future__ import annotations

import argparse
import shutil
import zipfile
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("pptx", help="PPTX file to repack in place.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    pptx = Path(args.pptx)
    tmp = pptx.with_suffix(".repacked.pptx")
    with zipfile.ZipFile(pptx, "r") as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            if info.is_dir():
                continue
            zout.writestr(info, zin.read(info.filename))
    shutil.move(tmp, pptx)
    print(f"repacked {pptx}")


if __name__ == "__main__":
    main()
