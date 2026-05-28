# MBSE Visual Design System

This skill includes its own visual design system. Do not depend on external page-design skills or remote style guides at runtime. The rules below are embedded so Codex, Claude, and non-multimodal agents can generate formal MBSE diagrams from deterministic assets, JSON plans, and validator checks.

## Design Intent

MBSE diagrams are engineering evidence, not posters or whiteboard sketches. The visual target is formal, compact, readable, and traceable:

- every page has one primary engineering question;
- every page has one dominant reading direction;
- semantic colors stay consistent across the package;
- text remains readable at report/PDF scale;
- routes use reserved gutters and rails instead of crossing content;
- long Chinese or bilingual explanations move to note rails, not connector centerlines.

Do not use hand-drawn, sticky-note, magazine, landing-page, decorative card, heavy-gradient, blurred, or poster-like styling in formal MBSE deliverables.

## Required Design Brief

Before generating `element-inventory.json`, create `diagram-design-brief.json`:

```json
{
  "visualProfile": "engineering_formal",
  "pagePreset": "a4_landscape",
  "density": "balanced",
  "primaryReadingDirection": "left_to_right",
  "semanticFocus": "service_interaction",
  "palette": "arcadia_light_semantic",
  "rails": {
    "title": true,
    "content": true,
    "routingGutters": ["left", "right", "between_lanes"],
    "noteRail": "bottom",
    "legendRail": "right"
  },
  "splitPolicy": {
    "maxNodes": 20,
    "maxEdges": 18,
    "maxInlineEdgeLabelsPerCorridor": 2
  }
}
```

The brief may contain per-page overrides under `pages[]`, keyed by `id`, `name`, or `kind`. If a page override conflicts with global settings, the page override wins, but it must still use a profile in `assets/layout/visual-design-profiles.json`.

## Page Rails

Every generated page must reserve these regions before placing nodes:

| Rail | Purpose | Intrusion rule |
|------|---------|----------------|
| Title rail | page title and view code | no nodes, edges, labels, or notes |
| Content rail | primary nodes and containers | only main engineering content |
| Routing gutters | edge corridors around or between groups | edge waypoints only |
| Note rail | external edge labels and explanatory notes | notes only; avoid through-lines |
| Legend rail | color/line semantics | legend only |

If a note is placed in the center of the content area, it must not be crossed by a connector and must not hide a primary node group. Prefer bottom or right note rails for edge explanations.

## Typography

Use a fixed five-level hierarchy:

| Level | Size | Rule |
|-------|------|------|
| Page title | 16 | bold, centered or left-aligned in title rail |
| Container/swimlane title | 13-14 | bold, inside swimlane header |
| Node title | 12 | bold, centered |
| Node detail | 10-11 | normal, centered |
| Edge label | 9-10 | scarce; only short codes or short labels |

Do not shrink fonts to solve density problems. Split the page, externalize labels, or reduce detail.

## Chinese Text Rules

- Single-line titles and short simple notes are centered.
- Multi-line notes and paragraph notes are left-aligned with `spacingLeft=20`, which approximates a two-CJK-character indent for the whole paragraph block.
- Chinese inline edge labels longer than six CJK characters must be externalized into note rails.
- Do not place dense Chinese notes in the middle of a connector mesh.

### CJK & English Text Dimension Estimation (中英文文本尺寸估算公式)
To enable the local MaxGraph backend to accurately estimate element bounds without visual feedback, the following mathematical constants and formulas MUST be enforced:
1. **Width Estimation Formula (宽度估算)**:
   $$\text{Estimated Width} = (\text{Count}_{\text{CJK}} \times \text{FontSize} \times F_{\text{CJK}}) + (\text{Count}_{\text{EN}} \times \text{FontSize} \times F_{\text{EN}}) + \text{Padding}_{\text{Horizontal}}$$
   - $F_{\text{CJK}} = 1.0$ (Chinese characters weight factor)
   - $F_{\text{EN}} = 0.55$ (English/alphanumeric characters weight factor)
   - $\text{Padding}_{\text{Horizontal}} \ge 12 \text{ px}$ (Minimum safety margin on both left and right sides)
2. **Height Estimation Formula (高度估算)**:
   $$\text{Estimated Height} = (\text{LineCount} \times \text{FontSize} \times H_{\text{Line}}) + \text{Padding}_{\text{Vertical}}$$
   - $H_{\text{Line}} = 1.3$ (Default line height factor)
   - $\text{Padding}_{\text{Vertical}} \ge 10 \text{ px}$ (Minimum safety margin on both top and bottom sides)
3. **Container Header Safe Padding**:
   - Container/swimlane headers must reserve a vertical clearance height of at least $30 \text{ px}$ for titles to prevent edge lines from overlapping text.

## Color and Stroke Rules

- Use the bundled ARCADIA semantic palette unless the source document requires a documented exception.
- Use no more than seven non-neutral semantic colors in a package.
- Use hairline or restrained strokes: 1 px for support lines, 2 px for normal flows, 3 px only for the primary story.
- Do not use decorative shadows, gradients, blur, or opacity on labeled shapes.
- Use `fillOpacity` only for container backgrounds; never use `opacity` on labeled containers.

## Layout and Density

- Prefer A4 portrait for compact single-thread views, A4 landscape for architecture views, and A3 landscape only for genuinely dense overview or matrix pages.
- Keep classification groups visually close. Do not spread two or three columns across an entire wide canvas.
- Swimlanes must look intentionally proportioned. Over-wide or over-tall empty swimlanes are visual failures.
- If a page has too many nodes, edges, cross-layer flows, or inline labels, split the page by scenario, layer pair, actor group, data family, or verification concern.
- Do not fix pressure by only widening swimlanes. First externalize labels, allocate routing gutters, compact columns, or split the view.

## Routing

- Route edges in reserved gutters before using content-space waypoints.
- A route that is more than about twice the source-target direct distance is usually a visible detour and must be repaired.
- Multiple edges between the same two nodes require separate routes, ports, or external labels.
- Line jumps are for occasional crossings only. They do not make a woven route mesh acceptable.
- Center annotations must not be crossed by connector segments.

## Visual Confirmation

After the JSON gates pass, inspect exported PNGs, the contact sheet, and the squint sheet. The page must still read correctly at 5/10/20 px blur:

- primary groups remain visible;
- main story remains traceable;
- note/legend rails remain secondary;
- no labels are visually suppressed by lines;
- no header, lane title, or Chinese paragraph is compressed.

