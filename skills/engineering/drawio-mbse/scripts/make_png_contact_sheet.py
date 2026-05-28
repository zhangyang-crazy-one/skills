#!/usr/bin/env python3
"""Create a PNG contact sheet for visual review evidence."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pngs", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--thumb-width", type=int, default=420)
    parser.add_argument("--cols", type=int, default=2)
    args = parser.parse_args()

    png_paths: list[Path] = []
    for item in args.pngs:
        if item.is_dir():
            png_paths.extend(sorted(item.glob("*.png")))
        else:
            png_paths.append(item)
    if not png_paths:
        parser.error("no PNG files found")

    thumb_sizes: list[tuple[Path, tuple[int, int]]] = []
    for png in png_paths:
        with Image.open(png) as image:
            scale = args.thumb_width / image.width
            thumb_sizes.append((png, (args.thumb_width, max(1, int(image.height * scale)))))

    label_h = 24
    gap = 16
    cols = max(1, args.cols)
    rows = math.ceil(len(thumb_sizes) / cols)
    cell_w = args.thumb_width
    cell_h = max(size[1] for _, size in thumb_sizes) + label_h
    sheet = Image.new("RGB", (cols * cell_w + (cols + 1) * gap, rows * cell_h + (rows + 1) * gap), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()

    for idx, (path, size) in enumerate(thumb_sizes):
        col = idx % cols
        row = idx // cols
        x = gap + col * (cell_w + gap)
        y = gap + row * (cell_h + gap)
        draw.text((x, y), path.name, fill=(40, 40, 40), font=font)
        with Image.open(path) as image:
            thumb = image.convert("RGB").resize(size)
            sheet.paste(thumb, (x, y + label_h))
            thumb.close()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out)
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
