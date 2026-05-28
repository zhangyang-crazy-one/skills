#!/usr/bin/env python3
"""Serialize resolved-layout JSON into clean draw.io mxGraphModel XML."""

from __future__ import annotations

import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def style_for_vertex(item: dict[str, Any]) -> str:
    role = item.get("role") or "node"
    style_role = item.get("styleRole") or role
    kind = item.get("kind") or style_role
    if role in {"swimlane", "container"} or style_role in {"swimlane", "boundary", "layer-ui", "layer-service", "layer-data"}:
        return (
            "swimlane;startSize=%s;rounded=0;collapsible=0;whiteSpace=wrap;html=1;"
            "fillOpacity=30;fillColor=#F5F5F5;strokeColor=#666666;strokeWidth=2;fontSize=12;fontStyle=1;pointerEvents=0;"
        ) % item.get("startSize", 44)
    if style_role in {"activity_initial", "state_initial"} or kind in {"activity_initial", "state_initial"}:
        return "ellipse;whiteSpace=wrap;html=1;aspect=fixed;fillColor=#111111;strokeColor=#111111;strokeWidth=1;"
    if style_role in {"activity_final", "state_final"} or kind in {"activity_final", "state_final"}:
        return "ellipse;shape=endState;whiteSpace=wrap;html=1;aspect=fixed;fillColor=#111111;strokeColor=#111111;strokeWidth=2;"
    if style_role == "flow_final" or kind == "flow_final":
        return "ellipse;shape=mxgraph.flowchart.or;whiteSpace=wrap;html=1;aspect=fixed;fillColor=#ffffff;strokeColor=#111111;strokeWidth=2;fontSize=10;"
    if style_role in {"activity_decision", "decision", "merge"} or kind in {"activity_decision", "decision", "merge"}:
        return "rhombus;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;strokeWidth=2;fontSize=12;align=center;verticalAlign=middle;"
    if style_role in {"activity_fork", "activity_join", "fork", "join"} or kind in {"activity_fork", "activity_join", "fork", "join"}:
        return "rounded=0;whiteSpace=wrap;html=1;fillColor=#111111;strokeColor=#111111;strokeWidth=1;fontSize=10;"
    if style_role in {"send_signal_action", "send_signal"} or kind in {"send_signal_action", "send_signal"}:
        return "shape=step;perimeter=stepPerimeter;whiteSpace=wrap;html=1;fixedSize=1;fillColor=#e1d5e7;strokeColor=#9673a6;strokeWidth=2;fontSize=12;align=center;verticalAlign=middle;"
    if style_role in {"accept_event_action", "receive_event", "receive_signal"} or kind in {"accept_event_action", "receive_event", "receive_signal"}:
        return "shape=hexagon;perimeter=hexagonPerimeter2;whiteSpace=wrap;html=1;fixedSize=1;fillColor=#dae8fc;strokeColor=#6c8ebf;strokeWidth=2;fontSize=12;align=center;verticalAlign=middle;"
    if style_role in {"object_node", "object"} or kind in {"object_node", "object"}:
        return "rounded=0;whiteSpace=wrap;html=1;fillColor=#f8fafc;strokeColor=#64748b;strokeWidth=1;fontSize=12;align=center;verticalAlign=middle;"
    if style_role in {"sysml_block", "block", "bdd_block", "ibd_block"} or kind in {"sysml_block", "block", "bdd_block", "ibd_block"}:
        return "rounded=0;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;strokeWidth=2;fontSize=12;align=center;verticalAlign=top;spacingTop=8;"
    if style_role in {"constraint_block", "constraint"} or kind in {"constraint_block", "constraint"}:
        return "rounded=0;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;strokeWidth=2;fontSize=12;align=center;verticalAlign=top;spacingTop=8;"
    if style_role in {"port", "boundary_port"} or kind in {"port", "boundary_port"}:
        return "ellipse;whiteSpace=wrap;html=1;aspect=fixed;fillColor=#d5e8d4;strokeColor=#82b366;strokeWidth=2;fontSize=10;align=center;verticalAlign=middle;"
    if style_role in {"state", "state_node"} or kind in {"state", "state_node"}:
        return "rounded=1;arcSize=18;whiteSpace=wrap;html=1;fillColor=#f8fafc;strokeColor=#64748b;strokeWidth=2;fontSize=12;align=center;verticalAlign=middle;"
    if style_role in {"activity_action", "action", "uml_action"} or kind in {"activity_action", "action", "uml_action"}:
        return "rounded=1;arcSize=30;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#82b366;strokeWidth=2;fontSize=12;align=center;verticalAlign=middle;"
    if role == "note":
        align = item.get("align", "left")
        spacing_left = item.get("spacingLeft", 20 if align == "left" else 0)
        return (
            "rounded=0;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;"
            f"fontSize=10;align={align};spacingLeft={spacing_left};"
        )
    if role in {"evidence", "matrix", "table", "rule", "verification"} or style_role in {"evidence", "matrix", "table", "rule", "verification"}:
        fill = {
            "matrix": "#F8FBFF",
            "table": "#F8FBFF",
            "rule": "#F7FFF2",
            "verification": "#FFF7F7",
        }.get(style_role, "#F8FBFF")
        stroke = {
            "matrix": "#6c8ebf",
            "table": "#6c8ebf",
            "rule": "#82b366",
            "verification": "#b85450",
        }.get(style_role, "#6c8ebf")
        return (
            "rounded=0;whiteSpace=wrap;html=1;"
            f"fillColor={fill};strokeColor={stroke};"
            "strokeWidth=1;fontSize=10;align=center;verticalAlign=middle;"
        )
    return "rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#666666;fontSize=12;"


