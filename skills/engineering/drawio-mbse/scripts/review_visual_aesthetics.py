#!/usr/bin/env python3
"""Review higher-level visual aesthetics for rendered draw.io MBSE packages."""

from __future__ import annotations

import argparse
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from PIL import Image


SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parents[0]
THRESHOLDS = json.loads((SKILL_DIR / "assets" / "layout" / "aesthetic-thresholds.json").read_text(encoding="utf-8"))
PROFILE_PATH = SKILL_DIR / "assets" / "layout" / "visual-design-profiles.json"


def issue(page: str, kind: str, severity: str, message: str, **extra: Any) -> dict[str, Any]:
    return {"page": page, "type": kind, "severity": severity, "message": message, **extra}


def rect(item: dict[str, Any], parent_offset: tuple[float, float] = (0, 0)) -> tuple[float, float, float, float]:
    return (
        float(item["x"]) + parent_offset[0],
        float(item["y"]) + parent_offset[1],
        float(item["width"]),
        float(item["height"]),
    )


def center(r: tuple[float, float, float, float]) -> tuple[float, float]:
    return (r[0] + r[2] / 2, r[1] + r[3] / 2)


def right(r: tuple[float, float, float, float]) -> float:
    return r[0] + r[2]


def bottom(r: tuple[float, float, float, float]) -> float:
    return r[1] + r[3]


def point_in_rect(point: tuple[float, float], r: tuple[float, float, float, float], pad: float = 0) -> bool:
    return r[0] - pad <= point[0] <= right(r) + pad and r[1] - pad <= point[1] <= bottom(r) + pad


def orientation(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> float:
    return (b[1] - a[1]) * (c[0] - b[0]) - (b[0] - a[0]) * (c[1] - b[1])


def segments_intersect(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float], d: tuple[float, float]) -> bool:
    o1 = orientation(a, b, c)
    o2 = orientation(a, b, d)
    o3 = orientation(c, d, a)
    o4 = orientation(c, d, b)
    return (o1 * o2 < 0) and (o3 * o4 < 0)


def segment_crosses_rect(a: tuple[float, float], b: tuple[float, float], r: tuple[float, float, float, float], pad: float = 0) -> bool:
    expanded = (r[0] - pad, r[1] - pad, r[2] + pad * 2, r[3] + pad * 2)
    if point_in_rect(a, expanded) or point_in_rect(b, expanded):
        return True
    x1, y1, w, h = expanded
    corners = [(x1, y1), (x1 + w, y1), (x1 + w, y1 + h), (x1, y1 + h)]
    edges = list(zip(corners, corners[1:] + corners[:1]))
    return any(segments_intersect(a, b, c, d) for c, d in edges)


def polyline_length(points: list[tuple[float, float]]) -> float:
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def profile_rules(design_brief: dict[str, Any] | None) -> dict[str, Any]:
    if not PROFILE_PATH.exists():
        return {}
    profiles = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    brief = design_brief or {}
    profile = profiles.get(brief.get("visualProfile", "engineering_formal"), {})
    rules = dict(profile.get("aesthetics", {}))
    rules.update(brief.get("aesthetics", {}))
    if "splitPolicy" in brief:
        rules["maxInlineEdgeLabelsPerCorridor"] = brief["splitPolicy"].get("maxInlineEdgeLabelsPerCorridor", rules.get("maxInlineEdgeLabelsPerCorridor"))
    return rules


def page_design_brief(page: dict[str, Any], global_brief: dict[str, Any] | None) -> dict[str, Any]:
    brief = dict(global_brief or {})
    brief.update(page.get("designBrief", {}))
    return brief


def is_simple_note(text: str) -> bool:
    return "<br>" not in text and "\n" not in text and len(text) <= THRESHOLDS["notes"]["simpleNoteMaxChars"]


def off_grid(value: float, step: int) -> bool:
    return abs(value / step - round(value / step)) > 0.01


