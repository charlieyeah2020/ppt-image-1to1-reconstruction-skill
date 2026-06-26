#!/usr/bin/env python3
"""Audit reconstructed PPTX packages for common image-to-PPT regressions."""

from __future__ import annotations

import argparse
import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
}
EMU_PER_INCH = 914400


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pptx", required=True)
    parser.add_argument("--report", required=True)
    parser.add_argument(
        "--aspect-name-regex",
        default=r"(circle|badge|icon|question|step)",
        help="Object names matching this regex are checked for near-square extents.",
    )
    parser.add_argument("--aspect-tolerance", type=float, default=0.03)
    parser.add_argument(
        "--palette-json",
        help="Optional JSON array of {'name_regex':'...', 'fill':'RRGGBB'} rules.",
    )
    return parser.parse_args()


def text_lines(shape: ET.Element) -> list[str]:
    lines: list[str] = []
    for paragraph in shape.findall(".//a:p", NS):
        parts = [node.text or "" for node in paragraph.findall(".//a:t", NS)]
        line = "".join(parts).strip()
        if line:
            lines.append(line)
    return lines


def shape_name(shape: ET.Element) -> str:
    node = shape.find(".//p:cNvPr", NS)
    return node.attrib.get("name", "") if node is not None else ""


def shape_extent(shape: ET.Element) -> tuple[int, int] | None:
    ext = shape.find(".//a:xfrm/a:ext", NS)
    if ext is None:
        return None
    try:
        return int(ext.attrib["cx"]), int(ext.attrib["cy"])
    except (KeyError, ValueError):
        return None


def shape_fills(shape: ET.Element) -> list[str]:
    fills: list[str] = []
    for node in shape.findall(".//a:solidFill/a:srgbClr", NS):
        val = node.attrib.get("val")
        if val:
            fills.append(val.upper())
    return fills


def suspicious_line_breaks(lines: list[str]) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if re.fullmatch(r"[A-Za-z]{1,2}", stripped):
            issues.append({"line": stripped, "reason": "isolated_latin_fragment"})
        if idx == 0:
            continue
        prev = lines[idx - 1].strip()
        if re.search(r"[A-Za-z]{3,}$", prev) and re.match(r"^[a-z]{1,3}\b", stripped):
            issues.append({"line": f"{prev}\\n{stripped}", "reason": "latin_word_split"})
    return issues


def slide_paths(pptx: zipfile.ZipFile) -> list[str]:
    return sorted(
        name for name in pptx.namelist()
        if name.startswith("ppt/slides/slide") and name.endswith(".xml")
    )


def parse_palette(path: str | None) -> list[dict[str, str]]:
    if not path:
        return []
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("palette-json must be a JSON array")
    return data


def add_issue(issues: list[dict], kind: str, **kwargs) -> None:
    issues.append({"kind": kind, **kwargs})


def audit(args: argparse.Namespace) -> dict:
    issues: list[dict] = []
    summary = {
        "slides": 0,
        "text_shapes": 0,
        "square_checked_objects": 0,
        "media_files": 0,
    }
    aspect_re = re.compile(args.aspect_name_regex, re.I)
    palette_rules = parse_palette(args.palette_json)

    with zipfile.ZipFile(args.pptx) as pptx:
        for name in pptx.namelist():
            if name.startswith("ppt/media/"):
                summary["media_files"] += 1
                if pptx.getinfo(name).file_size == 0:
                    add_issue(issues, "zero_byte_media", file=name)

        for slide_path in slide_paths(pptx):
            summary["slides"] += 1
            root = ET.fromstring(pptx.read(slide_path))
            objects = root.findall(".//p:sp", NS) + root.findall(".//p:pic", NS)
            for obj in objects:
                name = shape_name(obj)
                lines = text_lines(obj)
                if lines:
                    summary["text_shapes"] += 1
                    for detail in suspicious_line_breaks(lines):
                        add_issue(
                            issues,
                            "suspicious_line_break",
                            slide=slide_path,
                            object=name,
                            text="\n".join(lines),
                            **detail,
                        )

                extent = shape_extent(obj)
                if extent and name and aspect_re.search(name):
                    cx, cy = extent
                    ratio = abs(cx - cy) / max(cx, cy)
                    summary["square_checked_objects"] += 1
                    if ratio > args.aspect_tolerance:
                        add_issue(
                            issues,
                            "aspect_ratio_drift",
                            slide=slide_path,
                            object=name,
                            width_in=round(cx / EMU_PER_INCH, 4),
                            height_in=round(cy / EMU_PER_INCH, 4),
                            drift_ratio=round(ratio, 4),
                        )

                fills = shape_fills(obj)
                for rule in palette_rules:
                    if name and re.search(rule["name_regex"], name, re.I):
                        expected = rule["fill"].lstrip("#").upper()
                        if expected not in fills:
                            add_issue(
                                issues,
                                "palette_mismatch",
                                slide=slide_path,
                                object=name,
                                expected=expected,
                                actual=fills,
                            )

    return {
        "pptx": str(args.pptx),
        "status": "fail" if issues else "pass",
        "summary": summary,
        "issues": issues,
    }


def main() -> None:
    args = parse_args()
    report = audit(args)
    Path(args.report).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"status": report["status"], "issues": len(report["issues"]), "report": args.report}, indent=2))


if __name__ == "__main__":
    main()
