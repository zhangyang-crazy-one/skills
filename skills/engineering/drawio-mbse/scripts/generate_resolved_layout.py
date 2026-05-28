#!/usr/bin/env python3
"""Generate resolved draw.io layout JSON from MBSE inventory and layout-plan files."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "drawio-mbse.resolved-layout/1"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any], pretty: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2 if pretty else None, sort_keys=pretty)
    path.write_text(text + "\n", encoding="utf-8")


def by_id(items: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {str(item["id"]): item for item in items if item.get("id")}


def center(item: dict[str, Any]) -> tuple[float, float]:
    return float(item["x"]) + float(item["width"]) / 2.0, float(item["y"]) + float(item["height"]) / 2.0


def orthogonal_points(source: dict[str, Any], target: dict[str, Any]) -> list[list[float]]:
    sx, sy = center(source)
    tx, ty = center(target)
    mid_x = (sx + tx) / 2.0
    return [[round(mid_x, 2), round(sy, 2)], [round(mid_x, 2), round(ty, 2)]]


def normalize_box(item: dict[str, Any], default_parent: str = "1") -> dict[str, Any]:
    out: dict[str, Any] = {
        "id": item["id"],
        "label": item.get("label", item.get("text", "")),
        "parent": item.get("parent", default_parent),
        "x": item.get("x", 0),
        "y": item.get("y", 0),
        "width": item.get("width", 120),
        "height": item.get("height", 60),
    }
    for key in ("kind", "role", "styleRole", "detail", "startSize", "ports", "text", "align", "spacingLeft"):
        if key in item:
            out[key] = item[key]
    return out


def normalize_evidence_region(item: dict[str, Any]) -> dict[str, Any]:
    out = normalize_box(
        {
            **item,
            "label": item.get("label", item.get("title", "")),
            "text": item.get("text", ""),
            "role": item.get("role", "evidence"),
            "styleRole": item.get("styleRole", item.get("role", "evidence")),
        }
    )
    for key in ("title", "columns", "rows", "cells", "headers", "traceabilityIds", "render_policy", "renderPolicy"):
        if key in item:
            out[key] = item[key]
    return out


def inventory_page_map(inventory: dict[str, Any]) -> dict[str, dict[str, Any]]:
    pages = inventory.get("pages", [])
    return {str(page.get("id") or page.get("name")): page for page in pages}


def page_key(page: dict[str, Any]) -> str:
    return str(page.get("id") or page.get("name"))


def generate_deterministic(inventory: dict[str, Any], layout_plan: dict[str, Any]) -> dict[str, Any]:
    inv_pages = inventory_page_map(inventory)
    pages: list[dict[str, Any]] = []
    for page in layout_plan.get("pages", []):
        inv_page = inv_pages.get(page_key(page), {})
        page_bounds = page.get("page", {})
        containers = [normalize_box(container, default_parent="1") for container in page.get("containers", page.get("lanes", []))]
        for container in containers:
            container.setdefault("role", "swimlane")
            container.setdefault("styleRole", "swimlane")
        container_map = by_id(containers)
        nodes = []
        for node in page.get("nodes", []):
            normalized = normalize_box(node)
            parent = container_map.get(str(normalized.get("parent", "1")))
            if parent:
                normalized["x"] = float(normalized.get("x", 0)) + float(parent.get("x", 0))
                normalized["y"] = float(normalized.get("y", 0)) + float(parent.get("y", 0))
            nodes.append(normalized)
        notes = [normalize_box(note) for note in page.get("notes", [])]
        node_map = by_id(nodes)
        inv_edge_map = by_id(inv_page.get("edges", []))
        edges: list[dict[str, Any]] = []
        for edge in page.get("edges", inv_page.get("edges", [])):
            source = node_map.get(str(edge.get("source")))
            target = node_map.get(str(edge.get("target")))
            points = edge.get("points")
            if points is None and source and target:
                points = orthogonal_points(source, target)
            inv_edge = inv_edge_map.get(str(edge.get("id")), {})
            out_edge: dict[str, Any] = {
                "id": edge["id"],
                "source": edge["source"],
                "target": edge["target"],
                "label": edge.get("label", inv_edge.get("label", "")),
                "parent": edge.get("parent", "1"),
                "points": points or [],
            }
            for key in ("styleRole", "dashed", "crossLayer"):
                if key in edge:
                    out_edge[key] = edge[key]
                elif key in inv_edge:
                    out_edge[key] = inv_edge[key]
            edges.append(out_edge)
        legend = page.get("legend")
        pages.append(
            {
                "id": page.get("id"),
                "name": page.get("name"),
                "kind": page.get("kind", inv_page.get("kind", "mbse_view")),
                "page": {
                    "width": page_bounds.get("width", page.get("pageWidth", 800)),
                    "height": page_bounds.get("height", page.get("pageHeight", 600)),
                },
                "containers": containers,
                "nodes": nodes,
                "edges": edges,
                "notes": notes,
                "evidenceRegions": [normalize_evidence_region(item) for item in page.get("evidenceRegions", [])],
                "legend": legend,
            }
        )
    return {"schemaVersion": SCHEMA_VERSION, "backend": "deterministic", "pages": pages}


def resolve_sequence_plan_page(page: dict[str, Any], inventory: dict[str, Any]) -> dict[str, Any]:
    inv_pages = inventory_page_map(inventory)
    inv_page = inv_pages.get(page_key(page), {})
    containers = [normalize_box(container, default_parent="1") for container in page.get("containers", page.get("lanes", []))]
    for container in containers:
        container.setdefault("role", "swimlane")
        container.setdefault("styleRole", "swimlane")
    container_map = by_id(containers)
    nodes: list[dict[str, Any]] = []
    for node in page.get("nodes", []):
        normalized = normalize_box(node)
        parent = container_map.get(str(normalized.get("parent", "1")))
        if parent:
            normalized["x"] = float(normalized.get("x", 0)) + float(parent.get("x", 0))
            normalized["y"] = float(normalized.get("y", 0)) + float(parent.get("y", 0))
        nodes.append(normalized)
    node_map = by_id(nodes)
    inv_edge_map = by_id(inv_page.get("edges", []))
    edges: list[dict[str, Any]] = []
    for edge in page.get("edges", inv_page.get("edges", [])):
        source = node_map.get(str(edge.get("source")))
        target = node_map.get(str(edge.get("target")))
        points = edge.get("points")
        if points is None and source and target:
            sx, sy = center(source)
            tx, ty = center(target)
            if abs(sx - tx) < 8:
                offset = max(36.0, float(source.get("width", 0)) / 2 + 32.0)
                gutter_x = sx + offset
                points = [[round(gutter_x, 2), round(sy, 2)], [round(gutter_x, 2), round(ty, 2)]]
            else:
                mid_x = round((sx + tx) / 2.0, 2)
                points = [[mid_x, round(sy, 2)], [mid_x, round(ty, 2)]]
        inv_edge = inv_edge_map.get(str(edge.get("id")), {})
        out_edge: dict[str, Any] = {
            "id": edge["id"],
            "source": edge["source"],
            "target": edge["target"],
            "label": edge.get("label", inv_edge.get("label", "")),
            "parent": edge.get("parent", "1"),
            "points": points or [],
        }
        for key in ("styleRole", "dashed", "crossLayer"):
            if key in edge:
                out_edge[key] = edge[key]
            elif key in inv_edge:
                out_edge[key] = inv_edge[key]
        edges.append(out_edge)
    page_bounds = page.get("page", {})
    return {
        "id": page.get("id"),
        "name": page.get("name"),
        "kind": page.get("kind", inv_page.get("kind", "mbse_view")),
        "page": {
            "width": page_bounds.get("width", page.get("pageWidth", 800)),
            "height": page_bounds.get("height", page.get("pageHeight", 600)),
        },
        "containers": containers,
        "nodes": nodes,
        "edges": edges,
        "notes": [normalize_box(note) for note in page.get("notes", [])],
        "evidenceRegions": [normalize_evidence_region(item) for item in page.get("evidenceRegions", [])],
        "legend": page.get("legend"),
    }


def find_skill_root() -> Path:
    return Path(__file__).resolve().parents[1]


def check_elk_dependencies(skill_root: Path) -> None:
    node = shutil.which("node")
    if not node:
        raise RuntimeError("ELK backend requires node and elkjs; node executable was not found")
    env = os.environ.copy()
    local_node_modules = skill_root / "node_modules"
    if local_node_modules.exists():
        env["NODE_PATH"] = str(local_node_modules)
    check = subprocess.run(
        [node, "-e", "import('elkjs').then(()=>process.exit(0)).catch(()=>process.exit(2))"],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=skill_root,
        env=env,
        check=False,
    )
    if check.returncode != 0:
        raise RuntimeError(
            "ELK backend requires node and elkjs; run `npm install` in skills/engineering/drawio-mbse"
        )


def check_auto_graph_dependencies(skill_root: Path) -> None:
    node = shutil.which("node")
    if not node:
        raise RuntimeError("auto-graph backend requires node; node executable was not found")
    helper = skill_root / "scripts" / "auto_graph_layout_backend.mjs"
    if not helper.exists():
        raise RuntimeError(f"auto-graph backend helper missing: {helper}")
    if os.environ.get("DRAWIO_MBSE_AUTO_GRAPH_MODULE"):
        return
    env = os.environ.copy()
    local_node_modules = skill_root / "node_modules"
    if local_node_modules.exists():
        env["NODE_PATH"] = str(local_node_modules)
    check = subprocess.run(
        [
            node,
            "-e",
            "import('@crazyhappyone/auto-graph').then(()=>process.exit(0)).catch(()=>process.exit(2))",
        ],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=skill_root,
        env=env,
        check=False,
    )
    if check.returncode != 0:
        raise RuntimeError(
            "auto-graph backend requires @crazyhappyone/auto-graph; run `npm install` "
            "in skills/engineering/drawio-mbse or set DRAWIO_MBSE_AUTO_GRAPH_MODULE"
        )


def generate_auto_graph(inventory: dict[str, Any], layout_plan: dict[str, Any], skill_root: Path) -> dict[str, Any]:
    check_auto_graph_dependencies(skill_root)
    helper = skill_root / "scripts" / "auto_graph_layout_backend.mjs"
    node_bin = shutil.which("node")
    assert node_bin

    with tempfile.TemporaryDirectory(prefix="drawio-mbse-auto-graph-") as tmp:
        tmp_dir = Path(tmp)
        inventory_in = tmp_dir / "inventory.json"
        layout_in = tmp_dir / "layout-plan.json"
        resolved_out = tmp_dir / "resolved-layout.json"
        write_json(inventory_in, inventory, pretty=True)
        write_json(layout_in, layout_plan, pretty=True)
        env = os.environ.copy()
        env["NODE_PATH"] = str(skill_root / "node_modules")
        proc = subprocess.run(
            [
                node_bin,
                str(helper),
                "--inventory",
                str(inventory_in),
                "--layout-plan",
                str(layout_in),
                "--json-out",
                str(resolved_out),
            ],
            cwd=skill_root,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if proc.returncode != 0:
            message = proc.stderr.strip() or proc.stdout.strip() or "unknown auto-graph layout error"
            raise RuntimeError(f"auto-graph layout failed: {message}")
        solved_result = load_json(resolved_out)
    resolved_pages: list[dict[str, Any]] = []
    for solved_page in solved_result.get("pages", []):
        solved_page["generator"] = {
            "backend": "auto-graph",
            "structuralLayer": "maxgraph-compatible-in-memory-graph",
            "serialization": "native-drawio-mxGraphModel",
            "layoutMode": "all-pages-solved",
        }
        resolved_pages.append(solved_page)
    return {
        "schemaVersion": SCHEMA_VERSION,
        "backend": "auto-graph",
        "pages": resolved_pages,
    }


SIDE_ANCHORS: dict[str, tuple[float, float]] = {
    "left": (0.0, 0.5),
    "right": (1.0, 0.5),
    "top": (0.5, 0.0),
    "bottom": (0.5, 1.0),
}


def infer_source_side(edge: dict[str, Any]) -> str:
    return str(edge.get("sourceSide") or edge.get("preferredSourceSide") or edge.get("exitSide") or "right")


def infer_target_side(edge: dict[str, Any]) -> str:
    return str(edge.get("targetSide") or edge.get("preferredTargetSide") or edge.get("entrySide") or "left")


def anchor_for_side(side: str, slot_index: int = 0, slot_count: int = 1) -> tuple[float, float]:
    slot_count = max(1, slot_count)
    if slot_count == 1:
        slot = 0.5
    else:
        slot = 0.2 + (0.6 * min(max(slot_index, 0), slot_count - 1) / (slot_count - 1))
    if side == "left":
        return 0.0, round(slot, 4)
    if side == "right":
        return 1.0, round(slot, 4)
    if side == "top":
        return round(slot, 4), 0.0
    if side == "bottom":
        return round(slot, 4), 1.0
    return SIDE_ANCHORS.get(side, (0.5, 0.5))


def elk_port_constraint_for_sides(sides: set[str]) -> str:
    if not sides:
        return "FREE"
    return "FIXED_SIDE"


def node_port_id(node_id: str, side: str, index: int) -> str:
    return f"{node_id}__port_{side}_{index + 1}"


def collect_edge_ports(edges: list[dict[str, Any]]) -> dict[str, dict[str, list[str]]]:
    ports: dict[str, dict[str, list[str]]] = {}
    for edge in edges:
        source = str(edge.get("source", ""))
        target = str(edge.get("target", ""))
        if source:
            ports.setdefault(source, {}).setdefault(infer_source_side(edge), []).append(str(edge["id"]))
        if target:
            ports.setdefault(target, {}).setdefault(infer_target_side(edge), []).append(str(edge["id"]))
    return ports


def make_elk_node(item: dict[str, Any], port_sides: dict[str, list[str]]) -> dict[str, Any]:
    node: dict[str, Any] = {
        "id": str(item["id"]),
        "width": float(item.get("width", 120)),
        "height": float(item.get("height", 60)),
        "layoutOptions": {
            "elk.portConstraints": elk_port_constraint_for_sides(set(port_sides)),
        },
    }
    ports: list[dict[str, Any]] = []
    for side, edge_ids in sorted(port_sides.items()):
        for idx, _edge_id in enumerate(edge_ids):
            ax, ay = anchor_for_side(side, idx, len(edge_ids))
            ports.append(
                {
                    "id": node_port_id(str(item["id"]), side, idx),
                    "x": ax * node["width"],
                    "y": ay * node["height"],
                    "width": 1,
                    "height": 1,
                    "layoutOptions": {
                        "elk.port.side": side.upper(),
                    },
                }
            )
    if ports:
        node["ports"] = ports
    return node


def build_elk_graph(page: dict[str, Any]) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    containers = [normalize_box(container) for container in page.get("containers", [])]
    nodes = [normalize_box(node) for node in page.get("nodes", [])]
    for node in nodes:
        if str(node.get("parent", "1")) != "1":
            continue
        nx = float(node.get("x", 0))
        ny = float(node.get("y", 0))
        nw = float(node.get("width", 0))
        nh = float(node.get("height", 0))
        containing = [
            container
            for container in containers
            if nx >= float(container.get("x", 0))
            and ny >= float(container.get("y", 0))
            and nx + nw <= float(container.get("x", 0)) + float(container.get("width", 0))
            and ny + nh <= float(container.get("y", 0)) + float(container.get("height", 0))
        ]
        if containing:
            node["parent"] = min(containing, key=lambda item: float(item.get("width", 0)) * float(item.get("height", 0)))["id"]
    edges = list(page.get("edges", []))
    all_items = {str(item["id"]): item for item in containers + nodes}
    children_by_parent: dict[str, list[dict[str, Any]]] = {}
    for item in containers + nodes:
        children_by_parent.setdefault(str(item.get("parent", "1")), []).append(item)

    edge_ports = collect_edge_ports(edges)
    metadata: dict[str, dict[str, Any]] = {}

    def build_child(item: dict[str, Any]) -> dict[str, Any]:
        item_id = str(item["id"])
        port_sides = edge_ports.get(item_id, {})
        child = make_elk_node(item, port_sides)
        if item_id in children_by_parent:
            child.pop("height", None)
            child["children"] = [build_child(child_item) for child_item in children_by_parent[item_id]]
            child["layoutOptions"] = {
                **child.get("layoutOptions", {}),
                "elk.algorithm": "layered",
                "elk.padding": "[top=110,left=64,bottom=64,right=64]",
                "org.eclipse.elk.padding": "[top=110,left=64,bottom=64,right=64]",
                "padding": "[top=110,left=64,bottom=64,right=64]",
                "elk.spacing.nodeNode": "48",
                "org.eclipse.elk.spacing.nodeNode": "48",
                "spacing.nodeNode": "48",
                "spacing": "48",
            }
        metadata[item_id] = {
            "source": item,
            "portSides": port_sides,
            "ports": child.get("ports", []),
        }
        return child

    root_children = [build_child(item) for item in children_by_parent.get("1", [])]
    edge_port_indices: dict[tuple[str, str], int] = {}
    elk_edges: list[dict[str, Any]] = []
    for edge in edges:
        source = str(edge.get("source"))
        target = str(edge.get("target"))
        if source not in all_items or target not in all_items:
            continue
        source_side = infer_source_side(edge)
        target_side = infer_target_side(edge)
        source_idx = edge_port_indices.get((source, source_side), 0)
        target_idx = edge_port_indices.get((target, target_side), 0)
        edge_port_indices[(source, source_side)] = source_idx + 1
        edge_port_indices[(target, target_side)] = target_idx + 1
        metadata.setdefault(str(edge["id"]), {})["sourcePort"] = node_port_id(source, source_side, source_idx)
        metadata.setdefault(str(edge["id"]), {})["targetPort"] = node_port_id(target, target_side, target_idx)
        metadata[str(edge["id"])]["sourceSide"] = source_side
        metadata[str(edge["id"])]["targetSide"] = target_side
        metadata[str(edge["id"])]["sourceSlotIndex"] = source_idx
        metadata[str(edge["id"])]["targetSlotIndex"] = target_idx
        metadata[str(edge["id"])]["sourceSlotCount"] = len(edge_ports.get(source, {}).get(source_side, []))
        metadata[str(edge["id"])]["targetSlotCount"] = len(edge_ports.get(target, {}).get(target_side, []))
        elk_edges.append(
            {
                "id": str(edge["id"]),
                "sources": [metadata[str(edge["id"])]["sourcePort"]],
                "targets": [metadata[str(edge["id"])]["targetPort"]],
            }
        )

    page_bounds = page.get("page", {})
    is_sequence = "sequence" in str(page.get("kind", "")).lower() or "swimlane" in str(page.get("kind", "")).lower()
    graph = {
        "id": str(page.get("id") or page.get("name") or "page"),
        "width": float(page_bounds.get("width", page.get("pageWidth", 1100))),
        "height": float(page_bounds.get("height", page.get("pageHeight", 760))),
        "layoutOptions": {
            "elk.algorithm": "layered",
            "elk.direction": "DOWN" if is_sequence else "RIGHT",
            "elk.edgeRouting": "ORTHOGONAL",
            "elk.hierarchyHandling": "INCLUDE_CHILDREN",
            "elk.layered.nodePlacement.strategy": "BRANDES_KOEPF",
            "elk.layered.crossingMinimization.strategy": "LAYER_SWEEP",
            "elk.layered.cycleBreaking.strategy": "GREEDY",
            "elk.layered.spacing.nodeNodeBetweenLayers": "70" if is_sequence else "80",
            "elk.spacing.nodeNode": "36" if is_sequence else "44",
            "elk.spacing.edgeNode": "18" if is_sequence else "22",
            "elk.spacing.edgeEdge": "12" if is_sequence else "14",
            "elk.padding": "[top=80,left=80,bottom=80,right=80]",
            "org.eclipse.elk.padding": "[top=80,left=80,bottom=80,right=80]",
            "padding": "[top=80,left=80,bottom=80,right=80]",
        },
        "children": root_children,
        "edges": elk_edges,
    }
    return graph, metadata


def flatten_elk_nodes(node: dict[str, Any], x_offset: float = 0, y_offset: float = 0) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for child in node.get("children", []):
        abs_x = x_offset + float(child.get("x", 0))
        abs_y = y_offset + float(child.get("y", 0))
        out[str(child["id"])] = {**child, "absX": abs_x, "absY": abs_y}
        out.update(flatten_elk_nodes(child, abs_x, abs_y))
    return out


def collect_elk_edges(node: dict[str, Any], x_offset: float = 0, y_offset: float = 0) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for edge in node.get("edges", []):
        out[str(edge["id"])] = {**edge, "offsetX": x_offset, "offsetY": y_offset}
    for child in node.get("children", []):
        child_x = x_offset + float(child.get("x", 0))
        child_y = y_offset + float(child.get("y", 0))
        out.update(collect_elk_edges(child, child_x, child_y))
    return out


def fit_page_layout(page: dict[str, Any], margin: float = 40.0, min_scale: float = 0.72) -> None:
    boxes = page.get("containers", []) + page.get("nodes", []) + page.get("notes", []) + page.get("evidenceRegions", [])
    if not boxes:
        return
    page_bounds = page.get("page", {})
    page_w = float(page_bounds.get("width", 0))
    page_h = float(page_bounds.get("height", 0))
    if page_w <= margin * 2 or page_h <= margin * 2:
        return
    min_x = min(float(item.get("x", 0)) for item in boxes)
    min_y = min(float(item.get("y", 0)) for item in boxes)
    max_x = max(float(item.get("x", 0)) + float(item.get("width", 0)) for item in boxes)
    max_y = max(float(item.get("y", 0)) + float(item.get("height", 0)) for item in boxes)
    span_x = max(1.0, max_x - min_x)
    span_y = max(1.0, max_y - min_y)
    scale = min(1.0, (page_w - margin * 2) / span_x, (page_h - margin * 2) / span_y)
    if scale < min_scale:
        page.setdefault("generator", {})["fitWarning"] = {
            "requiredScale": round(scale, 3),
            "minScale": min_scale,
            "message": "ELK solved layout exceeds page; split this page or increase page preset before final delivery.",
        }
        scale = min_scale
    scaled_span_y = span_y * scale
    target_span_y = min(page_h - margin * 2, max(scaled_span_y, 420.0))
    y_spread = target_span_y / max(1.0, scaled_span_y)
    if (
        scale >= 0.999
        and y_spread <= 1.001
        and min_x >= margin
        and min_y >= margin
        and max_x <= page_w - margin
        and max_y <= page_h - margin
    ):
        return

    def transform_point(x: float, y: float) -> tuple[float, float]:
        return round(margin + (x - min_x) * scale, 2), round(margin + (y - min_y) * scale * y_spread, 2)

    for item in boxes:
        x, y = transform_point(float(item.get("x", 0)), float(item.get("y", 0)))
        item["x"] = x
        item["y"] = y
        item["width"] = round(float(item.get("width", 0)) * scale, 2)
        item["height"] = round(float(item.get("height", 0)) * scale, 2)
    for edge in page.get("edges", []):
        new_points = []
        for point in edge.get("points", []):
            x, y = transform_point(float(point[0]), float(point[1]))
            new_points.append([x, y])
        edge["points"] = new_points
    page.setdefault("generator", {})["fitToPage"] = {
        "scale": round(scale, 3),
        "ySpread": round(y_spread, 3),
        "margin": margin,
        "originalBounds": [round(min_x, 2), round(min_y, 2), round(max_x, 2), round(max_y, 2)],
    }


def section_points(edge: dict[str, Any]) -> list[list[float]]:
    sections = edge.get("sections") or []
    if not sections:
        return []
    points: list[list[float]] = []
    offset_x = float(edge.get("offsetX", 0))
    offset_y = float(edge.get("offsetY", 0))
    for section in sections:
        for point in section.get("bendPoints", []) or []:
            points.append([round(offset_x + float(point["x"]), 2), round(offset_y + float(point["y"]), 2)])
    return points


def port_anchor(metadata: dict[str, Any], source_or_target: str) -> tuple[float, float] | None:
    side = metadata.get(f"{source_or_target}Side")
    if not side:
        return None
    index = int(metadata.get(f"{source_or_target}SlotIndex", 0))
    count = int(metadata.get(f"{source_or_target}SlotCount", 1))
    return anchor_for_side(str(side), index, count)


def generate_elk(inventory: dict[str, Any], layout_plan: dict[str, Any], skill_root: Path) -> dict[str, Any]:
    check_elk_dependencies(skill_root)
    inv_pages = inventory_page_map(inventory)
    helper = skill_root / "scripts" / "elk_layout_backend.mjs"
    if not helper.exists():
        raise RuntimeError(f"ELK backend helper missing: {helper}")

    resolved_pages: list[dict[str, Any]] = []
    node_bin = shutil.which("node")
    assert node_bin

    with tempfile.TemporaryDirectory(prefix="drawio-mbse-elk-") as tmp:
        tmp_dir = Path(tmp)
        for page_index, page in enumerate(layout_plan.get("pages", [])):
            inv_page = inv_pages.get(page_key(page), {})
            is_sequence = "sequence" in str(page.get("kind", "")).lower() or "swimlane" in str(page.get("kind", "")).lower() or "sa_context" in str(page.get("kind", "")).lower()
            if is_sequence:
                resolved_page = resolve_sequence_plan_page(page, inventory)
                resolved_page["generator"] = {
                    "backend": "elk-hybrid",
                    "structuralLayer": "maxgraph-compatible-in-memory-graph",
                    "serialization": "native-drawio-mxGraphModel",
                    "layoutMode": "sequence-swimlane-preserve-plan",
                    "reason": "Sequence swimlane pages preserve lane-oriented plan coordinates and controlled routes; generic layered solving can over-expand lifelines and create false route obstacles.",
                }
                resolved_pages.append(resolved_page)
                continue
            graph, metadata = build_elk_graph(page)
            graph_in = tmp_dir / f"page-{page_index}-elk-input.json"
            graph_out = tmp_dir / f"page-{page_index}-elk-output.json"
            write_json(graph_in, graph, pretty=True)
            debug_path = Path("planning/artifacts/drawio-mbse/examples/asset-reference-case") / f"page-{page_index}-elk-input.json"
            write_json(debug_path, graph, pretty=True)
            env = os.environ.copy()
            env["NODE_PATH"] = str(skill_root / "node_modules")
            proc = subprocess.run(
                [node_bin, str(helper), str(graph_in), str(graph_out)],
                cwd=skill_root,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"ELK layout failed for page {page.get('name')}: {proc.stderr.strip()}")
            elk_result = load_json(graph_out)
            flat_nodes = flatten_elk_nodes(elk_result)
            flat_edges = collect_elk_edges(elk_result)

            containers: list[dict[str, Any]] = []
            nodes: list[dict[str, Any]] = []
            for container in page.get("containers", []):
                normalized = normalize_box(container)
                solved = flat_nodes.get(str(normalized["id"]), {})
                containers.append(
                    {
                        **normalized,
                        "x": round(float(solved.get("absX", normalized["x"])), 2),
                        "y": round(float(solved.get("absY", normalized["y"])), 2),
                        "width": round(float(solved.get("width", normalized["width"])), 2),
                        "height": round(float(solved.get("height", normalized["height"])), 2),
                    }
                )
            for node in page.get("nodes", []):
                normalized = normalize_box(node)
                solved = flat_nodes.get(str(normalized["id"]), {})
                node_id = str(normalized["id"])
                node_meta = metadata.get(node_id, {})
                inferred_source = node_meta.get("source", normalized)
                node_ports = node_meta.get("ports", [])
                out_node = {
                    **normalized,
                    "parent": inferred_source.get("parent", normalized.get("parent", "1")),
                    "x": round(float(solved.get("absX", normalized["x"])), 2),
                    "y": round(float(solved.get("absY", normalized["y"])), 2),
                    "width": round(float(solved.get("width", normalized["width"])), 2),
                    "height": round(float(solved.get("height", normalized["height"])), 2),
                }
                if node_ports:
                    out_node["ports"] = node_ports
                nodes.append(out_node)

            node_map = by_id(nodes)
            inv_edge_map = by_id(inv_page.get("edges", []))
            inv_node_map = by_id(inv_page.get("nodes", []))
            edges: list[dict[str, Any]] = []
            for edge in page.get("edges", inv_page.get("edges", [])):
                solved_edge = flat_edges.get(str(edge.get("id")), {})
                inv_edge = inv_edge_map.get(str(edge.get("id")), {})

                offset_x = 0.0
                offset_y = 0.0
                src_node = inv_node_map.get(str(edge.get("source")))
                tgt_node = inv_node_map.get(str(edge.get("target")))
                if src_node and tgt_node:
                    sp = src_node.get("parent", "1")
                    tp = tgt_node.get("parent", "1")
                    if sp == tp and sp != "1":
                        solved_parent = flat_nodes.get(str(sp), {})
                        if solved_parent:
                            offset_x = float(solved_parent.get("absX", 0))
                            offset_y = float(solved_parent.get("absY", 0))

                pts = section_points(solved_edge)
                if offset_x != 0.0 or offset_y != 0.0:
                    pts = [[round(p[0] + offset_x, 2), round(p[1] + offset_y, 2)] for p in pts]

                out_edge: dict[str, Any] = {
                    "id": edge["id"],
                    "source": edge["source"],
                    "target": edge["target"],
                    "label": edge.get("label", inv_edge.get("label", "")),
                    "parent": "1",
                    "points": pts,
                }
                if not out_edge["points"] and edge.get("source") in node_map and edge.get("target") in node_map:
                    out_edge["points"] = orthogonal_points(node_map[str(edge["source"])], node_map[str(edge["target"])])
                edge_meta = metadata.get(str(edge.get("id")), {})
                src_anchor = port_anchor(edge_meta, "source")
                tgt_anchor = port_anchor(edge_meta, "target")
                if src_anchor:
                    out_edge["sourceAnchor"] = {"x": src_anchor[0], "y": src_anchor[1], "side": edge_meta.get("sourceSide")}
                if tgt_anchor:
                    out_edge["targetAnchor"] = {"x": tgt_anchor[0], "y": tgt_anchor[1], "side": edge_meta.get("targetSide")}
                for key in ("styleRole", "dashed", "crossLayer"):
                    if key in edge:
                        out_edge[key] = edge[key]
                    elif key in inv_edge:
                        out_edge[key] = inv_edge[key]
                edges.append(out_edge)

            page_bounds = page.get("page", {})
            resolved_page = {
                    "id": page.get("id"),
                    "name": page.get("name"),
                    "kind": page.get("kind", inv_page.get("kind", "mbse_view")),
                    "page": {
                        "width": page_bounds.get("width", page.get("pageWidth", 800)),
                        "height": page_bounds.get("height", page.get("pageHeight", 600)),
                    },
                    "containers": containers,
                    "nodes": nodes,
                    "edges": edges,
                    "notes": [normalize_box(note) for note in page.get("notes", [])],
                    "evidenceRegions": [normalize_evidence_region(item) for item in page.get("evidenceRegions", [])],
                    "legend": page.get("legend"),
                    "generator": {
                        "backend": "elkjs",
                        "structuralLayer": "maxgraph-compatible-in-memory-graph",
                        "serialization": "native-drawio-mxGraphModel",
                    },
            }
            fit_page_layout(resolved_page)
            node_map = by_id(resolved_page["nodes"])
            for edge in resolved_page["edges"]:
                source = node_map.get(str(edge.get("source")))
                target = node_map.get(str(edge.get("target")))
                if not source or not target:
                    continue
                if edge.get("dashed") and float(target.get("x", 0)) >= float(source.get("x", 0)):
                    sx, sy = center(source)
                    tx, ty = center(target)
                    gutter_x = (sx + tx) / 2.0
                    if abs(gutter_x - sx) < 24:
                        gutter_x = sx + 48
                    edge["points"] = [
                        [round(gutter_x, 2), round(sy, 2)],
                        [round(gutter_x, 2), round(ty, 2)],
                    ]
                elif edge.get("dashed") or float(target.get("x", 0)) < float(source.get("x", 0)):
                    sx, sy = center(source)
                    tx, ty = center(target)
                    top_clear = 40.0
                    gutter_y = max(top_clear, min(sy, ty) - 70.0)
                    edge["points"] = [
                        [round(float(source["x"]) + float(source["width"]) + 32, 2), round(sy, 2)],
                        [round(float(source["x"]) + float(source["width"]) + 32, 2), round(gutter_y, 2)],
                        [round(float(target["x"]) - 32, 2), round(gutter_y, 2)],
                        [round(float(target["x"]) - 32, 2), round(ty, 2)],
                    ]
            resolved_pages.append(resolved_page)
    return {"schemaVersion": SCHEMA_VERSION, "backend": "elk", "pages": resolved_pages}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--layout-plan", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    parser.add_argument("--backend", choices=["deterministic", "elk", "auto-graph"], default="deterministic")
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()

    try:
        inventory = load_json(args.inventory)
        layout_plan = load_json(args.layout_plan)
        if args.backend == "elk":
            resolved = generate_elk(inventory, layout_plan, find_skill_root())
        elif args.backend == "auto-graph":
            resolved = generate_auto_graph(inventory, layout_plan, find_skill_root())
        else:
            resolved = generate_deterministic(inventory, layout_plan)
        write_json(args.json_out, resolved, pretty=args.pretty)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"resolved layout written: {args.json_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
