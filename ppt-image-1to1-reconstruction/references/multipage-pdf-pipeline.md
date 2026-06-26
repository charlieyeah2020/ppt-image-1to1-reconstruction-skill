# Multipage PDF Pipeline

Use this for PDFs or batches of images where loading every page into model context would waste tokens.

## Artifact Layout

```text
source/
  page_001.png
  page_002.png
scratch/
  page_001.ocr.json
  page_001.text_groups.json
  page_001.layers.json
  page_001.regions.json
  page_001.qa.json
  deck_qa_summary.json
svg/
  page_001/
assets/
  page_001/
output/
  deck_editable.pptx
```

## Page Pipeline

1. Convert PDF pages to images at one fixed DPI.
2. Run OCR per page and save raw OCR boxes.
3. Group text per page into semantic modules:
   - same baseline or line group
   - same font style and color
   - small horizontal or vertical gap
   - same meaning block, such as a header, bullet, diagnostic paragraph, or card label
4. Classify visual objects:
   - native shapes for flat geometry
   - transparent SVG for icons and line art
   - cropped raster only for photos/screenshots/logos that cannot be made editable
5. Build one slide per page.
6. Run structural audit, render, and before/after comparison per page.
7. Create a compact deck QA summary.

## Token Discipline

Keep large artifacts on disk. Bring only this into model context:

- Page dimensions and page count.
- OCR correction summary.
- Text group count and high-risk groups.
- Vector layer count and layers that use `force_square` or `solid_fill`.
- QA status per page.
- Paths to failing crops, heatmaps, and reports.

Do not paste all OCR JSON or all page images into the chat. When a 10-page deck has repeated layouts, inspect one representative page deeply, then apply the same layout rules to similar pages and let QA identify outliers.

## Parallelism

Safe to run in parallel:

- PDF page rendering.
- OCR extraction.
- source-vector layer generation.
- per-page before/after comparison.
- per-page PPTX audit after page generation.

Keep final PPTX assembly deterministic by ordering slides by page number.

## Quality Gates

Every page must pass:

- PPTX package validity.
- Editable text present.
- No full-page screenshot fallback.
- `audit_pptx_reconstruction.py` has zero hard failures.
- before/after report exists.
- Any failing visual region is either fixed or listed as a known limitation.

For 100 percent visual match requests, always provide the QA folder along with the PPTX so the remaining differences are inspectable.
