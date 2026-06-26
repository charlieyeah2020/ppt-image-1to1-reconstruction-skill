#!/usr/bin/env python3
"""Create transparent SVG vector layers from source-image crops.

The vectorization uses horizontal run-length rectangles. This preserves the
source crop visually while keeping the output as SVG vector geometry.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--layers-json", required=True, help="JSON file with a top-level layers array.")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--manifest", required=True)
    return parser.parse_args()


def mask_pixels(arr: np.ndarray, kind: str) -> np.ndarray:
    r = arr[:, :, 0].astype(np.int16)
    g = arr[:, :, 1].astype(np.int16)
    b = arr[:, :, 2].astype(np.int16)
    if kind == "blue":
        return (b > 90) & (r < 170) & (g < 190) & (b > r + 18)
    if kind == "light_blue_decor":
        return (b > 145) & (g > 80) & (r < 205) & (b > r + 22)
    if kind == "cyan_on_blue":
        return (b > 115) & (g > 80) & (r < 90) & ((g + b) > 260)
    if kind == "nonwhite":
        return np.maximum.reduce([255 - r, 255 - g, 255 - b]) > 18
    return np.ones(arr.shape[:2], dtype=bool)


def fill_row_holes(mask: np.ndarray) -> np.ndarray:
    filled = np.zeros_like(mask)
    for y in range(mask.shape[0]):
        xs = np.where(mask[y])[0]
        if len(xs) > 1:
            filled[y, xs.min():xs.max() + 1] = True
    return filled


def parse_hex_color(value: str | None) -> tuple[int, int, int] | None:
    if not value:
        return None
    cleaned = value.strip().lstrip("#")
    if len(cleaned) != 6:
        raise ValueError(f"Expected #RRGGBB color, got {value!r}")
    return tuple(int(cleaned[i:i + 2], 16) for i in (0, 2, 4))


def quant_color(rgb: np.ndarray, step: int = 12) -> tuple[int, int, int]:
    return tuple(int(round(int(v) / step) * step) for v in rgb[:3])


def square_padding_for_size(width: int, height: int) -> tuple[int, int, int]:
    side = max(width, height)
    return side, (side - width) // 2, (side - height) // 2


def pad_to_square(arr: np.ndarray, mask: np.ndarray) -> tuple[np.ndarray, np.ndarray, int, int]:
    h, w = mask.shape
    side, dx, dy = square_padding_for_size(w, h)
    if side == w == h:
        return arr, mask, 0, 0
    padded_arr = np.full((side, side, 3), 255, dtype=arr.dtype)
    padded_mask = np.zeros((side, side), dtype=bool)
    padded_arr[dy:dy + h, dx:dx + w] = arr
    padded_mask[dy:dy + h, dx:dx + w] = mask
    return padded_arr, padded_mask, dx, dy


def svg_for_crop(
    crop: Image.Image,
    kind: str,
    stride: int = 1,
    fill_holes: bool = False,
    solid_fill: str | None = None,
    force_square: bool = False,
) -> tuple[str, int]:
    arr = np.asarray(crop.convert("RGB"))
    mask = mask_pixels(arr, kind)
    solid_rgb = parse_hex_color(solid_fill)
    paint_arr = arr
    if fill_holes:
        if mask.any():
            fill_color = np.array(solid_rgb, dtype=np.uint8) if solid_rgb else np.median(arr[mask], axis=0).astype(np.uint8)
        else:
            fill_color = np.array(solid_rgb or (0, 58, 166), dtype=np.uint8)
        mask = fill_row_holes(mask)
        paint_arr = arr.copy()
        paint_arr[mask] = fill_color
    elif solid_rgb:
        paint_arr = arr.copy()
        paint_arr[mask] = np.array(solid_rgb, dtype=np.uint8)
    if force_square:
        paint_arr, mask, _, _ = pad_to_square(paint_arr, mask)
    h, w = mask.shape
    rects: list[str] = []
    for y in range(0, h, stride):
        x = 0
        while x < w:
            if not mask[y, x]:
                x += stride
                continue
            color = solid_rgb if solid_rgb else quant_color(paint_arr[y, x])
            start = x
            x += stride
            while x < w and mask[y, x] and (solid_rgb if solid_rgb else quant_color(paint_arr[y, x])) == color:
                x += stride
            run_w = max(stride, x - start)
            rects.append(
                f'<rect x="{start}" y="{y}" width="{run_w}" height="{stride}" '
                f'fill="rgb({color[0]},{color[1]},{color[2]})"/>'
            )
    svg = "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid meet">',
        '<g id="source-vectorized-rle">',
        *rects,
        "</g>",
        "</svg>",
        "",
    ])
    return svg, len(rects)


def main() -> None:
    args = parse_args()
    source = Image.open(args.source).convert("RGB")
    layer_doc = json.loads(Path(args.layers_json).read_text(encoding="utf-8"))
    layers = layer_doc["layers"] if isinstance(layer_doc, dict) else layer_doc
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    for layer in layers:
        x1, y1, x2, y2 = layer["box"]
        crop = source.crop((x1, y1, x2, y2))
        force_square = bool(layer.get("force_square", layer.get("pad_square", False)))
        svg, rect_count = svg_for_crop(
            crop,
            layer["mask"],
            int(layer.get("stride", 1)),
            bool(layer.get("fill_holes", False)),
            layer.get("solid_fill"),
            force_square,
        )
        out_path = out_dir / f"{layer['name']}.svg"
        out_path.write_text(svg, encoding="utf-8")
        placement_box = list(layer["box"])
        if force_square:
            side, dx, dy = square_padding_for_size(x2 - x1, y2 - y1)
            placement_box = [x1 - dx, y1 - dy, x1 - dx + side, y1 - dy + side]
        manifest.append({
            "name": layer["name"],
            "file": str(out_path),
            "source_box": layer["box"],
            "placement_box": placement_box,
            "mask": layer["mask"],
            "solid_fill": layer.get("solid_fill"),
            "force_square": force_square,
            "shape": layer.get("shape"),
            "rect_count": rect_count,
            "transparent_background": True,
            "vector_strategy": "source-color horizontal run-length rectangles",
        })
    Path(args.manifest).write_text(json.dumps({"layers": manifest}, indent=2), encoding="utf-8")
    print(json.dumps({"count": len(manifest), "manifest": args.manifest}, indent=2))


if __name__ == "__main__":
    main()
