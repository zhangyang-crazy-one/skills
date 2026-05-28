#!/usr/bin/env python3
"""Static geometry review for uncompressed draw.io XML.

This script is intentionally conservative. It catches layout defects that
should be fixed before an agent claims a rendered diagram is reviewable:
overlapping boxes, child nodes intruding into swimlane headers, labels without
backgrounds, overloaded pages, edge crossings, and edges that likely need
controlled routing lanes or waypoints.
"""

from __future__ import annotations

import argparse
import html
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mbse_invariants import compare_contract_to_actual, load_expected_contract


CRITICAL_TYPES = {
    "cell_overlap",
    "child_outside_container",
    "swimlane_header_intrusion",
    "edge_through_cell",
    "edge_through_swimlane_header",
    "edge_missing_visible_label_key",
    "edge_semantics_externalized_without_keys",
    "edge_crossing_without_jump",
    "parallel_edge_without_offset",
    "route_backtracking",
    "route_dominates_page",
    "edge_through_container_header",
    "long_cross_swimlane_message",
    "cell_missing_or_duplicate_id",
    "brief_layout_page_missing",
    "brief_layout_entity_missing",
    "brief_layout_type_demoted",
    "brief_layout_edge_missing",
}


@dataclass
class Rect:
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def bottom(self) -> float:
        return self.y + self.h

    @property
    def center(self) -> tuple[float, float]:
        return (self.x + self.w / 2.0, self.y + self.h / 2.0)

    def expanded(self, amount: float) -> "Rect":
        return Rect(self.x - amount, self.y - amount, self.w + amount * 2, self.h + amount * 2)

    def intersection_area(self, other: "Rect") -> float:
        x1 = max(self.x, other.x)
        y1 = max(self.y, other.y)
        x2 = min(self.right, other.right)
        y2 = min(self.bottom, other.bottom)
        if x2 <= x1 or y2 <= y1:
            return 0.0
        return (x2 - x1) * (y2 - y1)

    def contains(self, other: "Rect", padding: float = 0) -> bool:
        return (
            other.x >= self.x + padding
            and other.y >= self.y + padding
            and other.right <= self.right - padding
            and other.bottom <= self.bottom - padding
        )

    def x_overlap(self, other: "Rect") -> float:
        return max(0.0, min(self.right, other.right) - max(self.x, other.x))

    def y_overlap(self, other: "Rect") -> float:
        return max(0.0, min(self.bottom, other.bottom) - max(self.y, other.y))


@dataclass
class Cell:
    id: str
    value: str
    style_raw: str
    style: dict[str, str]
    parent: str | None
    vertex: bool
    edge: bool
    source: str | None
    target: str | None
    geometry: ET.Element | None
    local: Rect | None = None
    absolute: Rect | None = None
    points: list[tuple[float, float]] = field(default_factory=list)

    def is_container(self) -> bool:
        return (
            "container=1" in self.style_raw
            or "swimlane" in self.style_raw
            or self.style.get("shape") == "swimlane"
            or self.style.get("group") == "1"
        )

    def is_swimlane(self) -> bool:
        return "swimlane" in self.style_raw or self.style.get("shape") == "swimlane"

    def is_text_only(self) -> bool:
        return self.style_raw.startswith("text;") and "strokeColor=none" in self.style_raw

    def label_text(self) -> str:
        text = re.sub(r"<[^>]+>", " ", html.unescape(self.value or ""))
        return re.sub(r"\s+", " ", text).strip()


