#!/usr/bin/env python3
"""Compress meal photos and emit WebP sidecars for faster LCP."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
IMAGES_DIR = ROOT / "images"
IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
MAX_EDGE = 1600
JPEG_QUALITY = 82
WEBP_QUALITY = 78


def optimize_one(path: Path) -> tuple[int, int]:
    """Return (before_bytes, webp_bytes)."""
    before = path.stat().st_size
    with Image.open(path) as im:
        if im.mode in ("RGBA", "P", "LA"):
            # Flatten transparency onto white for photo delivery formats.
            rgba = im.convert("RGBA")
            background = Image.new("RGB", rgba.size, (255, 255, 255))
            background.paste(rgba, mask=rgba.split()[-1])
            im = background
        else:
            im = im.convert("RGB")

        w, h = im.size
        scale = min(1.0, MAX_EDGE / max(w, h))
        if scale < 1.0:
            im = im.resize(
                (max(1, int(w * scale)), max(1, int(h * scale))),
                Image.Resampling.LANCZOS,
            )

        suffix = path.suffix.lower()
        if suffix in {".jpg", ".jpeg"}:
            im.save(
                path,
                "JPEG",
                quality=JPEG_QUALITY,
                optimize=True,
                progressive=True,
            )

        webp_path = path.with_suffix(".webp")
        im.save(webp_path, "WEBP", quality=WEBP_QUALITY, method=6)
        return before, webp_path.stat().st_size


def main() -> None:
    files = sorted(
        p
        for p in IMAGES_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS and not p.name.startswith(".")
    )
    if not files:
        print("No images to optimize")
        return

    before_total = after_webp = 0
    for path in files:
        b, w = optimize_one(path)
        before_total += b
        after_webp += w
        after_src = path.stat().st_size
        print(
            f"{path.name}: {b/1024:.0f}KB → src {after_src/1024:.0f}KB, "
            f"webp {w/1024:.0f}KB"
        )

    print(
        f"\nTotal originals {before_total/1024/1024:.1f}MB → "
        f"webp set {after_webp/1024/1024:.1f}MB"
    )


if __name__ == "__main__":
    main()