def count_style_values(drawio_file: Path) -> tuple[set[str], set[str]]:
    colors: set[str] = set()
    font_sizes: set[str] = set()
    root = ET.fromstring(drawio_file.read_text(encoding="utf-8"))
    for cell in root.iter("mxCell"):
        style = cell.attrib.get("style", "")
        for key in ("fillColor",):
            match = re.search(rf"{key}=(#[0-9A-Fa-f]{{6}})", style)
            if match:
                color = match.group(1).upper()
                if color not in {"#FFFFFF", "#F5F5F5", "#333333", "#666666"}:
                    colors.add(color)
        match = re.search(r"fontSize=([0-9]+)", style)
        if match:
            font_sizes.add(match.group(1))
    return colors, font_sizes


def validate_layout(plan: dict[str, Any], global_brief: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    grid_step = int(THRESHOLDS["grid"]["step"])
    spacing = THRESHOLDS["spacing"]
    note_rules = THRESHOLDS["notes"]

    for page in plan.get("pages", []):
        name = page["name"]
        design_brief = page_design_brief(page, global_brief or plan.get("designBrief"))
        rules = profile_rules(design_brief)
        containers = {item["id"]: item for item in page.get("containers", [])}
        node_rects: dict[str, tuple[float, float, float, float]] = {}
        note_rects: dict[str, tuple[float, float, float, float]] = {}
        off_grid_items: list[str] = []

        for group_name in ("containers", "nodes", "notes"):
            for item in page.get(group_name, []):
                values = [float(item.get(key, 0)) for key in ("x", "y")]
                if any(off_grid(value, grid_step) for value in values):
                    off_grid_items.append(item["id"])

        if len(off_grid_items) > int(THRESHOLDS["grid"]["maxOffGridItems"]):
            findings.append(issue(name, "off_grid_geometry", "warn", "items are not aligned to the configured grid", items=off_grid_items[:12]))

        for item in page.get("nodes", []):
            parent = containers.get(item.get("parent"))
            parent_offset = (parent["x"], parent["y"]) if parent else (0, 0)
            node_rects[item["id"]] = rect(item, parent_offset)
            if parent:
                left_margin = float(item["x"])
                right_margin = float(parent["width"]) - float(item["x"]) - float(item["width"])
                top_margin = float(item["y"]) - float(parent.get("startSize", 0))
                bottom_margin = float(parent["height"]) - float(item["y"]) - float(item["height"])
                min_margin = min(left_margin, right_margin, bottom_margin)
                if min_margin < spacing["containerInnerMargin"] or top_margin < spacing["swimlaneHeaderMargin"]:
                    findings.append(
                        issue(
                            name,
                            "weak_container_margin",
                            "warn",
                            f"{item['id']} is visually close to its container boundary or swimlane header",
                            node=item["id"],
                            parent=parent["id"],
                            minMargin=round(min_margin, 1),
                            topMargin=round(top_margin, 1),
                        )
                    )

        for note in page.get("notes", []):
            note_rects[note["id"]] = rect(note)
            text = str(note["text"])
            align = note.get("align")
            spacing_left = float(note.get("spacingLeft", 0))
            if is_simple_note(text):
                if align != "center":
                    findings.append(issue(name, "simple_note_not_centered", "warn", f"{note['id']} should be centered", note=note["id"]))
            elif align != "left" or spacing_left < note_rules["paragraphSpacingLeft"]:
                findings.append(
                    issue(
                        name,
                        "paragraph_note_not_indented",
                        "warn",
                        f"{note['id']} paragraph note should be left-aligned with standard indentation",
                        note=note["id"],
                    )
                )

        main_area = page.get("page", {}).get("mainArea", {})
        main_rect = (
            float(main_area.get("x", 0)),
            float(main_area.get("y", 0)),
            float(main_area.get("width", 0)),
            float(main_area.get("height", 0)),
        )
        content_rects = [rect(item) for item in page.get("containers", [])] + list(node_rects.values())
        if content_rects and main_rect[2] and main_rect[3]:
            content_left = min(r[0] for r in content_rects)
            content_top = min(r[1] for r in content_rects)
            content_right = max(right(r) for r in content_rects)
            content_bottom = max(bottom(r) for r in content_rects)
            content_bbox = (content_left, content_top, content_right - content_left, content_bottom - content_top)
            fill_ratio = (content_bbox[2] * content_bbox[3]) / max(1.0, main_rect[2] * main_rect[3])
            min_fill = float(rules.get("minMainAreaFill", THRESHOLDS["spacing"].get("minMainAreaFill", 0.0)))
            max_fill = float(rules.get("maxMainAreaFill", THRESHOLDS["spacing"].get("maxMainAreaFill", 1.0)))
            if fill_ratio < min_fill:
                findings.append(issue(name, "weak_visual_focus", "warn", "content cluster is too small for the main area; page reads sparse or unfocused", fillRatio=round(fill_ratio, 3), minFill=min_fill))
            if fill_ratio > max_fill and (len(node_rects) > 12 or page.get("capacity", {}).get("splitRequired")):
                findings.append(issue(name, "overcrowded_visual_focus", "warn", "content cluster occupies too much of the main area; split or externalize details", fillRatio=round(fill_ratio, 3), maxFill=max_fill))
            main_center = center(main_rect)
            content_center = center(content_bbox)
            offset_ratio = math.dist(main_center, content_center) / max(1.0, math.hypot(main_rect[2], main_rect[3]))
            note_rail = design_brief.get("rails", {}).get("noteRail")
            has_side_note_rail = bool(page.get("notes")) and note_rail in {"left", "right"}
            if offset_ratio > float(rules.get("maxWhitespaceCenterOffsetRatio", 1.0)) and not has_side_note_rail:
                findings.append(issue(name, "unbalanced_whitespace", "warn", "content cluster is visibly off-center for the reserved main area", offsetRatio=round(offset_ratio, 3)))

        for container in page.get("containers", []):
            container_rect = rect(container)
            children = [r for node_id, r in node_rects.items() if next((n for n in page.get("nodes", []) if n["id"] == node_id), {}).get("parent") == container["id"]]
            if not children:
                continue
            child_left = min(r[0] for r in children)
            child_top = min(r[1] for r in children)
            child_right = max(right(r) for r in children)
            child_bottom = max(bottom(r) for r in children)
            usable_height = max(1.0, container_rect[3] - float(container.get("startSize", 0)))
            horizontal_fill = (child_right - child_left) / max(1.0, container_rect[2])
            vertical_fill = (child_bottom - child_top) / usable_height
            min_horizontal = float(THRESHOLDS["spacing"].get("minSwimlaneHorizontalFill", 0.45))
            min_vertical = float(THRESHOLDS["spacing"].get("minSwimlaneVerticalFill", 0.18))
            is_sequence_lane = container.get("styleRole") == "sequence" or page.get("kind") == "sequence_swimlane"
            sparse = horizontal_fill < min_horizontal and len(children) <= 1
            if not is_sequence_lane and len(children) <= 1:
                sparse = sparse or vertical_fill < min_vertical
            if sparse and (container_rect[2] > 500 or container_rect[3] > 240):
                findings.append(
                    issue(
                        name,
                        "sparse_swimlane",
                        "warn",
                        f"{container['id']} is oversized for its visible child content",
                        container=container["id"],
                        horizontalFill=round(horizontal_fill, 3),
                        verticalFill=round(vertical_fill, 3),
                    )
                )

        routes: dict[str, list[tuple[float, float]]] = {}
        lane_bins: dict[str, list[str]] = {}
        for edge in page.get("edges", []):
            source = node_rects.get(edge.get("source"))
            target = node_rects.get(edge.get("target"))
            if not source or not target:
                continue
            points = [center(source), *[(float(x), float(y)) for x, y in edge.get("points", [])], center(target)]
            routes[edge["id"]] = points
            direct = max(1.0, math.dist(points[0], points[-1]))
            route_ratio = polyline_length(points) / direct
            if route_ratio > 8.0:
                findings.append(issue(name, "route_backtracking", "critical", f"{edge['id']} route is much longer than the direct path", edge=edge["id"], routeRatio=round(route_ratio, 2)))

            label = str(edge.get("label", ""))
            inline_chars = len(label.replace(" ", ""))
            if label and edge.get("labelMode") != "external_note" and inline_chars > int(rules.get("maxInlineEdgeLabelChars", 6)):
                findings.append(issue(name, "inline_label_overuse", "warn", f"{edge['id']} has a long inline label; move it to a note rail", edge=edge["id"], labelLength=inline_chars))

            for a, b in zip(points, points[1:]):
                if abs(a[0] - b[0]) < 3:
                    key = f"v:{round(a[0] / 20) * 20}"
                elif abs(a[1] - b[1]) < 3:
                    key = f"h:{round(a[1] / 20) * 20}"
                else:
                    key = f"d:{round((a[0] + b[0]) / 40) * 20}:{round((a[1] + b[1]) / 40) * 20}"
                lane_bins.setdefault(key, []).append(edge["id"])

            for note_id, note_rect in note_rects.items():
                crosses = any(segment_crosses_rect(a, b, note_rect, pad=6) for a, b in zip(points, points[1:]))
                if crosses:
                    findings.append(issue(name, "center_annotation_occlusion", "critical", f"{edge['id']} crosses or touches note {note_id}", edge=edge["id"], note=note_id))

            if not edge.get("crossLayer"):
                continue
            dx = abs(center(source)[0] - center(target)[0])
            if dx > spacing["maxCrossLayerCenterDelta"]:
                findings.append(
                    issue(
                        name,
                        "cross_layer_column_misaligned",
                        "warn",
                        f"{edge['id']} connects cross-layer nodes that are not vertically aligned",
                        edge=edge["id"],
                        centerDelta=round(dx, 1),
                    )
                )

        overloaded = {key: sorted(set(ids)) for key, ids in lane_bins.items() if len(set(ids)) > int(rules.get("maxRouteLaneSegments", 5))}
        for key, ids in overloaded.items():
            findings.append(issue(name, "routing_lane_overload", "warn", "too many connector segments share one routing lane", lane=key, edges=ids[:10]))

    return findings


def validate_pngs(png_dir: Path) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    export = THRESHOLDS["export"]
    for png in sorted(png_dir.glob("*.png")):
        with Image.open(png) as image:
            width, height = image.size
        if width < export["minPngWidth"] or height < export["minPngHeight"]:
            findings.append(
                issue(
                    png.name,
                    "low_resolution_export",
                    "warn",
                    "PNG export is below the minimum review/print resolution",
                    width=width,
                    height=height,
                )
            )
    return findings


def write_markdown(path: Path, report: dict[str, Any]) -> None:
    lines = [
        "# draw.io Visual Aesthetics Review",
        "",
        f"- Critical findings: {report['critical_count']}",
        f"- Warnings: {report['warning_count']}",
        "",
    ]
    if not report["findings"]:
        lines.extend(["No aesthetic findings.", ""])
    for finding in report["findings"]:
        lines.append(f"- **{finding['severity'].upper()} {finding['type']}** ({finding['page']}): {finding['message']}")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawio_file", type=Path)
    parser.add_argument("--layout-plan", type=Path)
    parser.add_argument("--design-brief", type=Path)
    parser.add_argument("--png-dir", type=Path)
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--md-out", type=Path)
    parser.add_argument("--warn-only", action="store_true")
    args = parser.parse_args()

    findings: list[dict[str, Any]] = []
    design_brief = json.loads(args.design_brief.read_text(encoding="utf-8")) if args.design_brief else None
    if args.layout_plan:
        findings.extend(validate_layout(json.loads(args.layout_plan.read_text(encoding="utf-8")), design_brief))
    if args.png_dir:
        findings.extend(validate_pngs(args.png_dir))

    colors, font_sizes = count_style_values(args.drawio_file)
    if len(colors) > THRESHOLDS["style"]["maxSemanticColors"]:
        findings.append(issue("package", "too_many_semantic_colors", "warn", "diagram package uses too many semantic colors", colors=sorted(colors)))
    if len(font_sizes) > THRESHOLDS["style"]["maxFontSizes"]:
        findings.append(issue("package", "too_many_font_sizes", "warn", "diagram package uses too many font sizes", fontSizes=sorted(font_sizes)))

    report = {
        "critical_count": sum(1 for item in findings if item["severity"] == "critical"),
        "warning_count": sum(1 for item in findings if item["severity"] == "warn"),
        "findings": findings,
    }
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    if args.md_out:
        args.md_out.parent.mkdir(parents=True, exist_ok=True)
        write_markdown(args.md_out, report)
    if report["critical_count"] and not args.warn_only:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
