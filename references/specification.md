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

### Accent blocks

An accent can remain decorative or sit behind one selected text role:

```json
{
  "accent": {
    "enabled": true,
    "target_role": "dominant",
    "inverse_text": true,
    "padding_x": 29,
    "padding_y": 13
  }
}
```

- `target_role` is optional. It must identify exactly one element when supplied.
- Typographic roles are `eyebrow`, `lead`, `dominant`, `support`, and `citation`.
- Portrait roles are `prefix`, `first`, `last`, and `suffix`.
- `inverse_text: true` renders the selected text in the background colour. It defaults to `false` for backward compatibility.
- `padding_x` and `padding_y` are non-negative reference pixels at 1920 x 1080 and scale with the canvas.
- With no `target_role`, typographic mode retains the small decorative block and portrait mode accents `suffix` when that role exists.

## Typographic mode

Use one `dominant` element. Other supported roles are `eyebrow`, `lead`, `support`, and `citation`. Element order controls whether supporting text appears above or below the dominant element.

```json
{
  "mode": "typographic",
  "accent": {
    "enabled": true,
    "target_role": "dominant",
    "inverse_text": true
  },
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
  "accent": {
    "enabled": true,
    "target_role": "last",
    "inverse_text": true,
    "padding_x": 36,
    "padding_y": 24
  },
  "portrait": {
    "path": "portrait-cutout.png",
    "side": "right",
    "require_alpha": true,
    "edge_check": true,
    "scale": 1.08,
    "offset_x": 0,
    "offset_y": 80
  },
  "portrait_text": {
    "offset_y": 48,
    "gaps": {
      "prefix": 48,
      "first": 36,
      "last": 32,
      "suffix": 0
    }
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
- `edge_check` defaults to the value of `require_alpha`. When enabled, rendering stops if a sustained opaque source-image edge remains visible inside the canvas. Increase `scale` or adjust the offsets so that crop exits through a slide boundary. Disable it only for an intentional hard crop.

### Portrait text rhythm

`portrait_text` is optional and controls the stacked text without changing the portrait:

- `offset_y` moves the complete stack from its default position. It accepts `-600` to `600` reference pixels.
- `gaps` sets the space after each present role. Values are `0` to `400` reference pixels.
- Default gaps are `prefix: 28`, `first: 12`, `last: 32`, and `suffix: 0`.
- Reference pixels scale with the canvas height, so a specification keeps the same rhythm at other 16:9 sizes.

Use the smallest adjustment that establishes hierarchy. Check the rendered slide rather than treating large numerical gaps as inherently better.

## Command options

```text
render_swiss_slide.py SPEC OUTPUT [--manifest FILE] [--validate-only]
```

- `--validate-only` checks the specification and dependencies without writing an image.
- `--manifest` writes a portable JSON record containing the canvas, exact text, font filenames, and specification hash. It never stores source or output paths.
