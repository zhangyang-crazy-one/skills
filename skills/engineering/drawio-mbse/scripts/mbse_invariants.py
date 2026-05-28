#!/usr/bin/env python3
"""Shared MBSE contract invariants for drawio-mbse validators."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


PAGE_COVERAGE_THRESHOLD = 1.0
NODE_COVERAGE_THRESHOLD = 0.95
EDGE_COVERAGE_THRESHOLD = 0.90

PAGE_KEYS = ("pages", "views", "diagrams")
CONTAINER_KEYS = ("containers", "swimlanes", "groups", "lanes")
NODE_KEYS = ("nodes", "components", "entities", "elements")
EDGE_KEYS = ("edges", "interfaces", "flows")


def issue(kind: str, severity: str, message: str, **extra: Any) -> dict[str, Any]:
    return {"type": kind, "severity": severity, "message": message, **extra}


def load_json(path: Path | None) -> dict[str, Any]:
    if path is None:
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def stable_id(item: Any) -> str | None:
    if not isinstance(item, dict):
        return None
    for key in ("id", "key", "name", "label"):
        value = item.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return None


def aliases_for(item: dict[str, Any], primary: str) -> set[str]:
    aliases = {primary}
    for key in ("id", "key", "name", "label", "title"):
        value = item.get(key)
        if value is not None and str(value).strip():
            aliases.add(str(value).strip())
    return aliases


def infer_container_kind(item: dict[str, Any]) -> str:
    text = " ".join(
        str(item.get(key, ""))
        for key in ("id", "key", "name", "label", "type", "kind", "style", "shape")
    ).lower()
    return "swimlane" if "swimlane" in text or "lane" in text else "container"


def entity(
    primary: str,
    item: dict[str, Any],
    kind: str,
    *,
    source_file: str | None = None,
    json_pointer: str | None = None,
    source_kind: str | None = None,
) -> dict[str, Any]:
    render_policy = str(item.get("render_policy") or item.get("renderPolicy") or "required").strip().lower()
    required_physical = item.get("required_physical", item.get("requiredPhysical", True))
    if isinstance(required_physical, str):
        required_physical = required_physical.strip().lower() not in {"false", "0", "no", "optional"}
    aliases = aliases_for(item, primary)
    if kind == "edge":
        # Edge labels are often relationship classes such as CV-6, SV-5a,
        # alloc, derive, or DIV-1. Treating them as identity aliases makes
        # unrelated edges with the same relationship label look like endpoint
        # mutations instead of distinct required edges.
        label = item.get("label")
        if label is not None and str(label).strip() != primary:
            aliases.discard(str(label).strip())
    return {
        "id": primary,
        "kind": kind,
        "label": str(item.get("label") or item.get("name") or primary),
        "aliases": sorted(aliases),
        "source": item.get("source"),
        "target": item.get("target"),
        "render_policy": render_policy,
        "required_physical": bool(required_physical),
        "source_file": source_file,
        "json_pointer": json_pointer,
        "source_kind": source_kind,
    }


def _iter_items(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    if isinstance(value, dict):
        return [value]
    return []


def _pointer_part(value: str) -> str:
    return value.replace("~", "~0").replace("/", "~1")


def _collect_keyed(root: Any, keys: tuple[str, ...], pointer: str = "") -> list[tuple[dict[str, Any], str]]:
    collected: list[tuple[dict[str, Any], str]] = []
    if isinstance(root, dict):
        for key, value in root.items():
            child_pointer = f"{pointer}/{_pointer_part(str(key))}"
            if key in keys:
                if isinstance(value, list):
                    collected.extend((item, f"{child_pointer}/{idx}") for idx, item in enumerate(_iter_items(value)))
                elif isinstance(value, dict):
                    collected.extend((item, child_pointer) for item in _iter_items(value))
            if isinstance(value, (dict, list)):
                collected.extend(_collect_keyed(value, keys, child_pointer))
    elif isinstance(root, list):
        for idx, item in enumerate(root):
            collected.extend(_collect_keyed(item, keys, f"{pointer}/{idx}"))
    return collected


def add_unique(
    bucket: dict[str, dict[str, Any]],
    item: dict[str, Any],
    kind: str,
    *,
    source_file: str | None = None,
    json_pointer: str | None = None,
    source_kind: str | None = None,
) -> None:
    primary = stable_id(item)
    if primary is None:
        return
    bucket.setdefault(
        primary,
        entity(primary, item, kind, source_file=source_file, json_pointer=json_pointer, source_kind=source_kind),
    )


def load_expected_contract(
    design_brief_path: Path | None,
    inventory_path: Path | None,
) -> dict[str, dict[str, dict[str, Any]]]:
    docs = [
        (design_brief_path, load_json(design_brief_path), "design_brief"),
        (inventory_path, load_json(inventory_path), "element_inventory"),
    ]
    contract: dict[str, dict[str, dict[str, Any]]] = {
        "pages": {},
        "containers": {},
        "nodes": {},
        "edges": {},
    }
    for path, doc, source_kind in docs:
        source_file = str(path) if path is not None else None
        for item, pointer in _collect_keyed(doc, PAGE_KEYS):
            add_unique(
                contract["pages"],
                item,
                "page",
                source_file=source_file,
                json_pointer=pointer,
                source_kind=source_kind,
            )
        for item, pointer in _collect_keyed(doc, CONTAINER_KEYS):
            primary = stable_id(item)
            if primary is not None:
                contract["containers"].setdefault(
                    primary,
                    entity(
                        primary,
                        item,
                        infer_container_kind(item),
                        source_file=source_file,
                        json_pointer=pointer,
                        source_kind=source_kind,
                    ),
                )
        for item, pointer in _collect_keyed(doc, NODE_KEYS):
            primary = stable_id(item)
            if primary is None:
                continue
            inferred = str(item.get("kind") or item.get("type") or "").lower()
            if (
                "flow_final" not in inferred
                and "final" not in inferred
                and ("edge" in inferred or "interface" in inferred or inferred.endswith("flow") or inferred in {"flow", "item_flow"})
            ):
                contract["edges"].setdefault(
                    primary,
                    entity(primary, item, "edge", source_file=source_file, json_pointer=pointer, source_kind=source_kind),
                )
            elif "container" in inferred or "swimlane" in inferred or "group" in inferred:
                contract["containers"].setdefault(
                    primary,
                    entity(
                        primary,
                        item,
                        infer_container_kind(item),
                        source_file=source_file,
                        json_pointer=pointer,
                        source_kind=source_kind,
                    ),
                )
            else:
                contract["nodes"].setdefault(
                    primary,
                    entity(primary, item, "node", source_file=source_file, json_pointer=pointer, source_kind=source_kind),
                )
        for item, pointer in _collect_keyed(doc, EDGE_KEYS):
            add_unique(
                contract["edges"],
                item,
                "edge",
                source_file=source_file,
                json_pointer=pointer,
                source_kind=source_kind,
            )
    return contract


def expected_context(item: dict[str, Any], repair_hint: str) -> dict[str, Any]:
    return {
        "expected_id": item["id"],
        "expected_kind": item["kind"],
        "expected_label": item.get("label"),
        "source_file": item.get("source_file"),
        "json_pointer": item.get("json_pointer"),
        "source_kind": item.get("source_kind"),
        "repair_hint": repair_hint,
    }


def actual_context(item: dict[str, Any] | None) -> dict[str, Any]:
    if item is None:
        return {}
    return {
        "actual_id": item.get("id"),
        "actual_kind": item.get("kind"),
        "actual_label": item.get("label"),
        "actual_page": item.get("actual_page"),
        "actual_pointer": item.get("actual_pointer") or item.get("json_pointer"),
        "actual_source_file": item.get("source_file"),
        "actual_style": item.get("style_raw"),
        "actual_source": item.get("source"),
        "actual_target": item.get("target"),
    }


def physical_required(item: dict[str, Any]) -> bool:
    if not item.get("required_physical", True):
        return False
    return item.get("render_policy", "required") not in {"optional", "omitted", "matrix_only", "data_only"}


def required_bucket(bucket: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {key: item for key, item in bucket.items() if physical_required(item)}


def _index_aliases(bucket: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    index: dict[str, dict[str, Any]] = {}
    for item in bucket.values():
        for alias in item.get("aliases", [item["id"]]):
            index[str(alias)] = item
    return index


def _matches(expected_item: dict[str, Any], actual_bucket: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    actual_index = _index_aliases(actual_bucket)
    for alias in expected_item.get("aliases", [expected_item["id"]]):
        match = actual_index.get(str(alias))
        if match is not None:
            return match
    return None


def compare_contract_to_actual(
    expected: dict[str, dict[str, dict[str, Any]]],
    actual: dict[str, dict[str, dict[str, Any]]],
    *,
    check_pages: bool = True,
    check_nodes: bool = True,
    check_edges: bool = True,
) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    if check_pages:
        for page in required_bucket(expected.get("pages", {})).values():
            if _matches(page, actual.get("pages", {})) is None:
                findings.append(
                    issue(
                        "brief_layout_page_missing",
                        "critical",
                        f"required page/view is missing from physical layout: {page['id']}",
                        page=page["id"],
                        **expected_context(page, "add the required page/view to layout-plan and final draw.io output"),
                    )
                )
    for container in required_bucket(expected.get("containers", {})).values():
        match = _matches(container, actual.get("containers", {}))
        if match is not None:
            continue
        demoted = _matches(container, actual.get("demoted", {})) or _matches(container, actual.get("nodes", {}))
        if demoted is not None:
            findings.append(
                issue(
                    "brief_layout_type_demoted",
                    "critical",
                    f"required {container['kind']} was demoted to non-container physical entity: {container['id']}",
                    entity=container["id"],
                    **expected_context(container, "restore this entity as a real container/swimlane, not a text/note/legend cell"),
                    **actual_context(demoted),
                )
            )
        else:
            findings.append(
                issue(
                    "brief_layout_entity_missing",
                    "critical",
                    f"required container/swimlane is missing from physical layout: {container['id']}",
                    entity=container["id"],
                    **expected_context(container, "add the required container/swimlane to layout-plan and draw.io XML"),
                )
            )
    if check_nodes:
        for node in required_bucket(expected.get("nodes", {})).values():
            if _matches(node, actual.get("nodes", {})) is None and _matches(node, actual.get("containers", {})) is None:
                findings.append(
                    issue(
                        "brief_layout_entity_missing",
                        "critical",
                        f"required node/entity is missing from physical layout: {node['id']}",
                        entity=node["id"],
                        **expected_context(node, "add the required node/entity to the physical layout"),
                    )
                )
    if check_edges:
        for edge in required_bucket(expected.get("edges", {})).values():
            match = _matches(edge, actual.get("edges", {}))
            if match is None:
                findings.append(
                    issue(
                        "brief_layout_edge_missing",
                        "critical",
                        f"required edge/interface/flow is missing from physical layout: {edge['id']}",
                        edge=edge["id"],
                        **expected_context(edge, "add the required edge/interface/flow to layout-plan and draw.io XML"),
                    )
                )
                continue
            expected_source = edge.get("source")
            expected_target = edge.get("target")
            actual_source = match.get("source")
            actual_target = match.get("target")
            if expected_source and expected_target and actual_source and actual_target and (
                str(expected_source) != str(actual_source) or str(expected_target) != str(actual_target)
            ):
                findings.append(
                    issue(
                        "brief_layout_edge_endpoint_mismatch",
                        "critical",
                        f"required edge/interface/flow endpoints changed: {edge['id']}",
                        edge=edge["id"],
                        expected_source=expected_source,
                        expected_target=expected_target,
                        **expected_context(edge, "restore the edge source/target endpoints to match the inventory contract"),
                        **actual_context(match),
                    )
                )
    return findings


def _coverage(expected_count: int, actual_count: int) -> float:
    if expected_count <= 0:
        return 1.0
    return min(1.0, actual_count / expected_count)


def coverage_findings(
    expected: dict[str, dict[str, dict[str, Any]]],
    actual: dict[str, dict[str, dict[str, Any]]],
    *,
    page_threshold: float = PAGE_COVERAGE_THRESHOLD,
    node_threshold: float = NODE_COVERAGE_THRESHOLD,
    edge_threshold: float = EDGE_COVERAGE_THRESHOLD,
) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    metrics = [
        ("page", "pages", page_threshold, "brief_layout_page_coverage_below_threshold"),
        ("node", "nodes", node_threshold, "brief_layout_node_coverage_below_threshold"),
        ("edge", "edges", edge_threshold, "brief_layout_edge_coverage_below_threshold"),
    ]
    for label, bucket, threshold, finding_type in metrics:
        expected_items = required_bucket(expected.get(bucket, {}))
        expected_count = len(expected_items)
        actual_count = len(actual.get(bucket, {}))
        coverage = _coverage(expected_count, actual_count)
        if expected_count and coverage < threshold:
            findings.append(
                issue(
                    finding_type,
                    "critical",
                    f"required {label} coverage {coverage:.2f} is below threshold {threshold:.2f}",
                    expected=expected_count,
                    actual=actual_count,
                    threshold=threshold,
                    coverage=round(coverage, 4),
                    expected_ids=sorted(expected_items.keys()),
                    actual_ids=sorted(actual.get(bucket, {}).keys()),
                    repair_hint=f"restore enough physical {label}s to meet the required coverage threshold",
                )
            )
            if bucket == "pages":
                findings.append(
                    issue(
                        "brief_layout_consolidation_suspected",
                        "critical",
                        "multiple required pages/views appear to have been consolidated below 100% physical page coverage",
                        expected=expected_count,
                        actual=actual_count,
                        threshold=threshold,
                        coverage=round(coverage, 4),
                        expected_ids=sorted(expected_items.keys()),
                        actual_ids=sorted(actual.get(bucket, {}).keys()),
                        repair_hint="split consolidated views back into their required physical pages",
                    )
                )
    return findings
