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

    def write_transparent_portrait(self, directory: Path) -> Path:
        path = directory / "portrait.png"
        portrait = Image.new("RGBA", (480, 720), (0, 0, 0, 0))
        draw = ImageDraw.Draw(portrait)
        draw.ellipse((80, 30, 400, 350), fill=(165, 130, 105, 255))
        draw.polygon(
            [(50, 700), (130, 280), (350, 280), (430, 700)],
            fill=(30, 34, 40, 255),
        )
        portrait.save(path)
        return path

    def exact_colour_bbox(
        self,
        image: Image.Image,
        colour: tuple[int, int, int],
        box: tuple[int, int, int, int],
    ) -> tuple[int, int, int, int] | None:
        crop = image.crop(box).convert("RGB")
        mask = Image.new("L", crop.size)
        flattened = getattr(crop, "get_flattened_data", None)
        pixels = flattened() if flattened is not None else crop.getdata()
        mask.putdata([255 if pixel == colour else 0 for pixel in pixels])
        bbox = mask.getbbox()
        if bbox is None:
            return None
        return (
            bbox[0] + box[0],
            bbox[1] + box[1],
            bbox[2] + box[0],
            bbox[3] + box[1],
        )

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
            self.write_transparent_portrait(root)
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

    def test_portrait_text_spacing_and_targeted_accent_are_configurable(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.write_transparent_portrait(root)
            common = {
                "mode": "portrait",
                "accent": {
                    "enabled": True,
                    "target_role": "last",
                    "inverse_text": True,
                    "padding_x": 36,
                    "padding_y": 24,
                },
                "portrait": {"path": "portrait.png", "side": "right"},
                "elements": [
                    {"role": "prefix", "text": "SMALL"},
                    {"role": "last", "text": "DOMINANT"},
                ],
            }
            default_spec = self.write_spec(root, common)
            default_raw, _ = renderer.load_spec(default_spec)
            default_config = renderer.validate_spec(default_raw, default_spec)
            default_output = root / "default.png"
            renderer.render(default_config, default_output)

            adjusted = json.loads(json.dumps(common))
            adjusted["portrait_text"] = {
                "offset_y": 64,
                "gaps": {"prefix": 76},
            }
            adjusted_spec = root / "adjusted.json"
            adjusted_spec.write_text(
                json.dumps(adjusted, indent=2) + "\n", encoding="utf-8"
            )
            adjusted_raw, _ = renderer.load_spec(adjusted_spec)
            adjusted_config = renderer.validate_spec(adjusted_raw, adjusted_spec)
            adjusted_output = root / "adjusted.png"
            renderer.render(adjusted_config, adjusted_output)

            accent = (230, 51, 35)
            with Image.open(default_output) as default_image, Image.open(
                adjusted_output
            ) as adjusted_image:
                default_bbox = self.exact_colour_bbox(
                    default_image, accent, (0, 0, 960, 1080)
                )
                adjusted_bbox = self.exact_colour_bbox(
                    adjusted_image, accent, (0, 0, 960, 1080)
                )
            self.assertIsNotNone(default_bbox)
            self.assertIsNotNone(adjusted_bbox)
            assert default_bbox and adjusted_bbox
            self.assertGreaterEqual(adjusted_bbox[1] - default_bbox[1], 110)
            self.assertEqual(adjusted_config["portrait_text"]["offset_y"], 64)
            self.assertEqual(adjusted_config["portrait_text"]["gaps"]["prefix"], 76)

    def test_typographic_accent_can_target_the_dominant_role(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            spec_path = self.write_spec(
                root,
                {
                    "mode": "typographic",
                    "accent": {
                        "enabled": True,
                        "target_role": "dominant",
                        "inverse_text": True,
                    },
                    "elements": [{"role": "dominant", "text": "FOCUS"}],
                },
            )
            spec, _ = renderer.load_spec(spec_path)
            config = renderer.validate_spec(spec, spec_path)
            output = root / "targeted-accent.png"
            renderer.render(config, output)
            with Image.open(output) as image:
                accent_bbox = self.exact_colour_bbox(
                    image, (230, 51, 35), (0, 0, 1200, 900)
                )
            self.assertIsNotNone(accent_bbox)

    def test_exposed_portrait_source_edge_requires_overscan(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            portrait_path = root / "cropped-portrait.png"
            portrait = Image.new("RGBA", (300, 500), (0, 0, 0, 0))
            draw = ImageDraw.Draw(portrait)
            draw.rectangle((60, 20, 290, 499), fill=(40, 50, 70, 255))
            draw.rectangle((0, 450, 120, 499), fill=(40, 50, 70, 255))
            portrait.save(portrait_path)
            payload = {
                "mode": "portrait",
                "portrait": {"path": "cropped-portrait.png", "side": "right"},
                "elements": [{"role": "last", "text": "PORTRAIT"}],
            }
            spec_path = self.write_spec(root, payload)
            spec, _ = renderer.load_spec(spec_path)
            config = renderer.validate_spec(spec, spec_path)
            with self.assertRaisesRegex(renderer.SpecError, "left edge"):
                renderer.render(config, root / "exposed.png")

            payload["portrait"]["offset_y"] = 140
            safe_spec_path = root / "safe.json"
            safe_spec_path.write_text(
                json.dumps(payload, indent=2) + "\n", encoding="utf-8"
            )
            safe_spec, _ = renderer.load_spec(safe_spec_path)
            safe_config = renderer.validate_spec(safe_spec, safe_spec_path)
            safe_output = root / "safe.png"
            renderer.render(safe_config, safe_output)
            self.assertTrue(safe_output.is_file())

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
