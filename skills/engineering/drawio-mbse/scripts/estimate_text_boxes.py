#!/usr/bin/env python3
"""Estimate readable draw.io text boxes before geometry is assigned."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any


SKILL_DIR = Path(__file__).resolve().parents[1]
TYPOGRAPHY_PATH = SKILL_DIR / "assets" / "layout" / "typography.json"


def load_typography(path: Path = TYPOGRAPHY_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def char_width(ch: str, font_size: float, typography: dict[str, Any]) -> float:
    factors = typography["textWidthFactors"]
    if "\u4e00" <= ch <= "\u9fff":
        factor = factors["cjk"]
    elif ch.isspace():
        factor = factors["space"]
    elif ch.isascii() and not ch.isalnum():
        factor = factors["punctuation"]
    else:
        factor = factors["ascii"]
    return font_size * factor


def estimate_text_width(text: str, font_size: float, typography: dict[str, Any]) -> float:
    return sum(char_width(ch, font_size, typography) for ch in text)


def wrap_line(text: str, font_size: float, max_width: float, typography: dict[str, Any]) -> list[str]:
    if not text:
        return [""]
    lines: list[str] = []
    current = ""
    current_w = 0.0
    for ch in text:
        w = char_width(ch, font_size, typography)
        if current and current_w + w > max_width:
            lines.append(current)
            current = ch
            current_w = w
        else:
            current += ch
            current_w += w
    if current:
        lines.append(current)
    return lines


def wrap_text(text: str, font_size: float, max_width: float, typography: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    for raw in str(text or "").replace("<br>", "\n").splitlines() or [""]:
        lines.extend(wrap_line(raw.strip(), font_size, max_width, typography))
    return lines or [""]


def estimate_box(
    title: str,
    detail: str = "",
    kind: str = "node",
    max_width: float | None = None,
    typography: dict[str, Any] | None = None,
) -> dict[str, Any]:
    typography = typography or load_typography()
    sizes = typography["sizes"]
    padding = typography["padding"]
    minimums = typography["minimums"]
    maximums = typography["maximums"]
    title_size = sizes["nodeTitle"] if kind != "legend" else sizes["legend"]
    detail_size = sizes["nodeDetail"]
    if kind == "note":
        pad_x = padding["noteX"]
        pad_y = padding["noteY"]
        min_w = minimums["noteWidth"]
        min_h = minimums["noteHeight"]
        max_w = max_width or maximums["noteWidth"]
    else:
        pad_x = padding["nodeX"]
        pad_y = padding["nodeY"]
        min_w = minimums["nodeWidth"]
        min_h = minimums["nodeHeight"]
        max_w = max_width or maximums["nodeWidth"]

    available_w = max(40.0, max_w - pad_x * 2)
    title_lines = wrap_text(title, title_size, available_w, typography)
    detail_lines = wrap_text(detail, detail_size, available_w, typography) if detail else []
    title_w = max((estimate_text_width(line, title_size, typography) for line in title_lines), default=0)
    detail_w = max((estimate_text_width(line, detail_size, typography) for line in detail_lines), default=0)
    content_w = max(title_w, detail_w)
    line_h = typography["lineHeightRatio"]
    content_h = len(title_lines) * title_size * line_h + len(detail_lines) * detail_size * line_h
    width = min(max(max(content_w + pad_x * 2, min_w), min_w), max_w)
    height = max(math.ceil(content_h + pad_y * 2), min_h)
    return {
        "title": title,
        "detail": detail,
        "kind": kind,
        "width": math.ceil(width),
        "height": math.ceil(height),
        "titleLines": title_lines,
        "detailLines": detail_lines,
        "font": {"title": title_size, "detail": detail_size},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", required=True)
    parser.add_argument("--detail", default="")
    parser.add_argument("--kind", default="node", choices=["node", "note", "legend"])
    parser.add_argument("--max-width", type=float)
    parser.add_argument("--json-out", type=Path)
    args = parser.parse_args()
    result = estimate_box(args.text, args.detail, args.kind, args.max_width)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
