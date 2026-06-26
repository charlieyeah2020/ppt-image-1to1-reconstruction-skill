# PPT Image 1:1 Reconstruction Skill

Codex skill for converting JPG, PNG, screenshot, or PDF slide pages into editable PowerPoint decks.

The skill focuses on:

- OCR text extraction and editable PPT text reconstruction
- Semantic text grouping to avoid broken wrapping
- Native PowerPoint shapes for flat geometry
- Transparent SVG layers for icons, arrows, line art, and source-vectorized details
- Structural PPTX QA for suspicious line breaks, distorted circles, palette drift, and broken media
- Before/after render comparison for visual fidelity
- Low-token multi-page PDF workflow

## Repository Layout

```text
ppt-image-1to1-reconstruction/
  SKILL.md
  agents/openai.yaml
  references/
  scripts/
```

The actual Codex skill is the `ppt-image-1to1-reconstruction/` subdirectory. The repository root contains distribution documentation only.

## Install

Recommended git-based install:

```bash
python3 ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --repo charlieyeah2020/ppt-image-1to1-reconstruction-skill \
  --path ppt-image-1to1-reconstruction \
  --ref main \
  --method git
```

Manual install:

```bash
git clone https://github.com/charlieyeah2020/ppt-image-1to1-reconstruction-skill.git
mkdir -p ~/.codex/skills
cp -R ppt-image-1to1-reconstruction-skill/ppt-image-1to1-reconstruction ~/.codex/skills/
```

Restart Codex after installing so the new skill is discovered.

## Usage

Attach a slide image or PDF and ask Codex:

```text
Use $ppt-image-1to1-reconstruction to convert this slide image into a 1:1 editable PPTX with before/after QA.
```

For multi-page PDFs:

```text
Use $ppt-image-1to1-reconstruction to convert this 10-page PDF into editable PPTX. Keep token usage low, process page artifacts on disk, and provide QA reports.
```

## What The Skill Guards Against

The bundled QA scripts catch recurring reconstruction failures:

- `suspicious_line_break`: English words or labels split unexpectedly in PPT
- `aspect_ratio_drift`: circles, badges, and icon disks stretched into ovals
- `palette_mismatch`: declared palette values do not match expected fills
- `zero_byte_media`: invalid packaged media in PPTX

The source-vector layer generator supports:

- `solid_fill: "#RRGGBB"` to keep exact color values
- `force_square: true` / `pad_square: true` to preserve circular objects
- generated `placement_box` for correct SVG insertion

## Developer Verification

Run from the skill directory:

```bash
cd ppt-image-1to1-reconstruction
python3 -m py_compile scripts/*.py
python3 scripts/test_reconstruction_guards.py
```

Expected final line:

```text
reconstruction guard tests passed
```

## Optional Runtime Tools

The skill can still work with manual inspection, but quality improves with:

- Python 3 with `Pillow` and `numpy`
- LibreOffice for PPTX-to-PDF rendering
- Poppler `pdftoppm` for PDF-to-PNG preview generation
- A local OCR engine such as macOS Vision through `ocrmac`

## Notes

This skill reconstructs editable PowerPoint files from raster sources. Original vector control points cannot be recovered perfectly from screenshots, so the skill combines native PPT shapes, editable text, and transparent SVG layers, then uses before/after QA to drive fidelity.
