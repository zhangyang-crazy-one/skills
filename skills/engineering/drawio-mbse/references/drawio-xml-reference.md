# Draw.io XML Reference for MBSE Diagrams

## XML Structure

Every `.drawio` file follows this skeleton:

```xml
<mxfile host="drawio-mcp" type="device">
  <diagram name="Page-Name" id="page-id">
    <mxGraphModel dx="900" dy="800" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="800" pageHeight="800" math="0" shadow="0">
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

Multiple pages (tabs) = multiple `<diagram>` elements inside `<mxfile>`.

### Mandatory cells

- `id="0"` — root cell (always present, no parent)
- `id="1" parent="0"` — default rendering layer (all elements are children of this)

### Canvas sizing

- **pageWidth ≤ 800px** — wider canvases get auto-scaled, making text unreadable
- `dx` / `dy` must match or slightly exceed page dimensions
- Grid: `gridSize="10"` (all coordinates should be multiples of 10)

## Shapes

Shapes are `mxCell` elements with `vertex="1"`:

```xml
<mxCell id="unique-id" value="Label Text" style="STYLE-STRING" vertex="1" parent="1">
  <mxGeometry x="X" y="Y" width="W" height="H" as="geometry"/>
</mxCell>
```

### Common shapes for MBSE

| Purpose | Style key | Notes |
|---------|-----------|-------|
| Component / subsystem | `rounded=1` (default rectangle) | Standard box |
| Actor (external) | `shape=actor` | Stick figure |
| Decision / guard | `shape=rhombus` | Diamond |
| State / mode | `shape=ellipse` | Oval |
| Data store | `shape=cylinder3;size=8` | Cylinder |
| Note / annotation | `shape=note` | Folded corner |
| Swimlane container | `swimlane;startSize=32` | Titled container (preferred) |
| Invisible group | `group;` | No visual border |
| Custom container | `container=1;pointerEvents=0` | Any shape as container |
| Interface port | `shape=ellipse;size=10` | Small circle |

### Component box styles by ARCADIA layer

**OA — Operational entities** (light blue):
```
rounded=1;whiteSpace=wrap;html=1;fillColor=#DAE8FC;strokeColor=#6c8ebf;fontColor=#1e40af;
```

**SA — System functions / actors** (light green):
```
rounded=1;whiteSpace=wrap;html=1;fillColor=#D5E8D4;strokeColor=#82b366;fontColor=#047857;
```

**LA — Logical components** (light amber):
```
rounded=1;whiteSpace=wrap;html=1;fillColor=#FFF2CC;strokeColor=#d6b656;fontColor=#854d0e;
```

**PA — Physical nodes** (light gray):
```
rounded=1;whiteSpace=wrap;html=1;fillColor=#F5F5F5;strokeColor=#999999;fontColor=#333333;
```

**Alerts / guards / violations** (light red):
```
rounded=1;whiteSpace=wrap;html=1;fillColor=#F8CECC;strokeColor=#b85450;fontColor=#991b1b;
```

**Notes / annotations** (light yellow):
```
shape=note;whiteSpace=wrap;html=1;fillColor=#FFF2CC;strokeColor=#d6b656;
```

### Font hierarchy

| Level | fontSize | fontStyle | How to apply |
|-------|----------|-----------|-------------|
| Diagram title | 16px | bold (1) | Text cell style |
| Container / layer header | 13–14px | bold (1) | Swimlane style |
| Component / node name | 12px | bold via `<b>` | Inline HTML in value |
| Node detail text | 10–11px | normal | Plain text in value |
| Edge label | 9–10px | normal | Edge style or inline |

For mixed sizes in one cell:
```xml
value="&lt;b style=&quot;font-size:13px&quot;&gt;Title&lt;/b&gt;&lt;br&gt;Detail text"
```

## Edges (Connectors)

Edges connect shapes via `source` and `target` IDs:

```xml
<mxCell id="edge-id" value="label" style="STYLE-STRING" edge="1" source="source-id" target="target-id" parent="1">
  <mxGeometry relative="1" as="geometry"/>
