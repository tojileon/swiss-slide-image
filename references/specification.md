# Render specification

The renderer reads one UTF-8 JSON file. Paths inside the specification are resolved relative to that JSON file. Use relative paths when practical.

## Shared fields

```json
{
  "mode": "typographic",
  "canvas": {"width": 1920, "height": 1080},
  "palette": {
    "background": "#F6F3EB",
    "foreground": "#111111",
    "accent": "#E63323"
  },
  "accent": {"enabled": false},
  "elements": []
}
```

- `mode` must be `typographic` or `portrait`.
- `canvas` is optional. If supplied, it must be 16:9 and at least 1280 x 720.
- `palette` is optional. Colours must be six-digit hexadecimal values.
- `accent.enabled` defaults to `false`. The renderer uses blocks only, never lines.
- `fonts.latin` and `fonts.malayalam` can override the bundled fonts. Paths are relative to the JSON file.
- Each element needs non-empty `text` and a supported `role`. Text is rendered as supplied and is not Unicode-normalized.

## Typographic mode

Use one `dominant` element. Other supported roles are `eyebrow`, `lead`, `support`, and `citation`. Element order controls whether supporting text appears above or below the dominant element.

```json
{
  "mode": "typographic",
  "accent": {"enabled": false},
  "elements": [
    {"role": "eyebrow", "text": "A SHORT OPENING"},
    {"role": "lead", "text": "A SUPPORTING STATEMENT"},
    {"role": "dominant", "text": "FOCUS."},
    {"role": "citation", "text": "SOURCE 1:1"}
  ]
}
```

Keep copy concise. If a supporting statement is long, split it into two elements at a meaningful phrase boundary instead of forcing a tiny font.

## Portrait mode

Use `prefix`, `first`, `last`, and `suffix` roles. `last` is required and becomes the dominant typographic element. The portrait must be a PNG with real transparency by default.

```json
{
  "mode": "portrait",
  "accent": {"enabled": true},
  "portrait": {
    "path": "portrait-cutout.png",
    "side": "right",
    "require_alpha": true,
    "scale": 1.0,
    "offset_x": 0,
    "offset_y": 0
  },
  "elements": [
    {"role": "prefix", "text": "DR."},
    {"role": "first", "text": "ALEX"},
    {"role": "last", "text": "MORGAN"},
    {"role": "suffix", "text": "(CHAIR)"}
  ]
}
```

- `side` can be `right` or `left`; text is placed on the opposite side.
- `scale` must be between `0.5` and `1.5`.
- `offset_x` and `offset_y` are pixel adjustments after fitting the portrait.
- Keep `require_alpha` enabled unless a rectangular photograph is intentionally part of the design.

## Command options

```text
render_swiss_slide.py SPEC OUTPUT [--manifest FILE] [--validate-only]
```

- `--validate-only` checks the specification and dependencies without writing an image.
- `--manifest` writes a portable JSON record containing the canvas, exact text, font filenames, and specification hash. It never stores source or output paths.
