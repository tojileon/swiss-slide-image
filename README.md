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
- Auto-fitted statement layouts with explicit semantic line groups
- Inline accent blocks around exact words or phrases, with surrounding punctuation kept separate
- Configurable font range, weight, line-height factor, margins, and vertical offset
- Typographic quotation and dominant-word layouts
- Portrait-and-name layouts
- Exact English and Malayalam text rendering
- Optional Swiss-red blocks behind any selected text role
- Configurable portrait text-stack position and role spacing
- Detection of exposed portrait source-image edges
- Portable JSON specifications and path-free manifests
- Render manifests with resolved typography, content bounds, and edge clearances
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

### Example prompts

Attach any required portrait, then adapt one of these prompts.

#### Portrait with a stressed word

```text
Use $swiss-slide-image with the attached portrait to create a 16:9 Swiss-style slide image. Place the portrait on the right and set the exact text on three lines:

IDEAS
ARE
FRAGILE

Move the text stack slightly below centre and place FRAGILE in a Swiss-red block. Keep the spacing between lines balanced, use no decorative lines, and ensure every portrait source-image boundary exits through a slide edge. Export a 1920 x 1080 PNG for PowerPoint, Keynote, or Google Slides.
```

#### Typographic quotation

```text
Use $swiss-slide-image to create a 16:9 typographic quotation slide.

TEXT: [paste the exact quotation here]

Preserve the wording, punctuation, and capitalization exactly. Make [dominant word or phrase] the visual focus, use an asymmetric Swiss grid with generous negative space, add no portrait or decorative lines, and export a 1920 x 1080 PNG.
```

#### Statement with inline emphasis

```text
Use $swiss-slide-image to create a 16:9 statement slide from this exact text:

TEXT: [paste the exact statement here]

Emphasise only: [exact word or phrase]

Keep complete questions and clauses together when choosing line breaks. Place only the requested phrase in the accent block, keep its trailing punctuation outside unless I explicitly include it, use 1.4x line height, make the type as large as the semantic line grouping safely permits, and export a 1920 x 1080 PNG.
```

#### Exact Malayalam text

```text
Use $swiss-slide-image to create a 16:9 slide from this exact Malayalam text:

TEXT: [paste the exact Malayalam text here]

Preserve every character, vowel sign, conjunct, punctuation mark, and word order. Use restrained Swiss typography, generous negative space, and no decorative lines. Export a 1920 x 1080 PNG for presentation software.
```

See [references/specification.md](references/specification.md) for the portable JSON format used by the renderer.

## Direct renderer usage

```bash
python3 scripts/render_swiss_slide.py spec.json slide.png --manifest slide.manifest.json
```

The manifest contains the exact rendered strings, canvas dimensions, font filenames, specification hash, rendered content bounds, and edge clearances. Statement manifests also contain the resolved font size, line height, display lines, and accented phrases. No manifest stores source-image or filesystem paths.

## Privacy

The repository contains one explicitly authorized, flattened presentation example under `assets/examples/`. Its source portrait is not published separately, and the PNG contains no local username, machine-specific path, or embedded metadata. Keep other render specifications, user-provided media, and task outputs in the active task workspace unless the user separately authorizes publication.

## Licensing

The renderer and skill instructions use the MIT License. Bundled fonts retain their separate SIL Open Font License files under `assets/fonts/`.
