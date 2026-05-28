#!/usr/bin/env python3
"""Build a complete MagicGrid Book of Knowledge methodology-split reference case through inventory -> layout plan -> draw.io XML."""

from __future__ import annotations

import argparse
import html
import json
import sys
import uuid
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parents[0]
ASSET_DIR = SKILL_DIR / "assets"
sys.path.insert(0, str(SCRIPT_DIR))

from plan_drawio_layout import plan_inventory  # noqa: E402


def load_asset(kind: str, name: str) -> str:
    return (ASSET_DIR / kind / name).read_text(encoding="utf-8")


def fill(text: str, **values: object) -> str:
    out = text
    for key, value in values.items():
        out = out.replace("{{" + key + "}}", str(value))
    return out


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def style_colors(role: str) -> tuple[str, str, str]:
    colors = {
        "actor": ("#DAE8FC", "#6c8ebf", "#1e40af"),
        "entity": ("#DAE8FC", "#6c8ebf", "#1e40af"),
        "capability": ("#D5E8D4", "#82b366", "#047857"),
        "function": ("#FFFFFF", "#82b366", "#047857"),
        "external_system": ("#F5F5F5", "#666666", "#333333"),
        "ui": ("#FFFFFF", "#6c8ebf", "#1e40af"),
        "service": ("#FFFFFF", "#d6b656", "#854d0e"),
        "data": ("#FFFFFF", "#666666", "#333333"),
        "sequence": ("#FFFFFF", "#d6b656", "#854d0e"),
    }
    return colors.get(role, colors["entity"])


def lane_colors(role: str) -> tuple[str, str]:
    colors = {
        "boundary": ("#D5E8D4", "#82b366"),
        "layer-ui": ("#DAE8FC", "#6c8ebf"),
        "layer-service": ("#FFF2CC", "#d6b656"),
        "layer-data": ("#F5F5F5", "#666666"),
        "sequence": ("#FFF2CC", "#d6b656"),
    }
    return colors.get(role, ("#F5F5F5", "#666666"))


def title_cell(page: dict[str, Any]) -> str:
    title = page["title"]
    return fill(
        load_asset("fragments", "title-cell.xml"),
        id=f"title-{uuid.uuid4().hex[:6]}",
        title=esc(title["text"]),
        x=title["x"],
        y=title["y"],
        width=title["width"],
        height=title["height"],
    )


def node_cell(item: dict[str, Any]) -> str:
    fill_color, stroke_color, font_color = style_colors(item.get("styleRole", item.get("role", "entity")))
    return fill(
        load_asset("fragments", "component-node.xml"),
        id=item["id"],
        name=esc(item["label"]),
        detail=esc(item.get("detail", "")),
        x=item["x"],
        y=item["y"],
        width=item["width"],
        height=item["height"],
        parent=item.get("parent", "1"),
        fillColor=fill_color,
        strokeColor=stroke_color,
        fontColor=font_color,
    )


def lane_cell(item: dict[str, Any]) -> str:
    fill_color, stroke_color = lane_colors(item.get("styleRole", item.get("role", "swimlane")))
    return fill(
        load_asset("fragments", "swimlane-layer.xml"),
        id=item["id"],
        label=esc(item["label"]),
        x=item["x"],
        y=item["y"],
        width=item["width"],
        height=item["height"],
        startSize=item.get("startSize", 44),
        parent="1",
        fillColor=fill_color,
        strokeColor=stroke_color,
        fontColor="#333333",
    )


def note_cell(item: dict[str, Any]) -> str:
    text = str(item["text"])
    simple = "<br>" not in text and len(text) <= 12
    align = item.get("align", "center" if simple else "left")
    spacing_left = item.get("spacingLeft", 0 if align == "center" else 20)
    return fill(
        load_asset("fragments", "edge-label-note.xml"),
        id=item["id"],
        label=esc(text),
        x=item["x"],
        y=item["y"],
        width=item["width"],
        height=item["height"],
        align=align,
        spacingLeft=spacing_left,
    )


def legend_cell(item: dict[str, Any] | None) -> str:
    if not item or not item.get("text"):
        return ""
    return fill(
        load_asset("fragments", "legend.xml"),
        id=f"legend-{uuid.uuid4().hex[:6]}",
        lines=esc(item["text"]),
        x=item["x"],
        y=item["y"],
        width=item["width"],
        height=item["height"],
    )


def evidence_rows(item: dict[str, Any]) -> list[list[str]]:
    rows = item.get("rows", [])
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
    if not out and item.get("text"):
        out.append([str(item["text"])])
    return out or [["", ""]]


def evidence_cell(item: dict[str, Any]) -> str:
    base = node_cell(
        {
            **item,
            "label": item.get("title") or item.get("label") or item["id"],
            "detail": item.get("text", ""),
            "styleRole": item.get("styleRole", item.get("role", "evidence")),
            "role": item.get("role", "evidence"),
        }
    )
    region_id = item["id"]
    width = float(item["width"])
    height = float(item["height"])
    title_h = min(28.0, max(22.0, height * 0.18))
    columns = item.get("columns", item.get("headers", [])) or ["Evidence", "Trace"]
    rows = evidence_rows(item)
    col_count = max(1, max(len(columns), *(len(row) for row in rows)))
    row_count = len(rows) + 1
    cell_w = width / col_count
    cell_h = max(18.0, (height - title_h) / row_count)
    cells: list[str] = [base]

    def table_part(cell_id: str, label: str, x: float, y: float, w: float, h: float, fill_color: str) -> str:
        return fill(
            load_asset("fragments", "component-node.xml"),
            id=cell_id,
            name=esc(label),
            detail="",
            x=round(x, 2),
            y=round(y, 2),
            width=round(w, 2),
            height=round(h, 2),
            parent=region_id,
            fillColor=fill_color,
            strokeColor="#CBD5E1",
            fontColor="#111827",
        )

    for col in range(col_count):
        label = str(columns[col]) if col < len(columns) else ""
        cells.append(table_part(f"{region_id}__h{col}", label, col * cell_w, title_h, cell_w, cell_h, "#EEF2FF"))
    for row_idx, row in enumerate(rows):
        for col in range(col_count):
            label = row[col] if col < len(row) else ""
            cells.append(table_part(f"{region_id}__r{row_idx}c{col}", label, col * cell_w, title_h + (row_idx + 1) * cell_h, cell_w, cell_h, "#FFFFFF"))
    return "\n".join(cells)