def style_for_edge(item: dict[str, Any]) -> str:
    style = "edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=blockThin;endFill=1;strokeWidth=2;jumpStyle=arc;labelBackgroundColor=#ffffff;"
    style_role = str(item.get("styleRole") or item.get("kind") or "")
    source_anchor = item.get("sourceAnchor")
    target_anchor = item.get("targetAnchor")
    source_side = str(item.get("sourceSide") or "").lower()
    target_side = str(item.get("targetSide") or "").lower()
    side_to_point = {
        "left": ("0", "0.5"),
        "right": ("1", "0.5"),
        "top": ("0.5", "0"),
        "bottom": ("0.5", "1"),
    }
    if source_anchor is None and source_side in side_to_point:
        sx, sy = side_to_point[source_side]
        source_anchor = {"x": sx, "y": sy}
    if target_anchor is None and target_side in side_to_point:
        tx, ty = side_to_point[target_side]
        target_anchor = {"x": tx, "y": ty}
    if isinstance(source_anchor, dict):
        style += (
            f"exitX={source_anchor.get('x', 1)};"
            f"exitY={source_anchor.get('y', 0.5)};"
            "exitPerimeter=0;"
        )
    if isinstance(target_anchor, dict):
        style += (
            f"entryX={target_anchor.get('x', 0)};"
            f"entryY={target_anchor.get('y', 0.5)};"
            "entryPerimeter=0;"
        )
    if item.get("dashed") or style_role in {"dependency", "trace", "allocation"}:
        style += "dashed=1;endArrow=open;endFill=0;"
    if style_role in {"object_flow", "item_flow"}:
        style += "strokeColor=#64748b;endArrow=blockThin;endFill=1;"
    if style_role in {"signal_flow", "event_flow"}:
        style += "dashed=1;strokeColor=#9673a6;endArrow=open;endFill=0;"
    if style_role in {"binding_connector", "binding"}:
        style += "dashed=1;strokeColor=#b85450;endArrow=none;endFill=0;"
    if style_role in {"control_flow", "token_flow"}:
        style += "strokeColor=#047857;endArrow=blockThin;endFill=1;"
    return style


def style_for_text_annotation(annotation: dict[str, Any]) -> str:
    if annotation.get("surfaceKind") == "edge-label":
        return (
            "text;html=1;strokeColor=none;fillColor=#ffffff;rounded=0;whiteSpace=wrap;"
            "fontSize=%s;align=center;verticalAlign=middle;spacing=2;"
        ) % int(float(annotation.get("fontSize", 12)))
    return (
        "text;html=1;strokeColor=none;fillColor=none;rounded=0;whiteSpace=wrap;"
        "fontSize=%s;align=center;verticalAlign=middle;spacing=0;"
    ) % int(float(annotation.get("fontSize", 12)))


