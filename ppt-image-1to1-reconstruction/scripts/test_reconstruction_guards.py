#!/usr/bin/env python3
"""Regression checks for image-to-editable-PPT reconstruction guards."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"


def load_script(name: str):
    path = SCRIPTS / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise AssertionError(f"Unable to load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_vectorizer_preserves_circle_box_and_palette() -> None:
    vectorizer = load_script("vectorize_source_layers")
    crop = Image.new("RGB", (8, 12), "white")
    pixels = crop.load()
    for y in range(2, 10):
        for x in range(1, 7):
            pixels[x, y] = (3, 70, 190)

    svg, rect_count = vectorizer.svg_for_crop(
        crop,
        "blue",
        solid_fill="#003DA6",
        force_square=True,
    )

    assert rect_count > 0
    assert 'width="12" height="12"' in svg
    assert 'viewBox="0 0 12 12"' in svg
    assert 'preserveAspectRatio="xMidYMid meet"' in svg
    assert "rgb(0,61,166)" in svg


def make_minimal_pptx(path: Path) -> None:
    slide_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
       xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
  <p:cSld>
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr/>
      <p:sp>
        <p:nvSpPr><p:cNvPr id="2" name="step_05_header"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>
        <p:spPr/>
        <p:txBody>
          <a:bodyPr/>
          <a:lstStyle/>
          <a:p><a:r><a:t>Retentio</a:t></a:r></a:p>
          <a:p><a:r><a:t>n</a:t></a:r></a:p>
        </p:txBody>
      </p:sp>
      <p:pic>
        <p:nvPicPr><p:cNvPr id="3" name="question_icon_circle"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr>
        <p:blipFill/>
        <p:spPr>
          <a:xfrm>
            <a:off x="0" y="0"/>
            <a:ext cx="914400" cy="457200"/>
          </a:xfrm>
        </p:spPr>
      </p:pic>
    </p:spTree>
  </p:cSld>
</p:sld>
"""
    with zipfile.ZipFile(path, "w") as pptx:
        pptx.writestr("[Content_Types].xml", "<Types/>")
        pptx.writestr("ppt/slides/slide1.xml", slide_xml)


def test_pptx_audit_flags_suspicious_word_breaks() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        pptx_path = Path(tmp) / "broken.pptx"
        report_path = Path(tmp) / "report.json"
        make_minimal_pptx(pptx_path)
        cmd = [
            sys.executable,
            str(SCRIPTS / "audit_pptx_reconstruction.py"),
            "--pptx",
            str(pptx_path),
            "--report",
            str(report_path),
        ]
        subprocess.run(cmd, check=True)
        report = json.loads(report_path.read_text(encoding="utf-8"))

    assert report["status"] == "fail"
    assert any(issue["kind"] == "suspicious_line_break" for issue in report["issues"])
    assert any(issue["kind"] == "aspect_ratio_drift" for issue in report["issues"])


def main() -> None:
    test_vectorizer_preserves_circle_box_and_palette()
    test_pptx_audit_flags_suspicious_word_breaks()
    print("reconstruction guard tests passed")


if __name__ == "__main__":
    main()
