# Failure Prevention

Use this file when a reconstructed PPTX opens with text wrapping, distorted vector objects, or color drift.

## 1. Unexpected Text Wrapping

Observed symptom:

- Header or card text wraps differently in PowerPoint than in the rendered preview.
- English words split across lines, for example `Retentio` plus `n`.
- Chinese labels become uneven because every OCR line or token became a separate text box.

Likely causes:

- Text box width is too close to the measured text width.
- PowerPoint uses different font metrics than the renderer.
- Auto-fit or auto-wrap is doing layout decisions after export.
- OCR boxes were not merged into semantic text modules.

Prevention:

- Group OCR tokens into semantic modules before building PPTX.
- Use explicit line breaks only where the source has an intentional break.
- For headers and step labels, widen text boxes by 8-15 percent before reducing font size.
- Use `Microsoft YaHei` for Chinese and `Arial` for English-only text.
- Run `audit_pptx_reconstruction.py` and fail on `suspicious_line_break`.

## 2. Circles Become Ovals

Observed symptom:

- Round icons, step numbers, or badges become vertically or horizontally stretched.

Likely causes:

- SVG was inserted into a non-square PPT box.
- Source crop was not square, then PowerPoint stretched it to fit.
- Pixel-to-inch conversion used separate x and y scale factors.

Prevention:

- Prefer native PPT circles for flat disks and badges.
- If using SVG, set `force_square: true` in the source-vector layer.
- Insert the layer with generated `placement_box`, not the raw `source_box`.
- Name circle-like objects with `circle`, `badge`, `icon`, `question`, or `step`.
- Run `audit_pptx_reconstruction.py` and fail on `aspect_ratio_drift`.

## 3. Color Drift and RLE Striping

Observed symptom:

- Blue areas do not match across objects or pages.
- Large flat fills show horizontal stripe artifacts.

Likely causes:

- RLE vectorization captured antialiasing, gradients, or screenshot compression.
- Per-crop median color and color quantization drift from the intended palette.
- A flat shape was reconstructed as many source-colored rectangles.

Prevention:

- Use native PPT shapes for flat headers, cards, circles, and bands.
- If source-vectorization is necessary, use `solid_fill: "#RRGGBB"`.
- Keep a deck palette and reuse exact fills across pages.
- Reserve RLE source-vectorization for detailed icons, line art, maps, and hard-to-redraw decorations.
- Add optional palette rules to `audit_pptx_reconstruction.py` for repeated brand objects.

## 4. Self-Improvement Rule

When a failure appears twice:

1. Add a minimal regression to `scripts/test_reconstruction_guards.py` or a focused sibling test.
2. Run it and confirm it fails for the current behavior.
3. Implement the smallest workflow or script change that makes it pass.
4. Re-run the regression and the slide-level before/after comparison.
5. Update this reference if the failure mode is reusable.
