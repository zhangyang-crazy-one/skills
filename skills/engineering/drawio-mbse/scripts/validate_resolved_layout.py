#!/usr/bin/env python3
"""Verification gate for resolved layouts (the 7 static validation gates).

Implements the 7 gates defined in references/layout_backend_design.md:
Gate 1: resolved-layout.json Schema validation
Gate 2: Coordinate Parent-Relative Transform Gate
Gate 3: Port constraints side/order Gate
Gate 4: Edge route obstacle Gate
Gate 5: Route preservation Gate
Gate 6: MaxGraph compatibility Gate
Gate 7: draw.io roundtrip Gate
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


GATE_DEFINITIONS: dict[str, str] = {
    "gate_1_schema": "Schema",
    "gate_2_parent_relative_transform": "Parent-relative transform",
    "gate_3_ports": "Ports",
    "gate_4_obstacles": "Obstacles",
    "gate_5_route_preservation": "Route preservation",
    "gate_6_maxgraph_compatibility": "MaxGraph compatibility",
    "gate_7_roundtrip": "draw.io roundtrip",
}

GATE_EVIDENCE: dict[str, str] = {
    "gate_1_schema": "resolved-layout.json contains pages, nodes, containers, and edge structure required by the serializer.",
    "gate_2_parent_relative_transform": "XML mxGeometry offsets match resolved absolute coordinates after parent-relative conversion.",
    "gate_3_ports": "Port cells on the same side keep at least 12px spacing.",
    "gate_4_obstacles": "Static route segments avoid unrelated nodes, solved text surfaces, safety clearance zones, and swimlane title bands.",
    "gate_5_route_preservation": "This static validator checks resolved-layout -> XML waypoint preservation; exported SVG route comparison requires explicit SVG evidence.",
    "gate_6_maxgraph_compatibility": "XML contains no lowercase mxcell, mxEvent, or maxGraph proprietary markers.",
    "gate_7_roundtrip": "EXTERNAL: actual draw.io roundtrip/export evidence is enforced by validate_mbse_delivery.py.",
}

ISSUE_GATE_MAP: dict[str, str] = {
    "resolved_layout_missing": "gate_1_schema",
    "resolved_layout_corrupted": "gate_1_schema",
    "invalid_schema": "gate_1_schema",
    "missing_page": "gate_1_schema",
    "cell_missing_in_xml": "gate_2_parent_relative_transform",
    "text_annotation_cell_missing": "gate_2_parent_relative_transform",
    "coordinate_transform_mismatch": "gate_2_parent_relative_transform",
    "port_constraint_overlap": "gate_3_ports",
    "port_anchor_missing": "gate_3_ports",
    "port_anchor_perimeter_enabled": "gate_3_ports",
    "edge_route_obstacle_intersection": "gate_4_obstacles",
    "edge_route_text_intersection": "gate_4_obstacles",
    "edge_through_swimlane_header": "gate_4_obstacles",
    "route_preservation_deviation": "gate_5_route_preservation",
    "drawio_file_missing": "gate_6_maxgraph_compatibility",
    "drawio_corrupted": "gate_6_maxgraph_compatibility",
    "maxgraph_pollution": "gate_6_maxgraph_compatibility",
}


def mtime(path: Path) -> float:
    return path.stat().st_mtime if path.exists() else 0.0


def issue(kind: str, severity: str, message: str, **extra: Any) -> dict[str, Any]:
    return {"type": kind, "severity": severity, "message": message, **extra}


def coordinate_tolerance(size: float) -> float:
    return max(1.0, abs(size) * 0.002)


def style_value(style: str, key: str) -> str | None:
    match = re.search(rf"(?:^|;){re.escape(key)}=([^;]+)", style)
    return match.group(1) if match else None


def style_float(style: str, key: str) -> float | None:
    value = style_value(style, key)
    if value is None:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def anchor_side(x: float | None, y: float | None) -> str | None:
    if x is None or y is None:
        return None
    if abs(x) < 0.001:
        return "left"
    if abs(x - 1.0) < 0.001:
        return "right"
    if abs(y) < 0.001:
        return "top"
    if abs(y - 1.0) < 0.001:
        return "bottom"
    return None


def anchor_distance(size: dict[str, float], side: str, x: float, y: float) -> float:
    return y * size["h"] if side in {"left", "right"} else x * size["w"]


def anchored_point(info: dict[str, float], ax: float | None, ay: float | None) -> tuple[float, float]:
    if ax is None or ay is None:
        return (info["x"] + info["w"] / 2.0, info["y"] + info["h"] / 2.0)
    return (info["x"] + info["w"] * ax, info["y"] + info["h"] * ay)


def text_annotation_cell_id(annotation: dict[str, Any]) -> str:
    owner_id = str(annotation.get("ownerId", "unknown"))
    surface_kind = str(annotation.get("surfaceKind", "text"))
    surface_index = annotation.get("surfaceIndex")
    suffix = "" if surface_index is None else f"__{surface_index}"
    return f"{owner_id}__{surface_kind}{suffix}"


def gate_template() -> dict[str, dict[str, str]]:
    gates: dict[str, dict[str, str]] = {}
    for gate_key, gate_name in GATE_DEFINITIONS.items():
        gates[gate_key] = {
            "name": gate_name,
            "status": "EXTERNAL" if gate_key == "gate_7_roundtrip" else "PASS",
            "evidence": GATE_EVIDENCE[gate_key],
        }
    return gates


def apply_gate_findings(gates: dict[str, dict[str, str]], findings: list[dict[str, Any]]) -> None:
    for finding in findings:
        gate_key = ISSUE_GATE_MAP.get(finding["type"], "gate_1_schema")
        if gate_key == "gate_7_roundtrip":
            continue
        if finding["severity"] == "critical":
            gates[gate_key]["status"] = "FAIL"
        elif finding["severity"] == "warn" and gates[gate_key]["status"] != "FAIL":
            gates[gate_key]["status"] = "WARN"


def segment_intersects_rect(
    p1: tuple[float, float], p2: tuple[float, float], rx: float, ry: float, rw: float, rh: float
) -> bool:
    # Check if segment (p1, p2) intersects axis-aligned rectangle
    # Simple line-rectangle intersection check
    x1, y1 = p1
    x2, y2 = p2
    
    # 1. Check if either endpoint is inside the rectangle
    if rx <= x1 <= rx + rw and ry <= y1 <= ry + rh:
        return True
    if rx <= x2 <= rx + rw and ry <= y2 <= ry + rh:
        return True
        
    # 2. Check intersections with each of the 4 borders
    borders = [
        ((rx, ry), (rx + rw, ry)),  # Top
        ((rx + rw, ry), (rx + rw, ry + rh)),  # Right
        ((rx + rw, ry + rh), (rx, ry + rh)),  # Bottom
        ((rx, ry + rh), (rx, ry)),  # Left
    ]
    for b1, b2 in borders:
        # Segment intersection formula
        # Line 1: p1 -> p2, Line 2: b1 -> b2
        dx1, dy1 = x2 - x1, y2 - y1
        dx2, dy2 = b2[0] - b1[0], b2[1] - b1[1]
        denom = dx1 * dy2 - dy1 * dx2
        if denom == 0:
            continue  # Parallel
        t = ((b1[0] - x1) * dy2 - (b1[1] - y1) * dx2) / denom
        u = ((b1[0] - x1) * dy1 - (b1[1] - y1) * dx1) / denom
        if 0 <= t <= 1 and 0 <= u <= 1:
            return True
            
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resolved-layout", type=Path, required=True, help="Path to resolved-layout.json")
    parser.add_argument("--drawio-file", type=Path, required=True, help="Path to draw.io XML file")
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--md-out", type=Path)
    parser.add_argument("--warn-only", action="store_true")
    args = parser.parse_args()

    findings: list[dict[str, Any]] = []

    # --- Gate 1: Schema Validation ---
    if not args.resolved_layout.exists():
        findings.append(issue("resolved_layout_missing", "critical", "resolved-layout.json does not exist", file=str(args.resolved_layout)))
    else:
        try:
            layout_data = json.loads(args.resolved_layout.read_text(encoding="utf-8"))
            if "pages" not in layout_data:
                findings.append(issue("invalid_schema", "critical", "resolved-layout.json is missing 'pages' key"))
            else:
                for idx, page in enumerate(layout_data["pages"]):
                    pname = page.get("name", f"page_{idx}")
                    for node in page.get("nodes", []) + page.get("evidenceRegions", []):
                        if not all(k in node for k in ("id", "x", "y", "width", "height")):
                            findings.append(issue("invalid_schema", "critical", f"Node in page '{pname}' is missing layout keys", node=node.get("id")))
                    for edge in page.get("edges", []):
                        if not all(k in edge for k in ("id", "source", "target")):
                            findings.append(issue("invalid_schema", "critical", f"Edge in page '{pname}' is missing structure keys", edge=edge.get("id")))
                    for annotation in page.get("textAnnotations", []):
                        box = annotation.get("box", {})
                        if not all(k in annotation for k in ("ownerId", "surfaceKind", "text", "box")) or not all(
                            k in box for k in ("x", "y", "width", "height")
                        ):
                            findings.append(issue("invalid_schema", "critical", f"Text annotation in page '{pname}' is missing owner/surface/box keys", owner=annotation.get("ownerId")))
        except Exception as e:
            findings.append(issue("resolved_layout_corrupted", "critical", f"Failed to parse resolved-layout.json: {e}"))

    # If layout data couldn't be loaded, we can't do Gates 2-5
    if any(f["type"] in ("resolved_layout_missing", "resolved_layout_corrupted", "invalid_schema") for f in findings):
        return write_report(findings, args)

    layout_data = json.loads(args.resolved_layout.read_text(encoding="utf-8"))
    
    # Load draw.io XML
    if not args.drawio_file.exists():
        findings.append(issue("drawio_file_missing", "critical", "draw.io XML file does not exist", file=str(args.drawio_file)))
        return write_report(findings, args)

    try:
        tree = ET.parse(args.drawio_file)
        root_el = tree.getroot()
    except Exception as e:
        findings.append(issue("drawio_corrupted", "critical", f"Failed to parse draw.io XML: {e}"))
        return write_report(findings, args)

    # --- Gate 6: MaxGraph Compatibility Gate ---
    # Scan raw XML file for occurrences of events, lowercase mxcell, and MaxGraph proprietary markers
    xml_str = args.drawio_file.read_text(encoding="utf-8")
    if re.search(r"<\s*mxcell\b", xml_str):
        findings.append(issue("maxgraph_pollution", "critical", "XML contains lowercase '<mxcell' elements which violate standard draw.io schemas"))
    if "mxEvent" in xml_str:
        findings.append(issue("maxgraph_pollution", "critical", "XML contains 'mxEvent' event listener registration attributes which violate compatibility"))
    if "maxGraph" in xml_str:
        findings.append(issue("maxgraph_pollution", "critical", "XML contains 'maxGraph' proprietary configuration tags or styles"))

    # Let's map XML diagrams and cells
    diagrams = root_el.findall(".//diagram")
    xml_pages = {}
    for d in diagrams:
        dname = d.get("name")
        model = d.find(".//mxGraphModel")
        if model is not None:
            cells = model.findall(".//mxCell")
            xml_pages[dname] = {c.get("id"): c for c in cells}

    for page in layout_data.get("pages", []):
        pname = page["name"]
        if pname not in xml_pages:
            # Maybe match by ID
            pid = page.get("id")
            found = False
            for d in diagrams:
                if d.get("id") == pid:
                    pname = d.get("name")
                    found = True
                    break
            if not found:
                findings.append(issue("missing_page", "critical", f"Page '{pname}' is defined in resolved-layout.json but missing in draw.io XML"))
                continue

        xml_cells = xml_pages[pname]
        
        # Build map of absolute positions from resolved-layout.json
        abs_coords = {}
        # Containers first
        for container in page.get("containers", []):
            abs_coords[container["id"]] = {
                "x": float(container["x"]),
                "y": float(container["y"]),
                "w": float(container["width"]),
                "h": float(container["height"]),
                "parent": container.get("parent", "1"),
            }
        # Nodes
        for node in page.get("nodes", []) + page.get("evidenceRegions", []):
            abs_coords[node["id"]] = {
                "x": float(node["x"]),
                "y": float(node["y"]),
                "w": float(node["width"]),
                "h": float(node["height"]),
                "parent": node.get("parent", "1"),
            }

        # --- Gate 2: Coordinate Parent-Relative Transform Gate ---
        # Draw.io requires child node geometries to be stored relative to their parent's top-left corner.
        # Check: child_xml.x + parent_absolute_x == child_absolute_x with a small
        # dynamic tolerance. draw.io can round or normalize coordinates during
        # XML serialization, so sub-pixel mismatch should not be a hard fail.
        for node_id, ninfo in abs_coords.items():
            cell = xml_cells.get(node_id)
            if cell is None:
                findings.append(issue("cell_missing_in_xml", "critical", f"Node '{node_id}' in layout is missing from page '{pname}' XML", node=node_id, page=pname))
                continue
            
            geo = cell.find("mxGeometry")
            if geo is not None:
                parent_id = cell.get("parent")
                xml_rel_x = float(geo.get("x", 0))
                xml_rel_y = float(geo.get("y", 0))
                
                # If parent_id is in abs_coords, it is a nested container
                if parent_id in abs_coords:
                    pinfo = abs_coords[parent_id]
                    expected_rel_x = ninfo["x"] - pinfo["x"]
                    expected_rel_y = ninfo["y"] - pinfo["y"]
                    
                    diff_x = abs(xml_rel_x - expected_rel_x)
                    diff_y = abs(xml_rel_y - expected_rel_y)
                    
                    tol_x = coordinate_tolerance(ninfo["w"])
                    tol_y = coordinate_tolerance(ninfo["h"])
                    if diff_x > tol_x or diff_y > tol_y:
                        findings.append(issue(
                            "coordinate_transform_mismatch",
                            "critical",
                            f"Node '{node_id}' parent-relative coordinate math mismatch in XML! Expected rel_x={expected_rel_x:.2f}, rel_y={expected_rel_y:.2f}, got rel_x={xml_rel_x:.2f}, rel_y={xml_rel_y:.2f}",
                            node=node_id,
                            page=pname,
                            expected_rel_x=expected_rel_x,
                            expected_rel_y=expected_rel_y,
                            xml_rel_x=xml_rel_x,
                            xml_rel_y=xml_rel_y,
                            tolerance_x=tol_x,
                            tolerance_y=tol_y,
                        ))
                else:
                    # Parent is root canvas, absolute coordinates should match
                    diff_x = abs(xml_rel_x - ninfo["x"])
                    diff_y = abs(xml_rel_y - ninfo["y"])
                    tol_x = coordinate_tolerance(ninfo["w"])
                    tol_y = coordinate_tolerance(ninfo["h"])
                    if diff_x > tol_x or diff_y > tol_y:
                        findings.append(issue(
                            "coordinate_transform_mismatch",
                            "critical",
                            f"Node '{node_id}' root coordinate mismatch in XML! Expected abs_x={ninfo['x']:.2f}, abs_y={ninfo['y']:.2f}, got x={xml_rel_x:.2f}, y={xml_rel_y:.2f}",
                            node=node_id,
                            page=pname,
                            tolerance_x=tol_x,
                            tolerance_y=tol_y,
                        ))

        text_boxes: list[dict[str, Any]] = []
        for annotation in page.get("textAnnotations", []):
            surface_kind = str(annotation.get("surfaceKind", ""))
            if surface_kind not in {"node-label", "edge-label"}:
                continue
            cell_id = text_annotation_cell_id(annotation)
            cell = xml_cells.get(cell_id)
            box = annotation.get("box", {})
            if cell is None:
                findings.append(issue(
                    "text_annotation_cell_missing",
                    "critical",
                    f"Solved text annotation for '{annotation.get('ownerId')}' ({surface_kind}) is missing from draw.io XML",
                    owner=annotation.get("ownerId"),
                    page=pname,
                    surface=surface_kind,
                ))
                continue
            geo = cell.find("mxGeometry")
            if geo is not None:
                expected_x = float(box.get("x", 0))
                expected_y = float(box.get("y", 0))
                expected_w = float(box.get("width", 0))
                expected_h = float(box.get("height", 0))
                diff_x = abs(float(geo.get("x", 0)) - expected_x)
                diff_y = abs(float(geo.get("y", 0)) - expected_y)
                if diff_x > coordinate_tolerance(expected_w) or diff_y > coordinate_tolerance(expected_h):
                    findings.append(issue(
                        "coordinate_transform_mismatch",
                        "critical",
                        f"Solved text annotation '{cell_id}' coordinate mismatch in XML",
                        node=cell_id,
                        page=pname,
                        tolerance_x=coordinate_tolerance(expected_w),
                        tolerance_y=coordinate_tolerance(expected_h),
                    ))
                text_boxes.append({
                    "ownerId": str(annotation.get("ownerId")),
                    "surfaceKind": surface_kind,
                    "x": expected_x,
                    "y": expected_y,
                    "w": expected_w,
                    "h": expected_h,
                })

        # --- Gate 3: Port constraints side/order Gate ---
        # The ELK backend serializes fixed ports as draw.io terminal anchors on
        # edge styles. Validate those anchors plus any explicit child port cells.
        anchor_slots: dict[tuple[str, str], list[float]] = {}
        for edge in page.get("edges", []):
            edge_cell = xml_cells.get(edge.get("id"))
            if edge_cell is None:
                continue
            style = edge_cell.get("style", "")
            source_info = abs_coords.get(edge.get("source"))
            target_info = abs_coords.get(edge.get("target"))
            exit_x = style_float(style, "exitX")
            exit_y = style_float(style, "exitY")
            entry_x = style_float(style, "entryX")
            entry_y = style_float(style, "entryY")
            if ("sourceAnchor" in edge or "targetAnchor" in edge) and (
                exit_x is None or exit_y is None or entry_x is None or entry_y is None
            ):
                findings.append(issue(
                    "port_anchor_missing",
                    "critical",
                    f"Edge '{edge['id']}' has resolved port metadata but XML style lacks fixed terminal anchors",
                    edge=edge["id"],
                    page=pname,
                ))
            if "sourceAnchor" in edge and style_value(style, "exitPerimeter") != "0":
                findings.append(issue(
                    "port_anchor_perimeter_enabled",
                    "critical",
                    f"Edge '{edge['id']}' source anchor must set exitPerimeter=0 to prevent draw.io rerouting the fixed port",
                    edge=edge["id"],
                    page=pname,
                ))
            if "targetAnchor" in edge and style_value(style, "entryPerimeter") != "0":
                findings.append(issue(
                    "port_anchor_perimeter_enabled",
                    "critical",
                    f"Edge '{edge['id']}' target anchor must set entryPerimeter=0 to prevent draw.io rerouting the fixed port",
                    edge=edge["id"],
                    page=pname,
                ))
            source_side = anchor_side(exit_x, exit_y)
            target_side = anchor_side(entry_x, entry_y)
            if source_info and source_side and exit_x is not None and exit_y is not None:
                anchor_slots.setdefault((str(edge["source"]), source_side), []).append(
                    anchor_distance(source_info, source_side, exit_x, exit_y)
                )
            if target_info and target_side and entry_x is not None and entry_y is not None:
                anchor_slots.setdefault((str(edge["target"]), target_side), []).append(
                    anchor_distance(target_info, target_side, entry_x, entry_y)
                )

        for node_id, ninfo in abs_coords.items():
            for cid, c in xml_cells.items():
                if c.get("parent") == node_id and c.get("vertex") == "1" and c.get("style") and "port" in c.get("style").lower():
                    geo = c.find("mxGeometry")
                    if geo is None:
                        continue
                    px = float(geo.get("x", 0)) * ninfo["w"]
                    py = float(geo.get("y", 0)) * ninfo["h"]
                    if abs(px) < 1.0:
                        anchor_slots.setdefault((node_id, "left"), []).append(py)
                    elif abs(px - ninfo["w"]) < 1.0:
                        anchor_slots.setdefault((node_id, "right"), []).append(py)
                    elif abs(py) < 1.0:
                        anchor_slots.setdefault((node_id, "top"), []).append(px)
                    elif abs(py - ninfo["h"]) < 1.0:
                        anchor_slots.setdefault((node_id, "bottom"), []).append(px)

        for (node_id, side), coords in anchor_slots.items():
            if len(coords) >= 2:
                coords.sort()
                for c1, c2 in zip(coords, coords[1:]):
                    dist = c2 - c1
                    if dist < 12.0:
                        findings.append(issue(
                            "port_constraint_overlap",
                            "critical",
                            f"Adjacent fixed anchors on side '{side}' of node '{node_id}' are spaced too close ({dist:.1f}px < 12px)",
                            node=node_id,
                            page=pname,
                            side=side,
                            distance=dist
                        ))

        # --- Gate 4: Edge route obstacle Gate ---
        # Checks that edge segments do not intersect with:
        # (1) Unrelated nodes, (2) Container title rails (y_abs <= y_container + 30), (3) Notes/legend rails.
        # Segment must keep clearance distance >= 10 px.
        edges = page.get("edges", [])
        for edge in edges:
            cell = xml_cells.get(edge["id"])
            if cell is None:
                continue
            
            geo = cell.find("mxGeometry")
            points: list[tuple[float, float]] = []
            
            # Start at source center
            source_info = abs_coords.get(edge["source"])
            target_info = abs_coords.get(edge["target"])
            if not source_info or not target_info:
                continue
                
            style = cell.get("style", "")
            source_center = anchored_point(source_info, style_float(style, "exitX"), style_float(style, "exitY"))
            target_center = anchored_point(target_info, style_float(style, "entryX"), style_float(style, "entryY"))
            
            points.append(source_center)
            if geo is not None:
                arr = geo.find("Array")
                if arr is not None:
                    for pt in arr.findall("mxPoint"):
                        px = pt.get("x")
                        py = pt.get("y")
                        if px and py:
                            points.append((float(px), float(py)))
            points.append(target_center)
            
            # Check segments against obstacle cells
            container_ids = {c["id"] for c in page.get("containers", [])} | {c["id"] for c in page.get("lanes", [])} | {c["id"] for c in page.get("groups", [])}
            for obs_id, obs_info in abs_coords.items():
                if obs_id in (edge["source"], edge["target"]):
                    continue  # Connects directly to source/target, so overlaps are allowed at ends
                if obs_id in container_ids:
                    continue  # Skip container/lane/group boundaries as obstacles

                
                # Check intersection with unrelated nodes/containers
                # Standard clearance 10px
                for i in range(len(points) - 1):
                    p1, p2 = points[i], points[i + 1]
                    
                    # 1. Unrelated nodes (standard clearance 10px)
                    # Let's check overlap
                    if segment_intersects_rect(
                        p1, p2, obs_info["x"] - 10, obs_info["y"] - 10, obs_info["w"] + 20, obs_info["h"] + 20
                    ):
                        severity = "critical" if len(points) > 2 else "warn"
                        findings.append(issue(
                            "edge_route_obstacle_intersection",
                            severity,
                            f"Edge '{edge['id']}' segment intersects unrelated cell '{obs_id}' or its 10px safety clearance zone",
                            edge=edge["id"],
                            cell=obs_id,
                            page=pname,
                            route_has_explicit_waypoints=len(points) > 2,
                        ))
                        break
                        
                # 2. Container title rails (y_abs <= y_container + 30)
                cell_xml = xml_cells.get(obs_id)
                if cell_xml is not None and cell_xml.get("style") and "swimlane" in cell_xml.get("style").lower():
                    # It is a swimlane container! Check if edge intersects its title rail
                    for i in range(len(points) - 1):
                        p1, p2 = points[i], points[i + 1]
                        if segment_intersects_rect(
                            p1, p2, obs_info["x"], obs_info["y"], obs_info["w"], 30.0
                        ):
                            findings.append(issue(
                                "edge_through_swimlane_header",
                                "critical",
                                f"Edge '{edge['id']}' route crosses the header band of swimlane '{obs_id}'; reserve a routing gutter outside title bands",
                                edge=edge["id"],
                                container=obs_id,
                                page=pname
                            ))
                            break

            for text_box in text_boxes:
                if text_box["ownerId"] in {str(edge["id"]), str(edge["source"]), str(edge["target"])}:
                    continue
                for i in range(len(points) - 1):
                    p1, p2 = points[i], points[i + 1]
                    if segment_intersects_rect(
                        p1,
                        p2,
                        text_box["x"] - 4,
                        text_box["y"] - 4,
                        text_box["w"] + 8,
                        text_box["h"] + 8,
                    ):
                        findings.append(issue(
                            "edge_route_text_intersection",
                            "critical",
                            f"Edge '{edge['id']}' segment intersects solved text surface '{text_box['surfaceKind']}' for '{text_box['ownerId']}'",
                            edge=edge["id"],
                            textOwner=text_box["ownerId"],
                            textSurface=text_box["surfaceKind"],
                            page=pname,
                        ))
                        break

        # --- Gate 5: Route preservation Gate ---
        # This static checker validates resolved-layout -> XML waypoint preservation.
        # Exported SVG route comparison requires explicit SVG evidence from the delivery wrapper.
        # Deviation RMSD <= 5px.
        for edge in edges:
            cell = xml_cells.get(edge["id"])
            if cell is None:
                continue
            
            geo = cell.find("mxGeometry")
            xml_points = []
            if geo is not None:
                arr = geo.find("Array")
                if arr is not None:
                    for pt in arr.findall("mxPoint"):
                        px = pt.get("x")
                        py = pt.get("y")
                        if px and py:
                            xml_points.append((float(px), float(py)))
                            
            planned_points = []
            for pt in edge.get("points", []):
                planned_points.append((float(pt[0]), float(pt[1])))
                
            if len(xml_points) != len(planned_points):
                # Major deviation in waypoint count
                findings.append(issue(
                    "route_preservation_deviation",
                    "warn",
                    f"Edge '{edge['id']}' waypoint count deviation! XML has {len(xml_points)} points, planned has {len(planned_points)}",
                    edge=edge["id"],
                    page=pname
                ))
            elif xml_points and planned_points:
                # Calculate Root-Mean-Square Deviation (RMSD)
                sq_sum = 0.0
                for (x1, y1), (x2, y2) in zip(xml_points, planned_points):
                    sq_sum += (x1 - x2) ** 2 + (y1 - y2) ** 2
                rmsd = math.sqrt(sq_sum / len(xml_points))
                if rmsd > 5.0:
                    findings.append(issue(
                        "route_preservation_deviation",
                        "warn",
                        f"Edge '{edge['id']}' route preservation RMSD={rmsd:.1f}px exceeds 5.0px threshold",
                        edge=edge["id"],
                        page=pname,
                        rmsd=rmsd
                    ))

    # --- Gate 7: draw.io roundtrip Gate ---
    # Triggered automatically as part of final validation checking (checks that XML compiles and exports successfully).
    # Since validate_mbse_delivery.py runs export_drawio_pages.py, we just log a PASS/FAIL for roundtrip in report.

    return write_report(findings, args)


def write_report(findings: list[dict[str, Any]], args: argparse.Namespace) -> int:
    critical_count = sum(1 for f in findings if f["severity"] == "critical")
    warning_count = sum(1 for f in findings if f["severity"] == "warn")
    gate_status = gate_template()
    apply_gate_findings(gate_status, findings)
    
    report = {
        "critical_count": critical_count,
        "warning_count": warning_count,
        "gate_status": gate_status,
        "findings": findings
    }
    
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        
    if args.md_out:
        args.md_out.parent.mkdir(parents=True, exist_ok=True)
        md_lines = [
            "# Resolved Layout Validation (The 7 Gates)",
            "",
            f"- Critical findings: {critical_count}",
            f"- Warnings: {warning_count}",
            "",
            "## Gate Status",
            "",
        ]
        for gate_key, gate in gate_status.items():
            md_lines.append(f"- **{gate_key}** ({gate['name']}): `{gate['status']}` - {gate['evidence']}")
        md_lines.extend(["", "## Findings", ""])
        if not findings:
            md_lines.append("No static findings. Gate 7 remains EXTERNAL until validate_mbse_delivery.py produces draw.io export evidence.")
        else:
            for f in findings:
                sev = f["severity"].upper()
                md_lines.append(f"- **{sev} {f['type']}**: {f['message']}")
                for k, v in f.items():
                    if k not in ("type", "severity", "message"):
                        md_lines.append(f"  - {k}: `{v}`")
        args.md_out.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(f"Resolved layout validation: {critical_count} critical / {warning_count} warnings")
    if critical_count and not args.warn_only:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
