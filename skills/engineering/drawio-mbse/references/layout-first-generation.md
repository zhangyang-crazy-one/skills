# Layout-First Generation Protocol

Use this protocol before writing draw.io XML. The model should not draw a full page from freehand coordinates and then repair it. It should first produce an element inventory, convert it into a deterministic layout plan, validate that plan, and only then generate draw.io XML.

## Required Artifacts

For every non-trivial diagram package, produce:

- `diagram-design-brief.json`: self-contained visual profile, page preset, density, reading direction, semantic focus, page rails, routing gutters, note/legend rails, and split policy.
- `element-inventory.json`: semantic elements, page kind, page preset, nodes, containers, edges, labels, notes, and traceability IDs.
- `layout-plan.json`: fixed page size, regions, node rectangles, container rectangles, note rectangles, edge route hints, and split decisions.
- `review-evidence/design-brief-review.json`
- `review-evidence/design-brief-review.md`
- `review-evidence/layout-review.json`
- `review-evidence/layout-review.md`

Then generate `.drawio`, export PNG/SVG, run SVG/geometry/aesthetics gates, and visually inspect the contact sheet plus squint sheet.

## Page Presets

Read `assets/layout/page-presets.json` and choose one preset before laying out anything:

- `report_inline_800`: compact report diagrams.
- `a4_portrait`: vertical document diagrams.
- `a4_landscape`: wider architecture diagrams.
- `a3_landscape`: dense architecture or matrix views.

Do not invent page dimensions unless the report explains why the built-in presets are insufficient.

## Visual Design Brief

Read `references/mbse-visual-design-system.md` and choose a profile from `assets/layout/visual-design-profiles.json` before creating the layout plan. The brief is the local, bundled replacement for generic page beautification skills; it must not reference external skill directories or external style-guide paths.

Validate it:

```bash
python3 scripts/validate_design_brief.py diagram-design-brief.json \
  --json-out review-evidence/design-brief-review.json \
  --md-out review-evidence/design-brief-review.md
```

Use it when planning layout:

```bash
python3 scripts/plan_drawio_layout.py element-inventory.json \
  --design-brief diagram-design-brief.json \
  --json-out layout-plan.json
```

The planner writes each page's resolved `designBrief` into `layout-plan.json`. Downstream validators use those budgets to detect sparse swimlanes, route backtracking, center-note occlusion, inline-label overuse, and routing-lane overload.

## Text First

Before assigning geometry, estimate text boxes with:

```bash
python3 scripts/estimate_text_boxes.py --text "节点标题" --detail "Detail" --kind node
```

The estimator uses `assets/layout/typography.json` for Chinese/ASCII width factors, padding, font sizes, line height, and minimum readable sizes.

If text does not fit inside a readable node size:

- shorten the node label;
- move detail into a note or report table;
- use an externalized label note;
- split the diagram.

Do not shrink fonts below the readable minimum.

## Capacity First

Run the layout planner:

```bash
python3 scripts/plan_drawio_layout.py element-inventory.json \
  --design-brief diagram-design-brief.json \
  --json-out layout-plan.json
```

The planner uses `assets/layout/layout-thresholds.json` to decide whether a page is over capacity. If `splitRequired=true`, split the view before writing XML.

## Layout Plan Gate

Run:

```bash
python3 scripts/validate_layout_plan.py layout-plan.json \
  --json-out review-evidence/layout-review.json \
  --md-out review-evidence/layout-review.md
```

This catches page-boundary errors, node/container overflow, node proximity, oversized sparse swimlanes, and capacity violations before draw.io XML is generated.

The gate also checks visual-efficiency rules that are hard for non-multimodal agents to see:

- classification columns must not be spread across the whole page when a compact node cluster plus note/legend zone would read better;
- layered component pages should use stable semantic columns across layers (`column` fields in the inventory) so cross-layer edges can run vertically instead of leaving a source, bending across the page, and entering the target from the side;
- edge routes should stay close to the direct source-target path; a route more than about twice the direct distance is usually a visible detour;
- line jumps only disambiguate occasional crossings. More than six crossings on one page, or more than three crossings involving the same connector, is a dense-routing failure and must be repaired by splitting the view or adding routing lanes;
- long explanatory notes use left alignment with `spacingLeft=20`, while titles and short single-line notes remain centered.

If one of these checks fires, repair the inventory or layout plan. Do not hide the problem by editing only final XML coordinates.

## Final Delivery Gate

Pass the layout plan into the hard validator:

```bash
python3 scripts/validate_mbse_delivery.py diagram.drawio \
  --design-brief diagram-design-brief.json \
  --layout-plan layout-plan.json \
  --out-dir review-evidence \
  --xvfb
```

The final package is not deliverable unless layout, geometry, SVG render, export, contact sheet, and real visual confirmation all pass or have explicit justified warnings.

## Aesthetics Gate

NotebookLM research on 2026-05-21 moved this workflow beyond defect-only review. A page with no overlaps can still fail if it has weak hierarchy, unbalanced whitespace, too many visual styles, or no clear reading direction.

Run the aesthetics gate directly when iterating:

```bash
python3 scripts/review_visual_aesthetics.py diagram.drawio \
  --design-brief diagram-design-brief.json \
  --layout-plan layout-plan.json \
  --png-dir review-evidence/pngs \
  --json-out review-evidence/aesthetic-review.json \
  --md-out review-evidence/aesthetic-review.md
```

Generate a squint sheet for human review:

```bash
python3 scripts/make_squint_sheet.py review-evidence/pngs \
  --out review-evidence/squint-sheet.png
```

Use `assets/layout/aesthetic-thresholds.json` as the calibrated MBSE threshold file. It intentionally distinguishes general frame guidance from compact swimlane guidance: background frames should breathe, but swimlane children only need enough header and side margin to remain readable without over-widening the lane.

The aesthetics gate checks:

- 10 px grid alignment for generated coordinates;
- paragraph-note indentation and simple-note centering;
- cross-layer semantic column alignment;
- center annotation occlusion by connector routes;
- route backtracking where a connector is much longer than direct source-target distance;
- routing-lane overload where many connector segments share one lane;
- sparse swimlanes created by widening lanes instead of splitting or externalizing labels;
- long inline edge labels that should move to note rails;
- unbalanced whitespace and weak visual focus against the selected profile;
- PNG export size for review/print evidence;
- bounded semantic color count and font-size hierarchy.

The squint sheet is still a human gate. If the 5/10/20 px blurred thumbnails no longer show the intended major groups, repair the layout plan before delivery.

## Warning Allowance Rule

Do not use validator `--allow-*` flags in a normal generated deliverable unless the report names the warning class and explains why the rendered PNG is still acceptable. The only common allowance is SVG `foreignObject` portability after PNG/PDF visual review. Geometry warnings about crossings, routed paths near boxes, dense inline labels, or line-through-label defects are design problems, not acceptable export noise.
