"""EXIF normalization, explicit upright rotation, HSV red masks and audit overlays.

Red masks are candidates, never automatic grading decisions. Red notes, a
neighbouring sheet and stamps can all be detected. Hand review remains required.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps


def normalize_upright(source: str | Path | Image.Image, rotation: int = 0) -> Image.Image:
    """Apply EXIF orientation then clockwise quarter-turns; never guess text direction."""
    if rotation not in (0, 90, 180, 270):
        raise ValueError("rotation must be clockwise 0/90/180/270 degrees")
    if isinstance(source, Image.Image):
        im = ImageOps.exif_transpose(source).convert("RGB")
    else:
        with Image.open(source) as original:
            im = ImageOps.exif_transpose(original).convert("RGB")
    if rotation:
        im = im.rotate(-rotation, expand=True)
    return im


def red_ink_mask(image: Image.Image, hue_width: int = 24, min_saturation: int = 45,
                 min_value: int = 40, min_red_excess: int = 12) -> Image.Image:
    """HSV hue wraps at 255; RGB excess rejects beige paper at low saturation."""
    if not 0 <= hue_width <= 127 or not all(0 <= n <= 255 for n in
            (min_saturation, min_value, min_red_excess)):
        raise ValueError("HSV thresholds out of range")
    rgb = np.asarray(image.convert("RGB"), dtype=np.int16)
    hsv = np.asarray(image.convert("RGB").convert("HSV"))
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    mask = (((h <= hue_width) | (h >= 255 - hue_width)) & (s >= min_saturation)
            & (v >= min_value) & (rgb[..., 0] - rgb[..., 1] >= min_red_excess)
            & (rgb[..., 0] - rgb[..., 2] >= min_red_excess))
    return Image.fromarray(mask.astype(np.uint8) * 255)


def component_boxes(mask: Image.Image, min_pixels: int = 8) -> list[list[int]]:
    """Eight-connected components; boxes describe candidate ink, not question grades."""
    a = np.asarray(mask).astype(bool)
    seen = np.zeros_like(a)
    height, width = a.shape
    boxes = []
    for y, x in zip(*np.nonzero(a)):
        if seen[y, x]:
            continue
        stack = [(int(x), int(y))]
        seen[y, x] = True
        x0 = x1 = int(x)
        y0 = y1 = int(y)
        count = 0
        while stack:
            px, py = stack.pop()
            count += 1
            x0, x1 = min(x0, px), max(x1, px)
            y0, y1 = min(y0, py), max(y1, py)
            for ny in range(max(0, py - 1), min(height, py + 2)):
                for nx in range(max(0, px - 1), min(width, px + 2)):
                    if a[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((nx, ny))
        if count >= min_pixels:
            boxes.append([x0, y0, x1 + 1, y1 + 1])
    return boxes


def overlay_red_ink(image: Image.Image, mask: Image.Image, boxes=None) -> Image.Image:
    if image.size != mask.size:
        raise ValueError("mask dimensions must match image")
    rgb = image.convert("RGB")
    highlight = Image.new("RGB", rgb.size, (255, 40, 180))
    result = Image.composite(Image.blend(rgb, highlight, .65), rgb, mask)
    draw = ImageDraw.Draw(result)
    for box in boxes if boxes is not None else component_boxes(mask):
        draw.rectangle(box, outline=(0, 180, 120), width=1)
    return result


def prepare_images(input_dir: str | Path, output_dir: str | Path,
                   rotations: dict[str, int] | None = None, **thresholds) -> list[dict]:
    source, target = Path(input_dir), Path(output_dir)
    if source.resolve() == target.resolve():
        raise ValueError("output directory must differ from input directory")
    target.mkdir(parents=True, exist_ok=True)
    paths = sorted(p for p in source.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".tif", ".tiff"})
    if not paths:
        raise ValueError(f"no images in {source}")
    if len({p.stem.casefold() for p in paths}) != len(paths):
        raise ValueError("image filenames must have unique stems to avoid overwriting audit outputs")
    rotations = rotations or {}
    unknown = set(rotations) - {p.name for p in paths}
    if unknown:
        raise ValueError(f"rotation manifest has unknown files: {unknown}")
    records = []
    for p in paths:
        im = normalize_upright(p, rotations.get(p.name, 0))
        mask = red_ink_mask(im, **thresholds)
        boxes = component_boxes(mask)
        base = p.stem
        im.save(target / f"{base}_upright.png")
        mask.save(target / f"{base}_mask.png")
        overlay_red_ink(im, mask, boxes).save(target / f"{base}_overlay.png")
        records.append({"source_image": str(p), "rotation_clockwise": rotations.get(p.name, 0),
                        "size": list(im.size), "candidate_boxes": boxes,
                        "red_pixel_count": int(np.count_nonzero(np.asarray(mask))),
                        "overlay": f"{base}_overlay.png", "requires_manual_review": True})
    (target / "manifest.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    return records