</mxCell>
```

**CRITICAL**: Every edge MUST use the expanded form with `<mxGeometry>` child. Self-closing `<mxCell ... />` is invalid.

### ELK auto-routing

After rendering, the viewer runs ELK (Eclipse Layout Kernel) edge-routing:
- Vertex positions stay pinned (your placement is respected)
- ELK recomputes bend points + connection points for every edge
- If ELK made routing worse, it reverts to the original
- **Do NOT set `exitX`/`exitY`/`entryX`/`entryY` unless you have specific geometric intent**
- **Do NOT add `<Array as="points">` waypoints** — ELK handles this

### Edge styles by purpose

| Purpose | Style string | strokeWidth |
|---------|-------------|-------------|
| Main data flow (solid arrow) | `edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=classic;endFill=1;` | 2 |
| Internal flow | `edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=blockThin;endFill=1;` | 1–2 |
| Dependency / async (dashed) | `edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;dashed=1;endArrow=open;endFill=0;` | 1–2 |
| Composition (filled diamond) | `edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;startArrow=diamondThin;startFill=1;endArrow=none;` | 1 |
| Generalization (hollow triangle) | `edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;endFill=0;` | 1 |
| Return / loop (dashed amber) | `edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;dashed=1;strokeColor=#d97706;endArrow=open;endFill=0;` | 2 |
| Bidirectional | `edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;startArrow=classic;startFill=1;endArrow=classic;endFill=1;` | 1–2 |

### Arrow types

`endArrow` / `startArrow` values: `none`, `classic`, `block`, `blockThin`, `open`, `oval`, `diamond`, `diamondThin`, `halfCircle`, `cross`, `dash`.

### Edge labels

Add `value="label text"` on the edge cell. Use `labelBackgroundColor=#ffffff` to give labels a solid backdrop over lines:

```
edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=blockThin;endFill=1;fontSize=10;labelBackgroundColor=#ffffff;
```

### Line jumps (edge crossing)

`jumpStyle` values:

| Value | Appearance | Use when |
|-------|-----------|----------|
| `arc` | Curved bridge | Recommended — cleanest visual |
| `gap` | Gap cut | Minimalist look |
| `sharp` | Sharp-angle bridge | High contrast needed |

```xml
style="edgeStyle=orthogonalEdgeStyle;rounded=1;jumpStyle=arc;jumpSize=6;html=1;endArrow=blockThin;endFill=1;"
```

## Containers

### Swimlane (preferred for all layered/zoned diagrams)

Has a built-in header bar (`startSize=32`) — the title is never obscured by fill:

```xml
<mxCell id="lane1" value="Layer Name" style="swimlane;startSize=32;rounded=0;collapsible=0;whiteSpace=wrap;html=1;fillOpacity=30;fillColor=#F5F5F5;strokeColor=#666666;strokeWidth=2;fontSize=13;fontStyle=1;pointerEvents=0;" vertex="1" parent="1">
  <mxGeometry x="20" y="40" width="760" height="200" as="geometry"/>
</mxCell>
```

- `startSize=32` — header height for the title
- `fillOpacity=30` — semi-transparent background only (text stays opaque)
- `pointerEvents=0` — prevents container from capturing clicks meant for children
- Child coordinates start at (x, y) below the header

### Invisible group

No visual border, auto `pointerEvents=0`:

```xml
<mxCell id="g1" value="" style="group;" vertex="1" parent="1">
  <mxGeometry x="20" y="40" width="760" height="200" as="geometry"/>
</mxCell>
```

### Custom container (legacy)

Any shape as container — must manually add `pointerEvents=0`:

```xml
<mxCell id="g2" value="Label" style="shape=ellipse;container=1;pointerEvents=0;html=1;" vertex="1" parent="1">
  <mxGeometry x="20" y="40" width="760" height="200" as="geometry"/>
</mxCell>
```

### Container rules

- Children use `parent="containerId"` with coordinates relative to the container
- Cross-container edges must use `parent="1"` (default layer), never a container ID
- Never use `container=1` without `pointerEvents=0`
- Swimlane child coordinates: origin (0,0) starts below the header

## Transparency