def edge_cell(item: dict[str, Any]) -> str:
    points = item.get("points", [])
    route = ""
    if points:
        route = "\n      <Array as=\"points\">" + "".join(f'\n        <mxPoint x="{x}" y="{y}"/>' for x, y in points) + "\n      </Array>\n    "
    style = "edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=blockThin;endFill=1;strokeWidth=2;jumpStyle=arc;"
    if item.get("dashed"):
        style += "dashed=1;endArrow=open;endFill=0;"
    return f'<mxCell id="{item["id"]}" parent="1" edge="1" source="{item["source"]}" target="{item["target"]}" style="{esc(style)}"><mxGeometry relative="1" as="geometry">{route}</mxGeometry></mxCell>'


def diagram_xml(page: dict[str, Any]) -> str:
    template_by_kind = {
        "oa_classification": "oa-classification.xml",
        "sa_context": "sa-context.xml",
        "la_layered_components": "la-layered-components.xml",
        "sequence_swimlane": "sequence-swimlane.xml",
    }
    containers = "\n".join(lane_cell(item) for item in page.get("containers", []))
    nodes = "\n".join(node_cell(item) for item in page.get("nodes", []))
    evidence = "\n".join(evidence_cell(item) for item in page.get("evidenceRegions", []))
    notes = "\n".join(note_cell(item) for item in page.get("notes", []))
    edges = "\n".join(edge_cell(item) for item in page.get("edges", []))
    legend = legend_cell(page.get("legend"))
    replacements = {
        "title": title_cell(page),
        "operationalEntities": nodes,
        "capabilityTree": "",
        "boundary": containers,
        "externalActors": nodes,
        "systemFunctions": "",
        "dataStores": "",
        "layers": containers,
        "components": nodes,
        "lanes": containers,
        "activitySteps": nodes,
        "edges": edges,
        "crossLayerEdges": edges,
        "messageEdges": edges,
        "evidenceRegions": evidence,
        "notes": notes,
        "externalizedLabels": notes,
        "guardsAndAlternates": notes,
        "routingGutters": "",
        "legend": legend,
        "diagramId": page["id"],
        "pageWidth": page["page"]["width"],
        "pageHeight": page["page"]["height"],
    }
    return fill(load_asset("templates", template_by_kind[page["kind"]]), **replacements)


