---
name: swiss-slide-image
description: Create exact 16:9 Swiss International Style slide images from supplied text and optional portraits. Use for typographic quotation, Scripture, title, and portrait-name slides where wording, multilingual glyphs, safe margins, and PowerPoint-ready PNG output must remain precise.
---

# Swiss Slide Image

Create a restrained, presentation-ready slide image with deterministic typography. Preserve the user's wording exactly.

## Default design system

- Canvas: 1920 x 1080 PNG, exact 16:9.
- Palette: warm off-white background, near-black type, and an optional Swiss-red block behind a selected text role.
- Layout: asymmetric modular grid, strong scale contrast, generous negative space.
- Decoration: no rules, borders, shadows, gradients, icons, or extra copy unless requested.
- Typography: use the bundled Archivo Narrow and Noto Sans Malayalam fonts through the renderer. Do not ask an image model to render final text.

## Choose a mode

- `typographic`: quotations, Scripture, statements, and dominant-word slides.
- `portrait`: a supplied portrait paired with a stacked name or title.

Read [references/specification.md](references/specification.md) before creating the JSON render specification. Read only the mode being used.

## Workflow

1. Capture the exact text, punctuation, capitalization, citation, and requested language. Do not silently correct or translate it.
2. Choose the smallest suitable mode and identify the dominant word or surname.
3. For a portrait, inspect the source image. If it lacks a clean transparent background, use the built-in image-generation edit flow only to extract the subject. Preserve facial identity, age, expression, glasses, clothing, and pose. Request no text. Verify the PNG has a real alpha channel; a visible checkerboard can still be baked into an opaque image.
4. Write a UTF-8 JSON specification in the task workspace. Keep generated specifications and source images outside this skill directory. Use `portrait_text` for stack position and gaps, and `accent.target_role` when a specific word needs a colour block.
5. Render with:

   ```bash
   python3 scripts/render_swiss_slide.py spec.json output.png --manifest output.manifest.json
   ```

6. Inspect the PNG visually. Check every displayed character against the supplied text, confirm that the dominant element is not cropped, and confirm that portrait identity is intact.
7. Check portrait crop boundaries as well as the subject outline. If a source-image edge is visible on a shoulder, garment, or head, increase `portrait.scale` or adjust the offsets so that edge exits through a slide boundary. Keep `portrait.edge_check` enabled unless the hard crop is intentional.
8. Confirm the PNG is 1920 x 1080 and keep all meaningful content inside safe margins. Iterate by changing the JSON specification, not by painting over the output.
9. Return the final PNG path. Mention any portrait preparation performed and any unverified risk.

## Invariants

- The renderer is the source of truth for final text. Image generation may prepare a portrait but must not add or redraw typography.
- Treat alpha validation and exposed portrait-edge validation as render gates, not optional visual polish.
- Use exact UTF-8 text from the user. Preserve Malayalam vowel signs, chillus, conjuncts, punctuation, and word order.
- Do not include local usernames, absolute personal paths, source-image names, or unapproved task-specific content in the skill repository or reusable examples.
- Do not publish, upload, or share source portraits unless the user separately authorizes that action.
- Save non-destructively. Do not overwrite an existing deliverable unless the user asks for replacement.
