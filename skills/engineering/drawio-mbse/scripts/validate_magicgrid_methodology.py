#!/usr/bin/env python3
"""Validate MagicGrid methodology evidence contracts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ALLOWED_SOURCE_KINDS = {"block", "value_property", "port", "interface", "item_flow"}
ALLOWED_FORWARD_TRACE_KINDS = {"moe", "requirement", "verification_case"}
INVENTORY_LIST_KEYS = {
    "blocks",
    "components",
    "ports",
    "interfaces",
    "item_flows",
    "value_properties",
    "nodes",
    "elements",
    "properties",
}


def issue(kind: str, severity: str, message: str, **extra: Any) -> dict[str, Any]:
    return {"type": kind, "severity": severity, "message": message, **extra}


def stable_string(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    return stripped or None


def stable_id(item: Any) -> str | None:
    if not isinstance(item, dict):
        return None
    for key in ("id", "key", "name", "label"):
        value = stable_string(item.get(key))
        if value:
            return value
    return None


def normalize_strings(values: Any) -> list[str]:
    if not isinstance(values, list):
        return []
    return [value for item in values if (value := stable_string(item))]


def normalize_event_ids(items: Any) -> set[str]:
    if not isinstance(items, list):
        return set()
    event_ids: set[str] = set()
    for item in items:
        if isinstance(item, dict):
            value = stable_string(item.get("id"))
            if value:
                event_ids.add(value)
        else:
            value = stable_string(item)
            if value:
                event_ids.add(value)
    return event_ids


def collect_inventory_ids(inventory: dict[str, Any] | None) -> set[str]:
    if not inventory:
        return set()
    collected: set[str] = set()

    def visit(node: Any, *, in_inventory_list: bool = False) -> None:
        if isinstance(node, dict):
            if in_inventory_list:
                item_id = stable_id(node)
                if item_id:
                    collected.add(item_id)
            for key, value in node.items():
                visit(value, in_inventory_list=key in INVENTORY_LIST_KEYS)
        elif isinstance(node, list):
            for item in node:
                visit(item, in_inventory_list=in_inventory_list)

    visit(inventory)
    return collected


def _cluster_id(cluster: dict[str, Any], index: int) -> str:
    return stable_string(cluster.get("id")) or f"behavior_clusters[{index}]"


def _validate_behavior_cluster(cluster: Any, index: int) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    if not isinstance(cluster, dict):
        findings.append(
            issue(
                "behavior_cluster_missing_activity",
                "critical",
                "behavior cluster must be an object with activity, sequence, and state_machines evidence",
                cluster_index=index,
            )
        )
        return findings

    cluster_id = _cluster_id(cluster, index)
    participants = normalize_strings(cluster.get("participants"))
    participant_set = set(participants)
    activity = cluster.get("activity")
    sequence = cluster.get("sequence")
    state_machines = cluster.get("state_machines")

    if not isinstance(activity, dict):
        findings.append(
            issue(
                "behavior_cluster_missing_activity",
                "critical",
                "behavior cluster is missing activity evidence",
                cluster_id=cluster_id,
            )
        )
        activity = {}
    if not isinstance(sequence, dict):
        findings.append(
            issue(
                "behavior_cluster_missing_sequence",
                "critical",
                "behavior cluster is missing sequence evidence",
                cluster_id=cluster_id,
            )
        )
        sequence = {}
    if not isinstance(state_machines, list) or not state_machines:
        findings.append(
            issue(
                "behavior_cluster_missing_state_machines",
                "critical",
                "behavior cluster is missing state-machine evidence",
                cluster_id=cluster_id,
            )
        )
        state_machines = []

    activity_swimlanes = normalize_strings(activity.get("swimlanes"))
    sequence_lifelines = normalize_strings(sequence.get("lifelines"))
    state_machine_owners = [
        owner
        for item in state_machines
        if isinstance(item, dict)
        if (owner := stable_string(item.get("owner")))
    ]

    activity_set = set(activity_swimlanes)
    sequence_set = set(sequence_lifelines)
    owner_set = set(state_machine_owners)
    if (
        activity_set != sequence_set
        or activity_set != owner_set
        or (participant_set and activity_set != participant_set)
        or (participant_set and sequence_set != participant_set)
        or (participant_set and owner_set != participant_set)
    ):
        findings.append(
            issue(
                "behavior_participant_set_mismatch",
                "critical",
                "activity swimlanes, sequence lifelines, state-machine owners, and declared participants must match",
                cluster_id=cluster_id,
                participants=sorted(participant_set),
                activity_swimlanes=sorted(activity_set),
                sequence_lifelines=sorted(sequence_set),
                state_machine_owners=sorted(owner_set),
            )
        )

    if (
        len(state_machine_owners) != len(participants)
        or len(owner_set) != len(state_machine_owners)
        or (participant_set and owner_set != participant_set)
    ):
        findings.append(
            issue(
                "behavior_state_machine_count_mismatch",
                "critical",
                "each participant must have exactly one state-machine owner",
                cluster_id=cluster_id,
                participant_count=len(participants),
                state_machine_owner_count=len(state_machine_owners),
                unique_state_machine_owner_count=len(owner_set),
                state_machine_owners=state_machine_owners,
            )
        )

    activity_events = normalize_event_ids(activity.get("flows"))
    sequence_events = normalize_event_ids(sequence.get("messages"))
    state_events: set[str] = set()
    for item in state_machines:
        if isinstance(item, dict):
            state_events.update(normalize_event_ids(item.get("trigger_event_ids")))

    for event_id in sorted(activity_events | sequence_events | state_events):
        missing_from = []
        if event_id not in activity_events:
            missing_from.append("activity.flows")
        if event_id not in sequence_events:
            missing_from.append("sequence.messages")
        if event_id not in state_events:
            missing_from.append("state_machines.trigger_event_ids")
        if missing_from:
            findings.append(
                issue(
                    "behavior_event_untraced",
                    "critical",
                    "event ID must be represented across activity flows, sequence messages, and state triggers",
                    cluster_id=cluster_id,
                    event_id=event_id,
                    missing_from=missing_from,
                )
            )

    return findings


def _validate_structure_parameter(
    parameter: Any,
    index: int,
    inventory_ids: set[str],
    inventory_supplied: bool,
) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    if not isinstance(parameter, dict):
        findings.append(
            issue(
                "parametric_parameter_missing_structural_source",
                "critical",
                "structure parameter must be an object with source_kind and source_id",
                parameter_index=index,
            )
        )
        return findings

    parameter_id = stable_string(parameter.get("parameter_id")) or f"structure_parameters[{index}]"
    source_kind = stable_string(parameter.get("source_kind"))
    source_id = stable_string(parameter.get("source_id"))
    if source_kind not in ALLOWED_SOURCE_KINDS or not source_id:
        findings.append(
            issue(
                "parametric_parameter_missing_structural_source",
                "critical",
                "parametric parameter must declare an allowed source_kind and source_id",
                parameter_id=parameter_id,
                source_kind=source_kind,
                source_id=source_id,
                allowed_source_kinds=sorted(ALLOWED_SOURCE_KINDS),
            )
        )
    elif inventory_supplied and source_id not in inventory_ids:
        findings.append(
            issue(
                "parametric_structural_source_missing_from_inventory",
                "critical",
                "parametric structural source is absent from the supplied element inventory",
                parameter_id=parameter_id,
                source_id=source_id,
                source_kind=source_kind,
            )
        )

    forward_trace = parameter.get("forward_trace")
    forward_kind = forward_trace.get("kind") if isinstance(forward_trace, dict) else None
    forward_kind = stable_string(forward_kind)
    if forward_kind not in ALLOWED_FORWARD_TRACE_KINDS:
        findings.append(
            issue(
                "parametric_parameter_missing_forward_trace",
                "critical",
                "parametric parameter must trace forward to a MoE, requirement, or verification case",
                parameter_id=parameter_id,
                forward_trace_kind=forward_kind,
                allowed_forward_trace_kinds=sorted(ALLOWED_FORWARD_TRACE_KINDS),
            )
        )

    return findings


def validate_methodology(contract: dict[str, Any], inventory: dict[str, Any] | None = None) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    behavior_clusters = contract.get("behavior_clusters")
    if behavior_clusters is None:
        behavior_clusters = []
    if not isinstance(behavior_clusters, list):
        findings.append(
            issue(
                "behavior_cluster_missing_activity",
                "critical",
                "behavior_clusters must be a list",
            )
        )
        behavior_clusters = []

    for index, cluster in enumerate(behavior_clusters):
        findings.extend(_validate_behavior_cluster(cluster, index))

    structure_parameters = contract.get("structure_parameters")
    if structure_parameters is None:
        structure_parameters = []
    if not isinstance(structure_parameters, list):
        findings.append(
            issue(
                "parametric_parameter_missing_structural_source",
                "critical",
                "structure_parameters must be a list",
            )
        )
        structure_parameters = []

    inventory_ids = collect_inventory_ids(inventory)
    inventory_supplied = inventory is not None
    for index, parameter in enumerate(structure_parameters):
        findings.extend(_validate_structure_parameter(parameter, index, inventory_ids, inventory_supplied))

    return {
        "critical_count": sum(1 for item in findings if item["severity"] == "critical"),
        "warning_count": sum(1 for item in findings if item["severity"] == "warn"),
        "findings": findings,
    }


def write_markdown(path: Path, report: dict[str, Any]) -> None:
    lines = [
        "# MagicGrid Methodology Review",
        "",
        f"- Critical findings: {report['critical_count']}",
        f"- Warnings: {report['warning_count']}",
        "",
    ]
    if not report["findings"]:
        lines.extend(["No MagicGrid methodology findings.", ""])
    for finding in report["findings"]:
        lines.append(f"- **{finding['severity'].upper()} {finding['type']}**: {finding['message']}")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("magicgrid_methodology", type=Path)
    parser.add_argument("--element-inventory", type=Path)
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--md-out", type=Path)
    parser.add_argument("--warn-only", action="store_true")
    args = parser.parse_args()

    contract = json.loads(args.magicgrid_methodology.read_text(encoding="utf-8"))
    inventory = json.loads(args.element_inventory.read_text(encoding="utf-8")) if args.element_inventory else None
    report = validate_methodology(contract, inventory)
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