def build_inventory() -> dict[str, Any]:
    return {
        "source": "magicgrid-bok-model-style",
        "pages": [
            {
                "id": "mg-method-chain",
                "name": "Page 1: MagicGrid Method Chain (BDD)",
                "kind": "oa_classification",
                "groups": [
                    {"id": "problem-black", "requiredPhysical": False, "required_physical": False},
                    {"id": "problem-white", "requiredPhysical": False, "required_physical": False},
                    {"id": "solution-domain", "requiredPhysical": False, "required_physical": False}
                ],
                "nodes": [
                    # Group: problem-black
                    {"id": "stakeholder-needs", "label": "用户需求 (Needs)", "detail": "Stakeholder Needs", "group": "problem-black", "role": "entity"},
                    {"id": "system-context", "label": "系统上下文 (Context)", "detail": "System Context", "group": "problem-black", "role": "entity"},
                    {"id": "black-usecases", "label": "黑盒用例 (Use Cases)", "detail": "Black Box Use Cases", "group": "problem-black", "role": "capability"},
                    {"id": "black-sequence", "label": "黑盒时序 (Sequence)", "detail": "Black Box Sequence", "group": "problem-black", "role": "capability"},
                    {"id": "black-state", "label": "黑盒状态 (State)", "detail": "Black Box State", "group": "problem-black", "role": "entity"},
                    # Group: problem-white
                    {"id": "functional-requirements", "label": "功能需求 (Reqs)", "detail": "Functional Requirements", "group": "problem-white", "role": "entity"},
                    {"id": "conceptual-subsystems", "label": "概念子系统 (Subsystems)", "detail": "Conceptual Subsystems", "group": "problem-white", "role": "entity"},
                    {"id": "allocated-activity", "label": "分配活动 (Activity)", "detail": "Allocated Activity", "group": "problem-white", "role": "capability"},
                    {"id": "subsystem-sequence", "label": "子系统时序 (Seq)", "detail": "Subsystem Sequence", "group": "problem-white", "role": "capability"},
                    {"id": "subsystem-states", "label": "子系统状态 (States)", "detail": "Subsystem States", "group": "problem-white", "role": "entity"},
                    {"id": "behavior-triad", "label": "行为三联 (Triad)", "detail": "Behavior Triad", "group": "problem-white", "role": "entity", "height": 90},
                    # Group: solution-domain
                    {"id": "system-requirements", "label": "系统需求 (SysReqs)", "detail": "System Requirements", "group": "solution-domain", "role": "entity"},
                    {"id": "logical-architecture", "label": "逻辑架构 (Arch)", "detail": "Logical Architecture", "group": "solution-domain", "role": "entity"},
                    {"id": "solution-activity", "label": "方案活动 (Activity)", "detail": "Solution Activity", "group": "solution-domain", "role": "capability"},
                    {"id": "component-sequence", "label": "组件时序 (Seq)", "detail": "Component Sequence", "group": "solution-domain", "role": "capability"},
                    {"id": "component-states", "label": "组件状态 (States)", "detail": "Component States", "group": "solution-domain", "role": "entity"},
                    {"id": "traceability-spine", "label": "追踪脊柱 (Spine)", "detail": "Traceability Spine", "group": "solution-domain", "role": "entity", "height": 110},
                ],
                "notes": [
                    {"id": "chain-note", "text": "说明: 本页面建立从问题定义 to 系统解决方案的经典 MagicGrid 方法学主线追溯。", "row": 0, "width": 200, "height": 78},
                    {"id": "method-anchor", "text": "M1 方法证据<br>完整矩阵见 matrices.md", "row": 1, "width": 190, "height": 70}
                ],
                "matrices": [
                    {
                        "id": "method-chain-map",
                        "title": "方法证据索引",
                        "columns": ["阶段", "证据", "闭环"],
                        "rows": [
                            ["问题黑盒", "Needs / Context / Use Case", "SN -> FR"],
                            ["问题白盒", "Activity / Seq / State", "行为三联"],
                            ["方案域", "Req / BDD / IBD", "验证闭环"],
                        ],
                        "render_policy": "matrix_only",
                        "height": 150,
                    }
                ],
                "rules": [
                    {
                        "id": "method-chain-rules",
                        "title": "追踪规则",
                        "columns": ["规则", "检查"],
                        "rows": [
                            ["需求", "先于结构"],
                            ["行为", "三图一致"],
                            ["架构", "可验证"],
                        ],
                        "render_policy": "matrix_only",
                        "height": 128,
                    }
                ],
                "edges": [
                    {"id": "e-sn-fr", "source": "stakeholder-needs", "target": "functional-requirements", "labelMode": "external_note"},
                    {"id": "e-fr-sr", "source": "functional-requirements", "target": "system-requirements", "labelMode": "external_note"},
                    {"id": "e-sc-cs", "source": "system-context", "target": "conceptual-subsystems", "labelMode": "external_note"},
                    {"id": "e-cs-la", "source": "conceptual-subsystems", "target": "logical-architecture", "labelMode": "external_note"},
                    {"id": "e-bu-aa", "source": "black-usecases", "target": "allocated-activity", "labelMode": "external_note"},
                    {"id": "e-aa-sa", "source": "allocated-activity", "target": "solution-activity", "labelMode": "external_note"},
                    {"id": "e-bs-ss", "source": "black-sequence", "target": "subsystem-sequence", "labelMode": "external_note"},
                    {"id": "e-ss-cs", "source": "subsystem-sequence", "target": "component-sequence", "labelMode": "external_note"},
                    {"id": "e-bst-sst", "source": "black-state", "target": "subsystem-states", "labelMode": "external_note"},
                    {"id": "e-sst-cst", "source": "subsystem-states", "target": "component-states", "labelMode": "external_note"},
                    {"id": "e-aa-bt", "source": "allocated-activity", "target": "behavior-triad", "labelMode": "external_note", "points": [[540, 340.4], [540, 657]], "sourceAnchor": {"x": 1, "y": 0.2}, "targetAnchor": {"x": 1, "y": 0.3}},
                    {"id": "e-ss-bt", "source": "subsystem-sequence", "target": "behavior-triad", "labelMode": "external_note", "points": [[530, 440.4], [530, 693]], "sourceAnchor": {"x": 1, "y": 0.2}, "targetAnchor": {"x": 1, "y": 0.7}},
                    {"id": "e-sst-bt", "source": "subsystem-states", "target": "behavior-triad", "labelMode": "external_note"},
                    {"id": "e-sn-ts", "source": "stakeholder-needs", "target": "traceability-spine", "labelMode": "external_note", "points": [[30, 171.6], [30, 760], [628, 760]], "sourceAnchor": {"x": 0, "y": 0.8}, "targetAnchor": {"x": 0.2, "y": 1}},
                    {"id": "e-sr-ts", "source": "system-requirements", "target": "traceability-spine", "labelMode": "external_note", "points": [[770, 156], [770, 663]], "sourceAnchor": {"x": 0.5, "y": 1}, "targetAnchor": {"x": 1, "y": 0.3}},
                    {"id": "e-la-ts", "source": "logical-architecture", "target": "traceability-spine", "labelMode": "external_note", "points": [[770, 256], [770, 707]], "sourceAnchor": {"x": 0.5, "y": 1}, "targetAnchor": {"x": 1, "y": 0.7}},
                    {"id": "e-bt-ts", "source": "behavior-triad", "target": "traceability-spine", "labelMode": "external_note"},
                ],
                "legend": "蓝色=问题定义/输入<br>绿色=活动与架构分配",
            },
            {
                "id": "mg-behavior-triad",
                "name": "Page 2: Behavior Triad Consistency (IBD)",
                "kind": "sequence_swimlane",
                "lanes": [
                    {"id": "lane-hmi", "label": "HMI生命线 / HMI Realm", "styleRole": "sequence"},
                    {"id": "lane-proc", "label": "处理器生命线 / Processor", "styleRole": "sequence"},
                    {"id": "lane-thermal", "label": "温控执行器生命线 / Thermal", "styleRole": "sequence"},
                    {"id": "lane-env", "label": "环境交互模块 / Environment", "styleRole": "sequence"},
                ],
                "nodes": [
                    {"id": "hmi-lifeline", "label": "HMI交互中心", "detail": "HMI Lifeline", "parent": "lane-hmi", "role": "actor", "styleRole": "actor", "order": 1},
                    {"id": "hmi-activity", "label": "HMI指令发送", "detail": "Activity", "parent": "lane-hmi", "role": "function", "order": 2},
                    {"id": "proc-lifeline", "label": "处理器核心", "detail": "Processor", "parent": "lane-proc", "role": "actor", "styleRole": "actor", "order": 1},
                    {"id": "proc-activity", "label": "核心分发活动", "detail": "Activity", "parent": "lane-proc", "role": "function", "order": 2},
                    {"id": "thermal-lifeline", "label": "温控执行组件", "detail": "Thermal Driver", "parent": "lane-thermal", "role": "actor", "styleRole": "actor", "order": 1},
                    {"id": "cooling-activity", "label": "制冷执行活动", "detail": "Activity", "parent": "lane-thermal", "role": "function", "order": 2},
                    {"id": "heating-activity", "label": "制热执行活动", "detail": "Activity", "parent": "lane-thermal", "role": "function", "order": 3},
                    {"id": "env-interaction", "label": "环境反馈组件", "detail": "External Sensor", "parent": "lane-env", "role": "external_system", "order": 1},
                ],
                "edges": [
                    {"id": "e-hmi-proc-act", "source": "hmi-activity", "target": "proc-activity", "labelMode": "external_note"},
                    {"id": "e-proc-cool-act", "source": "proc-activity", "target": "cooling-activity", "labelMode": "external_note"},
                    {"id": "e-proc-heat-act", "source": "proc-activity", "target": "heating-activity", "labelMode": "external_note"},
                    {"id": "e-hmi-proc-life", "source": "hmi-lifeline", "target": "proc-lifeline", "labelMode": "external_note"},
                    {"id": "e-proc-therm-life", "source": "proc-lifeline", "target": "thermal-lifeline", "labelMode": "external_note"},
                    {"id": "e-hmi-trace", "source": "hmi-lifeline", "target": "hmi-activity", "dashed": True, "labelMode": "external_note"},
                    {"id": "e-proc-trace", "source": "proc-lifeline", "target": "proc-activity", "dashed": True, "labelMode": "external_note"},
                    {"id": "e-cool-trace", "source": "thermal-lifeline", "target": "cooling-activity", "dashed": True, "labelMode": "external_note"},
                    {"id": "e-heat-trace", "source": "thermal-lifeline", "target": "heating-activity", "dashed": True, "labelMode": "external_note"},
                    {"id": "e-cool-env", "source": "cooling-activity", "target": "env-interaction", "labelMode": "external_note"},
                    {"id": "e-heat-env", "source": "heating-activity", "target": "env-interaction", "labelMode": "external_note"},
                ],
                "notes": [
                    {"id": "bt-labels", "text": "E1 输入指令<br>E2 时序交互<br>E3 一致性分配<br>E4 逻辑验证", "x": 780, "y": 120, "width": 140, "height": 110},
                    {"id": "bt-method-anchor", "text": "B1 三联一致性<br>同一参与者集合", "x": 610, "y": 500, "width": 160, "height": 70}
                ],
                "matrices": [
                    {
                        "id": "behavior-triad-matrix",
                        "title": "参与者一致性矩阵",
                        "columns": ["Subsystem", "Activity", "Sequence", "State"],
                        "rows": [
                            ["HMI", "✓", "✓", "✓"],
                            ["Processor", "✓", "✓", "✓"],
                            ["Thermal", "✓", "✓", "✓"],
                            ["Environment", "✓", "✓", "N/A"],
                        ],
                        "render_policy": "matrix_only",
                        "height": 150,
                    }
                ],
                "rules": [
                    {
                        "id": "behavior-triad-rules",
                        "title": "一致性规则",
                        "columns": ["Gate", "Rule"],
                        "rows": [
                            ["Set", "activity = sequence = state"],
                            ["Event", "message traces trigger"],
                            ["Owner", "one state owner"],
                        ],
                        "render_policy": "matrix_only",
                        "height": 128,
                    }
                ],
                "legend": "行为三联验证: Swimlanes 数量必须等于 Lifelines 数量",
            },
            {
                "id": "mg-state-pack",
                "name": "Page 3: Subsystem State Pack (SM)",
                "kind": "sequence_swimlane",
                "lanes": [
                    {"id": "lane-operator", "label": "人工操作生命线 / Operator", "styleRole": "sequence"},
                    {"id": "lane-hmi", "label": "人机交互生命线 / HMI Panel", "styleRole": "sequence"},
                    {"id": "lane-ctrl", "label": "中央控制生命线 / Controller", "styleRole": "sequence"},
                    {"id": "lane-data", "label": "云端数据生命线 / Cloud Storage", "styleRole": "sequence"},
                ],
                "nodes": [
                    {"id": "operator-trigger", "label": "人工操作系统", "detail": "Operator UI", "parent": "lane-operator", "role": "actor", "styleRole": "actor", "order": 1},
                    {"id": "sys-monitor", "label": "系统监控终端", "detail": "Terminal", "parent": "lane-operator", "role": "actor", "styleRole": "actor", "order": 3},
                    {"id": "hmi-state", "label": "显示面板状态机", "detail": "State Machine", "parent": "lane-hmi", "role": "function", "order": 1},
                    {"id": "hmi-block", "label": "人机交互组件", "detail": "HMI Panel", "parent": "lane-hmi", "role": "function", "order": 2},
                    {"id": "ctrl-state", "label": "主控机状态机", "detail": "State Machine", "parent": "lane-ctrl", "role": "function", "order": 1},
                    {"id": "ctrl-block", "label": "中央控制器组件", "detail": "Controller", "parent": "lane-ctrl", "role": "function", "order": 2},
                    {"id": "data-lake", "label": "云端数据中心", "detail": "Cloud Storage", "parent": "lane-data", "role": "external_system", "order": 1},
                ],
                "edges": [
                    {"id": "e-op-hmi-block", "source": "operator-trigger", "target": "hmi-block", "labelMode": "external_note"},
                    {"id": "e-op-hmi-state", "source": "operator-trigger", "target": "hmi-state", "labelMode": "external_note"},
                    {"id": "e-ctrl-hmi-block", "source": "ctrl-block", "target": "hmi-block", "labelMode": "external_note"},
                    {"id": "e-ctrl-hmi-state", "source": "ctrl-state", "target": "hmi-state", "labelMode": "external_note"},
                    {"id": "e-ctrl-alloc", "source": "ctrl-state", "target": "ctrl-block", "dashed": True, "labelMode": "external_note"},
                    {"id": "e-hmi-alloc", "source": "hmi-state", "target": "hmi-block", "dashed": True, "labelMode": "external_note"},
                    {"id": "e-ctrl-lake", "source": "ctrl-block", "target": "data-lake", "labelMode": "external_note"},
                    {"id": "e-mon-ctrl", "source": "sys-monitor", "target": "ctrl-block", "labelMode": "external_note", "points": [[575, 433.5], [575, 313.5]]},
                ],
                "notes": [
                    {"id": "sp-labels", "text": "说明: 建立并分配主控机与显示面板组件的状态机绑定关系。", "x": 780, "y": 120, "width": 140, "height": 110},
                    {"id": "sp-method-anchor", "text": "S1 状态机归属<br>触发来源见文档", "x": 610, "y": 500, "width": 160, "height": 70}
                ],
                "matrices": [
                    {
                        "id": "state-owner-matrix",
                        "title": "状态机归属矩阵",
                        "columns": ["Block", "State Machine", "Trigger"],
                        "rows": [
                            ["HMI Panel", "Display SM", "Operator / Ctrl"],
                            ["Controller", "Controller SM", "Monitor / HMI"],
                            ["Cloud", "Storage State", "Data event"],
                        ],
                        "render_policy": "matrix_only",
                        "height": 132,
                    }
                ],
                "verificationRegions": [
                    {
                        "id": "state-trigger-checks",
                        "title": "触发来源验证",
                        "columns": ["Check", "Evidence"],
                        "rows": [
                            ["External trigger", "operator + monitor"],
                            ["Allocation", "SM -> block"],
                            ["Interface", "control/data edge"],
                        ],
                        "render_policy": "matrix_only",
                        "height": 132,
                    }
                ],
                "legend": "状态包验证: 确认物理组件与其内部状态机的对应关系",
            },
            {
                "id": "mg-traceability-spine",
                "name": "Page 4: Traceability Spine (SD)",
                "kind": "la_layered_components",
                "containers": [
                    {"id": "la-req", "label": "需求层 Requirements", "styleRole": "layer-ui", "height": 140},
                    {"id": "la-behavior", "label": "行为层 Behaviors", "styleRole": "layer-service", "height": 150},
                    {"id": "la-blocks", "label": "物理层 Blocks", "styleRole": "layer-data", "height": 140},
                ],
                "nodes": [
                    # Layer 1
                    {"id": "sp-need-1", "label": "用户核心需求 (SN-001)", "detail": "User Need", "parent": "la-req", "styleRole": "ui", "column": 0, "x": 12},
                    {"id": "sp-need-2", "label": "高可用吞吐需求 (SN-002)", "detail": "Throughput Need", "parent": "la-req", "styleRole": "ui", "column": 1},
                    {"id": "sp-req-1", "label": "时延约束指标 (SR-101)", "detail": "Latency Spec", "parent": "la-req", "styleRole": "ui", "column": 2},
                    {"id": "sp-req-2", "label": "并发保障指标 (SR-102)", "detail": "Concurrency Spec", "parent": "la-req", "styleRole": "ui", "column": 3},
                    # Layer 2
                    {"id": "sp-act-1", "label": "实时数据流分发", "detail": "Kafka Dispatch", "parent": "la-behavior", "styleRole": "service", "column": 0, "x": 12},
                    {"id": "sp-act-2", "label": "流式计算与清洗", "detail": "Flink Stream", "parent": "la-behavior", "styleRole": "service", "column": 1},
                    {"id": "sp-act-3", "label": "数据持久化归档", "detail": "Store Database", "parent": "la-behavior", "styleRole": "service", "column": 2},
                    {"id": "sp-act-4", "label": "异常报警触发器", "detail": "Alert Processor", "parent": "la-behavior", "styleRole": "service", "column": 3},
                    # Layer 3
                    {"id": "sp-node-1", "label": "数据输入网关", "detail": "Edge Server", "parent": "la-blocks", "styleRole": "data", "column": 0, "x": 12},
                    {"id": "sp-node-2", "label": "流式解算集群", "detail": "Computing Node", "parent": "la-blocks", "styleRole": "data", "column": 1},
                    {"id": "sp-node-3", "label": "分布式数据库", "detail": "HBase Cluster", "parent": "la-blocks", "styleRole": "data", "column": 2},
                    {"id": "sp-node-4", "label": "物理报警蜂鸣器", "detail": "Alert Device", "parent": "la-blocks", "styleRole": "data", "column": 3},
                ],
                "edges": [
                    {"id": "e-sn1-act1", "source": "sp-need-1", "target": "sp-act-1", "crossLayer": True},
                    {"id": "e-sn2-act2", "source": "sp-need-2", "target": "sp-act-2", "crossLayer": True},
                    {"id": "e-sr1-act3", "source": "sp-req-1", "target": "sp-act-3", "crossLayer": True},
                    {"id": "e-sr2-act4", "source": "sp-req-2", "target": "sp-act-4", "crossLayer": True},
                    {"id": "e-act1-node1", "source": "sp-act-1", "target": "sp-node-1", "crossLayer": True},
                    {"id": "e-act2-node2", "source": "sp-act-2", "target": "sp-node-2", "crossLayer": True},
                    {"id": "e-act3-node3", "source": "sp-act-3", "target": "sp-node-3", "crossLayer": True},
                    {"id": "e-act4-node4", "source": "sp-act-4", "target": "sp-node-4", "crossLayer": True},
                ],
                "notes": [
                    {"id": "tr-labels", "text": "追踪脊柱: SN -> SR -> Function -> Behavior -> Block。完整追踪矩阵见 matrices.md。", "x": 520, "y": 590, "width": 260, "height": 90},
                    {"id": "tr-method-anchor", "text": "T1 追踪闭环<br>矩阵: SN/SR/F/TC", "x": 520, "y": 690, "width": 220, "height": 70}
                ],
                "matrices": [
                    {
                        "id": "sn-sr-matrix",
                        "title": "SN -> SR 覆盖矩阵",
                        "columns": ["Need", "SR-101", "SR-102", "SR-103"],
                        "rows": [
                            ["SN-001", "✓", "✓", ""],
                            ["SN-002", "", "✓", "✓"],
                            ["SN-003", "✓", "", "✓"],
                        ],
                        "render_policy": "matrix_only",
                        "height": 132,
                    },
                    {
                        "id": "sr-function-matrix",
                        "title": "SR -> Function 分配",
                        "columns": ["Req", "F1", "F2", "F3", "F4"],
                        "rows": [
                            ["SR-101", "✓", "✓", "", ""],
                            ["SR-102", "", "✓", "✓", ""],
                            ["SR-103", "", "", "✓", "✓"],
                        ],
                        "render_policy": "matrix_only",
                        "height": 132,
                    },
                    {
                        "id": "behavior-consistency-matrix",
                        "title": "行为一致性矩阵",
                        "columns": ["Event", "Activity", "Seq", "State"],
                        "rows": [
                            ["E1", "✓", "✓", "✓"],
                            ["E2", "✓", "✓", "✓"],
                            ["E3", "✓", "✓", "✓"],
                        ],
                        "render_policy": "matrix_only",
                        "height": 132,
                    },
                ],
                "verificationRegions": [
                    {
                        "id": "verification-case-matrix",
                        "title": "验证用例矩阵",
                        "columns": ["TC", "Req", "Behavior", "Block"],
                        "rows": [
                            ["TC-001", "✓", "✓", "✓"],
                            ["TC-002", "✓", "✓", ""],
                            ["TC-003", "", "✓", "✓"],
                        ],
                        "render_policy": "matrix_only",
                        "height": 132,
                    }
                ],
                "rules": [
                    {
                        "id": "trace-rules",
                        "title": "追踪闭环规则",
                        "columns": ["Rule", "Meaning"],
                        "rows": [
                            ["No orphan req", "每条需求有功能"],
                            ["No unverified behavior", "每个行为有 TC"],
                            ["No unrealized block", "每个 block 有来源"],
                        ],
                        "render_policy": "matrix_only",
                        "height": 132,
                    }
                ],
                "legend": "追踪脊柱: 建立从高层需求到低层物理节点的强映射链路",
            },
            {
                "id": "mg-parameter-extraction",
                "name": "Page 5: Structure Parameter Extraction (Parametric)",
                "kind": "la_layered_components",
                "containers": [
                    {"id": "pa-struct", "label": "结构层 Structure", "styleRole": "layer-ui", "height": 140},
                    {"id": "pa-params", "label": "约束层 Constraints", "styleRole": "layer-service", "height": 150},
                    {"id": "pa-moes", "label": "效能层 MoEs", "styleRole": "layer-data", "height": 140},
                ],
                "nodes": [
                    # Layer 1
                    {"id": "pa-block-1", "label": "分布式解算服务器", "detail": "Compute Server", "parent": "pa-struct", "styleRole": "ui", "column": 0, "x": 12},
                    {"id": "pa-block-2", "label": "千兆低时延网络", "detail": "1G Ethernet", "parent": "pa-struct", "styleRole": "ui", "column": 1},
                    {"id": "pa-block-3", "label": "高冗余存储阵列", "detail": "RAID Storage", "parent": "pa-struct", "styleRole": "ui", "column": 2},
                    {"id": "pa-block-4", "label": "备用电源供给器", "detail": "Backup Power", "parent": "pa-struct", "styleRole": "ui", "column": 3},
                    # Layer 2
                    {"id": "pa-const-1", "label": "计算吞吐约束方程", "detail": "Throughput Eq", "parent": "pa-params", "styleRole": "service", "column": 0, "x": 12},
                    {"id": "pa-const-2", "label": "排队传输时延方程", "detail": "Queueing Latency", "parent": "pa-params", "styleRole": "service", "column": 1},
                    {"id": "pa-const-3", "label": "IO并发读写约束", "detail": "IOPS Constraint", "parent": "pa-params", "styleRole": "service", "column": 2},
                    {"id": "pa-const-4", "label": "功耗负载估算方程", "detail": "Power Calculation", "parent": "pa-params", "styleRole": "service", "column": 3},
                    # Layer 3
                    {"id": "pa-moe-1", "label": "数据吞吐量 MoE", "detail": "Throughput MoE", "parent": "pa-moes", "styleRole": "data", "column": 0, "x": 12},
                    {"id": "pa-moe-2", "label": "全链路时延 MoE", "detail": "Latency MoE", "parent": "pa-moes", "styleRole": "data", "column": 1},
                    {"id": "pa-moe-3", "label": "存储可靠性 MoE", "detail": "Reliability MoE", "parent": "pa-moes", "styleRole": "data", "column": 2},
                    {"id": "pa-moe-4", "label": "能耗效率 MoE", "detail": "Power MoE", "parent": "pa-moes", "styleRole": "data", "column": 3},
                ],
                "edges": [
                    {"id": "e-b1-c1", "source": "pa-block-1", "target": "pa-const-1", "crossLayer": True},
                    {"id": "e-b2-c2", "source": "pa-block-2", "target": "pa-const-2", "crossLayer": True},
                    {"id": "e-b3-c3", "source": "pa-block-3", "target": "pa-const-3", "crossLayer": True},
                    {"id": "e-b4-c4", "source": "pa-block-4", "target": "pa-const-4", "crossLayer": True},
                    {"id": "e-c1-m1", "source": "pa-const-1", "target": "pa-moe-1", "crossLayer": True},
                    {"id": "e-c2-m2", "source": "pa-const-2", "target": "pa-moe-2", "crossLayer": True},
                    {"id": "e-c3-m3", "source": "pa-const-3", "target": "pa-moe-3", "crossLayer": True},
                    {"id": "e-c4-m4", "source": "pa-const-4", "target": "pa-moe-4", "crossLayer": True},
                    {"id": "e-b1-b2", "source": "pa-block-1", "target": "pa-block-2"},
                    {"id": "e-c1-c2", "source": "pa-const-1", "target": "pa-const-2"},
                ],
                "notes": [
                    {"id": "pe-labels", "text": "参数化提取: 结构属性/端口/item flow -> constraint parameter -> MoE/Req/TC。", "x": 520, "y": 590, "width": 260, "height": 90},
                    {"id": "pe-method-anchor", "text": "P1 参数闭环<br>完整表见 matrices.md", "x": 520, "y": 690, "width": 220, "height": 70}
                ],
                "tables": [
                    {
                        "id": "structure-parameter-table",
                        "title": "结构到参数提取",
                        "columns": ["Source", "Value / Port", "Parameter"],
                        "rows": [
                            ["Compute Server", "cpuLoad", "throughput"],
                            ["Ethernet", "port.latency", "delay"],
                            ["RAID Storage", "iops", "reliability"],
                            ["Power", "watt", "efficiency"],
                        ],
                        "render_policy": "matrix_only",
                        "height": 150,
                    }
                ],
                "matrices": [
                    {
                        "id": "parameter-moe-matrix",
                        "title": "参数 -> MoE -> 验证",
                        "columns": ["Param", "MoE", "Req", "TC"],
                        "rows": [
                            ["throughput", "吞吐量", "SR-101", "TC-01"],
                            ["delay", "时延", "SR-102", "TC-02"],
                            ["reliability", "可靠性", "SR-103", "TC-03"],
                            ["efficiency", "能耗", "SR-104", "TC-04"],
                        ],
                        "render_policy": "matrix_only",
                        "height": 150,
                    }
                ],
                "rules": [
                    {
                        "id": "parameter-rules",
                        "title": "禁忌与约束",
                        "columns": ["Rule", "Check"],
                        "rows": [
                            ["No free param", "参数必须有结构来源"],
                            ["No dead MoE", "MoE 必须有验证"],
                            ["No hidden evidence", "图中保留锚点"],
                        ],
                        "render_policy": "matrix_only",
                        "height": 132,
                    }
                ],
                "legend": "参数化提取: 物理结构导出技术参数并流经估算公式完成效能闭环",
            },
        ],
    }


