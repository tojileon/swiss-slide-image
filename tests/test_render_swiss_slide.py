from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw, features


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "render_swiss_slide.py"
SPEC = importlib.util.spec_from_file_location("render_swiss_slide", SCRIPT)
assert SPEC and SPEC.loader
renderer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(renderer)


class RendererTests(unittest.TestCase):
    def write_spec(self, directory: Path, payload: dict) -> Path:
        path = directory / "spec.json"
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return path

    def test_typographic_render_is_exact_16_by_9(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            spec_path = self.write_spec(
                root,
                {
                    "mode": "typographic",
                    "elements": [
                        {"role": "lead", "text": "FORM FOLLOWS"},
                        {"role": "dominant", "text": "FUNCTION."},
                        {"role": "citation", "text": "DESIGN NOTE 1"},
                    ],
                },
            )
            spec, _ = renderer.load_spec(spec_path)
            config = renderer.validate_spec(spec, spec_path)
            output = root / "slide.png"
            renderer.render(config, output)
            with Image.open(output) as image:
                self.assertEqual(image.size, (1920, 1080))
                self.assertEqual(image.mode, "RGB")
                self.assertNotIn("exif", image.info)

    @unittest.skipUnless(features.check("raqm"), "libraqm is required")
    def test_malayalam_text_is_preserved_in_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            text = "പുതിയ വഴി"
            spec_path = self.write_spec(
                root,
                {
                    "mode": "typographic",
                    "elements": [{"role": "dominant", "text": text}],
                },
            )
            spec, raw = renderer.load_spec(spec_path)
            config = renderer.validate_spec(spec, spec_path)
            manifest_path = root / "manifest.json"
            renderer.write_manifest(manifest_path, config, raw)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["text"], [text])
            self.assertNotIn(str(root), manifest_path.read_text(encoding="utf-8"))

    def test_portrait_mode_composites_a_transparent_subject(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            portrait_path = root / "portrait.png"
            portrait = Image.new("RGBA", (480, 720), (0, 0, 0, 0))
            draw = ImageDraw.Draw(portrait)
            draw.ellipse((80, 30, 400, 350), fill=(165, 130, 105, 255))
            draw.polygon(
                [(50, 700), (130, 280), (350, 280), (430, 700)],
                fill=(30, 34, 40, 255),
            )
            portrait.save(portrait_path)
            spec_path = self.write_spec(
                root,
                {
                    "mode": "portrait",
                    "accent": {"enabled": True},
                    "portrait": {"path": "portrait.png", "side": "right"},
                    "elements": [
                        {"role": "prefix", "text": "DR."},
                        {"role": "first", "text": "ALEX"},
                        {"role": "last", "text": "MORGAN"},
                        {"role": "suffix", "text": "(CHAIR)"},
                    ],
                },
            )
            spec, _ = renderer.load_spec(spec_path)
            config = renderer.validate_spec(spec, spec_path)
            output = root / "portrait-slide.png"
            renderer.render(config, output)
            with Image.open(output) as image:
                self.assertEqual(image.size, (1920, 1080))
                self.assertNotEqual(image.getpixel((1800, 900)), (246, 243, 235))

    def test_rejects_non_16_by_9_canvas(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            spec_path = self.write_spec(
                root,
                {
                    "mode": "typographic",
                    "canvas": {"width": 1600, "height": 1000},
                    "elements": [{"role": "dominant", "text": "INVALID"}],
                },
            )
            spec, _ = renderer.load_spec(spec_path)
            with self.assertRaisesRegex(renderer.SpecError, "exact 16:9"):
                renderer.validate_spec(spec, spec_path)

    def test_rejects_opaque_portrait_when_alpha_is_required(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            portrait_path = root / "opaque.png"
            Image.new("RGB", (100, 100), (255, 255, 255)).save(portrait_path)
            spec_path = self.write_spec(
                root,
                {
                    "mode": "portrait",
                    "portrait": {"path": "opaque.png"},
                    "elements": [{"role": "last", "text": "NAME"}],
                },
            )
            spec, _ = renderer.load_spec(spec_path)
            config = renderer.validate_spec(spec, spec_path)
            with self.assertRaisesRegex(renderer.SpecError, "no transparent pixels"):
                renderer.render(config, root / "slide.png")


if __name__ == "__main__":
    unittest.main()
