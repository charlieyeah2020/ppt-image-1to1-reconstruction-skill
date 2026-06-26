# QA SOP

## Structural Audit

Before visual QA, inspect the PPTX package:

```bash
python scripts/audit_pptx_reconstruction.py \
  --pptx output/deck_editable.pptx \
  --report scratch/pptx_audit.json
```

Hard failures:

- `suspicious_line_break`: a text box contains likely unintended wrapping, such as a Latin word split across lines.
- `aspect_ratio_drift`: an object named like a circle, icon, badge, question, or step is not near-square.
- `palette_mismatch`: an optional palette rule failed.
- `zero_byte_media`: package media is invalid.

Fix structural failures before comparing rendered images.

## Render

Render the PPTX to an image before judging fidelity. Prefer LibreOffice when available:

```bash
soffice --headless --convert-to pdf --outdir scratch/rendered output/deck_editable.pptx
pdftoppm -png -singlefile -r 150 scratch/rendered/deck_editable.pdf scratch/rendered/page_001_preview
```

## Compare

Run:

```bash
python scripts/compare_before_after.py \
  --source source/page_001.png \
  --preview scratch/rendered/page_001_preview.png \
  --out-dir scratch/before_after \
  --regions-json scratch/page_001.regions.json
```

Read:

- `before_after_side_by_side.png`: fastest visual review.
- `diff_heatmap.png`: find gross layout, color, and text-size drift.
- `edge_diff.png`: find shape alignment and missing detail.
- `difference_report.json`: rank regions by MAE.

## Iterate

Fix in this order:

1. Missing or wrong major shapes.
2. Tabs, arrows, icons, and high-contrast line art.
3. Text grouping, position, font size, and wrapping.
4. Circle/badge aspect ratio and icon placement.
5. Flat-fill color drift and unwanted RLE striping.
6. Low-opacity decorations.
7. Small residual color differences.

## Text QA Rules

- Merge adjacent OCR boxes into semantic modules when they share baseline, style, and meaning.
- Use editable text boxes for ordinary text. Do not rely on SVG text for editability.
- Use `Microsoft YaHei` for Chinese and `Arial` for English-only text.
- Avoid PowerPoint auto-wrap for headers, labels, and numbered step cards. Widen the box, reduce font size, or set the intended line break explicitly.
- Treat broken English words and isolated one-letter Latin lines as hard failures.

## Shape and Color QA Rules

- Native PPT circles must have identical width and height.
- SVG circles and icon disks must use `force_square: true` and be inserted with `placement_box`.
- Flat blue headers, disks, and cards should be native shapes or source-vector layers with `solid_fill`.
- RLE source-vectorization is allowed for detailed visual texture, but not for large flat fills if it creates visible horizontal striping.
- Keep a slide-level palette file when a deck repeats brand colors across pages.

## Acceptance

Before final response, verify:

- PPTX opens as a valid package.
- Text is editable PPT text.
- SVG/image layers are independent objects.
- No full-slide screenshot is used as the final background.
- No zero-byte media.
- No placeholder text.
- Preview has no doubled text, clipping, or obvious missing graphics.
- Header text does not split mid-word or into unexpected one-character lines.
- Circles, badges, and icon disks remain visually circular in the rendered preview.
- Main brand colors are consistent across repeated objects.
- Known limitations are stated, especially when source screenshots cannot recover original vector control points.