def parse_style(raw: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for part in (raw or "").split(";"):
        if not part:
            continue
        if "=" in part:
            key, value = part.split("=", 1)
            out[key] = value
        else:
            out[part] = "1"
    return out


def parse_float(value: str | None, default: float = 0.0) -> float:
    if value is None or value == "":
        return default
    try:
        return float(value)
    except ValueError:
        return default


def load_pages(path: Path) -> list[tuple[str, ET.Element]]:
    root = ET.parse(path).getroot()
    if root.tag == "mxGraphModel":
        return [(path.stem, root)]
    pages: list[tuple[str, ET.Element]] = []
    for diagram in root.findall("diagram"):
        graph = diagram.find("mxGraphModel")
        if graph is None:
            raise SystemExit(
                f"{path}: diagram {diagram.get('name', '<unnamed>')} is compressed or encoded. "
                "Export/save as uncompressed XML before static review."
            )
        if diagram.get("id"):
            graph.set("__diagram_id", str(diagram.get("id")))
        if diagram.get("name"):
            graph.set("__diagram_name", str(diagram.get("name")))
        pages.append((diagram.get("name") or diagram.get("id") or "diagram", graph))
    return pages


def cells_for_page(graph: ET.Element) -> dict[str, Cell]:
    cells: dict[str, Cell] = {}
    root = graph.find("root")
    if root is None:
        return cells
    for index, node in enumerate(root.findall("mxCell")):
        raw_id = node.get("id") or ""
        cid = raw_id
        if not cid or cid in cells:
            prefix = "__missing_id" if not cid else f"__duplicate_id_{cid}"
            cid = f"{prefix}_{index}"
        geo = node.find("mxGeometry")
        local = None
        points: list[tuple[float, float]] = []
        if geo is not None and all(k in geo.attrib for k in ("x", "y", "width", "height")):
            local = Rect(
                parse_float(geo.get("x")),
                parse_float(geo.get("y")),
                parse_float(geo.get("width")),
                parse_float(geo.get("height")),
            )
        if geo is not None:
            for arr in geo.findall("Array"):
                if arr.get("as") != "points":
                    continue
                for point in arr.findall("mxPoint"):
                    points.append((parse_float(point.get("x")), parse_float(point.get("y"))))
        style_raw = node.get("style") or ""
        cells[cid] = Cell(
            id=cid,
            value=node.get("value") or "",
            style_raw=style_raw,
            style=parse_style(style_raw),
            parent=node.get("parent"),
            vertex=node.get("vertex") == "1",
            edge=node.get("edge") == "1",
            source=node.get("source"),
            target=node.get("target"),
            geometry=geo,
            local=local,
            points=points,
        )
    return cells


def absolute_rect(cell: Cell, cells: dict[str, Cell], visiting: set[str] | None = None) -> Rect | None:
    if cell.absolute is not None:
        return cell.absolute
    if cell.local is None:
        return None
    visiting = visiting or set()
    if cell.id in visiting:
        return cell.local
    visiting.add(cell.id)
    x = cell.local.x
    y = cell.local.y
    parent = cells.get(cell.parent or "")
    if parent and parent.vertex:
        parent_rect = absolute_rect(parent, cells, visiting)
        if parent_rect is not None:
            x += parent_rect.x
            y += parent_rect.y
    cell.absolute = Rect(x, y, cell.local.w, cell.local.h)
    return cell.absolute


def is_ancestor(a: Cell, b: Cell, cells: dict[str, Cell]) -> bool:
    parent = b.parent
    while parent:
        if parent == a.id:
            return True
        parent = cells.get(parent).parent if parent in cells else None
    return False


def point_in_rect(point: tuple[float, float], rect: Rect) -> bool:
    return rect.x <= point[0] <= rect.right and rect.y <= point[1] <= rect.bottom


def orientation(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> float:
    return (b[1] - a[1]) * (c[0] - b[0]) - (b[0] - a[0]) * (c[1] - b[1])


def segments_intersect(
    a: tuple[float, float], b: tuple[float, float], c: tuple[float, float], d: tuple[float, float]
) -> bool:
    def on_segment(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> bool:
        return min(p[0], r[0]) <= q[0] <= max(p[0], r[0]) and min(p[1], r[1]) <= q[1] <= max(p[1], r[1])

    o1 = orientation(a, b, c)
    o2 = orientation(a, b, d)
    o3 = orientation(c, d, a)
    o4 = orientation(c, d, b)
    if o1 * o2 < 0 and o3 * o4 < 0:
        return True
    eps = 1e-9
    return (
        abs(o1) < eps and on_segment(a, c, b)
        or abs(o2) < eps and on_segment(a, d, b)
        or abs(o3) < eps and on_segment(c, a, d)
        or abs(o4) < eps and on_segment(c, b, d)
    )


def segment_intersects_rect(a: tuple[float, float], b: tuple[float, float], rect: Rect) -> bool:
    if point_in_rect(a, rect) or point_in_rect(b, rect):
        return True
    corners = [(rect.x, rect.y), (rect.right, rect.y), (rect.right, rect.bottom), (rect.x, rect.bottom)]
    edges = list(zip(corners, corners[1:] + corners[:1]))
    return any(segments_intersect(a, b, c, d) for c, d in edges)


def segment_length(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.dist(a, b)


def polyline_length(points: list[tuple[float, float]]) -> float:
    return sum(segment_length(a, b) for a, b in zip(points, points[1:]))


def segment_bounds(a: tuple[float, float], b: tuple[float, float]) -> Rect:
    x1, x2 = sorted((a[0], b[0]))
    y1, y2 = sorted((a[1], b[1]))
    return Rect(x1, y1, max(0.1, x2 - x1), max(0.1, y2 - y1))


def segment_hugs_rect_border(
    a: tuple[float, float],
    b: tuple[float, float],
    rect: Rect,
    clearance: float,
    min_length: float,
) -> tuple[bool, str | None, float]:
    length = segment_length(a, b)
    if length < min_length:
        return (False, None, length)
    bounds = segment_bounds(a, b)
    vertical = abs(a[0] - b[0]) <= clearance
    horizontal = abs(a[1] - b[1]) <= clearance
    if vertical:
        overlap = bounds.y_overlap(rect)
        if overlap >= min_length:
            if abs(a[0] - rect.x) <= clearance:
                return (True, "left", overlap)
            if abs(a[0] - rect.right) <= clearance:
                return (True, "right", overlap)
    if horizontal:
        overlap = bounds.x_overlap(rect)
        if overlap >= min_length:
            if abs(a[1] - rect.y) <= clearance:
                return (True, "top", overlap)
            if abs(a[1] - rect.bottom) <= clearance:
                return (True, "bottom", overlap)
    return (False, None, length)


def edge_polyline(edge: Cell, cells: dict[str, Cell]) -> list[tuple[float, float]]:
    src = cells.get(edge.source or "")
    tgt = cells.get(edge.target or "")
    if src is None or tgt is None:
        return []
    src_rect = absolute_rect(src, cells)
    tgt_rect = absolute_rect(tgt, cells)
    if src_rect is None or tgt_rect is None:
        return []
    return [src_rect.center, *edge.points, tgt_rect.center]


def container_header_rect(cell: Cell, args: argparse.Namespace) -> Rect | None:
    if not cell.absolute or not cell.is_container():
        return None
    if cell.is_swimlane():
        header_h = parse_float(cell.style.get("startSize"), 30)
    elif cell.label_text():
        header_h = min(args.max_container_header_height, max(args.min_container_header_height, cell.absolute.h * args.container_header_ratio))
    else:
        return None
    return Rect(cell.absolute.x, cell.absolute.y, cell.absolute.w, header_h).expanded(args.edge_clearance)


def is_composition_edge(edge: Cell) -> bool:
    return "diamond" in edge.style.get("startArrow", "").lower() and edge.style.get("endArrow", "none") == "none"


def is_boundary_port_cell(cell: Cell) -> bool:
    marker = " ".join((cell.id, cell.value, cell.style_raw)).lower()
    return "port" in marker and ("ellipse" in marker or "shape=ellipse" in marker)


def estimate_label_width(text: str, font_size: float) -> float:
    width = 0.0
    for ch in text:
        if "\u4e00" <= ch <= "\u9fff":
            width += font_size
        elif ch.isspace():
            width += font_size * 0.35
        else:
            width += font_size * 0.58
    return width


def estimate_wrapped_text_size(text: str, font_size: float, max_width: float) -> tuple[float, float, int]:
    max_width = max(1.0, max_width)
    visual_lines = 0
    widest = 0.0
    for line in text.splitlines() or [text]:
        width = estimate_label_width(line, font_size)
        widest = max(widest, width)
        visual_lines += max(1, math.ceil(width / max_width))
    return widest, visual_lines * font_size * 1.25, visual_lines


def edge_ids_in_text(text: str, edge_ids: set[str]) -> set[str]:
    normalized = text.replace("－", "-").replace("—", "-").replace("–", "-")
    tokens = set(re.findall(r"\b[A-Za-z]{0,4}-?\d+[A-Za-z]?\b", normalized))
    token_keys = {token.lower().replace("-", "") for token in tokens}
    return {edge_id for edge_id in edge_ids if edge_id.lower().replace("-", "") in token_keys}


def legend_text_is_structured(text: str, ids: set[str], min_rows: int) -> bool:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if "|" in text and ("短键" in text or "Key" in text or "说明" in text or "业务" in text):
        return True
    id_line_hits = 0
    for line in lines:
        normalized = line.lower().replace("-", "")
        if any(edge_id.lower().replace("-", "") in normalized for edge_id in ids):
            id_line_hits += 1
    return id_line_hits >= max(min_rows, len(ids))


def point_segment_distance(p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    denom = dx * dx + dy * dy
    if denom <= 1e-9:
        return math.dist(p, a)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / denom))
    return math.dist(p, (ax + t * dx, ay + t * dy))


def point_polyline_distance(p: tuple[float, float], points: list[tuple[float, float]]) -> float:
    if len(points) < 2:
        return math.inf
    return min(point_segment_distance(p, a, b) for a, b in zip(points, points[1:]))


def issue(page: str, kind: str, severity: str, message: str, **extra: Any) -> dict[str, Any]:
    return {"page": page, "type": kind, "severity": severity, "message": message, **extra}


def invariant_entity(
    primary: str,
    kind: str,
    label: str | None = None,
    *,
    actual_page: str | None = None,
    actual_pointer: str | None = None,
    style_raw: str | None = None,
    source: str | None = None,
    target: str | None = None,
) -> dict[str, Any]:
    aliases = {primary}
    if label:
        aliases.add(label)
    return {
        "id": primary,
        "kind": kind,
        "label": label or primary,
        "aliases": sorted(aliases),
        "actual_page": actual_page,
        "actual_pointer": actual_pointer,
        "style_raw": style_raw,
        "source": source,
        "target": target,
    }


def contract_from_drawio(drawio: Path) -> dict[str, dict[str, dict[str, Any]]]:
    actual: dict[str, dict[str, dict[str, Any]]] = {
        "pages": {},
        "containers": {},
        "nodes": {},
        "edges": {},
        "demoted": {},
    }
    for page_index, (name, graph) in enumerate(load_pages(drawio)):
        page_id = graph.get("__diagram_id") or name
        page_name = graph.get("__diagram_name") or name
        actual["pages"][page_id] = invariant_entity(
            page_id,
            "page",
            page_name,
            actual_page=name,
            actual_pointer=f"/diagram/{page_index}",
        )
        cells = cells_for_page(graph)
        for cell_index, cell in enumerate(cells.values()):
            if cell.id in {"0", "1"}:
                continue
            label = cell.label_text()
            pointer = f"/diagram/{page_index}/mxCell/{cell_index}"
            if cell.edge:
                actual["edges"][cell.id] = invariant_entity(
                    cell.id,
                    "edge",
                    label,
                    actual_page=name,
                    actual_pointer=pointer,
                    style_raw=cell.style_raw,
                    source=cell.source,
                    target=cell.target,
                )
            elif cell.vertex and cell.is_container():
                kind = "swimlane" if cell.is_swimlane() else "container"
                actual["containers"][cell.id] = invariant_entity(
                    cell.id,
                    kind,
                    label,
                    actual_page=name,
                    actual_pointer=pointer,
                    style_raw=cell.style_raw,
                )
            elif cell.vertex and cell.is_text_only():
                actual["demoted"][cell.id] = invariant_entity(
                    cell.id,
                    "text",
                    label,
                    actual_page=name,
                    actual_pointer=pointer,
                    style_raw=cell.style_raw,
                )
            elif cell.vertex:
                actual["nodes"][cell.id] = invariant_entity(
                    cell.id,
                    "node",
                    label,
                    actual_page=name,
                    actual_pointer=pointer,
                    style_raw=cell.style_raw,
                )
    return actual


def review_page(name: str, graph: ET.Element, args: argparse.Namespace) -> dict[str, Any]:
    cells = cells_for_page(graph)
    for cell in cells.values():
        if cell.vertex:
            absolute_rect(cell, cells)

    findings: list[dict[str, Any]] = []
    vertices = [c for c in cells.values() if c.vertex and c.absolute and c.id not in {"0", "1"}]
    visible_boxes = [c for c in vertices if not c.is_text_only()]
    edges = [c for c in cells.values() if c.edge]
    edge_ids = {edge.id for edge in edges}
    legend_edge_ids: set[str] = set()
    legend_edge_ids_by_cell: dict[str, set[str]] = {}
    legend_cell_ids: set[str] = set()
    for cell in cells.values():
        if cell.id.startswith("__missing_id") or cell.id.startswith("__duplicate_id"):
            findings.append(
                issue(
                    name,
                    "cell_missing_or_duplicate_id",
                    "critical",
                    f"mxCell has a missing or duplicate id; every node and connector needs a stable unique ID for review and traceability",
                    syntheticId=cell.id,
                    vertex=cell.vertex,
                    edge=cell.edge,
                )
            )
    root = graph.find("root")
    if root is not None:
        child_cells = list(root.findall("mxCell"))
        order = {node.get("id") or f"__index_{index}": index for index, node in enumerate(child_cells)}
        for edge in edges:
            edge_order = order.get(edge.id)
            if edge_order is None:
                continue
            for endpoint_id in (edge.source, edge.target):
                if not endpoint_id:
                    continue
                endpoint = cells.get(endpoint_id)
                endpoint_order = order.get(endpoint_id)
                if endpoint is None or endpoint_order is None or not endpoint.vertex:
                    continue
                if edge_order > endpoint_order:
                    findings.append(
                        issue(
                            name,
                            "edge_above_endpoint_node",
                            "critical",
                            f"{edge.id} is stacked above endpoint node {endpoint_id}; export can show connector strokes through node text/boxes",
                            edge=edge.id,
                            endpoint=endpoint_id,
                            edgeOrder=edge_order,
                            endpointOrder=endpoint_order,
                        )
                    )
    for vertex in visible_boxes:
        text = vertex.label_text()
        if vertex.id == "edge-legend" or "边描述" in text or "Edge" in text:
            ids = edge_ids_in_text(text, edge_ids)
            legend_cell_ids.add(vertex.id)
            legend_edge_ids_by_cell[vertex.id] = ids
            legend_edge_ids.update(ids)

    page_width = parse_float(graph.get("pageWidth"), 0)
    page_height = parse_float(graph.get("pageHeight"), 0)
    if page_width and page_height:
        page_rect = Rect(0, 0, page_width, page_height)
        for cell in visible_boxes:
            if cell.absolute and not page_rect.contains(cell.absolute, padding=-1):
                findings.append(
                    issue(name, "outside_page", "warn", f"{cell.id} is outside page bounds", cell=cell.id)
                )

    if len(edges) > args.max_edges:
        findings.append(
            issue(
                name,
                "overloaded_page",
                "warn",
                f"{len(edges)} edges exceeds max_edges={args.max_edges}; split by concern or scenario",
                edge_count=len(edges),
            )
        )

    for child in visible_boxes:
        parent = cells.get(child.parent or "")
        if not parent or not parent.vertex or parent.id == "1" or child.local is None:
            continue
        if parent.is_swimlane():
            start = parse_float(parent.style.get("startSize"), 30)
            if child.local.y < start + args.header_padding:
                findings.append(
                    issue(
                        name,
                        "swimlane_header_intrusion",
                        "critical",
                        f"{child.id} intrudes into swimlane header of {parent.id}",
                        cell=child.id,
                        parent=parent.id,
                        y=child.local.y,
                        required_y=start + args.header_padding,
                    )
                )
        if parent.local:
            allowed = Rect(0, 0, parent.local.w, parent.local.h)
            if not allowed.contains(child.local, padding=args.container_padding):
                findings.append(
                    issue(
                        name,
                        "child_outside_container",
                        "critical",
                        f"{child.id} is outside or too close to container {parent.id}",
                        cell=child.id,
                        parent=parent.id,
                    )
                )

    if page_width and page_height:
        page_diag = math.hypot(page_width, page_height)
        for cell in visible_boxes:
            if not cell.absolute:
                continue
            text = cell.label_text()
            is_note_or_legend = (
                cell.style.get("shape") == "note"
                or "shape=note" in cell.style_raw
                or "图例" in text
                or "边描述" in text
                or "legend" in text.lower()
                or "edge" in text.lower()
            )
            if not is_note_or_legend:
                continue
            margins = {
                "left": cell.absolute.x,
                "top": cell.absolute.y,
                "right": page_width - cell.absolute.right,
                "bottom": page_height - cell.absolute.bottom,
            }
            tight_edges = [
                side
                for side, margin in margins.items()
                if margin < max(args.note_canvas_margin, args.note_critical_canvas_margin)
            ]
            if tight_edges:
                severity = "critical" if any(margins[side] < args.note_critical_canvas_margin for side in tight_edges) else "warn"
                findings.append(
                    issue(
                        name,
                        "note_or_legend_canvas_margin",
                        severity,
                        f"{cell.id} note/legend is too close to the canvas boundary; reserve a note/legend rail margin",
                        cell=cell.id,
                        tightEdges=tight_edges,
                        margins={side: round(value, 1) for side, value in margins.items()},
                        pageDiagonal=round(page_diag, 1),
                    )
                )
            font_size = parse_float(cell.style.get("fontSize"), 10)
            spacing_left = parse_float(cell.style.get("spacingLeft"), 0)
            spacing_right = parse_float(cell.style.get("spacingRight"), 0)
            spacing_top = parse_float(cell.style.get("spacingTop"), 0)
            spacing_bottom = parse_float(cell.style.get("spacingBottom"), 0)
            usable_w = max(1.0, cell.absolute.w - spacing_left - spacing_right - args.note_text_padding)
            usable_h = max(1.0, cell.absolute.h - spacing_top - spacing_bottom - args.note_text_padding)
            widest, estimated_h, visual_lines = estimate_wrapped_text_size(text, font_size, usable_w)
            if estimated_h > usable_h:
                findings.append(
                    issue(
                        name,
                        "note_or_legend_text_overflow",
                        "critical",
                        f"{cell.id} note/legend text does not fit its box; resize the rail or use a structured table",
                        cell=cell.id,
                        estimatedHeight=round(estimated_h, 1),
                        usableHeight=round(usable_h, 1),
                        visualLines=visual_lines,
                        widestLine=round(widest, 1),
                        usableWidth=round(usable_w, 1),
                    )
                )
            referenced_edges = legend_edge_ids_by_cell.get(cell.id, set())
            if len(referenced_edges) >= args.min_structured_legend_edges and not legend_text_is_structured(
                text, referenced_edges, args.min_structured_legend_rows
            ):
                findings.append(
                    issue(
                        name,
                        "legend_edge_table_unstructured",
                        "critical",
                        f"{cell.id} lists {len(referenced_edges)} edge IDs as free text; use a row-based short-key legend table",
                        cell=cell.id,
                        edgeCount=len(referenced_edges),
                    )
                )

    for i, a in enumerate(visible_boxes):
        if a.is_container():
            continue
        for b in visible_boxes[i + 1 :]:
            if b.is_container() or is_ancestor(a, b, cells) or is_ancestor(b, a, cells):
                continue
            if a.parent != b.parent:
                continue
            if is_boundary_port_cell(a) or is_boundary_port_cell(b):
                continue
            area = a.absolute.intersection_area(b.absolute) if a.absolute and b.absolute else 0
            if area > args.min_overlap_area:
                findings.append(
                    issue(
                        name,
                        "cell_overlap",
                        "critical",
                        f"{a.id} overlaps {b.id}",
                        cells=[a.id, b.id],
                        overlap_area=round(area, 2),
                    )
                )

    polylines = {edge.id: edge_polyline(edge, cells) for edge in edges}
    key_boxes_by_edge: dict[str, list[Cell]] = {edge_id: [] for edge_id in edge_ids}
    for box in visible_boxes:
        if box.id in legend_cell_ids:
            continue
        text = box.label_text()
        for edge_id in edge_ids_in_text(text, edge_ids):
            key_boxes_by_edge.setdefault(edge_id, []).append(box)
    endpoint_groups: dict[tuple[str, str], list[Cell]] = {}
    for edge in edges:
        if edge.source and edge.target:
            key = tuple(sorted((edge.source, edge.target)))
            endpoint_groups.setdefault(key, []).append(edge)
    for endpoints, group in endpoint_groups.items():
        if len(group) < 2:
            continue
        unoffset = [
            edge
            for edge in group
            if not edge.points
            and not any(k in edge.style for k in ("exitX", "exitY", "entryX", "entryY"))
        ]
        if unoffset:
            findings.append(
                issue(
                    name,
                    "parallel_edge_without_offset",
                    "critical",
                    f"{len(group)} edges share endpoints {endpoints[0]} and {endpoints[1]} without controlled offsets",
                    edges=[edge.id for edge in group],
                    endpoints=list(endpoints),
                )
            )

    for edge in edges:
        polyline = polylines[edge.id]
        if len(polyline) < 2:
            findings.append(issue(name, "edge_missing_endpoint", "critical", f"{edge.id} has missing endpoint", edge=edge.id))
            continue
        direct = max(1.0, segment_length(polyline[0], polyline[-1]))
        route_length = polyline_length(polyline)
        route_ratio = route_length / direct
        skip_route_dominance = is_composition_edge(edge)
        if edge.style.get("dashed") == "1" and route_ratio > args.max_route_to_direct_ratio:
            findings.append(
                issue(
                    name,
                    "feedback_route_backtracking",
                    "critical",
                    f"{edge.id} dashed feedback route is {route_ratio:.2f}x the direct source-target distance; use a local feedback gutter or split the view",
                    edge=edge.id,
                    routeLength=round(route_length, 1),
                    directLength=round(direct, 1),
                    routeRatio=round(route_ratio, 2),
                )
            )
        if not skip_route_dominance and route_ratio > args.max_route_to_direct_ratio:
            findings.append(
                issue(
                    name,
                    "route_backtracking",
                    "critical",
                    f"{edge.id} route is {route_ratio:.2f}x the direct source-target distance; realign elements, split the page, or use explicit routing lanes",
                    edge=edge.id,
                    routeLength=round(route_length, 1),
                    directLength=round(direct, 1),
                    routeRatio=round(route_ratio, 2),
                )
            )
        if page_width and page_height:
            page_diag = math.hypot(page_width, page_height)
            if (
                not skip_route_dominance
                and route_length > page_diag * args.max_route_page_ratio
                and route_ratio > args.min_dominant_route_ratio
            ):
                findings.append(
                    issue(
                        name,
                        "route_dominates_page",
                        "critical",
                        f"{edge.id} route occupies too much of the page and reads as a perimeter/detour route",
                        edge=edge.id,
                        routeLength=round(route_length, 1),
                        pageDiagonal=round(page_diag, 1),
                        routeRatio=round(route_ratio, 2),
                    )
                )
        key_distances = [
            point_polyline_distance(box.absolute.center, polyline)
            for box in key_boxes_by_edge.get(edge.id, [])
            if box.absolute is not None
        ]
        has_inline_key = edge.id in edge_ids_in_text(edge.label_text(), edge_ids)
        has_near_external_key = bool(key_distances) and min(key_distances) <= args.max_edge_key_route_distance
        if edge.id in legend_edge_ids and not has_inline_key and not has_near_external_key:
            finding_type = "edge_visible_key_not_near_route" if key_distances else "edge_missing_visible_label_key"
            message = (
                f"{edge.id} has a visible key outside the legend, but it is not anchored near the connector route"
                if key_distances
                else f"{edge.id} is described in the edge legend but has no visible short key on or near the connector"
            )
            findings.append(
                issue(
                    name,
                    finding_type,
                    "critical",
                    message,
                    edge=edge.id,
                    nearestExternalKeyDistance=round(min(key_distances), 1) if key_distances else None,
                )
            )
        if edge.value and "labelBackgroundColor" not in edge.style:
            findings.append(
                issue(
                    name,
                    "edge_label_without_background",
                    "warn",
                    f"{edge.id} label lacks labelBackgroundColor",
                    edge=edge.id,
                    label=edge.label_text(),
                )
            )
        label = edge.label_text()
        font_size = parse_float(edge.style.get("fontSize"), 10)
        if label and estimate_label_width(label, font_size) > args.max_edge_label_width:
            findings.append(
                issue(
                    name,
                    "edge_label_too_long",
                    "warn",
                    f"{edge.id} label is too long for an inline edge label; use an external note/text cell",
                    edge=edge.id,
                    label=label,
                )
            )
        source_cell = cells.get(edge.source or "")
        target_cell = cells.get(edge.target or "")
        source_parent = source_cell.parent if source_cell else None
        target_parent = target_cell.parent if target_cell else None

        for box in visible_boxes:
            if box.id in {edge.source, edge.target} or box.is_container():
                continue
            rect = box.absolute.expanded(args.edge_clearance) if box.absolute else None
            if rect is None:
                continue
            for a, b in zip(polyline, polyline[1:]):
                if segment_intersects_rect(a, b, rect):
                    severity = "critical" if edge.points else "warn"
                    findings.append(
                        issue(
                            name,
                            "edge_through_cell" if edge.points else "edge_needs_controlled_route",
                            severity,
                            f"{edge.id} route intersects {box.id}; add routing lane/waypoints or split the diagram",
                            edge=edge.id,
                            cell=box.id,
                        )
                    )
                    break
        for box in visible_boxes:
            if not box.is_swimlane() or not box.absolute:
                continue
            if box.id in {edge.source, edge.target, source_parent, target_parent}:
                continue
            start_size = parse_float(box.style.get("startSize"), 30)
            header = Rect(box.absolute.x, box.absolute.y, box.absolute.w, start_size).expanded(args.edge_clearance)
            for a, b in zip(polyline, polyline[1:]):
                if segment_intersects_rect(a, b, header):
                    findings.append(
                        issue(
                            name,
                            "edge_through_swimlane_header",
                            "critical",
                            f"{edge.id} route crosses the header band of {box.id}; reserve a routing gutter below the header",
                            edge=edge.id,
                            container=box.id,
                        )
                    )
                    break
        for box in visible_boxes:
            if box.id in {edge.source, edge.target, source_parent, target_parent} or box.is_swimlane() or not box.is_container() or not box.absolute:
                continue
            header = container_header_rect(box, args)
            if header is None:
                continue
            for a, b in zip(polyline, polyline[1:]):
                if segment_intersects_rect(a, b, header):
                    findings.append(
                        issue(
                            name,
                            "edge_through_container_header",
                            "critical",
                            f"{edge.id} route crosses the title/header band of {box.id}; reserve a routing gutter outside title bands",
                            edge=edge.id,
                            container=box.id,
                        )
                    )
                    break
        for box in visible_boxes:
            if box.id in {edge.source, edge.target} or not box.is_container() or not box.absolute:
                continue
            for a, b in zip(polyline, polyline[1:]):
                hugs, side, overlap = segment_hugs_rect_border(
                    a,
                    b,
                    box.absolute,
                    args.border_hug_clearance,
                    args.min_border_hug_length,
                )
                if hugs:
                    findings.append(
                        issue(
                            name,
                            "edge_hugs_container_border",
                            "warn",
                            f"{edge.id} runs along the {side} border of {box.id}; use a clear external gutter or reroute away from the frame",
                            edge=edge.id,
                            container=box.id,
                            side=side,
                            overlap=round(overlap, 1),
                        )
                    )
                    break
        for a, b in zip(polyline, polyline[1:]):
            seg_len = segment_length(a, b)
            horizontal = abs(a[1] - b[1]) <= args.orthogonal_tolerance
            if not horizontal or not page_width or seg_len < page_width * args.max_cross_swimlane_segment_ratio:
                continue
            containers_crossed_by_long_segment: set[str] = set()
            for box in visible_boxes:
                if not box.is_container() or not box.absolute:
                    continue
                if segment_intersects_rect(a, b, box.absolute.expanded(args.edge_clearance)):
                    containers_crossed_by_long_segment.add(box.id)
            if len(containers_crossed_by_long_segment) >= args.max_crossed_swimlanes_per_segment:
                findings.append(
                    issue(
                        name,
                        "long_cross_swimlane_message",
                        "critical",
                        f"{edge.id} has a long horizontal segment crossing {len(containers_crossed_by_long_segment)} containers/swimlanes; split the flow or route with local message steps",
                        edge=edge.id,
                        segmentLength=round(seg_len, 1),
                        containers=sorted(containers_crossed_by_long_segment),
                    )
                )
                break

    empty_edges_with_legend = [edge.id for edge in edges if not edge.label_text() and edge.id in legend_edge_ids]
    if edges and legend_edge_ids and len(empty_edges_with_legend) / len(edges) >= args.max_unkeyed_legend_edge_ratio:
        findings.append(
            issue(
                name,
                "edge_semantics_externalized_without_keys",
                "critical",
                "edge semantics were moved to a legend without visible connector keys; use short edge IDs near routes plus expanded note text",
                edges=empty_edges_with_legend,
                ratio=round(len(empty_edges_with_legend) / len(edges), 2),
            )
        )

    edge_items = list(polylines.items())
    crossing_pairs: list[tuple[str, str, bool]] = []
    crossing_counts: dict[str, int] = {}
    for i, (edge_a, poly_a) in enumerate(edge_items):
        cell_a = cells[edge_a]
        for edge_b, poly_b in edge_items[i + 1 :]:
            cell_b = cells[edge_b]
            if {cell_a.source, cell_a.target} & {cell_b.source, cell_b.target}:
                continue
            crossed = False
            for seg_a in zip(poly_a, poly_a[1:]):
                for seg_b in zip(poly_b, poly_b[1:]):
                    if segments_intersect(seg_a[0], seg_a[1], seg_b[0], seg_b[1]):
                        crossed = True
                        break
                if crossed:
                    break
            if crossed:
                jump_a = "jumpStyle" in cell_a.style
                jump_b = "jumpStyle" in cell_b.style
                crossing_pairs.append((edge_a, edge_b, jump_a or jump_b))
                crossing_counts[edge_a] = crossing_counts.get(edge_a, 0) + 1
                crossing_counts[edge_b] = crossing_counts.get(edge_b, 0) + 1
                severity = "warn" if jump_a or jump_b else "critical"
                findings.append(
                    issue(
                        name,
                        "edge_crossing_without_jump" if severity == "critical" else "edge_crossing_with_jump",
                        severity,
                        f"{edge_a} crosses {edge_b}",
                        edges=[edge_a, edge_b],
                    )
                )

    if len(crossing_pairs) > args.max_crossings_per_page:
        findings.append(
            issue(
                name,
                "dense_edge_crossing_page",
                "critical",
                f"{len(crossing_pairs)} connector crossings exceed max_crossings_per_page={args.max_crossings_per_page}; split the view or reserve routing lanes",
                crossing_count=len(crossing_pairs),
            )
        )
    crowded_edges = sorted(edge for edge, count in crossing_counts.items() if count > args.max_crossings_per_edge)
    if crowded_edges:
        findings.append(
            issue(
                name,
                "dense_edge_crossing_edge",
                "critical",
                f"connector(s) cross too many other lines; reroute or split the page",
                edges=crowded_edges,
                maxAllowed=args.max_crossings_per_edge,
                crossingCounts={edge: crossing_counts[edge] for edge in crowded_edges},
            )
        )

    return {
        "page": name,
        "vertex_count": len(visible_boxes),
        "edge_count": len(edges),
        "critical_count": sum(1 for item in findings if item["severity"] == "critical"),
        "warning_count": sum(1 for item in findings if item["severity"] == "warn"),
        "findings": findings,
    }


def write_markdown(path: Path, report: dict[str, Any]) -> None:
    lines = [
        "# draw.io Geometry Review",
        "",
        f"- Source: `{report['source']}`",
        f"- Critical findings: {report['critical_count']}",
        f"- Warnings: {report['warning_count']}",
        "",
    ]
    for page in report["pages"]:
        lines.extend(
            [
                f"## {page['page']}",
                "",
                f"- Nodes: {page['vertex_count']}",
                f"- Edges: {page['edge_count']}",
                f"- Critical: {page['critical_count']}",
                f"- Warnings: {page['warning_count']}",
                "",
            ]
        )
        if not page["findings"]:
            lines.append("No geometry findings.")
            lines.append("")
            continue
        for finding in page["findings"]:
            lines.append(
                f"- **{finding['severity'].upper()} {finding['type']}**: {finding['message']}"
            )
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawio", type=Path)
    parser.add_argument("--design-brief", type=Path)
    parser.add_argument("--element-inventory", type=Path)
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--md-out", type=Path)
    parser.add_argument("--warn-only", action="store_true")
    parser.add_argument("--max-edges", type=int, default=24)
    parser.add_argument("--header-padding", type=float, default=8)
    parser.add_argument("--container-padding", type=float, default=6)
    parser.add_argument("--edge-clearance", type=float, default=3)
    parser.add_argument("--min-overlap-area", type=float, default=18)
    parser.add_argument("--max-edge-label-width", type=float, default=90)
    parser.add_argument("--max-crossings-per-page", type=int, default=6)
    parser.add_argument("--max-crossings-per-edge", type=int, default=3)
    parser.add_argument("--max-unkeyed-legend-edge-ratio", type=float, default=0.5)
    parser.add_argument("--max-route-to-direct-ratio", type=float, default=8.0)
    parser.add_argument("--max-route-page-ratio", type=float, default=3.0)
    parser.add_argument("--min-dominant-route-ratio", type=float, default=1.35)
    parser.add_argument("--min-container-header-height", type=float, default=24)
    parser.add_argument("--max-container-header-height", type=float, default=44)
    parser.add_argument("--container-header-ratio", type=float, default=0.12)
    parser.add_argument("--border-hug-clearance", type=float, default=5)
    parser.add_argument("--min-border-hug-length", type=float, default=80)
    parser.add_argument("--max-cross-swimlane-segment-ratio", type=float, default=0.45)
    parser.add_argument("--max-crossed-swimlanes-per-segment", type=int, default=3)
    parser.add_argument("--orthogonal-tolerance", type=float, default=4)
    parser.add_argument("--note-canvas-margin", type=float, default=12)
    parser.add_argument("--note-critical-canvas-margin", type=float, default=16)
    parser.add_argument("--note-text-padding", type=float, default=12)
    parser.add_argument("--max-note-line-width-ratio", type=float, default=1.25)
    parser.add_argument("--min-structured-legend-edges", type=int, default=3)
    parser.add_argument("--min-structured-legend-rows", type=int, default=3)
    parser.add_argument("--max-edge-key-route-distance", type=float, default=70)
    args = parser.parse_args()

    pages = [review_page(name, graph, args) for name, graph in load_pages(args.drawio)]
    invariant_findings: list[dict[str, Any]] = []
    if args.design_brief or args.element_inventory:
        expected = load_expected_contract(args.design_brief, args.element_inventory)
        actual = contract_from_drawio(args.drawio)
        invariant_findings.extend(compare_contract_to_actual(expected, actual))
    if invariant_findings:
        pages.insert(
            0,
            {
                "page": "Contract Invariants",
                "vertex_count": 0,
                "edge_count": 0,
                "critical_count": sum(1 for item in invariant_findings if item["severity"] == "critical"),
                "warning_count": sum(1 for item in invariant_findings if item["severity"] == "warn"),
                "findings": [
                    issue(
                        "Contract Invariants",
                        item["type"],
                        item["severity"],
                        item["message"],
                        **{k: v for k, v in item.items() if k not in {"type", "severity", "message", "page"}},
                    )
                    for item in invariant_findings
                ],
            },
        )
    report = {
        "source": str(args.drawio),
        "critical_count": sum(page["critical_count"] for page in pages),
        "warning_count": sum(page["warning_count"] for page in pages),
        "invariant_findings": invariant_findings,
        "pages": pages,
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
    sys.exit(main())
