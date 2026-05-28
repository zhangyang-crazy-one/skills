#!/usr/bin/env python3
"""Build an auto-graph solved MagicGrid methodology-split model package.

The package intentionally expands the five methodology reference sheets into
many model views plus document-backed evidence. The rendered diagrams contain
standard UML/SysML node kinds; dense matrices remain in matrices.md.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parents[0]
sys.path.insert(0, str(SCRIPT_DIR))

from plan_drawio_layout import plan_inventory  # noqa: E402


PARTICIPANTS = ["HMI", "Processing", "Cooling", "Heating"]
EVENTS = ["E1", "E2", "E3", "E4"]


def node(
    id_: str,
    label: str,
    *,
    kind: str = "activity_action",
    parent: str = "1",
    x: float | None = None,
    y: float | None = None,
    width: float | None = None,
    height: float | None = None,
    detail: str = "",
    column: int | None = None,
    order: int | None = None,
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "id": id_,
        "label": label,
        "detail": detail,
        "kind": kind,
        "role": kind,
        "styleRole": kind,
        "parent": parent,
    }
    if x is not None:
        item["x"] = x
    if y is not None:
        item["y"] = y
    if width is not None:
        item["width"] = width
    if height is not None:
        item["height"] = height
    if column is not None:
        item["column"] = column
    if order is not None:
        item["order"] = order
    return item


def manual_node(
    id_: str,
    label: str,
    *,
    kind: str,
    parent: str,
    x: float,
    y: float,
    width: float,
    height: float,
    detail: str = "",
) -> dict[str, Any]:
    return node(id_, label, kind=kind, parent=parent, x=x, y=y, width=width, height=height, detail=detail)


def edge(
    id_: str,
    source: str,
    target: str,
    *,
    label: str = "",
    kind: str = "control_flow",
    dashed: bool = False,
    cross_layer: bool = False,
    source_side: str | None = None,
    target_side: str | None = None,
    points: list[list[float]] | None = None,
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "id": id_,
        "source": source,
        "target": target,
        "label": label,
        "kind": kind,
        "styleRole": kind,
        "labelMode": "auto_graph_text",
    }
    if dashed:
        item["dashed"] = True
    if cross_layer:
        item["crossLayer"] = True
    if source_side:
        item["sourceSide"] = source_side
    if target_side:
        item["targetSide"] = target_side
    if points is not None:
        item["points"] = points
    return item


def lane(id_: str, label: str, *, height: float | None = None) -> dict[str, Any]:
    item: dict[str, Any] = {
        "id": id_,
        "label": label,
        "kind": "activity_partition",
        "role": "swimlane",
        "styleRole": "sequence",
        "startSize": 44,
    }
    if height is not None:
        item["height"] = height
    return item


def note(id_: str, text: str, x: float, y: float, width: float = 210, height: float = 70) -> dict[str, Any]:
    return {"id": id_, "text": text, "x": x, "y": y, "width": width, "height": height}


def matrix(id_: str, title: str, columns: list[str], rows: list[list[str]]) -> dict[str, Any]:
    return {
        "id": id_,
        "title": title,
        "columns": columns,
        "rows": rows,
        "render_policy": "matrix_only",
    }


def activity_page(page_id: str, name: str, *, prefix: str = "act") -> dict[str, Any]:
    lane_width = 240
    lanes = [
        {
            **lane(f"{page_id}-lane-{p.lower()}", p, height=520),
            "x": 60 + idx * 260,
            "y": 120,
            "width": lane_width,
        }
        for idx, p in enumerate(PARTICIPANTS)
    ]
    nodes = [
        manual_node(f"{prefix}-initial", "", kind="activity_initial", parent=f"{page_id}-lane-hmi", x=108, y=68, width=24, height=24),
        manual_node(f"{prefix}-receive-cmd", "Receive Command\n<<accept event>>", kind="accept_event_action", parent=f"{page_id}-lane-hmi", x=60, y=130, width=120, height=58),
        manual_node(f"{prefix}-send-request", "Send Setpoint\n<<send signal>>", kind="send_signal_action", parent=f"{page_id}-lane-hmi", x=60, y=230, width=120, height=58),
        manual_node(f"{prefix}-read-sensors", "Read Sensor Data", kind="activity_action", parent=f"{page_id}-lane-processing", x=60, y=110, width=120, height=58),
        manual_node(f"{prefix}-decision-mode", "Mode?", kind="activity_decision", parent=f"{page_id}-lane-processing", x=83, y=210, width=74, height=74),
        manual_node(f"{prefix}-fork", "", kind="activity_fork", parent=f"{page_id}-lane-processing", x=60, y=330, width=118, height=12),
        manual_node(f"{prefix}-cool", "Execute Cooling", kind="activity_action", parent=f"{page_id}-lane-cooling", x=62, y=286, width=120, height=58),
        manual_node(f"{prefix}-heat", "Execute Heating", kind="activity_action", parent=f"{page_id}-lane-heating", x=60, y=320, width=120, height=58),
        manual_node(f"{prefix}-flow-final", "x", kind="flow_final", parent=f"{page_id}-lane-cooling", x=60, y=245, width=26, height=26),
        manual_node(f"{prefix}-join", "", kind="activity_join", parent=f"{page_id}-lane-processing", x=60, y=405, width=118, height=12),
        manual_node(f"{prefix}-and-action", "Update Status\nAND inputs", kind="activity_action", parent=f"{page_id}-lane-processing", x=57, y=438, width=125, height=52),
        manual_node(f"{prefix}-activity-final", "", kind="activity_final", parent=f"{page_id}-lane-hmi", x=105, y=455, width=30, height=30),
    ]
    edges = [
        edge(f"{prefix}-e1", f"{prefix}-initial", f"{prefix}-receive-cmd", label="E1", source_side="bottom", target_side="top"),
        edge(f"{prefix}-e2", f"{prefix}-receive-cmd", f"{prefix}-send-request", label="E2", source_side="bottom", target_side="top"),
        edge(f"{prefix}-e3", f"{prefix}-send-request", f"{prefix}-read-sensors", label="E3", kind="signal_flow"),
        edge(f"{prefix}-e4", f"{prefix}-read-sensors", f"{prefix}-decision-mode", label="E4", source_side="bottom", target_side="top"),
        edge(f"{prefix}-guard-cool", f"{prefix}-decision-mode", f"{prefix}-fork", label="[cool]", source_side="bottom", target_side="top"),
        edge(f"{prefix}-guard-heat", f"{prefix}-decision-mode", f"{prefix}-heat", label="[heat]", source_side="right", target_side="left"),
        edge(f"{prefix}-fork-cool", f"{prefix}-fork", f"{prefix}-cool", source_side="right", target_side="left"),
        edge(f"{prefix}-cool-join", f"{prefix}-cool", f"{prefix}-join", source_side="left", target_side="right"),
        edge(f"{prefix}-heat-join", f"{prefix}-heat", f"{prefix}-join", source_side="left", target_side="right"),
        edge(f"{prefix}-cool-final", f"{prefix}-cool", f"{prefix}-flow-final", source_side="top", target_side="bottom"),
        edge(f"{prefix}-join-and", f"{prefix}-join", f"{prefix}-and-action", label="AND", source_side="bottom", target_side="top"),
        edge(f"{prefix}-done", f"{prefix}-and-action", f"{prefix}-activity-final", label="done", source_side="left", target_side="right"),
    ]
    return {
        "id": page_id,
        "name": name,
        "kind": "manual_canvas",
        "pagePreset": "a4_landscape",
        "containers": lanes,
        "nodes": nodes,
        "edges": edges,
        "notes": [
            note(f"{page_id}-token-note", "Token semantics:\nFork duplicates token\nJoin requires AND inputs", 820, 610, 245, 86),
            note(f"{page_id}-matrix-anchor", "B1 event IDs map to sequence/state evidence in matrices.md", 570, 610, 230, 80),
        ],
        "matrices": [
            matrix(
                f"{page_id}-token-matrix",
                "Activity token logic",
                ["Node", "Token rule", "Evidence"],
                [["Fork", "duplicate token", "E4 -> cool/heat"], ["Join", "AND logic", "token A + token B"], ["Decision", "exclusive guards", "[cool] / [heat]"]],
            )
        ],
        "legend": "UML Activity: initial/action/decision/fork/join/send/receive/flow-final/activity-final",
    }


def sequence_page() -> dict[str, Any]:
    lanes = [
        {**lane(f"02B-lane-{p.lower()}", p, height=500), "x": 60 + idx * 260, "y": 120, "width": 240}
        for idx, p in enumerate(PARTICIPANTS)
    ]
    nodes = [
        manual_node("seq-hmi", "HMI Lifeline", kind="sysml_block", parent="02B-lane-hmi", x=55, y=75, width=130, height=62),
        manual_node("seq-proc", "Processing Lifeline", kind="sysml_block", parent="02B-lane-processing", x=45, y=75, width=150, height=62),
        manual_node("seq-cooling", "Cooling Lifeline", kind="sysml_block", parent="02B-lane-cooling", x=55, y=75, width=130, height=62),
        manual_node("seq-heating", "Heating Lifeline", kind="sysml_block", parent="02B-lane-heating", x=55, y=75, width=130, height=62),
        manual_node("seq-hmi-event", "receive\nE1", kind="accept_event_action", parent="02B-lane-hmi", x=67, y=190, width=105, height=54),
        manual_node("seq-proc-decision", "mode?", kind="activity_decision", parent="02B-lane-processing", x=72, y=255, width=70, height=70),
        manual_node("seq-cool-signal", "cool cmd\nE3", kind="send_signal_action", parent="02B-lane-cooling", x=67, y=350, width=105, height=54),
        manual_node("seq-heat-signal", "heat cmd\nE4", kind="send_signal_action", parent="02B-lane-heating", x=67, y=350, width=105, height=54),
    ]
    edges = [
        edge("seq-e1", "seq-hmi-event", "seq-proc-decision", label="E1", kind="signal_flow"),
        edge(
            "seq-e2",
            "seq-proc-decision",
            "seq-cool-signal",
            label="E2",
            kind="signal_flow",
            source_side="top",
            target_side="left",
        ),
        edge("seq-e3", "seq-proc-decision", "seq-heat-signal", label="E3", kind="signal_flow", source_side="right", target_side="left"),
        edge("seq-l1", "seq-hmi", "seq-hmi-event", label="L1", kind="trace", dashed=True, source_side="bottom", target_side="top"),
        edge("seq-l2", "seq-proc", "seq-proc-decision", label="L2", kind="trace", dashed=True, source_side="bottom", target_side="top"),
    ]
    return {
        "id": "02B-sequence-lifelines",
        "name": "02B Sequence Lifelines with Message Events",
        "kind": "manual_canvas",
        "pagePreset": "a4_landscape",
        "containers": lanes,
        "nodes": nodes,
        "edges": edges,
        "notes": [note("02B-anchor", "Same participant set as 02A and 02C.\nMessage IDs trace to state triggers.", 770, 610, 285, 80)],
        "legend": "Sequence evidence: lifelines + message event IDs",
    }


def state_machine_page(page_id: str, owner: str) -> dict[str, Any]:
    nodes = [
        manual_node(f"{page_id}-initial", "", kind="state_initial", parent=f"{page_id}-frame", x=80, y=170, width=24, height=24),
        manual_node(f"{page_id}-idle", "Idle", kind="state", parent=f"{page_id}-frame", x=165, y=150, width=110, height=58),
        manual_node(f"{page_id}-active", "Active\nentry / execute", kind="state", parent=f"{page_id}-frame", x=335, y=145, width=135, height=70),
        manual_node(f"{page_id}-decision", "fault?", kind="activity_decision", parent=f"{page_id}-frame", x=540, y=145, width=72, height=72),
        manual_node(f"{page_id}-fault", "Fault", kind="state", parent=f"{page_id}-frame", x=720, y=90, width=120, height=58),
        manual_node(f"{page_id}-final", "", kind="state_final", parent=f"{page_id}-frame", x=745, y=305, width=30, height=30),
        manual_node(f"{page_id}-owner", f"<<block>>\n{owner}", kind="sysml_block", parent=f"{page_id}-frame", x=120, y=355, width=180, height=88),
        manual_node(f"{page_id}-port", "event port", kind="boundary_port", parent=f"{page_id}-frame", x=315, y=388, width=20, height=20),
    ]
    edges = [
        edge(f"{page_id}-e1", f"{page_id}-initial", f"{page_id}-idle", source_side="right", target_side="left"),
        edge(f"{page_id}-e2", f"{page_id}-idle", f"{page_id}-active", label="E1", source_side="right", target_side="left"),
        edge(f"{page_id}-e3", f"{page_id}-active", f"{page_id}-decision", label="E3", source_side="right", target_side="left"),
        edge(f"{page_id}-e4", f"{page_id}-decision", f"{page_id}-fault", label="F", source_side="right", target_side="left"),
        edge(f"{page_id}-e5", f"{page_id}-decision", f"{page_id}-final", label="D", source_side="bottom", target_side="top"),
        edge(f"{page_id}-alloc", f"{page_id}-owner", f"{page_id}-idle", kind="trace", dashed=True, source_side="top", target_side="bottom"),
    ]
    return {
        "id": page_id,
        "name": f"{page_id} {owner} State Machine",
        "kind": "manual_canvas",
        "pagePreset": "a4_landscape",
        "containers": [{"id": f"{page_id}-frame", "label": f"State machine: {owner}", "styleRole": "layer-service", "x": 70, "y": 120, "width": 940, "height": 480}],
        "nodes": nodes,
        "edges": edges,
        "notes": [
            note(f"{page_id}-anchor", "Triggers originate from item flows/messages.\nSee S1 trigger table.", 820, 620, 260, 80),
            note(f"{page_id}-owner-note", "owner allocation", 250, 560, 150, 48),
        ],
        "legend": "State machine: initial/state/decision/final + owner block",
    }


def ibd_page() -> dict[str, Any]:
    components = [
        ("ibd-hmi", "HMI\n<<block>>", 120, 190),
        ("ibd-proc", "Processing\n<<block>>", 390, 190),
        ("ibd-cooling", "Cooling\n<<block>>", 660, 110),
        ("ibd-heating", "Heating\n<<block>>", 660, 300),
    ]
    nodes = [node(id_, label, kind="sysml_block", x=x, y=y, width=160, height=105) for id_, label, x, y in components]
    for port_id, x, y in [
        ("ibd-hmi-out-port", 300, 235),
        ("ibd-proc-in-port", 360, 235),
        ("ibd-proc-cool-port", 575, 160),
        ("ibd-proc-heat-port", 575, 350),
        ("ibd-cool-in-port", 630, 160),
        ("ibd-heat-in-port", 630, 350),
    ]:
        nodes.append(node(port_id, "", kind="boundary_port", x=x, y=y, width=18, height=18))
    edges = [
        edge("ibd-flow-cmd", "ibd-hmi-out-port", "ibd-proc-in-port", label="IF1", kind="item_flow"),
        edge("ibd-flow-cool", "ibd-proc-cool-port", "ibd-cool-in-port", label="IF2", kind="item_flow"),
        edge("ibd-flow-heat", "ibd-proc-heat-port", "ibd-heat-in-port", label="IF3", kind="item_flow"),
    ]
    return {
        "id": "03A-central-subsystem-ibd",
        "name": "03A Central Subsystem IBD with Ports and Item Flows",
        "kind": "manual_canvas",
        "pagePreset": "a4_landscape",
        "containers": [{"id": "ibd-frame", "label": "Internal Block Diagram", "styleRole": "layer-data", "x": 70, "y": 120, "width": 940, "height": 480}],
        "nodes": [{**item, "parent": "ibd-frame"} for item in nodes],
        "edges": edges,
        "notes": [note("03A-anchor", "Ports are explicit green boundary nodes.\nItem flows trigger 03B-03E states.", 820, 620, 275, 86)],
        "matrices": [matrix("03A-port-matrix", "Port and item flow inventory", ["Flow", "Source", "Target"], [["IF1", "HMI.cmd", "Processing.in"], ["IF2", "Processing.cool", "Cooling.in"], ["IF3", "Processing.heat", "Heating.in"]])],
        "legend": "IBD: blocks + boundary ports + item flows",
    }


def layered_trace_page(page_id: str, name: str) -> dict[str, Any]:
    containers = [
        {"id": f"{page_id}-req", "label": "Needs / Requirements", "styleRole": "layer-ui", "height": 140},
        {"id": f"{page_id}-behavior", "label": "Functions / Behavior", "styleRole": "layer-service", "height": 150},
        {"id": f"{page_id}-blocks", "label": "Logical Verification", "styleRole": "layer-data", "height": 140},
    ]
    nodes = [
        node(f"{page_id}-sn1", "SN-1 Comfort", kind="sysml_block", parent=f"{page_id}-req", column=0),
        node(f"{page_id}-sr1", "SR-1 Temperature", kind="sysml_block", parent=f"{page_id}-req", column=1),
        node(f"{page_id}-sr2", "SR-2 Response", kind="sysml_block", parent=f"{page_id}-req", column=2),
        node(f"{page_id}-uc", "UC-1 Control Cabin", kind="activity_action", parent=f"{page_id}-behavior", column=0),
        node(f"{page_id}-act", "Activity 02A", kind="activity_action", parent=f"{page_id}-behavior", column=1),
        node(f"{page_id}-seq", "Sequence 02B", kind="send_signal_action", parent=f"{page_id}-behavior", column=2),
        node(f"{page_id}-state", "State Pack 03B-03E", kind="state", parent=f"{page_id}-behavior", column=3),
        node(f"{page_id}-ibd", "IBD 03A", kind="sysml_block", parent=f"{page_id}-blocks", column=0),
        node(f"{page_id}-param", "Parametric 05D", kind="constraint_block", parent=f"{page_id}-blocks", column=1),
        node(f"{page_id}-tc", "TC-003 Verify", kind="object_node", parent=f"{page_id}-blocks", column=2),
    ]
    edges = [
        edge(f"{page_id}-e1", f"{page_id}-sn1", f"{page_id}-sr1", label="T1", kind="trace", dashed=True),
        edge(f"{page_id}-e2", f"{page_id}-sr1", f"{page_id}-uc", label="T2"),
        edge(f"{page_id}-e3", f"{page_id}-uc", f"{page_id}-act", label="T3"),
        edge(f"{page_id}-e4", f"{page_id}-act", f"{page_id}-seq", label="T4"),
        edge(f"{page_id}-e5", f"{page_id}-seq", f"{page_id}-state", label="T5"),
        edge(f"{page_id}-e6", f"{page_id}-state", f"{page_id}-ibd", label="T6"),
        edge(f"{page_id}-e7", f"{page_id}-ibd", f"{page_id}-param", label="T7"),
        edge(f"{page_id}-e8", f"{page_id}-param", f"{page_id}-tc", label="T8"),
    ]
    return {
        "id": page_id,
        "name": name,
        "kind": "la_layered_components",
        "pagePreset": "a4_landscape",
        "containers": containers,
        "nodes": nodes,
        "edges": edges,
        "notes": [note(f"{page_id}-anchor", "Trace spine is rendered as anchors.\nFull coverage matrix stays in matrices.md.", 760, 610, 300, 86)],
        "matrices": [matrix(f"{page_id}-trace-matrix", "Traceability matrix", ["Need", "Req", "Behavior", "Block", "TC"], [["SN-1", "SR-1", "02A/02B/03B", "03A", "TC-003"]])],
        "legend": "Trace spine: need -> req -> behavior -> state -> block -> verification",
    }


def parametric_page() -> dict[str, Any]:
    containers = [
        {"id": "05D-structure", "label": "Structure Sources", "styleRole": "layer-ui", "height": 140},
        {"id": "05D-constraints", "label": "Constraint Blocks", "styleRole": "layer-service", "height": 155},
        {"id": "05D-verification", "label": "Verification Links", "styleRole": "layer-data", "height": 140},
    ]
    nodes = [
        node("05D-block-cooling", "<<block>> Cooling\nvalues: airflow", kind="sysml_block", parent="05D-structure", column=0),
        node("05D-port-air", "", kind="boundary_port", parent="05D-structure", column=1, width=32, height=32),
        node("05D-item-air", "IF2 Air Flow", kind="object_node", parent="05D-structure", column=2),
        node("05D-constraint-thermal", "<<constraint>>\nThermalBalance\n{heatIn=heatOut}", kind="constraint_block", parent="05D-constraints", column=0, width=165, height=88),
        node("05D-constraint-response", "<<constraint>>\nResponseTime\n{t < 2s}", kind="constraint_block", parent="05D-constraints", column=1, width=165, height=88),
        node("05D-moe-comfort", "MoE Comfort", kind="object_node", parent="05D-verification", column=0),
        node("05D-req-sr1", "SR-1 Temperature", kind="sysml_block", parent="05D-verification", column=1),
        node("05D-tc003", "TC-003 Balance Test", kind="object_node", parent="05D-verification", column=2),
    ]
    edges = [
        edge("05D-bind-1", "05D-block-cooling", "05D-constraint-thermal", label="B1", kind="binding_connector", dashed=True),
        edge("05D-bind-2", "05D-port-air", "05D-constraint-thermal", label="B2", kind="binding_connector", dashed=True),
        edge("05D-bind-3", "05D-item-air", "05D-constraint-response", label="B3", kind="binding_connector", dashed=True),
        edge("05D-trace-1", "05D-constraint-thermal", "05D-moe-comfort", label="P1"),
        edge("05D-trace-2", "05D-constraint-thermal", "05D-req-sr1", label="P2"),
        edge("05D-trace-3", "05D-constraint-response", "05D-tc003", label="P3"),
    ]
    return {
        "id": "05D-parametric-constraint-blocks",
        "name": "05D Parametric Constraint Blocks and Binding Connectors",
        "kind": "manual_canvas",
        "pagePreset": "a4_landscape",
        "containers": [
            {**containers[0], "x": 70, "y": 110, "width": 940, "height": 170},
            {**containers[1], "x": 70, "y": 315, "width": 940, "height": 180},
            {**containers[2], "x": 70, "y": 530, "width": 940, "height": 150},
        ],
        "nodes": [
            manual_node("05D-block-cooling", "<<block>> Cooling\nvalues: airflow", kind="sysml_block", parent="05D-structure", x=85, y=72, width=150, height=62),
            manual_node("05D-port-air", "", kind="boundary_port", parent="05D-structure", x=330, y=84, width=32, height=32),
            manual_node("05D-item-air", "IF2 Air Flow", kind="object_node", parent="05D-structure", x=520, y=76, width=130, height=54),
            manual_node("05D-constraint-thermal", "<<constraint>>\nThermalBalance\n{heatIn=heatOut}", kind="constraint_block", parent="05D-constraints", x=150, y=72, width=175, height=82),
            manual_node("05D-constraint-response", "<<constraint>>\nResponseTime\n{t < 2s}", kind="constraint_block", parent="05D-constraints", x=500, y=72, width=175, height=82),
            manual_node("05D-moe-comfort", "MoE Comfort", kind="object_node", parent="05D-verification", x=110, y=66, width=130, height=54),
            manual_node("05D-req-sr1", "SR-1 Temperature", kind="sysml_block", parent="05D-verification", x=385, y=66, width=145, height=54),
            manual_node("05D-tc003", "TC-003 Balance Test", kind="object_node", parent="05D-verification", x=660, y=66, width=145, height=54),
        ],
        "edges": edges,
        "notes": [note("05D-anchor", "No free parameters:\nstructure source -> constraint -> MoE/Req/TC", 760, 650, 320, 70)],
        "matrices": [
            matrix(
                "05D-param-matrix",
                "Structure parameter extraction",
                ["Key", "Source", "Parameter", "Constraint", "Forward"],
                [
                    ["B1/P1", "Cooling.airflow", "p_airflow", "ThermalBalance", "MoE Comfort"],
                    ["B2/P2", "air port", "p_port", "ThermalBalance", "SR-1"],
                    ["B3/P3", "IF2", "p_flow", "ResponseTime", "TC-003"],
                ],
            )
        ],
        "legend": {
            "text": "Parametric: constraint blocks + binding connectors",
            "x": 70,
            "y": 700,
            "width": 245,
            "height": 64,
        },
    }


def simple_chain_page(page_id: str, name: str, labels: list[str], *, style: str = "sysml_block") -> dict[str, Any]:
    nodes = [node(f"{page_id}-n{idx}", label, kind=style, x=95 + idx * 185, y=260, width=145, height=70) for idx, label in enumerate(labels)]
    edges = [edge(f"{page_id}-e{idx}", nodes[idx]["id"], nodes[idx + 1]["id"], label=f"T{idx + 1}") for idx in range(len(nodes) - 1)]
    return {
        "id": page_id,
        "name": name,
        "kind": "la_layered_components",
        "pagePreset": "a4_landscape",
        "containers": [{"id": f"{page_id}-frame", "label": name, "styleRole": "layer-ui", "height": 500}],
        "nodes": [{**item, "parent": f"{page_id}-frame"} for item in nodes],
        "edges": edges,
        "notes": [note(f"{page_id}-anchor", "Method anchor only.\nDetailed matrix is document evidence.", 780, 615, 280, 80)],
        "legend": "Method view anchor",
    }


def build_inventory() -> dict[str, Any]:
    pages = [
        simple_chain_page("01A-blackbox-requirements-context", "01A Black-box Requirements and Context", ["Stakeholder Need", "System Context", "External Actor", "Black-box Interface"]),
        simple_chain_page("01B-blackbox-usecase-behavior", "01B Black-box Use Case / Activity / Sequence / State", ["Use Case", "Activity", "Sequence", "State"], style="activity_action"),
        simple_chain_page("01C-whitebox-subsystem-behavior", "01C White-box Subsystem Behavior", ["Subsystem", "Allocated Activity", "Subsystem Sequence", "Subsystem State"]),
        simple_chain_page("01D-solution-logical-architecture", "01D Solution Logical Architecture", ["System Req", "Logical BDD", "Logical IBD", "Solution Behavior"]),
        layered_trace_page("01E-method-trace-spine", "01E Method Trace Spine"),
        activity_page("02A-activity-swimlanes", "02A Activity Swimlanes with Token Logic", prefix="02A"),
        sequence_page(),
        state_machine_page("02C-hmi-state-machine", "HMI"),
        state_machine_page("02C-processing-state-machine", "Processing"),
        simple_chain_page("02D-consistency-summary", "02D Behavior Triad Consistency Summary", ["4 Activity Lanes", "4 Sequence Lifelines", "4 State Machines", "B1 Contract"], style="object_node"),
        ibd_page(),
        state_machine_page("03B-hmi-state-machine", "HMI"),
        state_machine_page("03C-processing-state-machine", "Processing"),
        state_machine_page("03D-cooling-state-machine", "Cooling"),
        state_machine_page("03E-heating-state-machine", "Heating"),
        simple_chain_page("03F-trigger-source-summary", "03F Trigger Source Summary", ["IF1 Command", "IF2 Cool", "IF3 Heat", "State Triggers"], style="object_node"),
        layered_trace_page("04A-requirement-chain", "04A Requirement Chain"),
        layered_trace_page("04B-functional-structure", "04B Functional Structure"),
        activity_page("04C-functional-activity", "04C Functional Activity", prefix="04C"),
        layered_trace_page("04D-interaction-and-state", "04D Interaction and State Ownership"),
        ibd_page() | {"id": "04E-logical-architecture-ibd", "name": "04E Logical Architecture IBD"},
        layered_trace_page("04F-verification-trace-summary", "04F Verification Trace Summary"),
        simple_chain_page("05A-structure-bdd", "05A Structure BDD with Compartments", ["HMI\nvalues", "Processing\nports", "Cooling\nconstraints", "Heating\nvalues"]),
        ibd_page() | {"id": "05B-structure-ibd-ports", "name": "05B Structure IBD Ports and Item Flows"},
        simple_chain_page("05C-parameter-source-catalog", "05C Parameter Source Catalog Summary", ["value property", "port", "interface", "item flow"], style="object_node"),
        parametric_page(),
        simple_chain_page("05E-moe-requirement-verification-chain", "05E MoE Requirement Verification Chain", ["Parameter", "MoE", "Requirement", "Verification Case"], style="object_node"),
    ]
    return {"source": "magicgrid-bok-model-style-expanded-autograph", "pages": pages}


def build_design_brief() -> dict[str, Any]:
    return {
        "visualProfile": "engineering_formal",
        "pagePreset": "a4_landscape",
        "density": "balanced",
        "primaryReadingDirection": "left_to_right",
        "semanticFocus": "magicgrid_methodology_full_decomposition",
        "palette": "arcadia_light_semantic",
        "rails": {"title": True, "content": True, "noteRail": "bottom", "legendRail": "right"},
        "splitPolicy": {
            "maxNodes": 28,
            "maxEdges": 28,
            "maxSwimlanes": 5,
            "maxCrossLayerEdges": 14,
            "maxInlineEdgeLabelsPerCorridor": 2,
        },
        "pages": [],
    }


def build_methodology_contract() -> dict[str, Any]:
    return {
        "behavior_clusters": [
            {
                "id": "air-conditioning-whitebox-behavior",
                "scope": "methodology-split behavior triad",
                "participants": PARTICIPANTS,
                "activity": {"artifact": "02A-activity-swimlanes", "swimlanes": PARTICIPANTS, "flows": [{"id": event_id} for event_id in EVENTS]},
                "sequence": {"artifact": "02B-sequence-lifelines", "lifelines": PARTICIPANTS, "messages": [{"id": event_id} for event_id in EVENTS]},
                "state_machines": [{"owner": participant, "artifact": f"03{chr(66 + idx)}-{participant.lower()}-state-machine", "trigger_event_ids": EVENTS} for idx, participant in enumerate(PARTICIPANTS)],
            }
        ],
        "structure_parameters": [
            {"parameter_id": "p_latency", "source_kind": "value_property", "source_owner_id": "HMI", "source_id": "05D-block-cooling", "constraint_id": "ResponseTime", "forward_trace": {"kind": "moe", "id": "maxResponseTime"}},
            {"parameter_id": "p_temp", "source_kind": "item_flow", "source_owner_id": "Sensor", "source_id": "05D-item-air", "constraint_id": "ThermalBalance", "forward_trace": {"kind": "requirement", "id": "SR-1"}},
            {"parameter_id": "p_airflow", "source_kind": "port", "source_owner_id": "Cooling", "source_id": "05D-port-air", "constraint_id": "ThermalBalance", "forward_trace": {"kind": "verification_case", "id": "TC-003"}},
        ],
    }


def matrix_sections(page: dict[str, Any]) -> list[dict[str, Any]]:
    sections: list[dict[str, Any]] = []
    for key in ("tables", "matrices", "rules", "verificationRegions"):
        sections.extend(page.get(key, []))
    return sections


def markdown_table(columns: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join("---" for _ in columns) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(str(value) for value in row) + " |")
    return lines


def write_matrices(path: Path, inventory: dict[str, Any]) -> None:
    lines = [
        "# Expanded MagicGrid Methodology Matrices",
        "",
        "Dense matrix evidence stays in this document. Rendered SVG pages show compact anchors and model nodes only.",
        "",
    ]
    for page in inventory["pages"]:
        sections = matrix_sections(page)
        if not sections:
            continue
        lines.extend([f"## {page['name']}", ""])
        for section in sections:
            lines.extend([f"### {section.get('title', section['id'])}", "", f"- ID: `{section['id']}`", "- Render policy: `matrix_only`", ""])
            lines.extend(markdown_table([str(value) for value in section.get("columns", ["Evidence"])], section.get("rows", [])))
            lines.append("")
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def write_register(path: Path, inventory: dict[str, Any]) -> None:
    lines = [
        "# Expanded MagicGrid Methodology View Register",
        "",
        "| # | ID | View | SVG | Evidence |",
        "| --- | --- | --- | --- | --- |",
    ]
    for idx, page in enumerate(inventory["pages"]):
        lines.append(f"| {idx + 1} | `{page['id']}` | {page['name']} | `review-evidence/svgs/page{idx}.svg` | `matrices.md`, `magicgrid-methodology.json` |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run_checked(command: list[str], *, cwd: Path, env: dict[str, str] | None = None) -> None:
    proc = subprocess.run(command, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout).strip())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--backend", choices=["auto-graph"], default="auto-graph")
    parser.add_argument("--skip-solve", action="store_true", help="write inventory/layout evidence only")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    inventory = build_inventory()
    design_brief = build_design_brief()
    layout_plan = plan_inventory(inventory, design_brief)

    inventory_path = args.out_dir / "element-inventory.json"
    design_brief_path = args.out_dir / "diagram-design-brief.json"
    layout_plan_path = args.out_dir / "layout-plan.json"
    resolved_path = args.out_dir / "resolved-layout.json"
    write_json(inventory_path, inventory)
    write_json(design_brief_path, design_brief)
    write_json(layout_plan_path, layout_plan)
    write_json(args.out_dir / "magicgrid-methodology.json", build_methodology_contract())
    write_matrices(args.out_dir / "matrices.md", inventory)
    write_register(args.out_dir / "methodology-view-register.md", inventory)

    if not args.skip_solve:
        env = os.environ.copy()
        env.setdefault("DRAWIO_MBSE_AUTO_GRAPH_MODULE", "/home/zhangyangrui/my_programes/auto-graph/dist/index.js")
        run_checked(
            [
                sys.executable,
                str(SCRIPT_DIR / "generate_resolved_layout.py"),
                "--inventory",
                str(inventory_path),
                "--layout-plan",
                str(layout_plan_path),
                "--json-out",
                str(resolved_path),
                "--backend",
                args.backend,
                "--pretty",
            ],
            cwd=SKILL_DIR,
            env=env,
        )
        run_checked(
            [
                sys.executable,
                str(SCRIPT_DIR / "serialize_resolved_layout.py"),
                "--resolved-layout",
                str(resolved_path),
                "--drawio-out",
                str(args.out),
            ],
            cwd=SKILL_DIR,
            env=env,
        )
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
