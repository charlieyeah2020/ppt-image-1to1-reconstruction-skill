#!/usr/bin/env python3
"""Compare a source slide image with a rendered PPT preview."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont


def default_regions(width: int, height: int) -> dict[str, tuple[int, int, int, int]]:
    return {
        "header": (0, 0, width, int(height * 0.18)),
        "main": (0, int(height * 0.18), width, int(height * 0.74)),
        "footer": (0, int(height * 0.74), width, height),
        "main_left": (0, int(height * 0.18), int(width * 0.33), int(height * 0.74)),
        "main_center": (int(width * 0.33), int(height * 0.18), int(width * 0.66), int(height * 0.74)),
        "main_right": (int(width * 0.66), int(height * 0.18), width, int(height * 0.74)),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--preview", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--regions-json", help="Optional JSON object mapping region names to [x1,y1,x2,y2].")
    return parser.parse_args()


def load_rgb(path: str | Path) -> Image.Image:
    return Image.open(path).convert("RGB")


def edge_image(img: Image.Image) -> Image.Image:
    return img.convert("L").filter(ImageFilter.FIND_EDGES)


def metrics_for(src_arr: np.ndarray, prv_arr: np.ndarray) -> dict[str, float]:
    diff = np.abs(src_arr.astype(np.int16) - prv_arr.astype(np.int16))
    return {
        "mae": float(diff.mean()),
        "p95": float(np.percentile(diff, 95)),
        "max": float(diff.max()),
        "changed_pixel_ratio_gt_32": float((diff.max(axis=2) > 32).mean()),
        "changed_pixel_ratio_gt_64": float((diff.max(axis=2) > 64).mean()),
    }


def main() -> None:
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    src = load_rgb(args.source)
    preview = load_rgb(args.preview).resize(src.size, Image.Resampling.LANCZOS)

    src_arr = np.asarray(src)
    prv_arr = np.asarray(preview)
    diff = np.abs(src_arr.astype(np.int16) - prv_arr.astype(np.int16)).astype(np.uint8)
    diff_l = diff.max(axis=2)

    heat = Image.new("RGB", src.size, "white")
    heat_arr = np.asarray(heat).copy()
    heat_arr[:, :, 0] = np.clip(diff_l * 3, 0, 255)
    heat_arr[:, :, 1] = np.clip(255 - diff_l * 2, 0, 255)
    heat_arr[:, :, 2] = np.clip(255 - diff_l * 2, 0, 255)
    heat = Image.fromarray(heat_arr)
    heat.save(out_dir / "diff_heatmap.png")

    side = Image.new("RGB", (src.width * 2, src.height + 42), "white")
    side.paste(src, (0, 42))
    side.paste(preview, (src.width, 42))
    draw = ImageDraw.Draw(side)
    draw.rectangle((0, 0, side.width, 42), fill=(245, 248, 255))
    draw.text((18, 12), "BEFORE source image", fill=(0, 29, 116))
    draw.text((src.width + 18, 12), "AFTER rendered PPT preview", fill=(0, 29, 116))
    side.save(out_dir / "before_after_side_by_side.png")

    edge_src = edge_image(src)
    edge_prv = edge_image(preview)
    edge_diff = ImageChops.difference(edge_src, edge_prv)
    edge_diff.save(out_dir / "edge_diff.png")

    if args.regions_json:
        regions_doc = json.loads(Path(args.regions_json).read_text(encoding="utf-8"))
        regions = {name: tuple(map(int, box)) for name, box in regions_doc.items()}
    else:
        regions = default_regions(src.width, src.height)

    report = {
        "source": str(args.source),
        "preview": str(args.preview),
        "source_size": list(src.size),
        "preview_resized_to_source": True,
        "overall": metrics_for(src_arr, prv_arr),
        "edge_mae": float(np.asarray(edge_diff).mean()),
        "regions": {},
        "most_different_regions": [],
    }
    for name, box in regions.items():
        x1, y1, x2, y2 = box
        report["regions"][name] = metrics_for(src_arr[y1:y2, x1:x2], prv_arr[y1:y2, x1:x2])
    report["most_different_regions"] = sorted(
        report["regions"].items(),
        key=lambda item: item[1]["mae"],
        reverse=True,
    )[:5]
    (out_dir / "difference_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(json.dumps({
        "overall_mae": round(report["overall"]["mae"], 3),
        "edge_mae": round(report["edge_mae"], 3),
        "top_regions": [(name, round(vals["mae"], 3)) for name, vals in report["most_different_regions"]],
        "outputs": [str(out_dir / name) for name in ("before_after_side_by_side.png", "diff_heatmap.png", "edge_diff.png", "difference_report.json")],
    }, indent=2))


if __name__ == "__main__":
    main()
