# MaxGraph + ELK Hybrid Layout Backend Design Specification

This reference document defines the formal architecture, data pipeline, coordinate mapping rules, custom serializer constraints, and static validation gates for the local hybrid layout backend of the `drawio-mbse` skill. It provides the mathematical and structural blueprint for headless layout generation and validation.

---

## 1. Architecture Overview (架构概览)

Headless automation requires a completely stateless, local, and deterministic layout solver. Because the official `draw.io` CLI/MCP lacks a command-line interface to execute stateless post-layout edge-routing or node placement, we implement a decoupled local layout backend using **MaxGraph** for graph structural representation and **ELK (Eclipse Layout Kernel - `elkjs`)** for layered orthogonal layout solving.

### Decoupled Data Pipeline (解耦数据流管线)

```mermaid
graph TD
    A["element-inventory.json<br/>(Semantics)"] --> C["MaxGraph Model<br/>(Memory Graph, Groups, Ports)"]
    B["layout-plan.json<br/>(Style & Side Presets)"] --> C
    C -->|"Translate Structure"| D["ELK JSON<br/>(Hierarchical Nodes, Edges)"]
    D -->|"elkjs.layout()"| E["resolved-layout.json<br/>(Solved Absolute Coordinates)"]
    E -->|"Custom Serializer"| F["draw.io XML Serializer<br/>(Coordinate Offset, Clean mxGraphModel)"]
    F -->|"Output"| G["diagram.drawio XML<br/>(Stateless Native XML)"]
    G -->|"Headless Export"| H["draw.io CLI<br/>(PNG/SVG Renders)"]
    H -->|"Verification"| I["7 Static Validation Gates<br/>(Quality Control)"]
```

---

## 2. Role Separation (建模层与求解层分工)

### 2.1 MaxGraph (InMemory Structural Modeling Layer)
MaxGraph is the modern TypeScript successor to mxGraph. We utilize it exclusively as an **in-memory semantic builder**:
- **Hierarchy Management**: Build parent-child relationships, container/swimlane grouping, and swimlane header boundaries.
- **Port Semantic Allocation**: Manage ports/interfaces as structural sub-elements of nodes, specifying their logical direction (Input/Output/Bi-directional).
- **Style/Constraint Mapping**: Translate ARCADIA semantic definitions into mxGraph-compatible cell attributes.

> [!CAUTION]
> **Serialization Isolation**: MaxGraph's default internal XML serializer contains proprietary runtime events, plugins, and custom TS schemas. **Under no circumstances** should MaxGraph's native XML serialization be exported directly to the final `.drawio` file. It must only act as an in-memory structural tree.

### 2.2 ELKjs (Algorithmic Layout Layer)
We use `elkjs` (an Eclipse Layout Kernel JS wrapper) to solve the compound graph. The layout parameters must strictly enforce:
- **Algorithm**: `org.eclipse.elk.algorithm=layered` (Sugiyama-style layered layout, optimized for directional flows).
- **Edge Routing**: `org.eclipse.elk.edgeRouting=ORTHOGONAL` (Forces clean vertical/horizontal paths and prevents diagonal routes).
- **Hierarchy Handling**: `org.eclipse.elk.hierarchyHandling=INCLUDE_CHILDREN` (Ensures parent containers automatically expand to clear borders around their children).
- **Port Constraints**: `portConstraints=FIXED_SIDE` or `portConstraints=FIXED_ORDER` (Locks MBSE interfaces to their semantic sides: Input on Left, Output on Right, Controls on Top, Services on Bottom).

---

## 3. Custom Serializer Specifications (定制序列化器约束)

The custom serializer translates solved absolute coordinates from `resolved-layout.json` back into standard draw.io `mxGraphModel` XML. It must conform to the following strict constraints:

1. **Format Purity**: Strip all MaxGraph-specific metadata, events, listeners, runtime plugins, and unregistered key-value extensions.
2. **Element Mutual Exclusion**: Every element in the output XML must have a globally unique `mxCell` `id`. Vertex cells (`vertex="1"`) and Edge cells (`edge="1"`) must be mutually exclusive. The XML must declare root cells `mxCell id="0"` and `mxCell id="1"` (document parent).
3. **HTML Escaping**: Any string value used in cell labels must be thoroughly XML/HTML entity-escaped to prevent XML syntax breakdown.
4. **Parent-Relative Geometry Offset**:
   - ELK solves layout in absolute coordinate space.
   - Draw.io XML requires that all child elements nested inside a parent container (`parent="<parent_id>"`) express their coordinates **relative to the top-left corner of the parent bounds**.
    - **Formula**:
      $$x_{\text{drawio}} = x_{\text{absolute}} - x_{\text{parent\_absolute}}$$
      $$y_{\text{drawio}} = y_{\text{absolute}} - y_{\text{parent\_absolute}}$$
    - **Header Avoidance Constraint**:
      To ensure child elements do not overlap with the swimlane header (which contains the swimlane title), any child vertex within a swimlane container must satisfy:
      $$y_{\text{drawio}} \ge \text{HeaderHeight} + \text{padding}$$
      where $\text{HeaderHeight}$ is the height of the swimlane title bar (default $30\text{ px}$) and $\text{padding}$ is the safety clearance margin (minimum $10\text{ px}$). Subtracting $\text{HeaderHeight}$ directly from the relative coordinate is incorrect as draw.io parent-relative coordinates are measured relative to the very top edge of the parent, not the bottom of the title bar.

