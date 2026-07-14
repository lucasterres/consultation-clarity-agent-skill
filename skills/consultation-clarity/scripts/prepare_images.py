#!/usr/bin/env python3
"""Create privacy-reduced report copies without modifying source images."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

SUPPORTED = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}


def prepare_image(source: Path, output_dir: Path, index: int, max_width: int = 1600, quality: int = 85, overwrite: bool = False) -> dict[str, Any]:
    try:
        from PIL import Image, ImageOps  # type: ignore
    except ImportError as exc:
        raise RuntimeError("Image preparation requires Pillow. Install with: python -m pip install -e '.[documents]'") from exc
    source = source.resolve()
    if source.suffix.lower() not in SUPPORTED:
        raise ValueError(f"Unsupported image format: {source.suffix or '<none>'}")
    if not source.is_file():
        raise FileNotFoundError(f"Image file not found: {source}")
    if max_width < 100 or quality < 1 or quality > 95:
        raise ValueError("max_width must be at least 100 and quality must be 1-95")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()[:10]
    destination = output_dir.resolve() / f"image-{index:03d}-{digest}.jpg"
    output_dir.resolve().mkdir(parents=True, exist_ok=True)
    if destination.exists() and not overwrite:
        raise FileExistsError(f"Output exists: {destination}. Use --overwrite to replace it.")
    with Image.open(source) as opened:
        image = ImageOps.exif_transpose(opened)
        original_size = image.size
        if image.mode not in ("RGB", "L"):
            background = Image.new("RGB", image.size, "white")
            if "A" in image.getbands():
                background.paste(image, mask=image.getchannel("A"))
            else:
                background.paste(image.convert("RGB"))
            image = background
        else:
            image = image.convert("RGB")
        if image.width > max_width:
            height = max(1, round(image.height * max_width / image.width))
            image = image.resize((max_width, height), Image.Resampling.LANCZOS)
        image.save(destination, "JPEG", quality=quality, optimize=True, exif=b"")
    return {
        "source": str(source), "output": str(destination), "original_size": list(original_size),
        "output_size": list(image.size), "exif_removed": True, "cropped": False,
        "privacy_review_required": True,
        "privacy_warning": "Automated processing does not detect every direct or indirect identifier; manual review is required."
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", nargs="+", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--max-width", type=int, default=1600)
    parser.add_argument("--quality", type=int, default=85)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    try:
        results = [prepare_image(path, args.output_dir, index, args.max_width, args.quality, args.overwrite) for index, path in enumerate(args.images, 1)]
    except (OSError, ValueError, RuntimeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2, ensure_ascii=False))
        return 1
    print(json.dumps({"ok": True, "images": results, "manual_privacy_review_required": True}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
