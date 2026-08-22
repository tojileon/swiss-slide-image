# Swiss Slide Image

A Codex skill for creating exact 16:9 slide images in Swiss International Typographic Style, ready to use in PowerPoint, Keynote, Google Slides, and other presentation software.

The skill separates two jobs:

1. Optional image generation prepares a portrait or removes a background.
2. A deterministic renderer places all final text with bundled open-source fonts.

This avoids misspelled names, malformed Malayalam glyphs, inconsistent dimensions, and accidental decorative clutter.

## Example

[![Swiss-style portrait slide with stacked typography and a red accent block](assets/examples/portrait-accent-slide.png)](assets/examples/portrait-accent-slide.png)

*Portrait mode with controlled text rhythm, role-targeted emphasis, and a boundary-safe crop.*

## Capabilities

- 1920 x 1080 PowerPoint-ready PNG output
- Typographic quotation and dominant-word layouts
- Portrait-and-name layouts
- Exact English and Malayalam text rendering
- Optional Swiss-red blocks behind any selected text role
- Configurable portrait text-stack position and role spacing
- Detection of exposed portrait source-image edges
- Portable JSON specifications and path-free manifests
- Bundled Archivo Narrow and Noto Sans Malayalam fonts under the SIL Open Font License

## Requirements

- Python 3.10 or later
- Pillow with libraqm support for Malayalam text shaping

Install the Python dependency in an isolated environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Use as a Codex skill

Place this repository in the Codex skills directory, or link the repository there. For a standard Codex installation:

```bash
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
ln -s "$(pwd)" "${CODEX_HOME:-$HOME/.codex}/skills/swiss-slide-image"
```

The installed skill folder must contain `SKILL.md` at its root.

Invoke it with a request such as:

```text
Use $swiss-slide-image to create a 16:9 typographic slide from this exact quotation. Make the final word dominant and use no lines.
```

See [references/specification.md](references/specification.md) for the portable JSON format used by the renderer.

## Direct renderer usage

```bash
python3 scripts/render_swiss_slide.py spec.json slide.png --manifest slide.manifest.json
```

The manifest contains the exact rendered strings, canvas dimensions, font filenames, and specification hash. It does not store source-image or filesystem paths.

## Privacy

The repository contains one explicitly authorized, flattened presentation example under `assets/examples/`. Its source portrait is not published separately, and the PNG contains no local username, machine-specific path, or embedded metadata. Keep other render specifications, user-provided media, and task outputs in the active task workspace unless the user separately authorizes publication.

## Licensing

The renderer and skill instructions use the MIT License. Bundled fonts retain their separate SIL Open Font License files under `assets/fonts/`.