| Property | Affects | Use for |
|----------|---------|---------|
| `fillOpacity=30` | Background only | Container fills — text and strokes stay opaque |
| `opacity=50` | Entire shape | Decorative elements only — makes text unreadable |
| `labelBackgroundColor=#ffffff` | Edge label backdrop | Edge labels over lines |

**Never use `opacity` on labeled containers.** Always use `fillOpacity`.

## Color Adaptation (Dark Mode)

```xml
<mxGraphModel adaptiveColors="auto">
```

- `auto` — adjusts intensity of all colored elements for contrast
- `simple` — only adjusts black/white elements, preserves custom colors
- `none` — renders exactly as designed in light mode

For explicit control: `fillColor=light-dark(#DAE8FC, #1a2a3a);`

## Page Organization for ARCADIA

### Recommended: one file, multiple pages

```xml
<mxfile>
  <diagram name="OA-运营实体" id="oa-entities">...</diagram>
  <diagram name="OA-运营通信" id="oa-comms">...</diagram>
  <diagram name="SA-系统上下文" id="sa-context">...</diagram>
  <diagram name="SA-功能分解" id="sa-func">...</diagram>
  <diagram name="LA-逻辑组件" id="la-logical">...</diagram>
  <diagram name="PA-物理部署" id="pa-physical">...</diagram>
  <diagram name="核心流程时序" id="seq-flow">...</diagram>
</mxfile>
```

Each `<diagram>` contains its own `<mxGraphModel>` with independent ID spaces.

### Page naming convention

Within each ARCADIA layer, create separate pages per diagram family:

- `OA-运营实体` — classification (entities only)
- `OA-运营通信` — connection (communication flows)
- `SA-系统上下文` — connection (system boundary + actors)
- `SA-功能分解` — classification (function tree)
- `LA-逻辑组件` — connection (components + interfaces)
- `PA-物理部署` — connection (deployment nodes + network)
- `核心流程时序` — flow/sequence (swimlane-style)

### Global variables across pages

```xml
<mxfile vars="{&quot;version&quot;: &quot;v1.0&quot;, &quot;author&quot;: &quot;MBSE Team&quot;}">
```

Reference in cell values: `value="Version: %version%"`. Requires `placeholders="1"` on the cell.

## Layout Guidelines

### Asset-first templates

For any complex MBSE page, start from the skill assets instead of freehand XML:

- `assets/styles/mbse-style-tokens.json` defines page, spacing, size, color, font, and edge constants.
- `assets/styles/safe-text-styles.json` defines CJK/bilingual text thresholds and SVG review tolerances.
- `assets/templates/*.xml` provides safe page skeletons for OA/SA/LA/PA/sequence families.
- `assets/fragments/*.xml` provides reusable title, swimlane, node, port, edge, label-note, and legend cells.
- `assets/libraries/drawio-mbse-library.xml` packages common elements as a draw.io custom library.

Use these assets as stable composition units. Replace placeholders with local IDs and labels; avoid rewriting the style schema unless the whole view family changes.

### Grid placement

- Column x: `col_index * 180 + 40`
- Row y: `row_index * 120 + 40`
- Standard node: `width=140 height=60`
- Wide node (for longer labels): `width=200 height=60`
- Tall node (multi-line): `width=140 height=80`

### Spacing

- Horizontal gap between peers: 40–60px
- Vertical gap between rows: 80–120px (room for orthogonal edge elbows)
- Container left/right margin: 20px
- Swimlane child top margin: `startSize + 8px` minimum. Example: for `startSize=32`, first child `y >= 40`.
- Routing gutter: reserve at least 24–36px empty horizontal/vertical lanes between dense rows or layer bands when edges cross layer boundaries.

### Visual gates for generated XML

Use these gates before final SVG/PNG export. Final delivery must also run the wrapper:

```bash
python3 scripts/validate_mbse_delivery.py diagram.drawio --out-dir review-evidence --xvfb
```

If the wrapper returns non-zero, the diagram package is not deliverable. A geometry-only pass is insufficient because rendered SVG can still contain text collisions, label/path collisions, or compressed Chinese swimlane headers.

