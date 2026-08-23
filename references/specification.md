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

- `mode` must be `statement`, `typographic`, or `portrait`.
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
- Statement mode does not use `target_role`; set `accent: true` on each exact inline run that needs a block.
- `inverse_text: true` renders the selected text in the background colour. It defaults to `false` for backward compatibility.
- `padding_x` and `padding_y` are non-negative reference pixels at 1920 x 1080 and scale with the canvas.
- With no `target_role`, typographic mode retains the small decorative block and portrait mode accents `suffix` when that role exists.

## Statement mode

Use `statement` for continuous copy set at one auto-fitted scale. Lines are explicit so questions, clauses, and other semantic units remain readable. A line contains one or more adjacent runs; any run can receive an accent block without forcing surrounding punctuation into that block.

```json
{
  "mode": "statement",
  "canvas": {"width": 1920, "height": 1080},
  "palette": {
    "background": "#F6F3EB",
    "foreground": "#17324D",
    "accent": "#147D52"
  },
  "accent": {
    "enabled": true,
    "inverse_text": true,
    "padding_x": 18,
    "padding_y": 10
  },
  "statement": {
    "text": "Does the layout serve its purpose? Can every choice be explained? That is clarity.",
    "lines": [
      [{"text": "Does the layout serve"}],
      [{"text": "its purpose?"}],
      [{"text": "Can every choice be explained?"}],
      [
        {"text": "That is "},
        {"text": "clarity", "accent": true},
        {"text": "."}
      ]
    ],
    "typography": {
      "minimum_size": 48,
      "maximum_size": 560,
      "weight": 700,
      "line_height_factor": 1.4
    },
    "layout": {
      "margin_x": 96,
      "margin_y": 80,
      "accent_gap": 5,
      "offset_y": 0
    }
  }
}
```

- `statement.text` is the exact supplied wording without layout line breaks.
- `lines` contains 1 to 10 explicit display lines. Each line contains 1 to 16 runs.
- Joining the runs within each line, then joining the lines with single spaces, must reconstruct `statement.text` exactly. Rendering stops when they differ.
- A run needs non-empty `text`. Set `accent: true` only on the exact phrase to place inside the block. Accented runs cannot contain outer spaces.
- Set `accent.enabled: true` when any run is accented. For an explicit no-emphasis slide, set it to `false` and omit `accent` from every run.
- Multiple accented runs are allowed. They share the configured accent colour, padding, and inverse-text treatment.
- All lines use one auto-fitted font size. `minimum_size` accepts 24 to 560 reference pixels; `maximum_size` accepts 24 to 720 and cannot be smaller than the minimum.
- `weight` accepts 100 to 900. `line_height_factor` accepts 1.0 to 2.0 and controls the exact baseline-to-baseline distance.
- `margin_x` accepts 0 to 600 and `margin_y` accepts 0 to 400 reference pixels at 1920 x 1080.
- `accent_gap` accepts 0 to 80 reference pixels and adds breathing room after an accent block before the next run, such as a full stop outside the block.
- `offset_y` accepts -400 to 400 reference pixels. Rendering stops if the offset moves content outside the configured safe margins.
- Prefer complete questions and clauses as line groups. A slightly smaller font is better than beginning a new sentence at the end of the preceding line.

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
- `--manifest` writes a portable JSON record containing the canvas, exact text, font filenames, specification hash, rendered content bounds, and edge clearances. It never stores source or output paths.
- For statement mode, the manifest also records the display lines, accented phrases, resolved font size, resolved line height, and line-height factor.
