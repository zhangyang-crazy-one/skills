#!/usr/bin/env python3
"""Review exported draw.io SVGs for text/layout and beauty defects.

The script intentionally uses conservative approximations. It is meant to give
non-multimodal agents a repeatable gate for defects that are obvious in the
rendered image: long Chinese labels sitting on connector paths, labels packed
into one corridor, layer headers covered by children, text/node overlap, and
SVG text portability risks such as foreignObject.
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
        return (self.x + self.w / 2, self.y + self.h / 2)

    def expanded(self, amount: float) -> "Rect":
        return Rect(self.x - amount, self.y - amount, self.w + amount * 2, self.h + amount * 2)

    def intersects(self, other: "Rect") -> bool:
        return self.x < other.right and self.right > other.x and self.y < other.bottom and self.bottom > other.y

    def distance_to(self, other: "Rect") -> float:
        dx = max(other.x - self.right, self.x - other.right, 0)
        dy = max(other.y - self.bottom, self.y - other.bottom, 0)
        return math.hypot(dx, dy)

    @staticmethod
    def union(rects: list["Rect"]) -> "Rect | None":
        if not rects:
            return None
        left = min(rect.x for rect in rects)
        top = min(rect.y for rect in rects)
        right = max(rect.right for rect in rects)
        bottom = max(rect.bottom for rect in rects)
        return Rect(left, top, right - left, bottom - top)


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
    local: Rect | None
    absolute: Rect | None = None
    points: list[tuple[float, float]] = field(default_factory=list)

    def label_text(self) -> str:
        text = html.unescape(self.value or "")
        text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
        text = re.sub(r"</?(b|i|u|s|font|div|span|p|strong|em)[^>]*>", "", text, flags=re.I)
        text = re.sub(r"<[^>]+>", " ", text)
        lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
        return "\n".join(line for line in lines if line)

    def is_swimlane(self) -> bool:
        return "swimlane" in self.style_raw or self.style.get("shape") == "swimlane"

    def is_text_only(self) -> bool:
        return self.style_raw.startswith("text;") and "strokeColor=none" in self.style_raw

    def is_container(self) -> bool:
        return "container=1" in self.style_raw or self.is_swimlane() or self.style.get("group") == "1"


@dataclass
class TextBox:
    id: str
    text: str
    rect: Rect
    kind: str
    owner: str | None = None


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
    if value is None:
        return default
    try:
        return float(str(value).replace("px", ""))
    except ValueError:
        return default


def estimate_text_width(text: str, font_size: float) -> float:
    width = 0.0
    for ch in text:
        if "\u4e00" <= ch <= "\u9fff":
            width += font_size
        elif ch.isspace():
            width += font_size * 0.35
        else:
            width += font_size * 0.58
    return width


def estimate_text_rect(text: str, x: float, y: float, font_size: float, max_width: float | None = None) -> Rect:
    lines = text.splitlines() or [text]
    widths = [estimate_text_width(line, font_size) for line in lines]
    width = min(max(widths) if widths else 0, max_width or 10_000)
    height = max(1, len(lines)) * font_size * 1.25
    return Rect(x - 3, y - 3, width + 6, height + 6)


def estimate_wrapped_text_size(text: str, font_size: float, max_width: float) -> tuple[float, float, int]:
    max_width = max(1.0, max_width)
    visual_lines = 0
    widest = 0.0
    for line in text.splitlines() or [text]:
        width = estimate_text_width(line, font_size)
        widest = max(widest, width)
        visual_lines += max(1, math.ceil(width / max_width))
    return widest, visual_lines * font_size * 1.25, visual_lines


def content_xml(root: ET.Element) -> ET.Element | None:
    content = root.get("content")
    if not content:
        return None
    # ElementTree already decodes one XML-entity layer when reading an SVG
    # attribute. draw.io's embedded mxfile is valid at that point: the mxCell
    # values still keep their inner HTML escaped. A second unconditional
    # html.unescape() turns values such as &lt;font size=&quot;1&quot;&gt; into raw
    # nested tags/quotes inside an XML attribute, making the mxfile unparsable.
    for candidate in (content, html.unescape(content)):
        try:
            return ET.fromstring(candidate)
        except ET.ParseError:
            continue
    return None


def page_index(path: Path) -> int | None:
    match = re.search(r"page(\d+)", path.stem)
    return int(match.group(1)) if match else None


def select_graph(mx_root: ET.Element | None, idx: int | None) -> tuple[str, ET.Element | None]:
    if mx_root is None:
        return ("svg", None)
    if mx_root.tag == "mxGraphModel":
        return ("svg", mx_root)
    diagrams = mx_root.findall("diagram")
    if not diagrams:
        return ("svg", None)
    chosen = diagrams[idx] if idx is not None and idx < len(diagrams) else diagrams[0]
    return (chosen.get("name") or chosen.get("id") or "diagram", chosen.find("mxGraphModel"))


def cells_for_graph(graph: ET.Element | None) -> dict[str, Cell]:
    if graph is None:
        return {}
    root = graph.find("root")
    if root is None:
        return {}
    cells: dict[str, Cell] = {}
    for index, node in enumerate(root.findall("mxCell")):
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
        raw_id = node.get("id") or ""
        cid = raw_id
        if not cid or cid in cells:
            prefix = "__missing_id" if not cid else f"__duplicate_id_{cid}"
            cid = f"{prefix}_{index}"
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
    x, y = cell.local.x, cell.local.y
    parent = cells.get(cell.parent or "")
    if parent and parent.vertex:
        parent_rect = absolute_rect(parent, cells, visiting)
        if parent_rect is not None:
            x += parent_rect.x
            y += parent_rect.y
    cell.absolute = Rect(x, y, cell.local.w, cell.local.h)
    return cell.absolute


def edge_polyline(edge: Cell, cells: dict[str, Cell]) -> list[tuple[float, float]]:
    src = cells.get(edge.source or "")
    tgt = cells.get(edge.target or "")
    if not src or not tgt:
        return []
    src_rect = absolute_rect(src, cells)
    tgt_rect = absolute_rect(tgt, cells)
    if not src_rect or not tgt_rect:
        return []
    return [src_rect.center, *edge.points, tgt_rect.center]


def polyline_length(points: list[tuple[float, float]]) -> float:
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def container_header_rect(cell: Cell, args: argparse.Namespace) -> Rect | None:
    rect = absolute_rect(cell, {})
    if rect is None or not cell.is_container():
        return None
    if cell.is_swimlane():
        header_h = parse_float(cell.style.get("startSize"), 30)
    elif cell.label_text():
        header_h = min(args.max_container_header_height, max(args.min_container_header_height, rect.h * args.container_header_ratio))
    else:
        return None
    return Rect(rect.x, rect.y, rect.w, header_h)


def is_composition_edge(edge: Cell) -> bool:
    return "diamond" in edge.style.get("startArrow", "").lower() and edge.style.get("endArrow", "none") == "none"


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


def segment_intersects_rect(a: tuple[float, float], b: tuple[float, float], rect: Rect) -> bool:
    if rect.x <= a[0] <= rect.right and rect.y <= a[1] <= rect.bottom:
        return True
    if rect.x <= b[0] <= rect.right and rect.y <= b[1] <= rect.bottom:
        return True
    edges = [
        ((rect.x, rect.y), (rect.right, rect.y)),
        ((rect.right, rect.y), (rect.right, rect.bottom)),
        ((rect.right, rect.bottom), (rect.x, rect.bottom)),
        ((rect.x, rect.bottom), (rect.x, rect.y)),
    ]
    return any(segments_intersect(a, b, c, d) for c, d in edges)


def orientation(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> float:
    return (b[1] - a[1]) * (c[0] - b[0]) - (b[0] - a[0]) * (c[1] - b[1])


def segments_intersect(
    a: tuple[float, float], b: tuple[float, float], c: tuple[float, float], d: tuple[float, float]
) -> bool:
    def on_segment(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> bool:
        return min(p[0], r[0]) <= q[0] <= max(p[0], r[0]) and min(p[1], r[1]) <= q[1] <= max(p[1], r[1])

    o1, o2, o3, o4 = orientation(a, b, c), orientation(a, b, d), orientation(c, d, a), orientation(c, d, b)
    if o1 * o2 < 0 and o3 * o4 < 0:
        return True
    eps = 1e-9
    return (
        abs(o1) < eps and on_segment(a, c, b)
        or abs(o2) < eps and on_segment(a, d, b)
        or abs(o3) < eps and on_segment(c, a, d)
        or abs(o4) < eps and on_segment(c, b, d)
    )


def issue(page: str, kind: str, severity: str, message: str, **extra: Any) -> dict[str, Any]:
    return {"page": page, "type": kind, "severity": severity, "message": message, **extra}


def owner_element(owner: str | None, cells: dict[str, Cell]) -> Cell | None:
    if not owner:
        return None
    if "__" in owner:
        base_id, suffix = owner.split("__", 1)
        if suffix.startswith(("edge-label", "node-label", "group-label", "port-label", "swimlane-label", "frame-title", "compartment-row")):
            base = cells.get(base_id)
            if base is not None:
                return base
    return cells.get(owner)


def edge_shares_endpoint(first: Cell, second: Cell) -> bool:
    if not first.edge or not second.edge:
        return False
    return bool({first.source, first.target} & {second.source, second.target})


def text_owner_id(owner: str | None, cells: dict[str, Cell]) -> str | None:
    element = owner_element(owner, cells)
    return element.id if element is not None else owner


def rect_inside_or_near(a: Rect, b: Rect, clearance: float) -> bool:
    return (
        a.x >= b.x - clearance
        and a.y >= b.y - clearance
        and a.right <= b.right + clearance
        and a.bottom <= b.bottom + clearance
    )


def svg_text_boxes(root: ET.Element) -> list[TextBox]:
    boxes: list[TextBox] = []
    ns_pattern = re.compile(r"\{.*\}")
    for elem in root.iter():
        if ns_pattern.sub("", elem.tag) != "text":
            continue
        text = "".join(elem.itertext()).strip()
        if not text or text == "Text is not SVG - cannot display":
            continue
        x = parse_float(elem.get("x"))
        y = parse_float(elem.get("y"))
        font_size = parse_float(elem.get("font-size"), 10)
        boxes.append(TextBox(id=f"svg-text-{len(boxes)}", text=text, rect=estimate_text_rect(text, x, y, font_size), kind="svg_text"))
    return boxes


def cell_text_boxes(cells: dict[str, Cell]) -> tuple[list[TextBox], list[TextBox], list[tuple[str, Rect]]]:
    vertex_boxes: list[TextBox] = []
    edge_boxes: list[TextBox] = []
    node_rects: list[tuple[str, Rect]] = []
    for cell in cells.values():
        if cell.vertex:
            rect = absolute_rect(cell, cells)
            if not rect:
                continue
            if not cell.is_text_only():
                node_rects.append((cell.id, rect))
            text = cell.label_text()
            if text:
                font_size = parse_float(cell.style.get("fontSize"), 12)
                vertex_boxes.append(TextBox(cell.id, text, estimate_text_rect(text, rect.x + 5, rect.y + 5, font_size, rect.w - 10), "vertex", owner=cell.id))
        elif cell.edge:
            text = cell.label_text()
            if not text:
                continue
            polyline = edge_polyline(cell, cells)
            if not polyline:
                continue
            mid = polyline[len(polyline) // 2]
            font_size = parse_float(cell.style.get("fontSize"), 10)
            rect = estimate_text_rect(text, mid[0] - estimate_text_width(text.splitlines()[0], font_size) / 2, mid[1] - font_size, font_size)
            edge_boxes.append(TextBox(cell.id, text, rect, "edge_label", owner=cell.id))
    return vertex_boxes, edge_boxes, node_rects


def cjk_count(text: str) -> int:
    return sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")


def review_svg(path: Path, args: argparse.Namespace) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    root = ET.fromstring(raw)
    page_name, graph = select_graph(content_xml(root), page_index(path))
    cells = cells_for_graph(graph)
    for cell in cells.values():
        if cell.vertex:
            absolute_rect(cell, cells)

    findings: list[dict[str, Any]] = []
    if "foreignObject" in raw:
        findings.append(issue(page_name, "foreign_object_present", "info", f"{path.name} uses SVG foreignObject; PDF/non-browser renderers may crop or hide text"))


    for cell in cells.values():
        if cell.id.startswith("__missing_id") or cell.id.startswith("__duplicate_id"):
            findings.append(
                issue(
                    page_name,
                    "cell_missing_or_duplicate_id",
                    "critical",
                    "mxCell has a missing or duplicate id; every rendered connector/node needs a stable unique ID",
                    syntheticId=cell.id,
                    vertex=cell.vertex,
                    edge=cell.edge,
                )
            )

    edges = [cell for cell in cells.values() if cell.edge]
    edge_ids = {edge.id for edge in edges}
    legend_edge_ids: set[str] = set()
    legend_edge_ids_by_cell: dict[str, set[str]] = {}
    legend_cell_ids: set[str] = set()
    visible_non_legend_edge_ids: set[str] = set()

    for cell in cells.values():
        if not cell.vertex:
            continue
        text = cell.label_text()
        if not text:
            continue
        is_legend = (
            cell.id == "edge-legend"
            or "legend" in cell.id.lower()
            or "边描述" in text
            or "图例" in text
            or "Legend" in text
            or "Edge" in text
        )
        if is_legend:
            ids = edge_ids_in_text(text, edge_ids)
            legend_cell_ids.add(cell.id)
            legend_edge_ids_by_cell[cell.id] = ids
            legend_edge_ids.update(ids)
        else:
            visible_non_legend_edge_ids.update(edge_ids_in_text(text, edge_ids))

    for edge in edges:
        label_ids = edge_ids_in_text(edge.label_text(), edge_ids)
        if edge.id in label_ids:
            visible_non_legend_edge_ids.add(edge.id)

    missing_visible_keys = sorted(edge_id for edge_id in legend_edge_ids if edge_id not in visible_non_legend_edge_ids)
    for edge_id in missing_visible_keys:
        findings.append(
            issue(
                page_name,
                "edge_missing_visible_label_key",
                "critical",
                f"{edge_id} is described in the edge legend but has no visible short key on or near the connector",
                edge=edge_id,
            )
        )
    if edges and legend_edge_ids and len(missing_visible_keys) / len(edges) >= args.max_unkeyed_legend_edge_ratio:
        findings.append(
            issue(
                page_name,
                "edge_semantics_externalized_without_keys",
                "critical",
                "edge semantics were moved to a legend without visible connector keys; use short edge IDs near routes plus expanded note text",
                edges=missing_visible_keys,
                ratio=round(len(missing_visible_keys) / len(edges), 2),
            )
        )

    visible_svg_text = svg_text_boxes(root)
    vertex_text, edge_labels, node_rects = cell_text_boxes(cells)
    all_text = [*visible_svg_text, *vertex_text, *edge_labels]

    key_boxes_by_edge: dict[str, list[TextBox]] = {edge_id: [] for edge_id in edge_ids}
    for box in [*vertex_text, *edge_labels]:
        if box.owner in legend_cell_ids:
            continue
        for edge_id in edge_ids_in_text(box.text, edge_ids):
            key_boxes_by_edge.setdefault(edge_id, []).append(box)
    for edge_id in sorted(legend_edge_ids):
        if edge_id not in visible_non_legend_edge_ids:
            continue
        edge = cells.get(edge_id)
        if not edge:
            continue
        polyline = edge_polyline(edge, cells)
        if not polyline:
            continue
        distances = [point_polyline_distance(box.rect.center, polyline) for box in key_boxes_by_edge.get(edge_id, [])]
        if not distances or min(distances) > args.max_edge_key_route_distance:
            findings.append(
                issue(
                    page_name,
                    "edge_visible_key_not_near_route",
                    "critical",
                    f"{edge_id} has a visible key outside the legend, but it is not anchored near the connector route",
                    edge=edge_id,
                    nearestDistance=round(min(distances), 1) if distances else None,
                )
            )

    for label in edge_labels:
        text_single = label.text.replace("\n", " ")
        estimated = estimate_text_width(text_single, 10)
        if cjk_count(text_single) > args.max_inline_cjk or estimated > args.max_inline_width:
            findings.append(
                issue(
                    page_name,
                    "long_inline_edge_label",
                    "critical",
                    f"{label.owner} inline label is too long; externalize it as a note/text cell",
                    edge=label.owner,
                    text=text_single,
                    estimated_width=round(estimated, 1),
                )
            )

    # Header coverage: vertex inside a swimlane header band or text likely covered by children.
    for cell in cells.values():
        if not cell.vertex or not cell.local:
            continue
        parent = cells.get(cell.parent or "")
        if parent and parent.is_swimlane():
            start = parse_float(parent.style.get("startSize"), 30)
            if cell.local.y < start + args.header_padding:
                findings.append(
                    issue(
                        page_name,
                        "header_text_covered",
                        "critical",
                        f"{cell.id} is inside the header band of {parent.id}",
                        cell=cell.id,
                        parent=parent.id,
                    )
                )

    # Visual balance: do not solve layout issues by stretching swimlanes into
    # large mostly-empty bands. This is a warning because some sequence views
    # deliberately need vertical room, but it forces a real visual check.
    for lane in cells.values():
        if not lane.vertex or not lane.local or not lane.is_swimlane():
            continue
        children = [
            child.local
            for child in cells.values()
            if child.vertex
            and child.parent == lane.id
            and child.local is not None
            and not child.is_container()
        ]
        child_union = Rect.union(children)
        if child_union is None:
            continue
        start = parse_float(lane.style.get("startSize"), 30)
        inner_h = max(1.0, lane.local.h - start)
        inner_w = max(1.0, lane.local.w)
        vertical_fill = child_union.h / inner_h
        horizontal_fill = child_union.w / inner_w
        if lane.local.h >= args.max_swimlane_height and vertical_fill < args.min_swimlane_vertical_fill:
            findings.append(
                issue(
                    page_name,
                    "oversized_sparse_swimlane",
                    "warn",
                    f"{lane.id} is too tall for its visible content; split/compress the lane instead of stretching it",
                    swimlane=lane.id,
                    height=round(lane.local.h, 1),
                    vertical_fill=round(vertical_fill, 2),
                )
            )
        if lane.local.w >= args.max_swimlane_width and horizontal_fill < args.min_swimlane_horizontal_fill:
            findings.append(
                issue(
                    page_name,
                    "oversized_sparse_swimlane",
                    "warn",
                    f"{lane.id} is too wide for its visible content; use compact lanes or split the view instead of stretching it",
                    swimlane=lane.id,
                    width=round(lane.local.w, 1),
                    horizontal_fill=round(horizontal_fill, 2),
                )
            )

    page_width = parse_float(graph.get("pageWidth"), 0) if graph is not None else 0
    page_height = parse_float(graph.get("pageHeight"), 0) if graph is not None else 0
    for cell in cells.values():
        if not cell.vertex:
            continue
        rect = absolute_rect(cell, cells)
        if not rect or not page_width or not page_height:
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
            "left": rect.x,
            "top": rect.y,
            "right": page_width - rect.right,
            "bottom": page_height - rect.bottom,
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
                    page_name,
                    "note_or_legend_canvas_margin",
                    severity,
                    f"{cell.id} note/legend is too close to the canvas boundary; reserve a rail margin",
                    cell=cell.id,
                    tightEdges=tight_edges,
                    margins={side: round(value, 1) for side, value in margins.items()},
                )
            )
        font_size = parse_float(cell.style.get("fontSize"), 10)
        spacing_left = parse_float(cell.style.get("spacingLeft"), 0)
        spacing_right = parse_float(cell.style.get("spacingRight"), 0)
        spacing_top = parse_float(cell.style.get("spacingTop"), 0)
        spacing_bottom = parse_float(cell.style.get("spacingBottom"), 0)
        usable_w = max(1.0, rect.w - spacing_left - spacing_right - args.note_text_padding)
        usable_h = max(1.0, rect.h - spacing_top - spacing_bottom - args.note_text_padding)
        widest, estimated_h, visual_lines = estimate_wrapped_text_size(text, font_size, usable_w)
        if estimated_h > usable_h:
            findings.append(
                issue(
                    page_name,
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
                    page_name,
                    "legend_edge_table_unstructured",
                    "critical",
                    f"{cell.id} lists {len(referenced_edges)} edge IDs as free text; use a row-based short-key legend table",
                    cell=cell.id,
                    edgeCount=len(referenced_edges),
                )
            )

    for i, a in enumerate(all_text):
        for b in all_text[i + 1 :]:
            if a.owner and a.owner == b.owner:
                continue
            owner_a = owner_element(a.owner, cells)
            owner_b = owner_element(b.owner, cells)
            if owner_a and owner_b and owner_a.edge and owner_b.vertex:
                owner_b_rect = absolute_rect(owner_b, cells)
                if owner_b_rect and rect_inside_or_near(a.rect, owner_b_rect, args.text_node_clearance):
                    continue
            if owner_b and owner_a and owner_b.edge and owner_a.vertex:
                owner_a_rect = absolute_rect(owner_a, cells)
                if owner_a_rect and rect_inside_or_near(b.rect, owner_a_rect, args.text_node_clearance):
                    continue
            if a.rect.expanded(args.text_clearance).intersects(b.rect.expanded(args.text_clearance)):
                severity = "critical" if a.kind == "edge_label" or b.kind == "edge_label" else "warn"
                findings.append(issue(page_name, "text_overlaps_text", severity, f"text '{a.text[:24]}' overlaps '{b.text[:24]}'", texts=[a.text, b.text]))

    for label in edge_labels:
        edge = cells.get(label.owner or "")
        connected = {edge.source, edge.target} if edge else set()
        for node_id, rect in node_rects:
            if node_id in connected:
                continue
            if label.rect.expanded(args.text_node_clearance).intersects(rect):
                findings.append(issue(page_name, "text_overlaps_node", "critical", f"{label.owner} label overlaps a node box", edge=label.owner, text=label.text))
                break

    containers = [cell for cell in cells.values() if cell.vertex and cell.is_container() and absolute_rect(cell, cells)]
    for edge in edges:
        polyline = edge_polyline(edge, cells)
        if len(polyline) < 2:
            continue
        direct = max(1.0, math.dist(polyline[0], polyline[-1]))
        actual = polyline_length(polyline)
        route_ratio = actual / direct
        if not is_composition_edge(edge) and route_ratio > args.max_route_to_direct_ratio:
            findings.append(
                issue(
                    page_name,
                    "route_backtracking",
                    "critical",
                    f"{edge.id} route is {route_ratio:.2f}x the direct source-target distance",
                    edge=edge.id,
                    routeLength=round(actual, 1),
                    directLength=round(direct, 1),
                    routeRatio=round(route_ratio, 2),
                )
            )
        source_cell = cells.get(edge.source or "")
        target_cell = cells.get(edge.target or "")
        source_parent = source_cell.parent if source_cell else None
        target_parent = target_cell.parent if target_cell else None

        for container in containers:
            if container.id in {edge.source, edge.target, source_parent, target_parent}:
                continue
            header = container_header_rect(container, args)
            if header is None:
                continue
            for a, b in zip(polyline, polyline[1:]):
                if segment_intersects_rect(a, b, header.expanded(args.text_path_clearance)):
                    findings.append(
                        issue(
                            page_name,
                            "edge_through_container_header",
                            "critical",
                            f"{edge.id} route crosses the title/header band of {container.id}",
                            edge=edge.id,
                            container=container.id,
                        )
                    )
                    break
        if page_width:
            for a, b in zip(polyline, polyline[1:]):
                horizontal = abs(a[1] - b[1]) <= args.orthogonal_tolerance
                if not horizontal or math.dist(a, b) < page_width * args.max_cross_swimlane_segment_ratio:
                    continue
                crossed = [
                    container.id
                    for container in containers
                    if (rect := absolute_rect(container, cells))
                    and segment_intersects_rect(a, b, rect.expanded(args.text_path_clearance))
                ]
                if len(crossed) >= args.max_crossed_swimlanes_per_segment:
                    findings.append(
                        issue(
                            page_name,
                            "long_cross_swimlane_message",
                            "critical",
                            f"{edge.id} has a long horizontal segment crossing {len(crossed)} containers/swimlanes",
                            edge=edge.id,
                            containers=crossed,
                        )
                    )
                    break

    for box in [*vertex_text, *edge_labels]:
        box_owner_id = text_owner_id(box.owner, cells)
        close_edges: list[str] = []
        for edge in edges:
            if box.kind == "vertex" and box_owner_id in {edge.source, edge.target}:
                continue
            owner = owner_element(box.owner, cells)
            if box.kind == "edge_label" and owner and owner.edge and edge.id == owner.id:
                continue
            if box.kind in {"edge_label", "vertex"} and owner and owner.edge and owner.id == edge.id:
                continue
            if box.kind in {"edge_label", "vertex"} and owner and owner.edge and edge_shares_endpoint(owner, edge):
                continue
            if box.kind == "edge_label" and owner and owner.edge:
                source = cells.get(owner.source or "")
                target = cells.get(owner.target or "")
                source_rect = absolute_rect(source, cells) if source else None
                target_rect = absolute_rect(target, cells) if target else None
                if (source_rect and rect_inside_or_near(box.rect, source_rect, args.text_node_clearance)) or (
                    target_rect and rect_inside_or_near(box.rect, target_rect, args.text_node_clearance)
                ):
                    continue
            polyline = edge_polyline(edge, cells)
            if len(polyline) < 2:
                continue
            source = cells.get(edge.source or "")
            target = cells.get(edge.target or "")
            source_rect = absolute_rect(source, cells) if source else None
            target_rect = absolute_rect(target, cells) if target else None
            if source_rect and rect_inside_or_near(box.rect, source_rect, args.text_node_clearance):
                continue
            if target_rect and rect_inside_or_near(box.rect, target_rect, args.text_node_clearance):
                continue
            if box_owner_id == edge.id and cjk_count(box.text) <= args.max_inline_cjk:
                continue
            for a, b in zip(polyline, polyline[1:]):
                if segment_intersects_rect(a, b, box.rect.expanded(args.text_path_clearance)):
                    close_edges.append(edge.id)
                    break
        if close_edges:
            severity = "critical" if box.kind == "edge_label" or cjk_count(box.text) > args.max_inline_cjk else "warn"
            preview = ", ".join(close_edges[:4])
            if len(close_edges) > 4:
                preview += f", +{len(close_edges) - 4} more"
            findings.append(
                issue(
                    page_name,
                    "text_too_close_to_path",
                    severity,
                    f"text '{box.text[:30]}' is too close to connector path(s): {preview}",
                    text=box.text,
                    edges=close_edges,
                )
            )

    # Dense label cluster heuristic for corridors like JDBC / Redis Port / S3 API.
    for i, label in enumerate(edge_labels):
        neighbors = [other for j, other in enumerate(edge_labels) if i != j and math.dist(label.rect.center, other.rect.center) <= args.dense_label_radius]
        if len(neighbors) >= args.dense_label_max_neighbors:
            findings.append(
                issue(
                    page_name,
                    "dense_inline_label_cluster",
                    "critical",
                    f"{label.owner} is in a dense cluster of inline edge labels",
                    edge=label.owner,
                    nearby=[other.owner for other in neighbors],
                )
            )

    return {
        "file": str(path),
        "page": page_name,
        "critical_count": sum(1 for item in findings if item["severity"] == "critical"),
        "warning_count": sum(1 for item in findings if item["severity"] == "warn"),
        "findings": findings,
    }


def collect_svg_paths(inputs: list[Path]) -> list[Path]:
    paths: list[Path] = []
    for item in inputs:
        if item.is_dir():
            paths.extend(sorted(item.glob("*.svg")))
        else:
            paths.append(item)
    return paths


def write_markdown(path: Path, report: dict[str, Any]) -> None:
    lines = [
        "# draw.io SVG Render Review",
        "",
        f"- Critical findings: {report['critical_count']}",
        f"- Warnings: {report['warning_count']}",
        "",
    ]
    for page in report["pages"]:
        lines.extend(
            [
                f"## {page['page']}",
                "",
                f"- File: `{page['file']}`",
                f"- Critical: {page['critical_count']}",
                f"- Warnings: {page['warning_count']}",
                "",
            ]
        )
        if not page["findings"]:
            lines.extend(["No SVG render findings.", ""])
            continue
        for finding in page["findings"]:
            lines.append(f"- **{finding['severity'].upper()} {finding['type']}**: {finding['message']}")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg_inputs", nargs="+", type=Path)
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--md-out", type=Path)
    parser.add_argument("--warn-only", action="store_true")
    parser.add_argument("--max-inline-cjk", type=int, default=6)
    parser.add_argument("--max-inline-width", type=float, default=90)
    parser.add_argument("--header-padding", type=float, default=8)
    parser.add_argument("--text-clearance", type=float, default=2)
    parser.add_argument("--text-node-clearance", type=float, default=2)
    parser.add_argument("--text-path-clearance", type=float, default=4)
    parser.add_argument("--dense-label-radius", type=float, default=80)
    parser.add_argument("--dense-label-max-neighbors", type=int, default=2)
    parser.add_argument("--max-swimlane-height", type=float, default=620)
    parser.add_argument("--max-swimlane-width", type=float, default=760)
    parser.add_argument("--min-swimlane-vertical-fill", type=float, default=0.18)
    parser.add_argument("--min-swimlane-horizontal-fill", type=float, default=0.45)
    parser.add_argument("--note-canvas-margin", type=float, default=12)
    parser.add_argument("--note-critical-canvas-margin", type=float, default=16)
    parser.add_argument("--note-text-padding", type=float, default=12)
    parser.add_argument("--max-note-line-width-ratio", type=float, default=1.25)
    parser.add_argument("--min-structured-legend-edges", type=int, default=3)
    parser.add_argument("--min-structured-legend-rows", type=int, default=3)
    parser.add_argument("--max-edge-key-route-distance", type=float, default=70)
    parser.add_argument("--max-route-to-direct-ratio", type=float, default=8.0)
    parser.add_argument("--min-container-header-height", type=float, default=24)
    parser.add_argument("--max-container-header-height", type=float, default=44)
    parser.add_argument("--container-header-ratio", type=float, default=0.12)
    parser.add_argument("--max-cross-swimlane-segment-ratio", type=float, default=0.45)
    parser.add_argument("--max-crossed-swimlanes-per-segment", type=int, default=3)
    parser.add_argument("--orthogonal-tolerance", type=float, default=4)
    parser.add_argument("--max-unkeyed-legend-edge-ratio", type=float, default=0.5)
    args = parser.parse_args()

    pages = [review_svg(path, args) for path in collect_svg_paths(args.svg_inputs)]
    report = {
        "critical_count": sum(page["critical_count"] for page in pages),
        "warning_count": sum(page["warning_count"] for page in pages),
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
