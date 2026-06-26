---
name: ppt-image-1to1-reconstruction
description: Use when converting JPG, PNG, screenshots, or PDF slide pages into editable PPTX, especially when text wraps unexpectedly, vector icons deform, colors drift, multipage PDFs need low-token processing, or before/after visual QA is required.
---

# PPT Image 1:1 Reconstruction

## Core Posture

Rebuild the slide, do not use a full-slide screenshot as the final background. Ordinary text must become editable PPT text boxes. Simple geometry and flat fills should be native PowerPoint shapes. Complex icons, arrows, and decorations should become separate transparent SVG or image layers.

When 1:1 visual fidelity matters more than semantic vector purity, vectorize source-image crops into transparent SVG run-length geometry, then overlay corrected editable text. Use this for detailed icons, maps, line art, and hard-to-redraw decorations whose original vector paths are unavailable. Do not use RLE source vectorization for large flat blue cards, headers, or badges when a native shape with exact fill can represent the same object.

Primary fonts:

- Chinese and mixed Chinese text: `Microsoft YaHei`
- English-only text: `Arial`
- Mixed strings may use one text box with language-specific runs when the generator supports it.

## Workflow

1. Create a local workspace beside the source image:
   - `source/` for original images
   - `assets/page_###/` for cropped raster objects such as photos
   - `svg/page_###/` for hand SVG and source-vectorized SVG layers
   - `layouts/` for reconstruction JSON or build scripts
   - `scratch/` for OCR, previews, QA reports, and before/after images
   - `output/` for final PPTX

2. OCR and correct text:
   - Prefer a real OCR engine when available. On macOS, `ocrmac` with Vision works well if installed locally into task deps.
   - Save raw OCR with boxes.
   - Manually correct OCR errors and join diagnostic/body text into editable, contiguous text strings.
   - Keep line breaks only when they are needed for layout.
   - Group adjacent OCR boxes into semantic text modules by baseline overlap, line spacing, x-gap, style, and meaning. Do not create one text box per OCR token unless the source really has independent labels.

3. Inventory graphics:
   - Native PPT shapes: cards, rounded rectangles, simple lines, dividers, plain bands, flat color headers, flat circles, numbered badges.
   - Transparent SVG: arrows, icons, line art, detailed decorative maps, source-vectorized details.
   - Cropped PNG/JPG: photos, screenshots, logos, complex raster material.

4. Vectorize source crops when hand SVG is visibly off:
   - Read `references/source-vector-manifest.md`.
   - Write a `layers.json` with crop boxes and masks.
   - Run `scripts/vectorize_source_layers.py`.
   - Use `fill_holes: true` for tab/ribbon backgrounds so original text knockouts do not survive under editable text.
   - Use `solid_fill: "#RRGGBB"` for flat-color vector layers that must preserve a known brand color.
   - Use `force_square: true` for circles, badges, and icon disks. Insert the generated layer using `placement_box`, not the raw crop box.

5. Build the PPTX:
   - Use PptxGenJS or python-pptx.
   - Insert source-vectorized SVGs as independent picture objects.
   - Overlay editable text on top of tab/background SVGs.
   - Keep object names descriptive.
   - Name circle-like objects with `circle`, `badge`, `icon`, `question`, or `step` so the audit script can check aspect ratio.
   - For header labels and step cards, widen text boxes by 8-15 percent before reducing font size. Do not rely on PowerPoint auto-wrap for labels that must stay on one line.
   - If the source has an intentional line break, set it explicitly. If a word only wraps because the textbox is too narrow, fix the textbox or font size before exporting.
   - Repack with `scripts/repack_pptx.py` if package QA treats ZIP directory entries as zero-byte media.

6. Run structural QA:
   - Run `scripts/audit_pptx_reconstruction.py` on the PPTX before visual signoff.
   - Fail the iteration if the report has `suspicious_line_break`, `aspect_ratio_drift`, `palette_mismatch`, or `zero_byte_media`.
   - Treat these as regressions even when the slide looks acceptable in one renderer, because PowerPoint may reflow text or stretch SVGs differently.