- **Header gate**: no child vertex in a swimlane may overlap the header band. Check child-local `y >= startSize + 8`.
- **Containment gate**: every visual child must fit inside its declared parent with at least 6px padding unless the parent is only an invisible group.
- **Overlap gate**: sibling visual vertices may not overlap. Increase page height/width, split the page, or reduce semantic density before reducing text below legibility.
- **Edge-through gate**: an edge may not pass through an unrelated vertex. If auto-routing fails, add controlled waypoints in reserved routing gutters.
- **Label gate**: inline edge labels must be short, white-backed, and visually offset from bends/crossings. Long Chinese explanations should be separate note/text cells.
- **Parallel-edge gate**: two or more edges between the same pair of nodes must not share the same centerline. Use separate ports/routes, side gutters, waypoints, or split the exchanges into a detail view.
- **Density gate**: more than 24 edges, 4 swimlanes, or 8 cross-layer edges usually means the page must be split by concern or scenario.
- **Beauty gate**: color semantics, whitespace, font hierarchy, line hierarchy, label placement, and legend readability must remain coherent. A page with readable XML but visually cramped output still fails.
- **SVG text gate**: after export, run `scripts/review_svg_render.py` to catch text/path collisions, long inline CJK labels, dense inline label clusters, hidden headers, and `foreignObject` portability risk.

### Controlled waypoint pattern

Use waypoints only after the first auto-routed version fails geometry or rendered review. The waypoint path must run through empty routing lanes:

```xml
<mxCell id="e1" parent="1" edge="1" source="a" target="b"
  style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=blockThin;endFill=1;jumpStyle=arc;labelBackgroundColor=#ffffff;">
  <mxGeometry relative="1" as="geometry">
    <Array as="points">
      <mxPoint x="760" y="120"/>
      <mxPoint x="760" y="360"/>
    </Array>
  </mxGeometry>
</mxCell>
```

This is valid only if `x=760` is a clear side gutter or `y=360` is a clear inter-layer lane. Do not place waypoints through node interiors.

## Text and Labels

- Always set `html=1` for proper text rendering
- Use `whiteSpace=wrap` for automatic text wrapping
- HTML content in `value` must be XML-escaped: `<b>` → `&lt;b&gt;`
- Supported HTML tags: `<b>`, `<i>`, `<u>`, `<s>`, `<font>`, `<div>`, `<span>`, `<br>`, `<table>`
- Font styles: `fontStyle=1` (bold), `fontStyle=2` (italic), `fontStyle=3` (bold+italic)
- Multi-line labels: `&lt;b&gt;Name&lt;/b&gt;&lt;br&gt;&lt;font size=&quot;1&quot;&gt;stereotype&lt;/font&gt;`
- Line breaks: use `&#xa;` or `&lt;br&gt;`, never literal `\n`
- All node text uses `align=center`
- Use `labelBackgroundColor=#ffffff` for inline edge labels.
- Prefer external note/text cells for labels wider than roughly 90px, especially Chinese phrases that include conditions, units, or bilingual detail.
- Inline edge labels should usually be fewer than 6 CJK characters or 18 Latin characters. Longer content belongs in an adjacent note/text cell.
- If a line needs several data names such as `JDBC / Redis Port / S3 API / 日志流`, split those names into external labels or a detail interface page instead of packing them into one connector corridor.

## Gotchas

1. **No XML comments** — `<!-- -->` breaks rendering
2. **Always `html=1`** — missing it causes garbled text
3. **Every edge must have `<mxGeometry>`** — self-closing `<mxCell ... />` is invalid; use `<mxCell ...><mxGeometry relative="1" as="geometry"/></mxCell>`
4. **Cross-container edges use `parent="1"`** — not the container's ID, or they get clipped
5. **Children in containers use relative coordinates** — not absolute page coordinates
6. **Unique IDs per page** — must be unique within each `<diagram>`, but can repeat across different `<diagram>` elements
7. **Use `fillOpacity` not `opacity`** on labeled containers — otherwise text becomes unreadable
8. **Don't set exitX/entryY without specific intent** — auto-routing is the first pass; controlled anchors/waypoints are allowed only after a failed route and must stay in routing gutters
9. **HTML in value attributes must be escaped** — `&lt;b&gt;Title&lt;/b&gt;` not `<b>Title</b>`
10. **`pointerEvents=0` on all containers** — prevents the container from stealing mouse events from children
