# Asset Reference Case

This skill includes a real asset-first reference workflow. It exists to prove that bundled templates/fragments can produce visually usable PNG/SVG diagrams, not just valid XML.

## Generator

Use:

```bash
python3 scripts/build_asset_reference_case.py \
  --out planning/artifacts/drawio-mbse/examples/asset-reference-case/asset-reference.drawio \
  --inventory-out planning/artifacts/drawio-mbse/examples/asset-reference-case/element-inventory.json \
  --design-brief-out planning/artifacts/drawio-mbse/examples/asset-reference-case/diagram-design-brief.json \
  --layout-plan-out planning/artifacts/drawio-mbse/examples/asset-reference-case/layout-plan.json
```

The generator follows the layout-first pipeline and writes:

- `element-inventory.json`
- `diagram-design-brief.json`
- `layout-plan.json`

The generator reads from:

- `assets/templates/`
- `assets/fragments/`
- `assets/styles/`
- `assets/layout/`

It produces a four-page MBSE reference package:

- OA classification
- SA context
- LA layered components
- Sequence swimlane flow

## Required Validation

Run:

```bash
python3 scripts/validate_mbse_delivery.py \
  planning/artifacts/drawio-mbse/examples/asset-reference-case/asset-reference.drawio \
  --design-brief planning/artifacts/drawio-mbse/examples/asset-reference-case/diagram-design-brief.json \
  --layout-plan planning/artifacts/drawio-mbse/examples/asset-reference-case/layout-plan.json \
  --out-dir planning/artifacts/drawio-mbse/examples/asset-reference-case/review-evidence \
  --xvfb \
  --allow-svg-warnings
```

Expected result for the checked reference:

- Layout: `0 critical / 0 warnings`
- Design brief: `0 critical / 0 warnings`
- Geometry: `0 critical / 0 warnings`
- Aesthetics: `0 critical / 0 warnings`
- SVG render: `0 critical / 5 warnings`
- Contact sheet: `planning/artifacts/drawio-mbse/examples/asset-reference-case/review-evidence/contact-sheet.png`
- Squint sheet: `planning/artifacts/drawio-mbse/examples/asset-reference-case/review-evidence/squint-sheet.png`

## Methodology-Split Caution

The bundled asset reference and `build_asset_reference_case.py` are compact generator smoke tests. They are not a full reproduction of `reference/magicgrid-bok-model-style/generated/methodology-split/`.

For methodology-split work, load [magicgrid-bok-model-decomposition.md](magicgrid-bok-model-decomposition.md). A correct reproduction requires a model package with decomposed subviews, `magicgrid-methodology.json`, `matrices.md`, and a view register. Passing SVG export for five compact pages only proves renderability; it does not prove MagicGrid BOK model completeness.

The expected SVG warnings are `foreignObject` portability warnings and one conservative LA header proximity warning that must still be visually checked.

## Real Visual Confirmation

The reference case is only valid after the rendered PNG contact sheet and squint sheet are opened and inspected. The confirmed reference artifact is:

- `planning/artifacts/drawio-mbse/examples/asset-reference-case/visual-confirmation.md`

Use this reference as the minimum bar:

- every page renders as a complete page;
- no missing actors, lanes, components, or notes;
- no swimlane title compression;
- swimlanes remain compact and intentionally proportioned; large empty swimlanes are not acceptable as an overlap fix;
- no Chinese text clipping;
- compact classification groups rather than semantic columns spread across the whole page;
- paragraph notes use left alignment plus the standard two-character indent, while short/title notes are centered;
- no dense inline edge-label clusters;
- no line crossing through node text;
- no long return-route connector that travels across the page and comes back to a nearby target;
- edge labels are externalized when they are longer than a short code.
- the squint sheet preserves major groups under 5 px and 10 px blur; 20 px blur should still show overall page balance even when labels disappear.
- `review-evidence/aesthetic-review.md` has no findings.

If a future asset change alters the rendered PNGs, regenerate this case and repeat real visual confirmation before claiming the skill is improved.
