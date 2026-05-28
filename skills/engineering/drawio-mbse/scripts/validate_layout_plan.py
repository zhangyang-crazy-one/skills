#!/usr/bin/env python3
"""Validate layout-plan JSON before draw.io XML is generated."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from mbse_invariants import compare_contract_to_actual, coverage_findings, load_expected_contract

SKILL_DIR = Path(__file__).resolve().parents[1]
THRESHOLDS = json.loads((SKILL_DIR / "assets" / "layout" / "layout-thresholds.json").read_text(encoding="utf-8"))


def rect(item: dict[str, Any], parent_offset: tuple[float, float] = (0, 0)) -> tuple[float, float, float, float]:
    return (
        float(item["x"]) + parent_offset[0],
        float(item["y"]) + parent_offset[1],
        float(item["width"]),
        float(item["height"]),
    )


def intersects(a: tuple[float, float, float, float], b: tuple[float, float, float, float], clearance: float = 0) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax - clearance < bx + bw and ax + aw + clearance > bx and ay - clearance < by + bh and ay + ah + clearance > by


def center(r: tuple[float, float, float, float]) -> tuple[float, float]:
    return (r[0] + r[2] / 2, r[1] + r[3] / 2)


def polyline_length(points: list[tuple[float, float]]) -> float:
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def column_gap(rects: list[tuple[float, float, float, float]]) -> float:
    """Return the largest horizontal empty band between node columns."""
    if len(rects) < 2:
        return 0
    by_left = sorted(rects, key=lambda item: item[0])
    max_gap = 0.0
    current_right = by_left[0][0] + by_left[0][2]
    for item in by_left[1:]:
        gap = item[0] - current_right
        if gap > max_gap:
            max_gap = gap
        current_right = max(current_right, item[0] + item[2])
    return max_gap


def issue(page: str, kind: str, severity: str, message: str, **extra: Any) -> dict[str, Any]:
    return {"page": page, "type": kind, "severity": severity, "message": message, **extra}


def is_boundary_port(item: dict[str, Any]) -> bool:
    marker = " ".join(str(item.get(key, "")) for key in ("kind", "role", "styleRole", "id", "label")).lower()
    return "port" in marker


def entity(
    primary: str,
    kind: str,
    label: str | None = None,
    *,
    actual_page: str | None = None,
    actual_pointer: str | None = None,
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
        "source": source,
        "target": target,
    }


def contract_from_layout_plan(plan: dict[str, Any]) -> dict[str, dict[str, dict[str, Any]]]:
    actual: dict[str, dict[str, dict[str, Any]]] = {
        "pages": {},
        "containers": {},
        "nodes": {},
        "edges": {},
        "demoted": {},
    }
    for page_index, page in enumerate(plan.get("pages", [])):
        page_id = str(page.get("id") or page.get("name") or "")
        page_name = str(page.get("name") or page_id)
        if page_id:
            actual["pages"][page_id] = entity(page_id, "page", page.get("name"), actual_page=page_name, actual_pointer=f"/pages/{page_index}")
        for container_index, container in enumerate(page.get("containers", [])):
            cid = str(container.get("id") or container.get("name") or "")
            if not cid:
                continue
            kind_text = " ".join(str(container.get(key, "")) for key in ("kind", "type", "style", "shape", "name")).lower()
            kind = "swimlane" if "swimlane" in kind_text or "lane" in kind_text else "container"
            actual["containers"][cid] = entity(
                cid,
                kind,
                container.get("label") or container.get("name"),
                actual_page=page_name,
                actual_pointer=f"/pages/{page_index}/containers/{container_index}",
            )
        for node_index, node in enumerate(page.get("nodes", [])):
            nid = str(node.get("id") or node.get("name") or "")
            if nid:
                actual["nodes"][nid] = entity(
                    nid,
                    "node",
                    node.get("label") or node.get("name"),
                    actual_page=page_name,
                    actual_pointer=f"/pages/{page_index}/nodes/{node_index}",
                )
        for region_index, region in enumerate(page.get("evidenceRegions", [])):
            rid = str(region.get("id") or region.get("name") or "")
            if rid:
                actual["nodes"][rid] = entity(
                    rid,
                    str(region.get("role") or "evidence"),
                    region.get("label") or region.get("title") or region.get("name"),
                    actual_page=page_name,
                    actual_pointer=f"/pages/{page_index}/evidenceRegions/{region_index}",
                )
        for edge_index, edge in enumerate(page.get("edges", [])):
            eid = str(edge.get("id") or edge.get("name") or "")
            if eid:
                actual["edges"][eid] = entity(
                    eid,
                    "edge",
                    edge.get("label") or edge.get("name"),
                    actual_page=page_name,
                    actual_pointer=f"/pages/{page_index}/edges/{edge_index}",
                    source=str(edge.get("source")) if edge.get("source") is not None else None,
                    target=str(edge.get("target")) if edge.get("target") is not None else None,
                )
    return actual


def validate_page(page: dict[str, Any]) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    page_w = page["page"]["width"]
    page_h = page["page"]["height"]
    name = page["name"]
    if not isinstance(page.get("capacity"), dict):
        findings.append(
            issue(
                name,
                "layout_plan_missing_capacity",
                "critical",
                f"{name} is missing required capacity metadata; regenerate layout-plan.json with plan_drawio_layout.py or include nodes/edges/swimlanes/splitRequired/overCapacity",
                pageId=page.get("id"),
            )
        )
        page["capacity"] = {
            "nodes": len(page.get("nodes", [])),
            "edges": len(page.get("edges", [])),
            "swimlanes": len(page.get("containers", [])) + len(page.get("lanes", [])),
            "crossLayerEdges": sum(1 for edge in page.get("edges", []) if edge.get("crossLayer")),
            "splitRequired": False,
            "overCapacity": {},
        }
    if page["capacity"].get("splitRequired"):
        findings.append(issue(name, "split_required", "critical", "element inventory exceeds single-page capacity", capacity=page["capacity"]))

    containers = {item["id"]: item for item in page.get("containers", [])}
    absolute_nodes: list[tuple[dict[str, Any], tuple[float, float, float, float]]] = []
    node_rects: dict[str, tuple[float, float, float, float]] = {}
    for item in page.get("nodes", []) + page.get("evidenceRegions", []):
        parent = containers.get(item.get("parent"))
        parent_offset = (parent["x"], parent["y"]) if parent else (0, 0)
        r = rect(item, parent_offset)
        node_rects[item["id"]] = r
        absolute_nodes.append((item, r))
        x, y, w, h = r
        if x < 0 or y < 0 or x + w > page_w or y + h > page_h:
            findings.append(issue(name, "node_outside_page", "critical", f"{item['id']} is outside page bounds", node=item["id"]))
        if parent:
            start = float(parent.get("startSize", 0))
            if float(item["y"]) < start + 8:
                findings.append(issue(name, "node_in_swimlane_header", "critical", f"{item['id']} intrudes into {parent['id']} header", node=item["id"], parent=parent["id"]))
            if float(item["x"]) + float(item["width"]) > float(parent["width"]) - 8 or float(item["y"]) + float(item["height"]) > float(parent["height"]) - 8:
                findings.append(issue(name, "node_outside_container", "critical", f"{item['id']} does not fit inside {parent['id']}", node=item["id"], parent=parent["id"]))

    for idx, (a_item, a_rect) in enumerate(absolute_nodes):
        for b_item, b_rect in absolute_nodes[idx + 1 :]:
            if a_item.get("parent") != b_item.get("parent"):
                continue
            if is_boundary_port(a_item) or is_boundary_port(b_item):
                continue
            if intersects(a_rect, b_rect, THRESHOLDS["density"]["minNodeGapX"] / 2):
                findings.append(issue(name, "node_overlap_or_too_close", "critical", f"{a_item['id']} overlaps or is too close to {b_item['id']}", nodes=[a_item["id"], b_item["id"]]))

    for container in page.get("containers", []):
        child_rects = [r for item, r in absolute_nodes if item.get("parent") == container["id"]]
        if not child_rects:
            continue
        left = min(r[0] for r in child_rects)
        top = min(r[1] for r in child_rects)
        right = max(r[0] + r[2] for r in child_rects)
        bottom = max(r[1] + r[3] for r in child_rects)
        content_w = right - left
        content_h = bottom - top
        inner_h = max(1, float(container["height"]) - float(container.get("startSize", 0)))
        inner_w = max(1, float(container["width"]))
        vertical_fill = content_h / inner_h
        horizontal_fill = content_w / inner_w
        density = THRESHOLDS["density"]
        if float(container["height"]) >= density["maxSparseSwimlaneHeight"] and vertical_fill < density["minSwimlaneVerticalFill"]:
            findings.append(issue(name, "oversized_sparse_swimlane", "warn", f"{container['id']} is too tall for its content", swimlane=container["id"], verticalFill=round(vertical_fill, 2)))
        if float(container["width"]) >= density["maxSparseSwimlaneWidth"] and horizontal_fill < density["minSwimlaneHorizontalFill"]:
            findings.append(issue(name, "oversized_sparse_swimlane", "warn", f"{container['id']} is too wide for its content", swimlane=container["id"], horizontalFill=round(horizontal_fill, 2)))

    free_node_rects = [r for item, r in absolute_nodes if item.get("parent", "1") == "1"]
    if len(free_node_rects) >= 4 and page.get("kind") in {"oa_classification"}:
        gap = column_gap(free_node_rects)
        max_gap = float(THRESHOLDS["density"].get("maxClassificationColumnGap", 180))
        if gap > max_gap:
            findings.append(
                issue(
                    name,
                    "sparse_classification_columns",
                    "warn",
                    "classification columns are too far apart; reserve whitespace for notes and keep semantic groups visually close",
                    columnGap=round(gap, 1),
                    maxAllowed=round(max_gap, 1),
                )
            )

    for edge in page.get("edges", []):
        source_rect = node_rects.get(edge.get("source"))
        target_rect = node_rects.get(edge.get("target"))
        if not source_rect or not target_rect:
            continue
        route = [center(source_rect), *[(float(x), float(y)) for x, y in edge.get("points", [])], center(target_rect)]
        if len(route) < 2:
            continue
        direct = max(1.0, math.dist(route[0], route[-1]))
        actual = polyline_length(route)
        longest_segment = max((math.dist(a, b) for a, b in zip(route, route[1:])), default=0)
        ratio = actual / direct
        if actual > 250 and ratio > 2.0:
            findings.append(
                issue(
                    name,
                    "inefficient_edge_detour",
                    "warn",
                    f"{edge['id']} route is much longer than the direct path; align columns or use a closer target instead of a return route",
                    edge=edge["id"],
                    routeLength=round(actual, 1),
                    directLength=round(direct, 1),
                    ratio=round(ratio, 2),
                )
            )
        if edge.get("points") and longest_segment > 420 and ratio > 1.3:
            findings.append(
                issue(
                    name,
                    "long_orthogonal_segment",
                    "warn",
                    f"{edge['id']} has a long straight segment; avoid large pull-back lines across the page",
                    edge=edge["id"],
                    longestSegment=round(longest_segment, 1),
                )
            )

    return {
        "page": name,
        "critical_count": sum(1 for item in findings if item["severity"] == "critical"),
        "warning_count": sum(1 for item in findings if item["severity"] == "warn"),
        "findings": findings,
    }


def write_markdown(path: Path, report: dict[str, Any]) -> None:
    lines = [
        "# draw.io Layout Plan Review",
        "",
        f"- Critical findings: {report['critical_count']}",
        f"- Warnings: {report['warning_count']}",
        "",
    ]
    for page in report["pages"]:
        lines.extend([f"## {page['page']}", "", f"- Critical: {page['critical_count']}", f"- Warnings: {page['warning_count']}", ""])
        if not page["findings"]:
            lines.extend(["No layout-plan findings.", ""])
            continue
        for finding in page["findings"]:
            lines.append(f"- **{finding['severity'].upper()} {finding['type']}**: {finding['message']}")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("layout_plan", type=Path)
    parser.add_argument("--design-brief", type=Path)
    parser.add_argument("--element-inventory", type=Path)
    parser.add_argument("--min-page-coverage", type=float, default=1.0)
    parser.add_argument("--min-node-coverage", type=float, default=0.95)
    parser.add_argument("--min-edge-coverage", type=float, default=0.90)
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--md-out", type=Path)
    parser.add_argument("--warn-only", action="store_true")
    args = parser.parse_args()
    plan = json.loads(args.layout_plan.read_text(encoding="utf-8"))
    pages = [validate_page(page) for page in plan["pages"]]
    invariant_findings: list[dict[str, Any]] = []
    if args.design_brief or args.element_inventory:
        expected = load_expected_contract(args.design_brief, args.element_inventory)
        actual = contract_from_layout_plan(plan)
        invariant_findings.extend(compare_contract_to_actual(expected, actual))
        invariant_findings.extend(
            coverage_findings(
                expected,
                actual,
                page_threshold=args.min_page_coverage,
                node_threshold=args.min_node_coverage,
                edge_threshold=args.min_edge_coverage,
            )
        )
    if invariant_findings:
        pages.insert(
            0,
            {
                "page": "Contract Invariants",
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
    raise SystemExit(main())
