#!/usr/bin/env python3
"""Create blurred PNG evidence for a visual-hierarchy squint test."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


def collect_pngs(items: list[Path]) -> list[Path]:
    paths: list[Path] = []
    for item in items:
        if item.is_dir():
            paths.extend(sorted(item.glob("*.png")))
        else:
            paths.append(item)
    return paths


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pngs", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--thumb-width", type=int, default=300)
    parser.add_argument("--radii", default="5,10,20", help="comma-separated Gaussian blur radii")
    args = parser.parse_args()

    png_paths = collect_pngs(args.pngs)
    if not png_paths:
        parser.error("no PNG files found")

    radii = [int(item.strip()) for item in args.radii.split(",") if item.strip()]
    font = ImageFont.load_default()
    label_h = 24
    gap = 16
    cols = len(radii) + 1

    thumb_sizes: list[tuple[Path, tuple[int, int]]] = []
    for png in png_paths:
        with Image.open(png) as image:
            scale = args.thumb_width / image.width
            thumb_sizes.append((png, (args.thumb_width, max(1, int(image.height * scale)))))

    cell_h = max(size[1] for _, size in thumb_sizes) + label_h
    width = cols * args.thumb_width + (cols + 1) * gap
    height = len(thumb_sizes) * cell_h + (len(thumb_sizes) + 1) * gap
    sheet = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(sheet)

    for row_idx, (png, size) in enumerate(thumb_sizes):
        y = gap + row_idx * (cell_h + gap)
        with Image.open(png) as image:
            base = image.convert("RGB").resize(size)
        row = [(f"{png.name} original", base)]
        for radius in radii:
            row.append((f"blur {radius}px", base.filter(ImageFilter.GaussianBlur(radius))))
        for col_idx, (label, image) in enumerate(row):
            x = gap + col_idx * (args.thumb_width + gap)
            draw.text((x, y), label, fill=(40, 40, 40), font=font)
            sheet.paste(image, (x, y + label_h))
            image.close()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out)
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
