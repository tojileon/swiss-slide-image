#!/usr/bin/env python3
"""Render exact 16:9 Swiss-style slide images from a UTF-8 JSON spec."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

try:
    from PIL import Image, ImageDraw, ImageFont, features
except ImportError as exc:  # pragma: no cover - installation failure
    raise SystemExit(
        "Pillow is required. Install the dependencies from requirements.txt."
    ) from exc


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LATIN_FONT = ROOT / "assets" / "fonts" / "ArchivoNarrow-wght.ttf"
DEFAULT_MALAYALAM_FONT = (
    ROOT / "assets" / "fonts" / "NotoSansMalayalam-wdth-wght.ttf"
)
DEFAULT_CANVAS = (1920, 1080)
DEFAULT_PALETTE = {
    "background": "#F6F3EB",
    "foreground": "#111111",
    "accent": "#E63323",
}
PORTRAIT_ROLES = ("prefix", "first", "last", "suffix")
DEFAULT_PORTRAIT_GAPS = {
    "prefix": 28,
    "first": 12,
    "last": 32,
    "suffix": 0,
}
DEFAULT_ACCENT_PADDING = (29, 13)
MALAYALAM_START = 0x0D00
MALAYALAM_END = 0x0D7F


class SpecError(ValueError):
    """Raised when a render specification is invalid."""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render a deterministic Swiss-style 16:9 slide PNG."
    )
    parser.add_argument("spec", type=Path, help="UTF-8 JSON specification")
    parser.add_argument("output", type=Path, nargs="?", help="PNG output path")
    parser.add_argument("--manifest", type=Path, help="Optional portable JSON manifest")
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Validate the specification and dependencies without rendering",
    )
    return parser.parse_args()


def load_spec(path: Path) -> tuple[dict[str, Any], bytes]:
    if not path.is_file():
        raise SpecError(f"Specification not found: {path}")
    raw = path.read_bytes()
    try:
        data = json.loads(raw.decode("utf-8"))
    except UnicodeDecodeError as exc:
        raise SpecError("Specification must be UTF-8.") from exc
    except json.JSONDecodeError as exc:
        raise SpecError(f"Invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise SpecError("Specification root must be an object.")
    return data, raw


def is_malayalam(text: str) -> bool:
    return any(MALAYALAM_START <= ord(char) <= MALAYALAM_END for char in text)


def reject_control_characters(text: str) -> None:
    for char in text:
        if ord(char) < 32 and char not in {"\n", "\t"}:
            raise SpecError("Text contains an unsupported control character.")


def resolve_relative(value: str, base: Path) -> Path:
    candidate = Path(value).expanduser()
    if not candidate.is_absolute():
        candidate = base / candidate
    return candidate.resolve()


def parse_hex_colour(value: Any, field: str) -> tuple[int, int, int]:
    if not isinstance(value, str) or len(value) != 7 or not value.startswith("#"):
        raise SpecError(f"{field} must be a six-digit hexadecimal colour.")
    try:
        return tuple(int(value[index : index + 2], 16) for index in (1, 3, 5))
    except ValueError as exc:
        raise SpecError(f"{field} must be a six-digit hexadecimal colour.") from exc


def validate_canvas(spec: dict[str, Any]) -> tuple[int, int]:
    canvas = spec.get("canvas", {})
    if not isinstance(canvas, dict):
        raise SpecError("canvas must be an object.")
    width = canvas.get("width", DEFAULT_CANVAS[0])
    height = canvas.get("height", DEFAULT_CANVAS[1])
    if not isinstance(width, int) or not isinstance(height, int):
        raise SpecError("Canvas width and height must be integers.")
    if width < 1280 or height < 720:
        raise SpecError("Canvas must be at least 1280 x 720.")
    if width * 9 != height * 16:
        raise SpecError("Canvas must use an exact 16:9 aspect ratio.")
    return width, height


def validate_elements(spec: dict[str, Any], mode: str) -> list[dict[str, str]]:
    raw_elements = spec.get("elements")
    if not isinstance(raw_elements, list) or not raw_elements:
        raise SpecError("elements must be a non-empty array.")
    roles = {
        "typographic": {"eyebrow", "lead", "dominant", "support", "citation"},
        "portrait": {"prefix", "first", "last", "suffix"},
    }[mode]
    elements: list[dict[str, str]] = []
    for index, item in enumerate(raw_elements):
        if not isinstance(item, dict):
            raise SpecError(f"elements[{index}] must be an object.")
        role = item.get("role")
        text = item.get("text")
        if role not in roles:
            raise SpecError(f"Unsupported role in elements[{index}]: {role!r}")
        if not isinstance(text, str) or not text:
            raise SpecError(f"elements[{index}].text must be a non-empty string.")
        if text != text.strip():
            raise SpecError(f"elements[{index}].text has leading or trailing whitespace.")
        reject_control_characters(text)
        elements.append({"role": role, "text": text})

    required_role = "dominant" if mode == "typographic" else "last"
    if sum(item["role"] == required_role for item in elements) != 1:
        raise SpecError(f"Exactly one {required_role!r} element is required.")
    if mode == "typographic" and sum(item["role"] == "citation" for item in elements) > 1:
        raise SpecError("At most one citation element is allowed.")
    return elements


def load_font_paths(spec: dict[str, Any], spec_dir: Path) -> dict[str, Path]:
    raw_fonts = spec.get("fonts", {})
    if not isinstance(raw_fonts, dict):
        raise SpecError("fonts must be an object.")
    paths = {
        "latin": DEFAULT_LATIN_FONT,
        "malayalam": DEFAULT_MALAYALAM_FONT,
    }
    for key in ("latin", "malayalam"):
        if key in raw_fonts:
            if not isinstance(raw_fonts[key], str) or not raw_fonts[key]:
                raise SpecError(f"fonts.{key} must be a non-empty path string.")
            paths[key] = resolve_relative(raw_fonts[key], spec_dir)
    for key, path in paths.items():
        if not path.is_file():
            raise SpecError(f"{key.capitalize()} font not found: {path}")
    return paths


def validate_palette(spec: dict[str, Any]) -> dict[str, tuple[int, int, int]]:
    raw_palette = spec.get("palette", {})
    if not isinstance(raw_palette, dict):
        raise SpecError("palette must be an object.")
    palette: dict[str, tuple[int, int, int]] = {}
    for key, default in DEFAULT_PALETTE.items():
        palette[key] = parse_hex_colour(raw_palette.get(key, default), f"palette.{key}")
    return palette


def validate_integer(
    value: Any,
    field: str,
    *,
    minimum: int,
    maximum: int,
) -> int:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or not minimum <= value <= maximum
    ):
        raise SpecError(f"{field} must be an integer from {minimum} to {maximum}.")
    return value


def validate_accent(
    spec: dict[str, Any],
    mode: str,
    elements: list[dict[str, str]],
) -> dict[str, Any]:
    raw = spec.get("accent", {})
    if not isinstance(raw, dict):
        raise SpecError("accent must be an object.")
    enabled = raw.get("enabled", False)
    if not isinstance(enabled, bool):
        raise SpecError("accent.enabled must be true or false.")
    target_role = raw.get("target_role")
    if target_role is not None:
        roles = {
            "typographic": {"eyebrow", "lead", "dominant", "support", "citation"},
            "portrait": set(PORTRAIT_ROLES),
        }[mode]
        if not isinstance(target_role, str) or target_role not in roles:
            raise SpecError(
                f"accent.target_role is not supported in {mode!r} mode."
            )
        if sum(item["role"] == target_role for item in elements) != 1:
            raise SpecError(
                "accent.target_role must identify exactly one rendered element."
            )
    inverse_text = raw.get("inverse_text", False)
    if not isinstance(inverse_text, bool):
        raise SpecError("accent.inverse_text must be true or false.")
    padding_x = validate_integer(
        raw.get("padding_x", DEFAULT_ACCENT_PADDING[0]),
        "accent.padding_x",
        minimum=0,
        maximum=200,
    )
    padding_y = validate_integer(
        raw.get("padding_y", DEFAULT_ACCENT_PADDING[1]),
        "accent.padding_y",
        minimum=0,
        maximum=200,
    )
    return {
        "enabled": enabled,
        "target_role": target_role,
        "inverse_text": inverse_text,
        "padding_x": padding_x,
        "padding_y": padding_y,
    }


def validate_portrait_text(spec: dict[str, Any]) -> dict[str, Any] | None:
    if spec.get("mode") != "portrait":
        return None
    raw = spec.get("portrait_text", {})
    if not isinstance(raw, dict):
        raise SpecError("portrait_text must be an object.")
    offset_y = validate_integer(
        raw.get("offset_y", 0),
        "portrait_text.offset_y",
        minimum=-600,
        maximum=600,
    )
    raw_gaps = raw.get("gaps", {})
    if not isinstance(raw_gaps, dict):
        raise SpecError("portrait_text.gaps must be an object.")
    unknown_roles = set(raw_gaps) - set(PORTRAIT_ROLES)
    if unknown_roles:
        raise SpecError(
            "portrait_text.gaps contains unsupported roles: "
            + ", ".join(sorted(unknown_roles))
        )
    gaps = {
        role: validate_integer(
            raw_gaps.get(role, default),
            f"portrait_text.gaps.{role}",
            minimum=0,
            maximum=400,
        )
        for role, default in DEFAULT_PORTRAIT_GAPS.items()
    }
    return {"offset_y": offset_y, "gaps": gaps}


def validate_portrait(
    spec: dict[str, Any], spec_dir: Path
) -> dict[str, Any] | None:
    if spec.get("mode") != "portrait":
        return None
    raw = spec.get("portrait")
    if not isinstance(raw, dict):
        raise SpecError("portrait mode requires a portrait object.")
    path_value = raw.get("path")
    if not isinstance(path_value, str) or not path_value:
        raise SpecError("portrait.path must be a non-empty path string.")
    path = resolve_relative(path_value, spec_dir)
    if not path.is_file():
        raise SpecError(f"Portrait not found: {path}")
    side = raw.get("side", "right")
    if side not in {"left", "right"}:
        raise SpecError("portrait.side must be 'left' or 'right'.")
    require_alpha = raw.get("require_alpha", True)
    if not isinstance(require_alpha, bool):
        raise SpecError("portrait.require_alpha must be true or false.")
    edge_check = raw.get("edge_check", require_alpha)
    if not isinstance(edge_check, bool):
        raise SpecError("portrait.edge_check must be true or false.")
    scale = raw.get("scale", 1.0)
    if (
        not isinstance(scale, (int, float))
        or isinstance(scale, bool)
        or not 0.5 <= float(scale) <= 1.5
    ):
        raise SpecError("portrait.scale must be between 0.5 and 1.5.")
    offsets: dict[str, int] = {}
    for key in ("offset_x", "offset_y"):
        value = raw.get(key, 0)
        offsets[key] = validate_integer(
            value,
            f"portrait.{key}",
            minimum=-2000,
            maximum=2000,
        )
    return {
        "path": path,
        "side": side,
        "require_alpha": require_alpha,
        "edge_check": edge_check,
        "scale": float(scale),
        **offsets,
    }


def validate_spec(spec: dict[str, Any], spec_path: Path) -> dict[str, Any]:
    mode = spec.get("mode")
    if mode not in {"typographic", "portrait"}:
        raise SpecError("mode must be 'typographic' or 'portrait'.")
    width, height = validate_canvas(spec)
    elements = validate_elements(spec, mode)
    if any(is_malayalam(item["text"]) for item in elements) and not features.check(
        "raqm"
    ):
        raise SpecError(
            "Malayalam rendering requires Pillow with libraqm text-layout support."
        )
    return {
        "mode": mode,
        "width": width,
        "height": height,
        "elements": elements,
        "fonts": load_font_paths(spec, spec_path.parent.resolve()),
        "palette": validate_palette(spec),
        "accent": validate_accent(spec, mode, elements),
        "portrait": validate_portrait(spec, spec_path.parent.resolve()),
        "portrait_text": validate_portrait_text(spec),
    }


def make_font(path: Path, size: int, weight: int = 700) -> ImageFont.FreeTypeFont:
    layout_engine = (
        ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC
    )
    font = ImageFont.truetype(str(path), size=size, layout_engine=layout_engine)
    try:
        axes = font.get_variation_axes()
    except (AttributeError, OSError):
        axes = []
    if axes:
        values: list[float] = []
        for axis in axes:
            name = axis.get("name", b"")
            if isinstance(name, bytes):
                name = name.decode("ascii", errors="ignore")
            minimum = float(axis["minimum"])
            maximum = float(axis["maximum"])
            default = float(axis["default"])
            if str(name).lower() == "weight":
                values.append(max(minimum, min(maximum, float(weight))))
            else:
                values.append(default)
        font.set_variation_by_axes(values)
    return font


def font_path_for(text: str, font_paths: dict[str, Path]) -> Path:
    return font_paths["malayalam"] if is_malayalam(text) else font_paths["latin"]


def text_box(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    spacing: int,
) -> tuple[int, int, int, int]:
    layout = {"direction": "ltr", "language": "ml"} if is_malayalam(text) else {}
    return draw.multiline_textbbox(
        (0, 0), text, font=font, spacing=spacing, **layout
    )


def fit_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    path: Path,
    max_size: int,
    min_size: int,
    max_width: int,
    max_height: int,
    weight: int = 700,
) -> tuple[ImageFont.FreeTypeFont, int, int]:
    low = min_size
    high = max_size
    best: tuple[ImageFont.FreeTypeFont, int, int] | None = None
    while low <= high:
        size = (low + high) // 2
        font = make_font(path, size, weight)
        spacing = max(4, round(size * 0.12))
        bbox = text_box(draw, text, font, spacing)
        width = math.ceil(bbox[2] - bbox[0])
        height = math.ceil(bbox[3] - bbox[1])
        if width <= max_width and height <= max_height:
            best = (font, width, height)
            low = size + 1
        else:
            high = size - 1
    if best is None:
        raise SpecError(f"Text cannot fit safely at the minimum size: {text!r}")
    return best


def draw_top_left(
    draw: ImageDraw.ImageDraw,
    position: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
) -> tuple[int, int]:
    spacing = max(4, round(font.size * 0.12))
    bbox = text_box(draw, text, font, spacing)
    x, y = position
    layout = {"direction": "ltr", "language": "ml"} if is_malayalam(text) else {}
    draw.multiline_text(
        (x - bbox[0], y - bbox[1]),
        text,
        font=font,
        fill=fill,
        spacing=spacing,
        **layout,
    )
    return math.ceil(bbox[2] - bbox[0]), math.ceil(bbox[3] - bbox[1])


def active_accent_role(config: dict[str, Any]) -> str | None:
    accent = config["accent"]
    if not accent["enabled"]:
        return None
    if accent["target_role"] is not None:
        return accent["target_role"]
    if config["mode"] == "portrait" and any(
        item["role"] == "suffix" for item in config["elements"]
    ):
        return "suffix"
    return None


def scaled_accent_padding(config: dict[str, Any]) -> tuple[int, int]:
    accent = config["accent"]
    return (
        round(accent["padding_x"] * config["width"] / 1920),
        round(accent["padding_y"] * config["height"] / 1080),
    )


def text_fit_area(
    config: dict[str, Any],
    role: str,
    max_width: int,
    max_height: int,
) -> tuple[int, int]:
    if role != active_accent_role(config):
        return max_width, max_height
    pad_x, pad_y = scaled_accent_padding(config)
    available_width = max_width - 2 * pad_x
    available_height = max_height - 2 * pad_y
    if available_width <= 0 or available_height <= 0:
        raise SpecError(f"Accent padding leaves no room for {role!r} text.")
    return available_width, available_height


def element_box_size(
    config: dict[str, Any],
    role: str,
    text_width: int,
    text_height: int,
) -> tuple[int, int]:
    if role != active_accent_role(config):
        return text_width, text_height
    pad_x, pad_y = scaled_accent_padding(config)
    return text_width + 2 * pad_x, text_height + 2 * pad_y


def draw_element(
    draw: ImageDraw.ImageDraw,
    config: dict[str, Any],
    role: str,
    position: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    text_width: int,
    text_height: int,
) -> tuple[int, int]:
    foreground = config["palette"]["foreground"]
    if role != active_accent_role(config):
        draw_top_left(draw, position, text, font, foreground)
        return text_width, text_height

    pad_x, pad_y = scaled_accent_padding(config)
    x, y = position
    total_width = text_width + 2 * pad_x
    total_height = text_height + 2 * pad_y
    draw.rectangle(
        (x, y, x + total_width, y + total_height),
        fill=config["palette"]["accent"],
    )
    text_colour = (
        config["palette"]["background"]
        if config["accent"]["inverse_text"]
        else foreground
    )
    draw_top_left(
        draw,
        (x + pad_x, y + pad_y),
        text,
        font,
        text_colour,
    )
    return total_width, total_height


def render_typographic(
    image: Image.Image,
    draw: ImageDraw.ImageDraw,
    config: dict[str, Any],
) -> None:
    width = config["width"]
    height = config["height"]
    margin_x = round(width * 0.055)
    margin_y = round(height * 0.075)
    max_width = width - 2 * margin_x
    elements = config["elements"]
    dominant_index = next(
        index for index, item in enumerate(elements) if item["role"] == "dominant"
    )
    before = [item for item in elements[:dominant_index] if item["role"] != "citation"]
    dominant = elements[dominant_index]
    after = [
        item
        for item in elements[dominant_index + 1 :]
        if item["role"] != "citation"
    ]
    citation = next((item for item in elements if item["role"] == "citation"), None)

    dominant_top = round(height * (0.34 if before else 0.20))
    dominant_area_height = round(height * 0.42)
    before_top = margin_y
    before_bottom = dominant_top - round(height * 0.035)

    if before:
        slot = max(1, (before_bottom - before_top) // len(before))
        for index, item in enumerate(before):
            role_max = {"eyebrow": 86, "lead": 128, "support": 104}.get(
                item["role"], 104
            )
            fit_width, fit_height = text_fit_area(
                config,
                item["role"],
                max_width,
                max(40, round(slot * 0.78)),
            )
            font, text_width, text_height = fit_font(
                draw,
                item["text"],
                font_path_for(item["text"], config["fonts"]),
                max_size=round(role_max * width / 1920),
                min_size=34,
                max_width=fit_width,
                max_height=fit_height,
                weight=700,
            )
            _, box_height = element_box_size(
                config, item["role"], text_width, text_height
            )
            y = before_top + index * slot + max(0, (slot - box_height) // 2)
            draw_element(
                draw,
                config,
                item["role"],
                (margin_x, y),
                item["text"],
                font,
                text_width,
                text_height,
            )

    dominant_fit_width, dominant_fit_height = text_fit_area(
        config,
        "dominant",
        max_width,
        dominant_area_height,
    )
    dominant_font, dominant_width, dominant_height = fit_font(
        draw,
        dominant["text"],
        font_path_for(dominant["text"], config["fonts"]),
        max_size=round(560 * width / 1920),
        min_size=82,
        max_width=dominant_fit_width,
        max_height=dominant_fit_height,
        weight=700,
    )
    _, dominant_box_height = draw_element(
        draw,
        config,
        "dominant",
        (margin_x, dominant_top),
        dominant["text"],
        dominant_font,
        dominant_width,
        dominant_height,
    )

    after_top = dominant_top + dominant_box_height + round(height * 0.035)
    after_bottom = height - margin_y - (70 if citation else 0)
    if after:
        slot = max(1, (after_bottom - after_top) // len(after))
        for index, item in enumerate(after):
            fit_width, fit_height = text_fit_area(
                config,
                item["role"],
                max_width,
                max(40, round(slot * 0.8)),
            )
            font, text_width, text_height = fit_font(
                draw,
                item["text"],
                font_path_for(item["text"], config["fonts"]),
                max_size=round(108 * width / 1920),
                min_size=34,
                max_width=fit_width,
                max_height=fit_height,
                weight=700,
            )
            _, box_height = element_box_size(
                config, item["role"], text_width, text_height
            )
            y = after_top + index * slot + max(0, (slot - box_height) // 2)
            draw_element(
                draw,
                config,
                item["role"],
                (margin_x, y),
                item["text"],
                font,
                text_width,
                text_height,
            )

    if citation:
        fit_width, fit_height = text_fit_area(
            config,
            "citation",
            round(max_width * 0.5),
            60,
        )
        font, text_width, text_height = fit_font(
            draw,
            citation["text"],
            font_path_for(citation["text"], config["fonts"]),
            max_size=round(46 * width / 1920),
            min_size=28,
            max_width=fit_width,
            max_height=fit_height,
            weight=700,
        )
        _, box_height = element_box_size(
            config, "citation", text_width, text_height
        )
        draw_element(
            draw,
            config,
            "citation",
            (margin_x, height - margin_y - box_height),
            citation["text"],
            font,
            text_width,
            text_height,
        )

    if config["accent"]["enabled"] and active_accent_role(config) is None:
        block_w = round(width * 0.018)
        block_h = round(height * 0.13)
        draw.rectangle(
            (
                width - margin_x - block_w,
                height - margin_y - block_h,
                width - margin_x,
                height - margin_y,
            ),
            fill=config["palette"]["accent"],
        )


def prepare_portrait_asset(
    config: dict[str, Any],
) -> tuple[Image.Image, dict[str, bool]]:
    portrait_config = config["portrait"]
    assert portrait_config is not None
    with Image.open(portrait_config["path"]) as source:
        portrait = source.convert("RGBA")
    alpha = portrait.getchannel("A")
    extrema = alpha.getextrema()
    if portrait_config["require_alpha"] and extrema == (255, 255):
        raise SpecError(
            "Portrait has no transparent pixels. Prepare a real transparent cutout first."
        )
    bbox = alpha.getbbox()
    if bbox is None:
        raise SpecError("Portrait is fully transparent.")
    source_edges = {
        "left": bbox[0] == 0,
        "top": bbox[1] == 0,
        "right": bbox[2] == portrait.width,
        "bottom": bbox[3] == portrait.height,
    }
    return portrait.crop(bbox), source_edges


def prepare_portrait(config: dict[str, Any]) -> Image.Image:
    portrait, _ = prepare_portrait_asset(config)
    return portrait


def longest_opaque_run(values: list[int], threshold: int = 192) -> int:
    longest = 0
    current = 0
    for value in values:
        if value >= threshold:
            current += 1
            longest = max(longest, current)
        else:
            current = 0
    return longest


def visible_edge_values(
    alpha: Image.Image,
    edge: str,
    start: int,
    end: int,
) -> list[int]:
    if end <= start:
        return []
    if edge == "left":
        region = alpha.crop((0, start, 1, end))
    elif edge == "right":
        region = alpha.crop((alpha.width - 1, start, alpha.width, end))
    elif edge == "top":
        region = alpha.crop((start, 0, end, 1))
    else:
        region = alpha.crop((start, alpha.height - 1, end, alpha.height))
    flattened = getattr(region, "get_flattened_data", None)
    if flattened is not None:
        return list(flattened())
    return list(region.getdata())


def exposed_portrait_edges(
    portrait: Image.Image,
    source_edges: dict[str, bool],
    x: int,
    y: int,
    canvas_width: int,
    canvas_height: int,
) -> list[str]:
    alpha = portrait.getchannel("A")
    run_threshold = max(8, round(min(portrait.size) * 0.015))
    visible_y_start = max(0, -y)
    visible_y_end = min(portrait.height, canvas_height - y)
    visible_x_start = max(0, -x)
    visible_x_end = min(portrait.width, canvas_width - x)
    exposed: list[str] = []

    checks = {
        "left": source_edges["left"] and 0 < x < canvas_width,
        "right": (
            source_edges["right"]
            and 0 < x + portrait.width < canvas_width
        ),
        "top": source_edges["top"] and 0 < y < canvas_height,
        "bottom": (
            source_edges["bottom"]
            and 0 < y + portrait.height < canvas_height
        ),
    }
    for edge, should_check in checks.items():
        if not should_check:
            continue
        if edge in {"left", "right"}:
            values = visible_edge_values(
                alpha, edge, visible_y_start, visible_y_end
            )
        else:
            values = visible_edge_values(
                alpha, edge, visible_x_start, visible_x_end
            )
        if longest_opaque_run(values) >= run_threshold:
            exposed.append(edge)
    return exposed


def validate_portrait_edge_placement(
    portrait: Image.Image,
    source_edges: dict[str, bool],
    x: int,
    y: int,
    config: dict[str, Any],
) -> None:
    portrait_config = config["portrait"]
    assert portrait_config is not None
    if not portrait_config["edge_check"]:
        return
    exposed = exposed_portrait_edges(
        portrait,
        source_edges,
        x,
        y,
        config["width"],
        config["height"],
    )
    if exposed:
        joined = ", ".join(exposed)
        raise SpecError(
            "Portrait source crop is visibly exposed along the "
            f"{joined} edge. Increase portrait.scale or adjust portrait offsets "
            "so the cropped edge exits through a slide boundary. Set "
            "portrait.edge_check to false only for an intentional hard crop."
        )


def place_portrait(image: Image.Image, config: dict[str, Any]) -> None:
    width = config["width"]
    height = config["height"]
    portrait_config = config["portrait"]
    assert portrait_config is not None
    portrait, source_edges = prepare_portrait_asset(config)
    region_width = round(width * 0.60)
    region_height = round(height * 0.97)
    fit_scale = min(region_width / portrait.width, region_height / portrait.height)
    scale = fit_scale * portrait_config["scale"]
    resized = portrait.resize(
        (
            max(1, round(portrait.width * scale)),
            max(1, round(portrait.height * scale)),
        ),
        Image.Resampling.LANCZOS,
    )
    if portrait_config["side"] == "right":
        x = width - resized.width + portrait_config["offset_x"]
    else:
        x = portrait_config["offset_x"]
    y = height - resized.height + portrait_config["offset_y"]
    validate_portrait_edge_placement(
        resized,
        source_edges,
        x,
        y,
        config,
    )
    image.alpha_composite(resized, (x, y))


def render_portrait(
    image: Image.Image,
    draw: ImageDraw.ImageDraw,
    config: dict[str, Any],
) -> None:
    width = config["width"]
    height = config["height"]
    margin_x = round(width * 0.05)
    portrait_config = config["portrait"]
    assert portrait_config is not None
    portrait_text = config["portrait_text"]
    assert portrait_text is not None
    place_portrait(image, config)

    text_area_width = round(width * 0.39)
    if portrait_config["side"] == "right":
        text_x = margin_x
    else:
        text_x = width - margin_x - text_area_width

    by_role = {item["role"]: item for item in config["elements"]}
    cursor_y = round(height * 0.18) + round(
        portrait_text["offset_y"] * height / 1080
    )
    role_sizes = {"prefix": 94, "first": 162, "last": 330, "suffix": 78}
    role_heights = {"prefix": 96, "first": 170, "last": 390, "suffix": 98}

    for role in PORTRAIT_ROLES:
        item = by_role.get(role)
        if not item:
            continue
        fit_width, fit_height = text_fit_area(
            config,
            role,
            text_area_width,
            round(role_heights[role] * height / 1080),
        )
        font, text_width, text_height = fit_font(
            draw,
            item["text"],
            font_path_for(item["text"], config["fonts"]),
            max_size=round(role_sizes[role] * width / 1920),
            min_size=34 if role != "last" else 80,
            max_width=fit_width,
            max_height=fit_height,
            weight=700,
        )
        _, box_height = draw_element(
            draw,
            config,
            role,
            (text_x, cursor_y),
            item["text"],
            font,
            text_width,
            text_height,
        )
        cursor_y += box_height
        cursor_y += round(portrait_text["gaps"][role] * height / 1080)

    if cursor_y > height - round(height * 0.07):
        raise SpecError("Portrait title stack exceeds the bottom safe margin.")


def render(config: dict[str, Any], output: Path) -> None:
    image = Image.new(
        "RGBA",
        (config["width"], config["height"]),
        (*config["palette"]["background"], 255),
    )
    draw = ImageDraw.Draw(image)
    if config["mode"] == "typographic":
        render_typographic(image, draw, config)
    else:
        render_portrait(image, draw, config)
    output.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(output, format="PNG", optimize=True, compress_level=9)


def write_manifest(
    path: Path,
    config: dict[str, Any],
    raw_spec: bytes,
) -> None:
    manifest = {
        "schema_version": 1,
        "mode": config["mode"],
        "canvas": {"width": config["width"], "height": config["height"]},
        "text": [item["text"] for item in config["elements"]],
        "fonts": {
            "latin": config["fonts"]["latin"].name,
            "malayalam": config["fonts"]["malayalam"].name,
        },
        "spec_sha256": hashlib.sha256(raw_spec).hexdigest(),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def main() -> int:
    args = parse_args()
    try:
        spec, raw = load_spec(args.spec)
        config = validate_spec(spec, args.spec)
        if args.validate_only:
            print("Specification is valid.")
            return 0
        if args.output is None:
            raise SpecError("OUTPUT is required unless --validate-only is used.")
        if args.output.suffix.lower() != ".png":
            raise SpecError("Output filename must use the .png extension.")
        render(config, args.output)
        if args.manifest:
            write_manifest(args.manifest, config, raw)
        print(
            json.dumps(
                {
                    "output": str(args.output),
                    "width": config["width"],
                    "height": config["height"],
                    "mode": config["mode"],
                },
                ensure_ascii=False,
            )
        )
        return 0
    except SpecError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
