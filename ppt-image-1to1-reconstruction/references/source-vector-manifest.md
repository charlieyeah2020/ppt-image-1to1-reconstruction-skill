# Source Vector Manifest

Use source vectorization when the original vector asset is unavailable and a hand-redrawn SVG is visibly different from the screenshot.

## Manifest Shape

```json
{
  "layers": [
    {
      "name": "src_tab_01",
      "box": [42, 158, 276, 201],
      "mask": "blue",
      "fill_holes": true
    },
    {
      "name": "icon_question_circle",
      "box": [1310, 328, 1392, 410],
      "mask": "blue",
      "shape": "circle",
      "force_square": true,
      "solid_fill": "#003DA6"
    },
    {
      "name": "src_globe_map",
      "box": [1305, 0, 1672, 155],
      "mask": "light_blue_decor",
      "stride": 2
    }
  ]
}
```

`box` is `[x1, y1, x2, y2]` in source-image pixels.

## Masks

- `blue`: dark and medium blue icons, tabs, arrows, line art.
- `light_blue_decor`: pale blue decorative maps or meshes. Use this to avoid catching dark title text.
- `cyan_on_blue`: bright cyan line art over dark blue backgrounds.
- `nonwhite`: anything different from a white background. Use carefully because it can capture text.
- `all`: preserve all crop pixels as vector rectangles.

## Options

- `fill_holes: true`: fill text knockouts and holes inside colored ribbons or tabs before vectorizing. Use this for tab backgrounds that will receive editable text overlays.
- `stride`: skip rows in dense decorations to reduce SVG size. `2` is usually enough for pale map/mesh backgrounds.
- `solid_fill: "#RRGGBB"`: force every masked vector rectangle to an exact color. Use for brand-color tabs, icon disks, and other flat-color layers where median or quantized color drift is unacceptable.
- `force_square: true` or `pad_square: true`: pad the SVG viewBox to a square while keeping transparent background. Use for circles, badges, step numbers, and icon disks so PowerPoint does not stretch them into ovals.
- `shape`: optional intent label such as `circle`, `badge`, `arrow`, or `map`. Use names and shape labels that make QA easier.

The generated manifest includes `placement_box`. When `force_square` is used, insert the SVG with `placement_box`, not `source_box`, because the crop may have been padded to preserve aspect ratio.

## Placement

Insert ordinary generated SVGs back into the PPT at the same source box dimensions. If the manifest has a different `placement_box`, use `placement_box`.

For flat circles and badges, prefer native PPT circles. Use source-vectorized circles only when the source edge texture or icon interior is hard to redraw, and still enforce square placement.

Do not use source-vectorized text as the only text layer. It is acceptable only as an underlying visual support for logos, wordmarks, or decorative text that should not be edited.