def build_drawio(plan: dict[str, Any]) -> str:
    return "<mxfile host=\"asset-reference\" version=\"26.2.2\">\n" + "\n".join(diagram_xml(page) for page in plan["pages"]) + "\n</mxfile>\n"


def matrix_sections(page: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    sections: list[tuple[str, dict[str, Any]]] = []
    for key, label in (
        ("tables", "Table"),
        ("matrices", "Matrix"),
        ("rules", "Rule"),
        ("verificationRegions", "Verification"),
    ):
        for item in page.get(key, []):
            sections.append((label, item))
    return sections


def markdown_table(columns: list[str], rows: list[list[str]]) -> list[str]:
    if not columns:
        columns = ["Evidence", "Trace"]
    width = max(len(columns), *(len(row) for row in rows)) if rows else len(columns)
    normalized_columns = [str(columns[idx]) if idx < len(columns) else "" for idx in range(width)]
    lines = [
        "| " + " | ".join(normalized_columns) + " |",
        "| " + " | ".join("---" for _ in normalized_columns) + " |",
    ]
    for row in rows:
        normalized_row = [str(row[idx]) if idx < len(row) else "" for idx in range(width)]
        lines.append("| " + " | ".join(normalized_row) + " |")
    return lines


def build_matrices_markdown(inventory: dict[str, Any]) -> str:
    lines = [
        "# MagicGrid Methodology Matrices",
        "",
        "This document holds matrix/table/rule evidence that is intentionally not rendered as dense text inside the diagrams.",
        "Diagram pages keep compact anchors such as M1, B1, S1, T1, and P1; the complete rows remain here for review and traceability.",
        "",
    ]
    for page in inventory["pages"]:
        sections = matrix_sections(page)
        if not sections:
            continue
        lines.extend([f"## {page['name']}", ""])
        for kind, item in sections:
            title = item.get("title", item.get("label", item["id"]))
            render_policy = item.get("render_policy", item.get("renderPolicy", "required"))
            lines.extend([f"### {title}", "", f"- Type: `{kind}`", f"- ID: `{item['id']}`", f"- Render policy: `{render_policy}`", ""])
            rows = evidence_rows(item)
            lines.extend(markdown_table([str(value) for value in item.get("columns", item.get("headers", []))], rows))
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build_view_register_markdown(inventory: dict[str, Any]) -> str:
    rows = [
        ["01A", "Method Chain", "black-box requirements/context", "rendered summary", "SN/FR tables in matrices.md"],
        ["01B", "Method Chain", "black-box use case/activity/sequence/state", "model split required", "behavior evidence"],
        ["01C", "Method Chain", "white-box subsystem behavior", "rendered summary", "behavior triad evidence"],
        ["01D", "Method Chain", "solution logical architecture", "rendered summary", "SR/architecture trace"],
        ["01E", "Method Chain", "method trace spine", "rendered anchor", "method-chain-map"],
        ["02A", "Behavior Triad", "activity swimlanes", "rendered", "behavior_clusters.activity"],
        ["02B", "Behavior Triad", "sequence lifelines", "rendered", "behavior_clusters.sequence"],
        ["02C", "Behavior Triad", "state machines", "rendered", "behavior_clusters.state_machines"],
        ["02D", "Behavior Triad", "consistency summary", "rendered anchor", "behavior-triad-matrix"],
        ["03A", "Subsystem State Pack", "central subsystem IBD", "rendered", "port/item-flow inventory"],
        ["03B-03E", "Subsystem State Pack", "one state machine per subsystem", "rendered split required", "state-owner-matrix"],
        ["03F", "Subsystem State Pack", "trigger source summary", "rendered anchor", "state-trigger-checks"],
        ["04A", "Traceability Spine", "stakeholder/system requirement chain", "rendered", "sn-sr-matrix"],
        ["04B", "Traceability Spine", "functional structure", "rendered", "sr-function-matrix"],
        ["04C", "Traceability Spine", "functional activity", "rendered", "function-activity evidence"],
        ["04D", "Traceability Spine", "interaction/state ownership", "rendered", "behavior-consistency-matrix"],
        ["04E", "Traceability Spine", "logical architecture IBD", "rendered", "state-architecture evidence"],
        ["04F", "Traceability Spine", "verification trace summary", "rendered anchor", "verification-case-matrix"],
        ["05A", "Structure Parameter", "structure BDD", "rendered", "structural source inventory"],
        ["05B", "Structure Parameter", "structure IBD with ports/item flows", "rendered", "port/item-flow inventory"],
        ["05C", "Structure Parameter", "parameter source catalog summary", "rendered anchor", "structure-parameter-table"],
        ["05D", "Structure Parameter", "parametric constraint blocks", "rendered", "structure_parameters"],
        ["05E", "Structure Parameter", "MoE/requirement/verification chain", "rendered", "parameter-moe-matrix"],
    ]
    lines = [
        "# MagicGrid Methodology View Register",
        "",
        "This register prevents the methodology-split benchmark from collapsing into five simple diagrams.",
        "Each row is a model view or document-backed anchor that must be represented by rendered SVG/PNG or explicit matrix-only evidence.",
        "",
        "| ID | Source Sheet | Model View | Render Policy | Evidence |",
        "| --- | --- | --- | --- | --- |",
    ]
    lines.extend("| " + " | ".join(row) + " |" for row in rows)
    lines.extend([
        "",
        "Current reference generator renders a compact five-page summary only. Full reproduction must expand the `model split required` rows into separate diagrams before claiming parity with the source reference.",
        "",
    ])
    return "\n".join(lines)


def build_design_brief() -> dict[str, Any]:
    return {
        "visualProfile": "engineering_formal",
        "pagePreset": "a4_landscape",
        "density": "balanced",
        "primaryReadingDirection": "left_to_right",
        "semanticFocus": "magicgrid_methodology_traceability",
        "palette": "arcadia_light_semantic",
        "rails": {
            "title": True,
            "content": True,
            "routingGutters": ["left", "right", "between_groups"],
            "noteRail": "bottom",
            "legendRail": "right",
        },
        "splitPolicy": {
            "maxNodes": 24,
            "maxEdges": 24,
            "maxSwimlanes": 5,
            "maxCrossLayerEdges": 12,
            "maxInlineEdgeLabelsPerCorridor": 2,
        },
        "pages": [
            {"id": "mg-method-chain", "visualProfile": "compact_classification", "semanticFocus": "magicgrid_method_chain"},
            {"id": "mg-behavior-triad", "visualProfile": "sequence_swimlane", "semanticFocus": "behavior_triad_consistency"},
            {"id": "mg-state-pack", "visualProfile": "sequence_swimlane", "semanticFocus": "subsystem_state_pack"},
            {"id": "mg-traceability-spine", "visualProfile": "layered_architecture", "semanticFocus": "traceability_spine_verification"},
            {"id": "mg-parameter-extraction", "visualProfile": "layered_architecture", "semanticFocus": "structure_parameter_extraction"},
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--inventory-out", type=Path)
    parser.add_argument("--design-brief-out", type=Path)
    parser.add_argument("--layout-plan-out", type=Path)
    parser.add_argument("--matrices-out", type=Path)
    parser.add_argument("--view-register-out", type=Path)
    args = parser.parse_args()
    inventory = build_inventory()
    design_brief = build_design_brief()
    plan = plan_inventory(inventory, design_brief)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(build_drawio(plan), encoding="utf-8")
    if args.inventory_out:
        args.inventory_out.parent.mkdir(parents=True, exist_ok=True)
        args.inventory_out.write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.design_brief_out:
        args.design_brief_out.parent.mkdir(parents=True, exist_ok=True)
        args.design_brief_out.write_text(json.dumps(design_brief, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.layout_plan_out:
        args.layout_plan_out.parent.mkdir(parents=True, exist_ok=True)
        args.layout_plan_out.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.matrices_out:
        args.matrices_out.parent.mkdir(parents=True, exist_ok=True)
        args.matrices_out.write_text(build_matrices_markdown(inventory), encoding="utf-8")
    if args.view_register_out:
        args.view_register_out.parent.mkdir(parents=True, exist_ok=True)
        args.view_register_out.write_text(build_view_register_markdown(inventory), encoding="utf-8")
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