7. Render and compare:
   - Export PPTX to PDF/PNG with LibreOffice or another available renderer.
   - Run `scripts/compare_before_after.py`.
   - Inspect side-by-side, heatmap, and edge diff.
   - Iterate on the highest-difference regions first.

8. Final QA:
   - Confirm PPTX has slides, media, and editable text runs.
   - Confirm no zero-byte media and no placeholder text.
   - Confirm preview has no text clipping, doubled text, missing icons, or full-slide screenshot fallback.
   - Report output PPTX, preview, text map, SVG manifest, and known residual differences.

9. Self-improvement:
   - If a reconstruction failure appears twice, write or update a regression check before changing the workflow.
   - Keep the check inside `scripts/test_reconstruction_guards.py` or a focused sibling script.
   - Re-run the guard tests plus the slide-specific render compare before calling the skill update complete.

## Important Heuristics

- Do not vectorize text into SVG unless it is a logo or wordmark. OCR it and rebuild as text.
- For exact-looking tabs or arrows, source-vectorize the colored background only and overlay editable text.
- If vectorized crops include unwanted text, either tighten the mask or use `fill_holes: true`.
- If decorative crops pollute nearby title text, shift the crop or use a light-color mask that excludes dark text.
- If a rendered text line wraps unexpectedly, widen the textbox first, then slightly reduce font size.
- If English text splits inside a word, treat it as a hard failure. Example: `Retentio` plus `n`.
- If a circle becomes an oval, the root cause is usually non-square crop placement or independent x/y scaling. Use native circles or `force_square: true` plus `placement_box`.
- If a flat blue region shows horizontal stripes, it was probably RLE-vectorized from a gradient or anti-aliased crop. Replace it with a native shape or use `solid_fill`.
- Use exact palette values for recurring brand colors. Do not let per-crop median/quantized colors drift across pages.
- Keep a before/after report for every serious iteration; do not rely only on eyeballing.

## Multipage PDF Low-Token Strategy

For PDFs or 10+ page batches, do not paste every page into context. Use files and manifests:

1. Convert PDF pages to numbered images at a fixed DPI.
2. For each page, save OCR JSON, grouped text JSON, vector layer manifest, and QA report.
3. Process pages with deterministic scripts in parallel when possible.
4. Bring only compact page summaries and failing crop paths into model context.
5. Reuse layout decisions across similar pages instead of re-analyzing every pixel verbally.
6. Produce one PPTX with one editable slide per source page.
7. Use a page-level QA table with pass/fail metrics and inspect only failing heatmaps.

Read `references/multipage-pdf-pipeline.md` before handling a multi-page PDF.

## Scripts

Vectorize source-image layers:

```bash
python scripts/vectorize_source_layers.py \
  --source source/page_001.png \
  --layers-json scratch/page_001.layers.json \
  --out-dir svg/page_001/source_vectorized \
  --manifest scratch/source_vectorized_manifest.json
```

Compare rendered PPT preview to source:

```bash
python scripts/compare_before_after.py \
  --source source/page_001.png \
  --preview scratch/rendered/page_001_preview.png \
  --out-dir scratch/before_after
```

Repack PPTX:

```bash
python scripts/repack_pptx.py output/deck_editable.pptx
```

Audit PPTX structure:

```bash
python scripts/audit_pptx_reconstruction.py \
  --pptx output/deck_editable.pptx \
  --report scratch/pptx_audit.json
```

Run guard regressions after editing this skill or its scripts:

```bash
python scripts/test_reconstruction_guards.py
```

## References

- `references/source-vector-manifest.md`: manifest schema and masking rules for source-derived transparent SVG layers.
- `references/qa-sop.md`: before/after QA loop and acceptance checklist.
- `references/failure-prevention.md`: recurring failures and required prevention gates.
- `references/multipage-pdf-pipeline.md`: low-token workflow for multi-page PDF or batch image inputs.