---

## 4. Coordinate & Port Mapping Rules (坐标与端口映射)

### 4.1 Node & Container mxGeometry
For vertices, the serializer outputs `mxGeometry` using `x`, `y`, `width`, and `height`.
- **Text Bounds Safe Area**: Width and height calculations must integrate the safety margins defined in `references/mbse-visual-design-system.md` to prevent multi-line truncation.
- **Swimlane Header Clearance**: Containers must enforce a minimum top clearance `HeaderHeight = 30` to keep the swimlane title rail isolated from any internal child nodes.

### 4.2 Port & Interface mxConnectionConstraint
MBSE interfaces are mapped directly to terminal attachment points on cells using draw.io `mxConnectionConstraint` style attributes:
- **Style Mapping**: Anchor points are written in the cell `style` string as relative coordinates.
  - Left Side (Input): `exitX=0;exitY=0.5;entryX=0;entryY=0.5;portConstraint=eastwest`
  - Right Side (Output): `exitX=1;exitY=0.5;entryX=1;entryY=0.5;portConstraint=eastwest`
  - Top Side (Control): `exitX=0.5;exitY=0;entryX=0.5;entryY=0;portConstraint=northsouth`
  - Bottom Side (Service): `exitX=0.5;exitY=1;entryX=0.5;entryY=1;portConstraint=northsouth`
- **Port Slots**: Multiple ports on the same side must be evenly distributed along the edge:
  $$y_{\text{port\_n}} = \text{CellHeight} \times \frac{n}{N + 1}$$
  where $n$ is the 1-based port index and $N$ is the total count of ports on that side.

### 4.3 Cross-Container Edges Waypoints
Edges crossing container/swimlane borders must be managed carefully:
- **XML Parent Rule**: All cross-container edges must be declared under `parent="1"` (root drawing canvas) to prevent coordinate-clipping by container boundaries.
- **ELK Waypoint Mapping**: The absolute bends generated by ELK must be serialized to `<mxGeometry>` as `<mxPoint>` items inside an `<array as="points">` block.

---

## 5. The 7 Static Validation Gates (七大静态校验门限)

For non-multimodal runs (Path B), these 7 validation gates constitute the quality assurance firewall:

```
[ Gate 1: Schema ] ➔ [ Gate 2: Transform ] ➔ [ Gate 3: Ports ] ➔ [ Gate 4: Obstacle ] ➔ [ Gate 5: Route ] ➔ [ Gate 6: MaxGraph ] ➔ [ Gate 7: Roundtrip ]
```

| Gate | Name | Verification Formula / Rule | Block Level |
|------|------|-----------------------------|-------------|
| **Gate 1** | **`resolved-layout.json` Schema** | Validates layout JSON conforms to standard JSON schema; all nodes have $x, y, w, h$, all edges have a series of absolute coordinate points. | **CRITICAL** (Blocker) |
| **Gate 2** | **Parent-Relative Offset** | Checks that for every child node, the relative offset math matches: $x_{\text{drawio}} + x_{\text{parent}} = x_{\text{absolute}}$. Tolerance: $\pm 0.1\text{ px}$. | **CRITICAL** (Blocker) |
| **Gate 3** | **Port Side/Order** | Verifies that ports match specified input/output directions and do not overlap. Distances between adjacent ports on the same side must be $\ge 12\text{ px}$. | **CRITICAL** (Blocker) |
| **Gate 4** | **Edge Route Obstacle** | Checks that edge segments do not intersect with: (1) Unrelated nodes, (2) Container title rails ($y_{\text{absolute}} \le y_{\text{container}} + 30$), (3) Notes/legend rails. Edge segment must keep a clearance distance $\ge 10\text{ px}$. | **CRITICAL** (Blocker) |
| **Gate 5** | **Route Preservation** | The static validator blocks on resolved-layout -> XML waypoint preservation by comparing planned waypoints in `resolved-layout.json` with serialized draw.io XML waypoints. The Root-Mean-Square Deviation (RMSD) must be $\le 5\text{ px}$ for that static check. exported SVG route comparison requires explicit SVG evidence from the draw.io export/review path and must not be claimed from XML-only validation. | **WARN** |
| **Gate 6** | **MaxGraph Compatibility** | A static XML regex sweep confirming zero occurrences of `mxcell` (lowercase), `mxEvent`, `maxGraph-specific` attributes, or custom serializations in `.drawio`. | **CRITICAL** (Blocker) |
| **Gate 7** | **draw.io Roundtrip** | Triggers headless Chromium/Electron export via draw.io CLI. Any exit status code other than `0` (or empty file output) triggers an immediate failure. | **CRITICAL** (Blocker) |

---

## 6. Execution Guidelines

- When planning a layout implementation, the developer must write testing scripts to independently evaluate Gate 1 through Gate 6 against the dry-run output XML before executing the full draw.io render CLI (Gate 7).
- If any critical gate fails, the pipeline must halt and throw a structured error containing the exact coordinate mismatch, obstacle crossing coordinates, or compatibility violator tag.
