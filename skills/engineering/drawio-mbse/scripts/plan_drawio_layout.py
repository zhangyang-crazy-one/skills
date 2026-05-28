#!/usr/bin/env python3
"""Create deterministic draw.io layout plans from MBSE element inventories."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from estimate_text_boxes import estimate_box


SKILL_DIR = Path(__file__).resolve().parents[1]
LAYOUT_DIR = SKILL_DIR / "assets" / "layout"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def snap(value: float, step: int = 10) -> int:
    return int(round(value / step) * step)


def layout_assets() -> tuple[dict[str, Any], dict[str, Any]]:
    return (
        load_json(LAYOUT_DIR / "page-presets.json"),
        load_json(LAYOUT_DIR / "layout-thresholds.json"),
    )


def visual_profiles() -> dict[str, Any]:
    path = LAYOUT_DIR / "visual-design-profiles.json"
    if not path.exists():
        return {}
    return load_json(path)


def page_brief(global_brief: dict[str, Any] | None, page: dict[str, Any], profiles: dict[str, Any]) -> dict[str, Any]:
    if not global_brief:
        profile_name = {
            "oa_classification": "compact_classification",
            "la_layered_components": "layered_architecture",
            "sequence_swimlane": "sequence_swimlane",
        }.get(page.get("kind"), "engineering_formal")
        profile = profiles.get(profile_name, {})
        return {
            "visualProfile": profile_name,
            "pagePreset": page.get("pagePreset", profile.get("defaultPagePreset", "report_inline_800")),
            "density": profile.get("density", "balanced"),
            "primaryReadingDirection": profile.get("primaryReadingDirection", "left_to_right"),
            "semanticFocus": page.get("kind", "mbse_view"),
            "palette": profile.get("palette", "arcadia_light_semantic"),
            "rails": profile.get("rails", {}),
            "splitPolicy": profile.get("capacity", {}),
            "aesthetics": profile.get("aesthetics", {}),
        }

    page_override: dict[str, Any] = {}
    for override in global_brief.get("pages", []):
        if override.get("id") == page.get("id") or override.get("name") == page.get("name") or override.get("kind") == page.get("kind"):
            page_override = override
            break
    merged = {**global_brief, **page_override}
    profile_name = merged.get("visualProfile", "engineering_formal")
    global_profile_name = global_brief.get("visualProfile", "engineering_formal")
    profile = profiles.get(profile_name, {})
    rails = dict(profile.get("rails", {}))
    if profile_name == global_profile_name:
        rails.update(global_brief.get("rails", {}))
    rails.update(page_override.get("rails", {}))
    return {
        "visualProfile": profile_name,
        "pagePreset": merged.get("pagePreset") or page.get("pagePreset") or profile.get("defaultPagePreset", "report_inline_800"),
        "density": merged.get("density", profile.get("density", "balanced")),
        "primaryReadingDirection": merged.get("primaryReadingDirection", profile.get("primaryReadingDirection", "left_to_right")),
        "semanticFocus": merged.get("semanticFocus", page.get("kind", "mbse_view")),
        "palette": merged.get("palette", profile.get("palette", "arcadia_light_semantic")),
        "rails": rails,
        "splitPolicy": {**profile.get("capacity", {}), **merged.get("splitPolicy", {})},
        "aesthetics": {**profile.get("aesthetics", {}), **merged.get("aesthetics", {})},
    }


def capacity_report(page: dict[str, Any], thresholds: dict[str, Any], brief: dict[str, Any] | None = None) -> dict[str, Any]:
    limits = dict(thresholds["singlePage"])
    if brief:
        policy = brief.get("splitPolicy", {})
        limits["maxNodes"] = policy.get("maxNodes", limits["maxNodes"])
        limits["maxEdges"] = policy.get("maxEdges", limits["maxEdges"])
        limits["maxSwimlanes"] = policy.get("maxSwimlanes", limits["maxSwimlanes"])
        limits["maxCrossLayerEdges"] = policy.get("maxCrossLayerEdges", limits["maxCrossLayerEdges"])
    nodes = len(page.get("nodes", []))
    edges = len(page.get("edges", []))
    containers = len(page.get("containers", [])) + len(page.get("lanes", []))
    cross_edges = sum(1 for edge in page.get("edges", []) if edge.get("crossLayer"))
    over = {
        "nodes": nodes > limits["maxNodes"],
        "edges": edges > limits["maxEdges"],
        "swimlanes": containers > limits["maxSwimlanes"],
        "crossLayerEdges": cross_edges > limits["maxCrossLayerEdges"],
    }
    return {
        "nodes": nodes,
        "edges": edges,
        "swimlanes": containers,
        "crossLayerEdges": cross_edges,
        "splitRequired": any(over.values()),
        "overCapacity": over,
    }


def base_page(page: dict[str, Any], presets: dict[str, Any], thresholds: dict[str, Any], brief: dict[str, Any] | None = None) -> dict[str, Any]:
    preset_name = page.get("pagePreset") or (brief or {}).get("pagePreset") or "report_inline_800"
    preset = presets[preset_name]
    return {
        "id": page["id"],
        "name": page["name"],
        "kind": page["kind"],
        "preset": preset_name,
        "page": {
            "width": preset["pageWidth"],
            "height": preset["pageHeight"],
            "margin": preset["margin"],
            "titleBand": preset["titleBand"],
            "mainArea": preset["mainArea"],
            "legendArea": preset["legendArea"],
        },
        "capacity": capacity_report(page, thresholds, brief),
        "designBrief": brief or {},
        "title": {"text": page["name"], **preset["titleBand"]},
        "containers": [],
        "nodes": [],
        "edges": [],
        "notes": [],
        "evidenceRegions": [],
        "legend": None,
        "warnings": [],
    }


def add_node(plan: dict[str, Any], source: dict[str, Any], x: float, y: float, parent: str = "1", max_width: float | None = None) -> dict[str, Any]:
    box = estimate_box(source["label"], source.get("detail", ""), "node", max_width)
    item = {
        "id": source["id"],
        "label": source["label"],
        "detail": source.get("detail", ""),
        "role": source.get("role", "node"),
        "parent": parent,
        "x": snap(x),
        "y": snap(y),
        "width": source.get("width", box["width"]),
        "height": source.get("height", box["height"]),
        "styleRole": source.get("styleRole", source.get("role", "node")),
    }
    plan["nodes"].append(item)
    return item


def add_note(plan: dict[str, Any], note: dict[str, Any], x: float, y: float, width: float = 170, height: float | None = None) -> dict[str, Any]:
    text = str(note["text"])
    box = estimate_box(text, "", "note", width)
    simple = "<br>" not in text and len(text) <= 12
    align = note.get("align", "center" if simple else "left")
    item = {
        "id": note["id"],
        "text": text,
        "x": snap(x),
        "y": snap(y),
        "width": round(width),
        "height": round(height or box["height"]),
        "align": align,
        "spacingLeft": note.get("spacingLeft", 0 if align == "center" else 20),
    }
    plan["notes"].append(item)
    return item


def add_container(plan: dict[str, Any], container: dict[str, Any], x: float, y: float, width: float, height: float) -> dict[str, Any]:
    item = {
        "id": container["id"],
        "label": container["label"],
        "role": container.get("role", "swimlane"),
        "x": snap(x),
        "y": snap(y),
        "width": round(width),
        "height": round(height),
        "startSize": container.get("startSize", 44),
        "styleRole": container.get("styleRole", container.get("role", "swimlane")),
    }
    plan["containers"].append(item)
    return item


def evidence_sources(page: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for key, role in (
        ("evidenceRegions", "evidence"),
        ("tables", "table"),
        ("matrices", "matrix"),
        ("rules", "rule"),
        ("verificationRegions", "verification"),
    ):
        for index, item in enumerate(page.get(key, [])):
            render_policy = item.get("render_policy", item.get("renderPolicy"))
            if render_policy in {"matrix_only", "document_only", "omitted"} or item.get("required_physical") is False:
                continue
            out.append({"role": role, "sourceKey": key, "sourceIndex": index, **item})
    return out


def evidence_rail_width(page: dict[str, Any], area: dict[str, Any]) -> float:
    if not evidence_sources(page):
        return 0.0
    return max(240.0, min(360.0, float(area["width"]) * 0.30)) + 24.0


def add_evidence_region(
    plan: dict[str, Any],
    region: dict[str, Any],
    x: float,
    y: float,
    width: float,
    height: float,
) -> dict[str, Any]:
    item = {
        "id": region.get("id", f"{plan['id']}-evidence-{len(plan['evidenceRegions']) + 1}"),
        "title": region.get("title", region.get("label", "")),
        "label": region.get("label", region.get("title", "")),
        "text": region.get("text", ""),
        "role": region.get("role", "evidence"),
        "styleRole": region.get("styleRole", region.get("role", "evidence")),
        "x": snap(region.get("x", x)),
        "y": snap(region.get("y", y)),
        "width": round(region.get("width", width)),
        "height": round(region.get("height", height)),
    }
    for key in ("columns", "rows", "cells", "headers", "traceabilityIds", "render_policy", "renderPolicy"):
        if key in region:
            item[key] = region[key]
    plan["evidenceRegions"].append(item)
    return item


def add_evidence_regions(plan: dict[str, Any], page: dict[str, Any]) -> None:
    regions = evidence_sources(page)
    if not regions:
        return
    area = plan["page"]["mainArea"]
    explicit = [region for region in regions if "x" in region and "y" in region]
    automatic = [region for region in regions if region not in explicit]
    for region in explicit:
        add_evidence_region(
            plan,
            region,
            region.get("x", area["x"] + area["width"] - region.get("width", 220) - 20),
            region.get("y", area["y"] + 20),
            region.get("width", 220),
            region.get("height", 120),
        )
    if not automatic:
        return
    rail_w = max(220, min(340, area["width"] * 0.28))
    x = area["x"] + area["width"] - rail_w - 10
    gap = 16
    available_h = max(120, area["height"] - gap * (len(automatic) - 1) - 20)
    default_h = max(90, available_h / len(automatic))
    y = area["y"] + 10
    for region in automatic:
        height = region.get("height", default_h)
        add_evidence_region(plan, region, x, y, region.get("width", rail_w), height)
        y += height + gap


def layout_oa_classification(page: dict[str, Any], presets: dict[str, Any], thresholds: dict[str, Any], brief: dict[str, Any] | None = None) -> dict[str, Any]:
    plan = base_page(page, presets, thresholds, brief)
    area = plan["page"]["mainArea"]
    groups = page.get("groups", [])
    note_w = max((note.get("width", 190) for note in page.get("notes", [])), default=0)
    note_zone_w = note_w + 70 if note_w else 0
    evidence_w = evidence_rail_width(page, area)
    content_w = max(420, min(800, area["width"] - note_zone_w - evidence_w - 20))
    start_x = area["x"] + 20
    cols = max(1, len(groups))
    col_w = content_w / cols
    for col, group in enumerate(groups):
        nodes = [node for node in page["nodes"] if node.get("group") == group["id"]]
        x = start_x + col * col_w + 10
        y = area["y"] + 40
        for node in nodes:
            add_node(plan, node, x, y, max_width=min(160, col_w - 20))
            y += 100
    for note in page.get("notes", []):
        note_w = note.get("width", 190)
        note_x = note.get("x", area["x"] + area["width"] - note_w - 70)
        note_y = note.get("y", area["y"] + note.get("row", 0) * 110 + 70)
        add_note(plan, note, note_x, note_y, note_w, note.get("height", 78))
    legend_area = plan["page"]["legendArea"]
    plan["legend"] = {
        "text": page.get("legend", ""),
        "x": legend_area["x"] + 20,
        "y": max(legend_area["y"] - 20, area["y"] + area["height"] - 120),
        "width": max(120, legend_area["width"] - 40),
        "height": max(50, legend_area["height"] - 20),
    }
    plan["edges"] = page.get("edges", [])
    add_evidence_regions(plan, page)
    return plan


def layout_sa_context(page: dict[str, Any], presets: dict[str, Any], thresholds: dict[str, Any], brief: dict[str, Any] | None = None) -> dict[str, Any]:
    plan = base_page(page, presets, thresholds, brief)
    area = plan["page"]["mainArea"]
    evidence_w = evidence_rail_width(page, area)
    boundary = page["containers"][0]
    bx = area["x"] + 200
    by = area["y"] + 10
    bw = min(420, area["x"] + area["width"] - bx - evidence_w - 150)
    bh = 420
    add_container(plan, boundary, bx, by, bw, bh)

    actors = [node for node in page["nodes"] if node.get("role") == "actor"]
    right_nodes = [node for node in page["nodes"] if node.get("role") == "external_system"]
    functions = [node for node in page["nodes"] if node.get("role") == "function"]
    actor_y = by + 50
    for node in actors:
        add_node(plan, node, area["x"] + 10, actor_y, max_width=150)
        actor_y += 165
    for node in right_nodes:
        add_node(plan, node, bx + bw + 35, by + 150, max_width=150)
    function_positions = [(45, 70), (245, 160), (45, 270), (245, 270)]
    for node, (x, y) in zip(functions, function_positions):
        add_node(plan, node, x, y, parent=boundary["id"], max_width=130)
    for note in page.get("notes", []):
        note_x = note.get("x", area["x"] + 40)
        note_y = note.get("y", area["y"] + area["height"] - note.get("height", 64) - 20)
        add_note(plan, note, note_x, note_y, note.get("width", 230), note.get("height"))
    plan["legend"] = {"text": page.get("legend", ""), "x": area["x"] + area["width"] - 180, "y": area["y"] + area["height"] - 90, "width": 160, "height": 70}
    plan["edges"] = page.get("edges", [])
    add_evidence_regions(plan, page)
    return plan


def layout_la_layered_components(page: dict[str, Any], presets: dict[str, Any], thresholds: dict[str, Any], brief: dict[str, Any] | None = None) -> dict[str, Any]:
    plan = base_page(page, presets, thresholds, brief)
    area = plan["page"]["mainArea"]
    layers = page["containers"]
    layer_gap = 32
    layer_h = 120
    evidence_w = evidence_rail_width(page, area)
    layer_w = area["width"] - evidence_w - 40
    x = area["x"] + 10
    y = area["y"] + 10
    max_column = max((int(node["column"]) for node in page["nodes"] if "column" in node), default=-1)
    max_layer_nodes = max((len([node for node in page["nodes"] if node.get("parent") == item["id"]]) for item in layers), default=1)
    column_count = max(max_column + 1, max_layer_nodes, 1)
    for layer in layers:
        nodes = [node for node in page["nodes"] if node.get("parent") == layer["id"]]
        height = layer.get("height", layer_h)
        add_container(plan, layer, x, y, layer_w, height)
        usable_w = layer_w - 240
        step = usable_w / column_count
        for idx, node in enumerate(nodes):
            column = int(node.get("column", idx))
            add_node(plan, node, 150 + column * step, 58, parent=layer["id"], max_width=150)
        y += height + layer_gap
    for note in page.get("notes", []):
        add_note(plan, note, note.get("x", area["x"] + area["width"] - 210), note.get("y", y + 10), note.get("width", 170), note.get("height"))
    plan["legend"] = {"text": page.get("legend", ""), "x": area["x"] + 20, "y": y + 10, "width": 180, "height": 70}
    plan["edges"] = page.get("edges", [])
    add_evidence_regions(plan, page)
    return plan


def layout_sequence_swimlane(page: dict[str, Any], presets: dict[str, Any], thresholds: dict[str, Any], brief: dict[str, Any] | None = None) -> dict[str, Any]:
    plan = base_page(page, presets, thresholds, brief)
    area = plan["page"]["mainArea"]
    lanes = page["lanes"]
    steps = page["nodes"]
    max_order = max((int(step.get("order", 1)) for step in steps), default=1)
    step_gap = 120
    lane_h = max(320, 88 + max_order * step_gap)
    lane_h = min(lane_h, area["height"] - 140)
    if max_order > 1:
        step_gap = max(58, (lane_h - 126) / (max_order - 1))
    lane_gap = 26
    evidence_w = evidence_rail_width(page, area)
    lane_w = (area["width"] - evidence_w - lane_gap * (len(lanes) - 1) - 30) / len(lanes)
    y = area["y"] + 10
    lane_x: dict[str, float] = {}
    for idx, lane_item in enumerate(lanes):
        x = area["x"] + 10 + idx * (lane_w + lane_gap)
        lane_x[lane_item["id"]] = x
        add_container(plan, lane_item, x, y, lane_w, lane_h)
    for step in steps:
        lane_id = step["parent"]
        local_x = max(14, (lane_w - 98) / 2)
        local_y = 64 + (int(step.get("order", 1)) - 1) * step_gap
        add_node(plan, step, local_x, local_y, parent=lane_id, max_width=105)
    note_y = min(y + lane_h + 18, area["y"] + area["height"] - 82)
    for idx, note in enumerate(page.get("notes", [])):
        note_x = note.get("x", area["x"] + area["width"] - note.get("width", 170) - 70 - idx * 190)
        add_note(plan, note, note_x, note_y, note.get("width", 170), note.get("height", 58))
    plan["legend"] = {"text": page.get("legend", ""), "x": area["x"] + 10, "y": note_y, "width": 180, "height": 70}
    plan["edges"] = page.get("edges", [])
    add_evidence_regions(plan, page)
    return plan


def layout_manual_canvas(page: dict[str, Any], presets: dict[str, Any], thresholds: dict[str, Any], brief: dict[str, Any] | None = None) -> dict[str, Any]:
    plan = base_page(page, presets, thresholds, brief)
    area = plan["page"]["mainArea"]
    for container in page.get("containers", []):
        add_container(
            plan,
            container,
            container.get("x", area["x"] + 10),
            container.get("y", area["y"] + 10),
            container.get("width", area["width"] - 20),
            container.get("height", area["height"] - 90),
        )
    for source in page.get("nodes", []):
        add_node(
            plan,
            source,
            source.get("x", area["x"] + 20),
            source.get("y", area["y"] + 20),
            parent=source.get("parent", "1"),
            max_width=source.get("width", 160),
        )
        planned = plan["nodes"][-1]
        for key in ("kind", "ports"):
            if key in source:
                planned[key] = source[key]
    for note_item in page.get("notes", []):
        add_note(
            plan,
            note_item,
            note_item.get("x", area["x"] + area["width"] - note_item.get("width", 220) - 20),
            note_item.get("y", area["y"] + area["height"] - note_item.get("height", 70) - 20),
            note_item.get("width", 220),
            note_item.get("height"),
        )
    legend = page.get("legend", "")
    if isinstance(legend, dict):
        plan["legend"] = {
            "text": legend.get("text", ""),
            "x": legend.get("x", area["x"] + 20),
            "y": legend.get("y", area["y"] + area["height"] - 80),
            "width": legend.get("width", 220),
            "height": legend.get("height", 64),
        }
    else:
        plan["legend"] = {
            "text": legend,
            "x": area["x"] + 20,
            "y": area["y"] + area["height"] - 80,
            "width": 220,
            "height": 64,
        }
    plan["edges"] = page.get("edges", [])
    add_evidence_regions(plan, page)
    return plan


LAYOUTERS = {
    "oa_classification": layout_oa_classification,
    "sa_context": layout_sa_context,
    "la_layered_components": layout_la_layered_components,
    "sequence_swimlane": layout_sequence_swimlane,
    "manual_canvas": layout_manual_canvas,
}


def plan_inventory(inventory: dict[str, Any], design_brief: dict[str, Any] | None = None) -> dict[str, Any]:
    presets, thresholds = layout_assets()
    profiles = visual_profiles()
    pages = []
    for page in inventory["pages"]:
        kind = page["kind"]
        if kind not in LAYOUTERS:
            raise SystemExit(f"unsupported page kind: {kind}")
        brief = page_brief(design_brief, page, profiles)
        page = {**page, "pagePreset": page.get("pagePreset") or brief.get("pagePreset")}
        pages.append(LAYOUTERS[kind](page, presets, thresholds, brief))
    return {
        "source": inventory.get("source", "inventory"),
        "designBrief": design_brief or {},
        "pages": pages,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("--design-brief", type=Path, help="self-contained diagram-design-brief.json")
    parser.add_argument("--json-out", type=Path)
    args = parser.parse_args()
    inventory = json.loads(args.inventory.read_text(encoding="utf-8"))
    design_brief = json.loads(args.design_brief.read_text(encoding="utf-8")) if args.design_brief else None
    plan = plan_inventory(inventory, design_brief)
    text = json.dumps(plan, ensure_ascii=False, indent=2)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