def parent_bounds_map(page: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {item["id"]: item for item in page.get("containers", []) + page.get("nodes", []) + page.get("evidenceRegions", [])}


def relative_geometry(item: dict[str, Any], parents: dict[str, dict[str, Any]]) -> tuple[float, float]:
    parent_id = str(item.get("parent", "1"))
    if parent_id in parents and parent_id != "1":
        pinfo = parents[parent_id]
        return float(item.get("x", 0)) - float(pinfo.get("x", 0)), float(item.get("y", 0)) - float(pinfo.get("y", 0))
    return float(item.get("x", 0)), float(item.get("y", 0))


def append_vertex(
    root: ET.Element,
    item: dict[str, Any],
    parents: dict[str, dict[str, Any]],
    *,
    role: str | None = None,
    hide_label: bool = False,
) -> None:
    label = item.get("label", item.get("text", ""))
    cell = ET.SubElement(
        root,
        "mxCell",
        {
            "id": str(item["id"]),
            "value": "" if hide_label else str(label),
            "style": style_for_vertex({**item, "role": role or item.get("role", "node")}),
            "vertex": "1",
            "parent": str(item.get("parent", "1")),
        },
    )
    x, y = relative_geometry(item, parents)
    ET.SubElement(
        cell,
        "mxGeometry",
        {
            "x": str(round(x, 2)),
            "y": str(round(y, 2)),
            "width": str(item.get("width", 120)),
            "height": str(item.get("height", 60)),
            "as": "geometry",
        },
    )


def evidence_rows(region: dict[str, Any]) -> list[list[str]]:
    rows = region.get("rows", [])
    if not isinstance(rows, list):
        return []
    out: list[list[str]] = []
    for row in rows:
        if isinstance(row, dict):
            values = row.get("cells", row.get("values", list(row.values())))
        else:
            values = row
        if isinstance(values, list):
            out.append([str(value) for value in values])
        else:
            out.append([str(values)])
    return out


def append_evidence_region(root: ET.Element, item: dict[str, Any], parents: dict[str, dict[str, Any]]) -> None:
    append_vertex(root, item, parents, role=item.get("role", "evidence"))
    region_id = str(item["id"])
    x0, y0 = relative_geometry(item, parents)
    width = float(item.get("width", 240))
    height = float(item.get("height", 120))
    title_h = min(28.0, max(22.0, height * 0.18))
    columns = item.get("columns", item.get("headers", []))
    if not isinstance(columns, list) or not columns:
        columns = ["Evidence", "Trace"]
    rows = evidence_rows(item)
    if not rows and item.get("text"):
        rows = [[str(item.get("text", ""))]]
    if not rows:
        rows = [["", ""]]
    row_count = len(rows) + 1
    col_count = max(1, max(len(columns), *(len(row) for row in rows)))
    cell_w = width / col_count
    cell_h = max(18.0, (height - title_h) / row_count)
    append_vertex(
        root,
        {
            "id": f"{region_id}__title",
            "label": item.get("title") or item.get("label") or region_id,
            "parent": region_id,
            "x": x0,
            "y": y0,
            "width": width,
            "height": title_h,
            "role": "evidence",
            "styleRole": item.get("styleRole", item.get("role", "evidence")),
        },
        parents,
        role=item.get("role", "evidence"),
    )
    for col in range(col_count):
        label = str(columns[col]) if col < len(columns) else ""
        append_vertex(
            root,
            {
                "id": f"{region_id}__h{col}",
                "label": label,
                "parent": region_id,
                "x": x0 + col * cell_w,
                "y": y0 + title_h,
                "width": cell_w,
                "height": cell_h,
                "role": "table",
                "styleRole": "table",
            },
            parents,
            role="table",
        )
    for row_idx, row in enumerate(rows):
        for col in range(col_count):
            label = row[col] if col < len(row) else ""
            append_vertex(
                root,
                {
                    "id": f"{region_id}__r{row_idx}c{col}",
                    "label": label,
                    "parent": region_id,
                    "x": x0 + col * cell_w,
                    "y": y0 + title_h + (row_idx + 1) * cell_h,
                    "width": cell_w,
                    "height": cell_h,
                    "role": "table",
                    "styleRole": "table",
                },
                parents,
                role="table",
            )


def append_edge(root: ET.Element, item: dict[str, Any], solved_edge_label_ids: set[str] | None = None) -> None:
    edge_id = str(item["id"])
    has_solved_label = solved_edge_label_ids is not None and edge_id in solved_edge_label_ids
    cell = ET.SubElement(
        root,
        "mxCell",
        {
            "id": edge_id,
            "value": "" if has_solved_label else str(item.get("label", "")),
            "style": style_for_edge(item),
            "edge": "1",
            "source": str(item["source"]),
            "target": str(item["target"]),
            "parent": "1",
        },
    )
    geo = ET.SubElement(cell, "mxGeometry", {"relative": "1", "as": "geometry"})
    points = item.get("points", [])
    if points:
        arr = ET.SubElement(geo, "Array", {"as": "points"})
        for x, y in points:
            ET.SubElement(arr, "mxPoint", {"x": str(x), "y": str(y)})


def annotation_lines_text(annotation: dict[str, Any]) -> str:
    lines = annotation.get("lines")
    if isinstance(lines, list) and lines:
        texts = []
        for line in lines:
            if isinstance(line, dict):
                texts.append(str(line.get("text", "")))
        if any(texts):
            return "<br>".join(texts)
    return str(annotation.get("text", ""))


def append_text_annotation(root: ET.Element, annotation: dict[str, Any]) -> None:
    box = annotation.get("box", {})
    owner_id = str(annotation.get("ownerId", "unknown"))
    surface_kind = str(annotation.get("surfaceKind", "text"))
    surface_index = annotation.get("surfaceIndex")
    suffix = "" if surface_index is None else f"__{surface_index}"
    cell_id = f"{owner_id}__{surface_kind}{suffix}"
    cell = ET.SubElement(
        root,
        "mxCell",
        {
            "id": cell_id,
            "value": annotation_lines_text(annotation),
            "style": style_for_text_annotation(annotation),
            "vertex": "1",
            "parent": "1",
            "drawioMbseTextOwner": owner_id,
            "drawioMbseTextSurface": surface_kind,
        },
    )
    ET.SubElement(
        cell,
        "mxGeometry",
        {
            "x": str(round(float(box.get("x", 0)), 2)),
            "y": str(round(float(box.get("y", 0)), 2)),
            "width": str(round(float(box.get("width", 40)), 2)),
            "height": str(round(float(box.get("height", 16)), 2)),
            "as": "geometry",
        },
    )


def build_page_model(page: dict[str, Any]) -> ET.Element:
    bounds = page.get("page", {})
    model = ET.Element(
        "mxGraphModel",
        {
            "dx": str(bounds.get("width", 800)),
            "dy": str(bounds.get("height", 600)),
            "grid": "1",
            "gridSize": "10",
            "guides": "1",
            "tooltips": "1",
            "connect": "1",
            "arrows": "1",
            "fold": "1",
            "page": "1",
            "pageScale": "1",
            "pageWidth": str(bounds.get("width", 800)),
            "pageHeight": str(bounds.get("height", 600)),
            "math": "0",
            "shadow": "0",
        },
    )
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", {"id": "0"})
    ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})
    parents = parent_bounds_map(page)
    for item in page.get("containers", []):
        append_vertex(root, item, parents, role="swimlane")
    solved_edge_label_ids = {
        str(annotation.get("ownerId"))
        for annotation in page.get("textAnnotations", [])
        if annotation.get("surfaceKind") == "edge-label" and annotation.get("ownerId")
    }
    # mxGraph/draw.io uses sibling order as visual stacking order. Keep
    # connectors below node boxes so terminal segments do not visibly run
    # through source/target labels in exported PNG/SVG.
    for item in page.get("edges", []):
        append_edge(root, item, solved_edge_label_ids)
    solved_node_label_ids = {
        str(annotation.get("ownerId"))
        for annotation in page.get("textAnnotations", [])
        if annotation.get("surfaceKind") == "node-label" and annotation.get("ownerId")
    }
    for item in page.get("nodes", []):
        append_vertex(root, item, parents, hide_label=str(item.get("id")) in solved_node_label_ids)
    for item in page.get("evidenceRegions", []):
        append_evidence_region(root, item, parents)
    for annotation in page.get("textAnnotations", []):
        if annotation.get("surfaceKind") in {"node-label", "edge-label"}:
            append_text_annotation(root, annotation)
    for item in page.get("notes", []):
        append_vertex(root, {**item, "label": item.get("text", "")}, parents, role="note")
    legend = page.get("legend")
    if isinstance(legend, dict) and legend.get("text"):
        append_vertex(root, {**legend, "id": legend.get("id", f"legend-{page.get('id', 'page')}"), "label": legend["text"]}, parents, role="note")
    return model


def write_drawio(resolved: dict[str, Any], output: Path, single_page: str | None = None) -> None:
    mxfile = ET.Element("mxfile", {"host": "drawio-mbse", "modified": "2026-05-22T00:00:00Z", "agent": "drawio-mbse"})
    for page in resolved.get("pages", []):
        if single_page and single_page not in {str(page.get("id")), str(page.get("name"))}:
            continue
        diagram = ET.SubElement(mxfile, "diagram", {"id": str(page.get("id")), "name": str(page.get("name"))})
        diagram.append(build_page_model(page))
    output.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(mxfile, space="  ")
    ET.ElementTree(mxfile).write(output, encoding="utf-8", xml_declaration=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resolved-layout", type=Path, required=True)
    parser.add_argument("--drawio-out", type=Path, required=True)
    parser.add_argument("--single-page")
    args = parser.parse_args()
    write_drawio(load_json(args.resolved_layout), args.drawio_out, args.single_page)
    print(f"draw.io XML written: {args.drawio_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
