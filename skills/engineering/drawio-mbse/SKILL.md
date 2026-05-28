---
name: drawio-mbse
description: Create and review ARCADIA-style and DoDAF/UAF-native MBSE architecture diagrams using draw.io, drawio-mcp, deterministic geometry gates, and headless CLI SVG/PNG export. Use when the user asks for doc-to-diagram abstraction, requirements-to-architecture workflow, MagicGrid problem-to-solution ordering, three-view diagram families, DoDAF/UAF-style view chains, DoDAF作战场景分析, 装备需求论证, 作战视图/能力视图/系统视图, CV/OV/SV view-product modeling, diagram visual-quality repair, non-multimodal draw.io review, or a complete systems-engineering case study from requirements to verified rendered diagrams and report.
---

# Drawio MBSE

## What This Skill Does

Use this skill to turn a requirements document into ARCADIA-style architecture diagrams via draw.io (drawio-mcp), generate `.drawio` files from reusable assets/templates, export rendered SVG/PNG evidence, and write a reviewable markdown report. It also works in reverse when the user gives you existing diagrams and wants a verification pass.

The skill treats visual quality as a hard engineering gate, not a cosmetic final pass. A diagram is not complete while nodes overlap, swimlane/container headers are invaded, Chinese labels are clipped/covered, edges cross without jump/routing intent, edge labels sit unreadably on lines, arrows pass through unrelated boxes, routes take long perimeter detours, routes hug container borders, sequence messages span multiple swimlanes as one long line, or notes/legends sit against the canvas edge.

For complex diagrams, use asset-first generation: select a page template from `assets/templates/`, fill reusable fragments from `assets/fragments/`, and use `assets/styles/` as the source of style, spacing, and text-safety constants. Do not freehand a dense page from scratch when a template exists.

The skill is self-contained for page aesthetics. Do not rely on external page-design skills, external style guides, or paths outside this skill at runtime. Use [mbse-visual-design-system.md](references/mbse-visual-design-system.md), `assets/layout/visual-design-profiles.json`, and the bundled validators as the source of truth for formal MBSE beauty rules.

## MagicGrid Problem-to-Solution Workflow

For complex MBSE deliveries, the workflow starts from problem-domain analysis, not from diagram families, BDD/IBD, or report layout.

The required order is:

`operating environment -> external actors/systems -> system context -> stakeholders -> functional/performance/constraint requirements -> requirement diagram/table -> use cases -> activity diagrams -> success/failure sequence diagrams -> logical architecture BDD/IBD -> internal component allocation -> swimlane allocation`

Rules:

- Do not begin complex work by choosing classification, connection, or flow/sequence diagram families.
- Do not begin complex work by choosing BDD/IBD or whitepaper structure first.
- `FULL_SEMANTIC_MBSE` uses the MagicGrid chain as the problem-to-solution backbone and adds the semantic evidence required by the source scope. DoDAF/UAF AV/CV/OV/SV/SvcV/DIV/RV continuity is mandatory only when the DoDAF operational scenario gate applies or the user explicitly asks for DoDAF/UAF-native products.
- `LIGHTWEIGHT` may tailor the chain, but it still requires a minimal source chain for operating context, stakeholder/requirement origin, use-case/interface rationale, and a traceability note.
- A package that jumps directly from requirements text to BDD/IBD, internal component diagrams, or whitepaper prose without context/use-case/activity/sequence evidence is incomplete.

### MagicGrid Evidence-Page Decomposition

MagicGrid/BOK methodology pages are model pages with evidence backing, not plain relationship graphs. When reproducing or generating pages such as method-chain, behavior-triad consistency, subsystem state packs, traceability spines, or structure-to-parameter extraction, the agent must first complete the underlying model and method correspondence before invoking any layout solver.

Required decomposition rules:

- Preserve matrix/table/rule/verification content as model evidence in `matrices.md`, `view-product-register`, `magicgrid-methodology.json`, or inventory entries with `render_policy: "matrix_only"` / `renderPolicy: "matrix_only"` when the content is primarily textual or tabular. Do not force large verification matrices into the image.
- Render only diagram-useful summaries in the picture: phase anchors, model nodes, traceability keys, matrix IDs, rule IDs, verification anchors, and 1-2 line evidence summaries. Full matrix rows belong in the document/model evidence unless the user explicitly asks for a table-heavy figure.
- Preserve lane semantics as physical `lanes` or `containers` with child ownership. Activity, sequence, and state-machine views must not collapse into flat side-by-side boxes.
- Preserve method-page structure: title/header, main model body, behavior lanes, interface/port structure, traceability spine, and compact legend/anchor rail are separate regions with reserved coordinates.
- Preserve interface evidence explicitly: ports, item flows, internal interfaces, trigger sources, and verification links need concrete source/target elements or compact anchor nodes. The full rows that prove them can live in matrix/document evidence.
- Preserve edge semantics with visible short keys plus document-backed matrix/legend rows. Long labels can move to `matrices.md` or `magicgrid-methodology.json`, but the connector must still show its keyed identity.

Auto-graph is the coordinate and route solver. It can solve routing, anchors, text annotation placement, and obstacle avoidance for the structures it receives, but it must not be expected to infer missing MagicGrid model elements, method-stage correspondence, ports, lanes, or traceability anchors from a simplified node-edge graph. If the generated PNG/SVG looks like a simple concept graph while the reference represents a model/methodology page, treat the defect as an inventory/model-completion failure first, then inspect solver limitations.

## DoDAF Operational Scenario Gate

Use [dodaf-operational-scenario-methodology.md](references/dodaf-operational-scenario-methodology.md) when the task involves explicit combat scenarios, mission threads, weapon-system requirement argumentation, operational architecture, joint operations, command-and-control, reconnaissance, strike, air defense, island seizure/control, red/blue force interaction, or Chinese triggers such as `DoDAF作战场景分析`, `装备需求论证`, `作战视图`, `能力视图`, `系统视图`, `作战体系设计`, `舰空导弹`, or `联合夺岛作战`.

For these tasks, DoDAF is the primary semantic delivery framework. MagicGrid remains the front-door reasoning sequence used to populate and validate DoDAF view products; it does not replace AV/CV/OV/SV/SvcV/DIV/RV products and matrices. ARCADIA-style classification, connection, and flow/sequence diagrams are derived presentation groupings over the DoDAF model, not substitutes for it.

Do not promote a package to the DoDAF operational scenario gate merely because it uses DoDAF/UAF terminology, traceability language, or a "mission thread" phrase in a business or enterprise IT context. If the source is an enterprise, data-platform, SaaS, or business architecture package without explicit combat, weapon-system, or operational-force context, keep it in `FULL_SEMANTIC_MBSE` without the DoDAF operational scenario gate.

Select `FULL_SEMANTIC_MBSE` by default for DoDAF operational scenario work unless the user explicitly asks only for local visual repair, a single lightweight component/interface diagram, or existing-diagram geometry review. Before any three-view diagram plan, create a DoDAF view-product register and matrices that cover the operational chain:

`AV context -> CV capabilities -> CV-6 capability/activity mapping -> OV-1 concept -> OV-2 resource flows -> OV-5b activities/performers -> OV-6b states -> OV-6c event traces -> SV/SvcV realization -> DIV data concepts -> RV/verification`

At minimum, DoDAF operational scenario packages must represent AV-1/AV-2, CV-1/CV-2/CV-6, OV-1/OV-2/OV-5b/OV-6b/OV-6c, applicable SV/SvcV products, DIV-1, and RV/verification closure. If a view product is not rendered, record it as `matrix_only` or `omitted` with rationale; do not collapse it into generic three-view prose.

## MagicGrid Methodology Contract Gate

Load [magicgrid-methodology-gates.md](references/magicgrid-methodology-gates.md) during normal drawio-mbse work whenever the request reaches semantic method evidence. Create and validate `magicgrid-methodology.json` when `FULL_SEMANTIC_MBSE` is selected, when behavior artifacts include activity/sequence/state-machine content, or when parametric diagrams, MoE/MOP, requirements, or verification closure are present.

When the task asks to reproduce, audit, or approximate the MagicGrid BOK methodology-split reference, also load [magicgrid-bok-model-decomposition.md](references/magicgrid-bok-model-decomposition.md). The decomposition reference is mandatory for `reference/magicgrid-bok-model-style/generated/methodology-split/` and similar sheets because the correct output is a model package with many rendered subviews plus document evidence, not merely five simple diagrams.

The methodology contract is not required for simple component diagrams, visual repair, or existing-diagram geometry review unless behavior or parametric methodology evidence is present. Preserve the `LIGHTWEIGHT` path for scoped diagrams that only need local glossary, traceability, layout, render, and report truth.

Behavior clusters must satisfy this invariant exactly:

`set(activity.swimlanes) == set(sequence.lifelines) == set(state_machine.owners)`

Every participant must have exactly one state-machine owner. Event IDs must trace across activity flows, sequence messages, and state transition trigger IDs within the same behavior cluster.

Parametric evidence must satisfy this structure-to-parameter chain exactly:

`block/value_property/port/interface/item_flow -> constraint parameter -> moe/requirement/verification_case`

Required critical finding type names are `behavior_participant_set_mismatch`, `behavior_event_untraced`, `parametric_parameter_missing_structural_source`, and `parametric_parameter_missing_forward_trace`; use the full vocabulary in [magicgrid-methodology-gates.md](references/magicgrid-methodology-gates.md) when reviewing methodology failures.

## Hard Delivery Rule

Final delivery MUST be gated by the bundled validator, not by visual confidence or a geometry-only pass:

```bash
python3 scripts/validate_mbse_delivery.py diagram.drawio \
  --design-brief diagram-design-brief.json \
  --element-inventory element-inventory.json \
  --layout-plan layout-plan.json \
  --resolved-layout resolved-layout.json \
  --methodology-contract magicgrid-methodology.json \
  --require-methodology-contract \
  --out-dir review-evidence \
  --xvfb \
  --export-timeout 180 \
  --step-timeout 300
```

Use `--methodology-contract magicgrid-methodology.json` and `--require-methodology-contract` when `FULL_SEMANTIC_MBSE`, behavior-triad, parametric, MoE/MOP, requirements, or verification-closure evidence is in scope. Omit those flags for valid `LIGHTWEIGHT` component diagrams, visual repair, and existing-diagram geometry review unless methodology evidence is present.

### Required Rendered Output Contract

For generated diagrams, `.drawio` and `resolved-layout.json` are intermediate artifacts, not sufficient review output. A reviewable package must include fresh rendered evidence under the same `review-evidence/` directory:

- User-facing inspection starts from rendered files, not source XML. The final answer or handoff must list the exact SVG and PNG paths that the user should open first.
- `review-evidence/svgs/pageN.svg` for every page, exported by `scripts/export_drawio_pages.py`.
- `review-evidence/pngs/pageN.png` for every page, exported by the same run.
- `review-evidence/svg-review.json` and `review-evidence/svg-review.md` from `scripts/review_svg_render.py`.
- `review-evidence/contact-sheet.png` and `review-evidence/squint-sheet.png` for visual inspection.
- `review-evidence/validate-mbse-delivery.json` from the full delivery validator when final delivery is claimed.

Do not tell the user "the diagram is ready to inspect" if only `diagram.drawio`, `layout-plan.json`, or `resolved-layout.json` exists. If draw.io CLI export is unavailable, state that the package is blocked at rendered-evidence generation and provide the exact missing executable or command failure. Static layout gates can prove coordinate consistency, but they cannot replace the SVG text/layout gate because edge labels, CJK text placement, connector masking, and renderer-specific clipping are only observable after SVG export.

When reporting completion, include a short "inspection paths" block with at least:

- `diagram.drawio`
- `review-evidence/svgs/`
- `review-evidence/pngs/`
- `review-evidence/svg-review.md`
- `review-evidence/contact-sheet.png`
- `review-evidence/squint-sheet.png`
- `review-evidence/validate-mbse-delivery.json`

If any of those paths is missing, do not describe the output as a complete diagram package. Use "intermediate solver output" or "blocked before rendered evidence" instead.

The validator runs design-brief review when `--design-brief` is provided, layout-plan review when `--layout-plan` is provided, geometry review, headless PNG/SVG export, SVG text/layout review, aesthetics review, evidence-freshness review, contact-sheet generation, and squint-sheet generation. If it returns non-zero, the package is not deliverable. Repair the design brief, inventory/layout plan, and `.drawio` model, then rerun the validator; do not write a final report that claims quality while `design-brief-review.json`, `layout-review.json`, `geometry-review.json`, `svg-review.json`, `aesthetic-review.json`, or `evidence-freshness-review.json` contains critical findings.

Export is memory-safe by default. The validator passes a per-page export timeout to `export_drawio_pages.py`; that exporter runs each draw.io/Electron export in an isolated temporary profile, starts it as a process group, and kills the group on timeout. If a runtime reports memory pressure, reduce `--scale`, split the diagram package, or add an explicit per-export guard such as `--export-max-memory-mb 4096`; do not repeatedly run the raw desktop CLI in the same profile.

Warnings are not silent passes. If warnings remain, either repair them or rerun with an explicit scoped allowance such as `--allow-svg-warnings`, then list every remaining warning class and justification in the report.

Common failure pattern to avoid: a page can show `0 geometry critical` and still fail rendered quality because labels overlap text, labels sit on connector paths, or swimlane headers are visually compressed. SVG-review critical findings are equal to geometry critical findings.

Common evidence-staleness pattern to avoid: old `review-evidence/*.json`, old `mbse-report.md`, or old `mbse-report.pdf` can falsely claim `0 critical` after the review scripts have been tightened. Treat any review file older than its input SVG/PNG, `.drawio`, or bundled review script as invalid. Run `check_review_evidence_fresh.py` or the full `validate_mbse_delivery.py` before trusting a report.

Evidence-integrity rule: if a report, handoff, or verdict cites `semantic-gate-decision.md`, `view-product-register`, `matrices.md`, `diagram-design-brief.json`, `element-inventory.json`, `layout-plan.json`, `resolved-layout.json`, `validate-mbse-delivery.json`, PNGs, or PDF evidence, those files must exist in the working tree or artifact directory. A PASS that depends on missing or stale files is a report-truth defect and must be treated as FAIL.
For DoDAF operational scenario work, missing required evidence is not a soft warning. If the requested scope requires the DoDAF gate and any cited gate, register, matrix, layout, validation, render, or reviewer artifact is missing, stale, or only described in prose, treat the package as not deliverable.

Do not use `--allow-geometry-warnings`, `--allow-svg-warnings`, or `--allow-aesthetic-warnings` during normal generation just to make a delivery pass. Those flags are only for narrowly justified legacy/export-portability cases after the PNGs have been opened and the report names the exact warning class. Dense line crossings, label/node overlap, line-through-label defects, and connector routes through cells are never acceptable warnings.

Use `--subagent-summary review-evidence/subagent-wave-summary.md` to gate delivery on subagent verdicts. The validator checks that the file exists, declares 9/9 agents executed, names all 9 agents by role, and is not in BLOCKED state. The subagent-summary review is included in the total critical count and blocks delivery when findings exist.

### Physical Anti-Cheating Gates

Strict delivery treats `diagram-design-brief.json` and `element-inventory.json` as physical contract inputs. Required pages must stay at 100% page coverage, required nodes must stay at 95% or higher node coverage, and required edges must stay at 90% or higher edge coverage. Legend rows, notes, Markdown prose, and report text cannot substitute for physical pages, containers, swimlanes, nodes, edges, or lanes.

The `LIGHTWEIGHT` and `FULL_SEMANTIC_MBSE` gates automatically handle the lane type. `CONTAINER_KEYS` in `mbse_invariants.py` covers `containers`, `swimlanes`, `groups`, and `lanes`. Sequence/activity lanes (OV-5b performer swimlanes, OV-6c lifeline lanes) stored under the `"lanes"` key are fully visible to the invariant checker. The contract auditor checks lanes at every pipeline stage: inventory→layout, layout→XML, and inventory→XML via `_collect_keyed(doc, CONTAINER_KEYS)`.

Normal delivery is strict delivery. `--allow-missing-resolved-layout`, `--skip-export`, and `--allow-*warnings` are non-deliverable review only and must not be used to produce a final PASS.

To avoid false positives, mark non-rendered or summary-only contract items explicitly in `element-inventory.json` or `diagram-design-brief.json`:

- `render_policy: "required"`: default; counted by physical coverage gates.
- `render_policy: "matrix_only"`: represented in a matrix/table rather than a physical diagram entity; not counted by page/node/edge physical coverage.
- `render_policy: "omitted"`: intentionally not rendered; requires omission rationale in semantic gate evidence.
- `render_policy: "optional"` or `required_physical: false`: not counted by physical coverage, but still available for traceability review.

Use `FULL_SEMANTIC_MBSE` for final mission/system-of-systems reports and `LIGHTWEIGHT` for simple component/interface diagrams or existing-diagram repair. In `LIGHTWEIGHT`, professional report dimensions such as ICD, DIV-1, MOE/MOP, quantitative model, and verification closure are advisory unless the user asks for a final technical report.

### Git Hook Sandbox

Preview hook installation before changing local Git hooks:

```bash
rtk bash scripts/install_hooks.sh --dry-run
```

Install the commit-time sandbox when the user wants repository enforcement:

```bash
rtk bash scripts/install_hooks.sh
```

The hook inspects staged `.drawio`, `.xml`, `diagram-design-brief.json`, `element-inventory.json`, `layout-plan.json`, `resolved-layout.json`, and `mbse-report.md` files. Hook tests must use temporary repositories or dry-run and must not overwrite an existing hook without a timestamped backup. This is a commit-time sandbox, not a replacement for explicit review evidence from the normal delivery validators.

## Runtime Vision Self-Detection & Bifurcated Validation Paths (运行时视觉自检测与双路径校验)

Before completing the review and finalizing any report, the agent MUST evaluate its own vision capabilities using the following self-detection prompt:
> **Self-Evaluation Mental Check**: *Do I have native multimodal vision capabilities active in my current runtime session that allow me to directly open, inspect, and analyze rendered PNG/SVG files (specifically contact-sheet.png and squint-sheet.png)?*

Based on the answer, branch into the appropriate validation path:

### Path A: Multimodal Vision Path (多模态视觉路径 - 适用于有视觉能力模型)
- **Visual Auditing**: Open and visually inspect `review-evidence/contact-sheet.png`, `review-evidence/squint-sheet.png`, and individual page PNGs. Perform squint sheet analysis (5/10/20 px blur) to confirm visual hierarchy, spatial density, color-code semantic consistency, and CJK text-safety.
- **Output Document**: Write a comprehensive `review-evidence/visual-confirmation.md` note recording the visual findings, page-level visual verdicts (PASS/WARN/FAIL), and squint sheet analysis details.

### Path B: Non-Multimodal Static Path (非多模态静态路径 - 适用于无视觉能力模型)
- **Deterministic Reliance**: Rely strictly on the deterministic validation scripts (`review_drawio_geometry.py`, `review_svg_render.py`, `validate_mbse_delivery.py`). The JSON and markdown files generated by these validators will act as the "eyes" of the agent.
- **Strict 7 Layout Validation Gates**: The agent must verify that the diagram passes all **7 static validation gates** designed for local execution (specified in detail in `references/layout_backend_design.md`):
  1. **Gate 1: `resolved-layout.json` Schema Validation Gate**
  2. **Gate 2: Coordinate Parent-Relative Transform Gate** (relative parent-bounds matching)
  3. **Gate 3: Port constraints side/order Gate** (validating fixed ports spacing and routing exit/entry)
  4. **Gate 4: Edge route obstacle Gate** (connectors must NOT cross node text, container titles, or notes rails)
  5. **Gate 5: Route preservation Gate** (waypoint coordinates matching ELK layouts)
  6. **Gate 6: MaxGraph compatibility Gate** (static scan of the `.drawio` XML to ensure zero MaxGraph proprietary styles/events/plugins exist)
  7. **Gate 7: draw.io roundtrip Gate** (validate that the XML renders seamlessly through draw.io headless CLI export)
- **Visual Handoff Request**: Since the agent cannot visually inspect the PNGs, it MUST NOT claim visual confirmation. Instead, it must write a structured visual review handoff document `review-evidence/visual-confirmation-handoff.md` delegating the final aesthetic/clipping inspection to the user or a vision-capable subagent.

## Subagent Review Gates

Use the bundled reviewer subagents when the runtime supports local subagents:

- `drawio-mbse-planning-checker` runs before draw.io XML is written. It independently checks `diagram-design-brief.json`, `element-inventory.json`, `layout-plan.json`, traceability coverage, page capacity, edge-label strategy, rail/gutter reservations, and diagram-family separation. If the checker returns `FAIL`, repair the design brief, inventory, or layout plan before creating XML.
- `drawio-mbse-dodaf-operational-architect` runs before draw.io XML is written when the DoDAF Operational Scenario Gate applies. It independently checks DoDAF gate selection, view-product register, native matrices, capability-to-activity-to-system traceability, DIV/RV closure, and invalid collapse into generic ARCADIA three-view groupings.
- `drawio-mbse-whitepaper-author` runs when a final report is required. It writes `mbse-report.md` as a formal MBSE model-analysis, system design, or operational architecture whitepaper based on model evidence, matrices, and rendered figures. It is an author, not a reviewer.
- `drawio-mbse-reviewer` runs after final PNG/SVG export and visual inspection. It independently checks rendered PNG/SVG evidence, connector routing, edge-label keys, inventory-to-XML consistency, stale-render risk, report truth, and PDF export evidence. If the reviewer returns `FAIL`, repair the deliverable and rerun the validator and reviewer.

These gates are part of the skill workflow, not optional polish. In Claude Code, proactively invoke the named subagents when they are installed under `.claude/agents/` or `~/.claude/agents/`. In Codex or another runtime, invoke the matching agent/config when available. If subagents are unavailable, perform the same checklist in the main process and save equivalent evidence files:

- `review-evidence/planning-checker-review.md`
- `review-evidence/dodaf-operational-architect-verdict.md` when the DoDAF Operational Scenario Gate applies
- `review-evidence/whitepaper-author-handoff.md` when a final report is required
- `review-evidence/reviewer-verdict.md`

The final delivery evidence MUST state whether each gate was performed by subagent or by main-process fallback, include the verdict, and link the evidence path. Keep process evidence out of `mbse-report.md`; place it in `review-evidence/subagent-wave-summary.md`, `review-evidence/whitepaper-author-handoff.md`, or a delivery evidence note. Do not claim final delivery when required evidence files are missing.

## Parallel Subagent Workflow

When Claude/Codex local subagents are available, the main agent must act as orchestrator and result collector. It assigns specialist checks, waits for verdicts, merges evidence, repairs failures, and writes `review-evidence/subagent-wave-summary.md`. It must not replace missing specialist evidence with self-certification.

Wave A `Pre-generation parallel checks` runs before XML generation:

- `drawio-mbse-semantic-architect`: scenario gate, FULL_SEMANTIC_MBSE view-chain continuity, render omissions, lightweight exemption protection.
- `drawio-mbse-dodaf-operational-architect`: DoDAF operational scenario gate, native view-product register, AV/CV/OV/SV/SvcV/DIV/RV matrices, capability-to-activity-to-system traceability, and invalid three-view collapse protection. Run this when the source includes combat, mission-thread, weapon-system requirement, operational architecture, CV/OV/SV, or Chinese DoDAF triggers.
- `drawio-mbse-planning-checker`: design brief, inventory, page capacity, rail/gutter strategy, edge-label plan, layout-plan readiness.
- `drawio-mbse-contract-auditor`: brief/inventory/layout existence, `brief_layout_type_demoted`, page/node/edge coverage, anti-structural-evaporation checks.

Wave B `Post-generation parallel checks` runs after XML/export and report authoring inputs are available:

- `drawio-mbse-physical-validator`: `validate_layout_plan.py`, `validate_resolved_layout.py`, `review_drawio_geometry.py`, SVG/aesthetic validators, and `validate_mbse_delivery.py`.
- `drawio-mbse-reviewer`: rendered PNG/SVG defects, connector routing, inventory/XML consistency, stale-render risk, report truth, and PDF evidence.
- `drawio-mbse-whitepaper-author`: generates the formal `mbse-report.md` model-analysis, system design, or operational whitepaper from source facts, semantic model evidence, applicable matrices, inventory, and rendered figures; saves `review-evidence/whitepaper-author-handoff.md`.
- `drawio-mbse-content-reviewer`: `mbse-report.md` professional content quality and AI process-log rejection.
- `drawio-mbse-evidence-integrity-auditor`: `evidence-freshness-review.json`, hook evidence, sync coverage, report freshness, and subagent summary completeness.

Wave C `Main-agent collection` writes `review-evidence/subagent-wave-summary.md` with each required subagent verdict, evidence path, PASS/FAIL status, and required repairs. Final delivery is blocked if any required subagent verdict is missing or `FAIL`.

If subagents are unavailable, perform the same checks as `main-process fallback`, save equivalent evidence files, and label every fallback verdict `main-process fallback` in the final report and subagent-wave summary.

## Whitepaper Authoring Gate

Whenever `mbse-report.md`, report Markdown, or a PDF source report is part of delivery, first run or request `drawio-mbse-whitepaper-author`. Save the author handoff as `review-evidence/whitepaper-author-handoff.md` and include it in `review-evidence/subagent-wave-summary.md`.

The report body must be a serious system design / operational whitepaper / engineering paper, not a delivery-status report. It must derive claims from source requirements, the semantic gate decision, applicable MagicGrid/ARCADIA/DoDAF evidence, `diagram-design-brief.json`, `element-inventory.json`, and rendered diagrams. It should embed rendered PNG figures when available and include formal sections for the applicable scope: system context, ConOps or usage scenarios, capability/requirement mapping, behavior evidence, functional architecture, interface/data architecture, MOE/MOP/MOS or equivalent measures, quantitative or algorithmic closure where relevant, verification closure, and a source traceability appendix.

For DoDAF operational scenario work, the report must be DoDAF/UAF-native. It must include a `DoDAF/UAF View Product Register` table that maps every required view product to its artifact path, rendered figure/table reference, source evidence, and omission rationale if not rendered. It must present OV/SV/SvcV/DIV/RV products as first-class model products. ARCADIA classification/connection/flow families may appear only as derived visualization groupings; a report that treats them as a substitute for DoDAF/UAF view products fails this gate. For non-DoDAF `FULL_SEMANTIC_MBSE`, do not require this register unless the user explicitly requested DoDAF/UAF-native products.

Process evidence such as validator commands, warning counts, script names, reviewer workflow, or repair history belongs in `review-evidence/`, not in `mbse-report.md`.

Bundled whitepaper-author resources:

- `agents/drawio-mbse-whitepaper-author.md`
- `agents/drawio-mbse-whitepaper-author.toml`

## Report Content Gate

Whenever `mbse-report.md`, report Markdown, or a PDF source report is part of delivery, run or request `drawio-mbse-content-reviewer` before final acceptance. Save the result as `review-evidence/content-reviewer-verdict.md` and include it in `review-evidence/subagent-wave-summary.md`.

Content review is separate from geometry, SVG, resolved-layout, and freshness gates. Geometry success cannot compensate for AI process-log report content. Final reports must read as professional system design documents or engineering papers: ConOps, capability matrix, functional architecture, physical architecture, interface/data architecture, ICD/DIV-1, MOE/MOP, quantitative model, and verification closure must be present when applicable, and every major report claim must map to the design brief, inventory, or rendered diagrams.

For DoDAF operational scenario work, content review must fail the report if it lacks a DoDAF/UAF View Product Register; if OV-1/OV-2/OV-5b/OV-6c, SV/SvcV traceability, resource-flow/interface matrices, DIV-1, and RV/verification closure are collapsed into generic "three-view families"; or if omitted view products are not represented as explicit matrix/table artifacts with rationale. For non-DoDAF `FULL_SEMANTIC_MBSE`, evaluate MagicGrid/ARCADIA semantic evidence and report-to-inventory truth without forcing DoDAF operational products.

Bundled content-reviewer resources:

- `agents/drawio-mbse-content-reviewer.md`
- `agents/drawio-mbse-content-reviewer.toml`

## Prerequisites

### drawio-mcp MCP server (for inline rendering)

Configure in project `.mcp.json`:

```json
{
  "mcpServers": {
    "drawio": {
      "command": "npx",
      "args": ["-y", "@drawio/mcp"]
    }
  }
}
```

Available MCP tools:
- `create_diagram` — renders draw.io XML inline in chat
- `search_shapes` — searches 10,000+ stencil shapes
- `open_drawio_xml` — opens XML as a diagram in the browser

### draw.io CLI (for SVG/PNG export — required)

Install the draw.io desktop AppImage for headless export:

```bash
mkdir -p ~/.local/drawio
curl -sL https://github.com/jgraph/drawio-desktop/releases/download/v26.2.2/drawio-x86_64-26.2.2.AppImage \
  -o ~/.local/drawio/drawio
chmod +x ~/.local/drawio/drawio
```

Preferred export usage:

```bash
python3 scripts/export_drawio_pages.py input.drawio --out-dir review-evidence --xvfb
```

The script wraps the draw.io desktop CLI, exports every page to `pngs/pageN.png` and `svgs/pageN.svg`, supports `xvfb-run -a` for headless Linux, and fails on missing or too-small files. It uses a temporary draw.io/Chromium profile for every page-format export, enforces `--timeout`, and can apply `--max-memory-mb` when an environment needs a hard guard.

Direct CLI fallback for one-off diagnosis only:

```bash
xvfb-run -a ~/.local/drawio/drawio -x -f png -p 0 --scale 2 --border 10 -o out.png input.drawio
xvfb-run -a ~/.local/drawio/drawio -x -f svg -p 0 --embed-diagram --border 10 -o out.svg input.drawio
```

Key flags: `-x` (export), `-f` (format: pdf/png/jpg/svg), `-p` (page index), `-a` (all pages, PDF only), `--scale 2` (2x resolution), `--embed-diagram` (self-contained SVG). Do not use the direct fallback for full package export because it has no process-group cleanup, timeout, or isolated profile.

## Scenario Gate Decision

Before creating `diagram-design-brief.json`, `element-inventory.json`, `layout-plan.json`, `resolved-layout.json`, or XML, choose exactly one semantic gate and record the decision at `review-evidence/semantic-gate-decision.md`.

The semantic gate is a scope and traceability contract. `resolved-layout` validation remains a presentation gate, not the semantic source of truth.

Use `LIGHTWEIGHT` when the request is scoped to simple component diagrams, local interface diagrams, visual repairs, or existing-diagram reviews where the user asks for geometry/render/report truth only. `LIGHTWEIGHT` still requires a local glossary, three-view plan when applicable, cross-view traceability, and existing layout/render evidence, but must not require full AV/CV/OV/SV/SvcV/DIV/RV matrices unless full-gate triggers are present.

Use `FULL_SEMANTIC_MBSE` when the source includes any trigger string or concept: `complex combat`, `mission thread`, `vignette`, `OODA-style operational cycle`, `system-of-systems`, `enterprise collaboration`, `DoDAF/UAF`, `capability-to-activity-to-system/service traceability`, `MOS/MOE/MOP`, `RV/verification closure`, `DoDAF作战场景分析`, `装备需求论证`, `作战视图`, `能力视图`, or `系统视图`.

When `## DoDAF Operational Scenario Gate` applies, record `DoDAF operational scenario: yes` in `review-evidence/semantic-gate-decision.md`, load [dodaf-operational-scenario-methodology.md](references/dodaf-operational-scenario-methodology.md), and treat the DoDAF view-product register and matrices as the semantic source of truth before ARCADIA-derived presentation grouping.

For `FULL_SEMANTIC_MBSE`, preserve a first-class semantic model chain before final diagram selection. If the DoDAF operational scenario gate applies, DoDAF/UAF view products are the primary model deliverables and the three ARCADIA-style diagram families are only derived presentation groupings. In that case, required evidence includes a DoDAF/UAF View Product Register, `CV-6`, `OV-1`, `OV-2`, `OV-5b`, `OV-6b`, `OV-6c`, `SV-5a / SvcV-5`, `OV-3 / SV-6 / SvcV-6` as applicable, `DIV-1`, and `RV / verification`. If the DoDAF operational gate does not apply, do not force DoDAF/UAF products; use the MagicGrid problem-to-solution chain, ARCADIA-style semantic traceability, and only the view-product/matrix artifacts explicitly needed by the source scope.

`review-evidence/semantic-gate-decision.md` template:

```markdown
# Semantic Gate Decision

## Selected gate
LIGHTWEIGHT | FULL_SEMANTIC_MBSE

## DoDAF operational scenario
yes | no

## Trigger or exemption evidence
- Source terms or scoped exemption that justify the selected gate.
- For DoDAF operational scenarios: combat, mission-thread, weapon-system, operational architecture, CV/OV/SV, or Chinese trigger terms that justify the DoDAF path.

## Source scope
- Included scenarios, systems, actors, activities, data, measures, and verification concerns.

## Required semantic evidence
- For LIGHTWEIGHT: glossary, diagram-family plan when applicable, cross-view traceability, and render/layout evidence.
- For FULL_SEMANTIC_MBSE without DoDAF operational scenario: MagicGrid evidence for context, stakeholders, requirements, use cases, behavior, logical architecture, traceability, measures, and verification closure as applicable.
- For DoDAF operational scenarios: load `references/dodaf-operational-scenario-methodology.md`; create a DoDAF/UAF View Product Register; represent AV context, CV capabilities, CV-6, OV-1, OV-2, OV-5b, OV-6b, OV-6c, SV/SvcV realization, DIV-1, and RV/verification closure.

## Render omission log
- View product:
- Rendered? yes/no
- If not rendered, rationale:
- Represented data or matrix location:

## Checker/reviewer handoff
- Planning-checker evidence path:
- Reviewer gate-choice notes:
```

## Default Workflow

1. Read the source requirements or existing diagrams and load [arcadia-viewpoints.md](references/arcadia-viewpoints.md). If the source is a DoDAF operational scenario, also load [dodaf-operational-scenario-methodology.md](references/dodaf-operational-scenario-methodology.md).
2. Apply `## Scenario Gate Decision` and write `review-evidence/semantic-gate-decision.md` before any design brief, inventory, layout, resolved-layout, or XML work.
3. Do a pre-modeling pass before drawing:
   - apply the MagicGrid front-door chain first for complex MBSE work: operating environment, external actors/systems, system context, stakeholders, functional/performance/constraint requirements, requirement diagram/table, use cases, activity diagrams, success/failure sequence diagrams, logical architecture, internal component allocation, and swimlane allocation;
   - identify engineering concerns: stakeholders, operational need, functional behavior, non-functional constraints, IVVQ/verification, safety/security/performance, lifecycle/reuse, and deployment constraints;
   - create a local glossary in the output language requested by the user;
   - separate the intended diagrams into classification, connection, and flow/sequence views.
4. If `FULL_SEMANTIC_MBSE` is selected and the DoDAF operational scenario gate applies, build the DoDAF/UAF model package before any three-view diagram plan:
   - create `view-product-register.md` or `view-product-register.json` listing each required AV/CV/OV/SV/SvcV/DIV/RV view product, its purpose, artifact path, rendered/non-rendered status, figure/table reference, and source traceability;
   - create or update `matrices.md` with native view-product sections for AV-1/AV-2, CV-1/CV-2/CV-6, OV-1/OV-2/OV-5b/OV-6c, SV/SvcV traceability, resource-flow/interface matrices, DIV-1, measures, requirements, and verification closure;
   - use the chain in [dodaf-operational-scenario-methodology.md](references/dodaf-operational-scenario-methodology.md) and include OV-6b state behavior plus applicable SV-10b/SV-10c or SvcV equivalents when system/service behavior matters;
   - use DoDAF/UAF view-product IDs as first-class page or matrix identities in `diagram-design-brief.json` and `element-inventory.json`;
   - only then derive ARCADIA-style classification, connection, and flow/sequence presentation groupings if they help readability.
5. If `FULL_SEMANTIC_MBSE` is selected but the DoDAF operational scenario gate does not apply, build a MagicGrid/ARCADIA semantic package before drawing: context, stakeholders, requirements, use cases, activity/sequence/state evidence when behavior matters, logical architecture, interface/data traceability, measures, and verification closure. Do not create DoDAF operational products unless the user explicitly requested DoDAF/UAF view products.
6. Build a view/matrix decomposition plan for the chosen semantic gate. For `LIGHTWEIGHT`, this may be the familiar classification/connection/flow family split. For non-DoDAF `FULL_SEMANTIC_MBSE`, it is a MagicGrid evidence decomposition that may include requirement tables, traceability matrices, rule/verification regions, and only the diagrams that are useful. For DoDAF operational `FULL_SEMANTIC_MBSE`, it is a derived presentation index over the DoDAF/UAF register:
   - **Classification diagram family**: component/function/type trees; use it for composition, constitution, derivation, inheritance, and ownership relationships.
   - **Connection diagram family**: component instances, interfaces, communication links, exchanged data, and dependency direction.
   - **Flow/sequence diagram family**: concrete capability paths, including actions, states, guards, and logical decisions.
   - Important: "three-view" means three **diagram categories/families**, not exactly three drawings, and it is not mandatory when matrices/tables are the clearer first-class view product. Complex systems usually need multiple diagrams and matrix/table regions per category.
   - In DoDAF operational `FULL_SEMANTIC_MBSE`, never claim the three families are the primary model; they are only a visual organization layer over the DoDAF/UAF register.
   - For MagicGrid BOK methodology-split reproduction, use [magicgrid-bok-model-decomposition.md](references/magicgrid-bok-model-decomposition.md) and split the five review sheets into many model subviews. Do not treat the number of reference PNGs as the number of required diagrams.
7. Check cross-view traceability before generating diagrams:
   - each connection-diagram instance must instantiate or refine a classification-diagram type;
   - each flow/sequence lifeline must come from the classification or connection view;
   - each flow/sequence message must correspond to connection-diagram interface data;
   - each lower-level function/component must refine a higher-level need or design decision.
8. Create `diagram-design-brief.json` using [mbse-visual-design-system.md](references/mbse-visual-design-system.md):
   - choose a bundled visual profile from `assets/layout/visual-design-profiles.json`;
   - define page preset, density, primary reading direction, semantic focus, palette, rails, routing gutters, note rail, legend rail, and split policy;
   - do not reference any external design skill path.
9. Validate the design brief:
   ```bash
   python3 scripts/validate_design_brief.py diagram-design-brief.json \
     --json-out review-evidence/design-brief-review.json \
     --md-out review-evidence/design-brief-review.md
   ```
10. Choose the closest existing asset template or fixture shape before writing XML:
   - OA classification / OA connection / SA context / SA function tree / LA layered components / LA interface detail / PA deployment / sequence swimlane, plus first-class evidence regions for matrices, tables, rules, and verification closure.
   - Fill fragments for title, swimlanes, nodes, edges, solved/externalized labels, legends, and evidence/table regions.
   - Use the style tokens for spacing, fonts, colors, routing gutters, and text thresholds.
11. Produce `element-inventory.json` before drawing. Include page kind, page preset, nodes, containers/swimlanes, ports/interfaces when applicable, edges, notes, compact rendered evidence anchors, non-rendered matrix/table/rule/verification evidence entries, and traceability IDs. Do not downgrade methods, ports, lanes, or traceability anchors into prose notes or ordinary concept boxes. If the source/reference page contains a visible matrix, checklist, validation table, or rule card whose content is mainly textual, represent the full content in `matrices.md`, `magicgrid-methodology.json`, or inventory entries marked `render_policy: "matrix_only"` / `renderPolicy: "matrix_only"` and render only a compact keyed anchor or summary in the diagram. For DoDAF operational scenario packages, every physical page must name its covered DoDAF/UAF view product IDs, and every non-rendered view product must have a `matrix_only` or `omitted` register entry with rationale.
12. Generate `layout-plan.json` from the inventory and design brief:
   ```bash
   python3 scripts/plan_drawio_layout.py element-inventory.json \
     --design-brief diagram-design-brief.json \
     --json-out layout-plan.json
   ```
13. Validate the layout plan before writing XML:
   ```bash
   python3 scripts/validate_layout_plan.py layout-plan.json \
     --json-out review-evidence/layout-review.json \
     --md-out review-evidence/layout-review.md
   ```
   If the layout plan fails, split the page, externalize labels, change the page preset, or choose a different diagram family. Do not fix this by freehand XML coordinates.
14. Run the planning-checker gate before writing XML:
   - Preferred: invoke `drawio-mbse-planning-checker` and save its response as `review-evidence/planning-checker-review.md`.
   - Fallback: perform the same checklist in the main process and save `review-evidence/planning-checker-review.md`.
   - Required checks: design brief pass, layout-plan pass, inventory completeness, traceability coverage, page capacity, split policy, reserved gutters/rails, stable semantic columns, edge-label plan with visible short keys, stable unique draw.io IDs, and no planned route through headers/nodes/note rails, along container borders, or through long perimeter detours.
   If the planning-checker verdict is `FAIL`, repair the design brief, element inventory, or layout plan before XML generation. Do not proceed by hand-adjusting coordinates to hide planning defects.
15. Generate a resolved layout and serialize it to draw.io XML:
   ```bash
   python3 scripts/generate_resolved_layout.py \
     --inventory element-inventory.json \
     --layout-plan layout-plan.json \
     --json-out resolved-layout.json \
     --backend auto-graph
   python3 scripts/serialize_resolved_layout.py \
     --resolved-layout resolved-layout.json \
     --drawio-out diagram.drawio
   python3 scripts/validate_resolved_layout.py \
     --resolved-layout resolved-layout.json \
     --drawio-file diagram.drawio \
     --json-out review-evidence/resolved-layout-review.json \
     --md-out review-evidence/resolved-layout-review.md
   ```
   Use `--backend auto-graph` for normal complex MBSE generation. The auto-graph backend converts the checked `layout-plan.json` into an auto-graph coordinated diagram, sends evidence regions as fixed obstacle boxes, uses auto-graph's orthogonal obstacle-aware route solver, fixed terminal-side anchors, multi-edge port shifting, and solved `textAnnotations` from Pretext/canvas text measurement when available, then converts the result back into the `resolved-layout.json` contract consumed by the draw.io serializer and 7 static gates. The serializer consumes solved node/edge text annotations as independent draw.io text cells so draw.io does not reflow labels at default positions. It still serializes only native `mxGraphModel` XML; no MaxGraph runtime objects or proprietary styles are written. If local development needs an unreleased auto-graph PR, set `DRAWIO_MBSE_AUTO_GRAPH_MODULE=/absolute/path/to/auto-graph/dist/index.js` for generation and record that in review evidence.
   Use `--backend elk` only when you explicitly need ELK layered graph solving for a package, and record that choice in the evidence. Use `--backend deterministic` only as a legacy/debug fallback or when Node dependencies are unavailable, and state that fallback in the evidence.
   For complex multi-page deliveries, build each page as a standalone `.drawio` file first (inventory → layout plan → resolved layout → XML → gates), then assemble into a single multi-page `.drawio` file. If the resolved-layout gate fails, repair the inventory/layout plan or serializer instead of hand-editing XML coordinates.
16. Use `create_diagram` to preview in chat, or `open_drawio_xml` to open in the browser for interactive editing. Write `.drawio` files to disk.
17. Produce rendered review evidence before asking for user inspection. This is the first user-facing output stage. At minimum, export PNG/SVG and run the SVG text/layout gate:
   ```bash
   python3 scripts/export_drawio_pages.py diagram.drawio \
     --out-dir review-evidence \
     --xvfb \
     --timeout 180
   python3 scripts/review_svg_render.py review-evidence/svgs \
     --json-out review-evidence/svg-review.json \
     --md-out review-evidence/svg-review.md
   ```
   The user-facing inspection paths are `review-evidence/svgs/pageN.svg`, `review-evidence/pngs/pageN.png`, `review-evidence/svg-review.md`, and later `contact-sheet.png` / `squint-sheet.png`. Do not stop at `/tmp/*.drawio` or `/tmp/*resolved-layout.json` unless the user explicitly asks only for intermediate solver evidence.
18. Run the hard delivery validator before final reporting:
   ```bash
   python3 scripts/validate_mbse_delivery.py diagram.drawio \
    --design-brief diagram-design-brief.json \
    --element-inventory element-inventory.json \
    --layout-plan layout-plan.json \
    --resolved-layout resolved-layout.json \
    --methodology-contract magicgrid-methodology.json \
    --require-methodology-contract \
    --out-dir review-evidence \
    --xvfb \
    --export-timeout 180 \
    --step-timeout 300
   ```
   If the validator reports any critical findings or unallowed warnings, split the diagram, resize/reposition nodes, reserve routing lanes, externalize labels, improve spacing/hierarchy, or add controlled waypoints; do not claim visual quality by inspection alone.
19. If you need to debug a failed validator pass, run the individual gates:
   ```bash
   python3 scripts/review_drawio_geometry.py diagram.drawio \
     --json-out review-evidence/geometry-review.json \
     --md-out review-evidence/geometry-review.md
   ```
20. Export every page to PNG/SVG with the draw.io CLI at 2x scale:
   ```bash
   python3 scripts/export_drawio_pages.py diagram.drawio --out-dir review-evidence --xvfb --timeout 180
   ```
21. Run the SVG render/text gate:
   ```bash
   python3 scripts/review_svg_render.py review-evidence/svgs \
     --json-out review-evidence/svg-review.json \
     --md-out review-evidence/svg-review.md
   ```
   If this gate reports critical findings, fix labels, text cells, routing gutters, or diagram decomposition before claiming rendered quality.
22. Create a contact sheet for visual audit:
   ```bash
   python3 scripts/make_png_contact_sheet.py review-evidence/pngs/page*.png \
     --out review-evidence/contact-sheet.png
   ```
23. Run the aesthetics gate and create a squint sheet:
   ```bash
   python3 scripts/review_visual_aesthetics.py diagram.drawio \
     --design-brief diagram-design-brief.json \
     --layout-plan layout-plan.json \
     --png-dir review-evidence/pngs \
     --json-out review-evidence/aesthetic-review.json \
     --md-out review-evidence/aesthetic-review.md
   python3 scripts/make_squint_sheet.py review-evidence/pngs \
     --out review-evidence/squint-sheet.png
   ```
24. Perform bifurcated visual/aesthetics inspection depending on your vision capability:
   - **Path A (Vision-Enabled)**: Inspect the rendered PNG images, SVG files, contact sheet, and squint sheet for layout and beauty quality: no crossed edges without jump/routing intent, no overlapping labels, no clipped Chinese text, no header intrusion, no long route/backtracking/perimeter loop, no connector hugging container borders, no cross-swimlane long message line, no cramped note/legend at the canvas edge, orthogonal routing, legible labels at 2x resolution, balanced whitespace, consistent color semantics, readable legends, and visual hierarchy that remains recognizable under 5/10/20 px blur.
   - **Path B (Non-Vision)**: Analyze the `aesthetic-review.json`, `geometry-review.json`, and `svg-review.json` output by the validators. Inspect the diagnostic data against all **7 static validation gates** (detailed in `references/layout_backend_design.md`) to evaluate layout quality, looking specifically for severe geometry clashes, parent-relative shifts, port ordering, note rail/title obstacles, MaxGraph event/plugin pollution, and draw.io export/roundtrip compliance.
25. Verify the diagrams against the source document: coverage, naming, traceability, orphan elements, diagram legibility, rendered-image quality, and visual polish.
26. Write the appropriate visual-confirmation/handoff document:
   - **Path A (Vision-Enabled)**: Write `review-evidence/visual-confirmation.md` after opening the contact sheet and squint sheet. Include page-level PASS/WARN/FAIL verdicts, squint sheet analysis, and visual risks note.
   - **Path B (Non-Vision)**: Write `review-evidence/visual-confirmation-handoff.md`. Present the Pass/Fail status of the 7 validation gates, note the paths to `contact-sheet.png` and `squint-sheet.png`, list specific aesthetic risks (e.g. CJK text truncation or line crossing densities), and explicitly delegate the final aesthetic/clipping inspection to the user or a vision-capable subagent.
27. Author the final report through the whitepaper authoring gate:
   - Preferred: invoke `drawio-mbse-whitepaper-author` after source facts, semantic gate evidence, matrices, inventory, and rendered figures are available.
   - Fallback: perform the same authoring work in the main process and save `review-evidence/whitepaper-author-handoff.md`.
   - Write `mbse-report.md` as a formal MBSE model-analysis / system design / operational architecture whitepaper. Embed rendered PNG figures when available, include a source traceability appendix, and derive claims from the model chain and matrices.
   - Do not put validator commands, warning cleanup, script names, XML generation notes, reviewer workflow, or repair history in `mbse-report.md`. Put delivery-process evidence in `review-evidence/subagent-wave-summary.md`, `review-evidence/whitepaper-author-handoff.md`, or a separate delivery evidence note.
   - If the DoDAF operational scenario gate applies, the report must contain a DoDAF/UAF View Product Register table mapping every required view product to artifact paths and figure/table references. It must cover mission facts, ConOps/vignettes, CV-6, OV-1/OV-2/OV-5b/OV-6b/OV-6c, SV/SvcV architecture, SV-5a/SvcV-5, ICD/DIV-1, MOE/MOP/MOS, quantitative or algorithmic closure, RV/verification closure, and source traceability unless a documented source limitation prevents it.
   - For DoDAF operational scenario work, a report that says the DoDAF/UAF chain was merely "mapped to ARCADIA three-view families" without native view-product register and matrices is a content failure.
28. Run the content-review gate against the authored report before PDF export:
   - Preferred: invoke `drawio-mbse-content-reviewer` and save its response as `review-evidence/content-reviewer-verdict.md`.
   - Fallback: perform the same strict content audit in the main process and save `review-evidence/content-reviewer-verdict.md`.
   - If the verdict is `FAIL`, repair `mbse-report.md`, update `review-evidence/whitepaper-author-handoff.md`, and rerun content review before exporting PDF.
29. Export the accepted markdown report to a polished A4 PDF with cover page, auto-generated table of contents, and print-optimized styling:

   ```bash
   python3 scripts/export_report_pdf.py <report.md> -o <report.pdf> --timeout 180
   ```

   The PDF includes: formal cover page (title, document type, version/date, scope/status, distribution/safety note), auto-TOC from heading structure, CJK-optimized typography, page-number footers, and break-inside avoidance for tables/figures. The cover must not mention validators, scripts, tools, gates, draw.io, Python, Chrome, AI, or delivery pass/fail status. Requires headless Chrome/Chromium.
30. Run the post-render reviewer gate against the final `.drawio`, rendered PNG/SVG evidence, markdown report, content-review evidence, and exported PDF:
   - Preferred: invoke `drawio-mbse-reviewer` and save its response as `review-evidence/reviewer-verdict.md`.
   - Fallback: perform the same rendered-output checklist in the main process and save `review-evidence/reviewer-verdict.md`.
   - Required checks: actual PNG/SVG inspection, inventory-to-XML consistency, stable unique mxCell IDs, visible connector keys for externalized labels, no stale/top-level PNG evidence, no generic routing-gate failures (`route_backtracking`, `route_dominates_page`, `edge_through_container_header`, `edge_hugs_container_border`, `long_cross_swimlane_message`, `note_or_legend_canvas_margin`), report truth, content-review PASS evidence, and final PDF existence/non-empty/freshness after export.
31. If the reviewer verdict is `FAIL`, repair the deliverable and repeat the failed gate sequence. If the verdict is `PASS` or `PASS_WITH_NOTES`, update `review-evidence/subagent-wave-summary.md` and a delivery evidence note with the final verdict path/summary, final PDF path, file size, and whether the PDF was regenerated after the final Markdown update. Do not add reviewer/process evidence back into the whitepaper body.
32. Final response/handoff format for generated diagrams must lead with rendered inspection evidence: list the `.drawio` source, SVG directory, PNG directory, `svg-review.md`, contact sheet, squint sheet, and `validate-mbse-delivery.json`. Include gate counts only after those paths. If SVG export failed or was skipped, say the package is not complete and name the blocked export command.

## Language and Complexity Defaults

- If the user asks in Chinese, default to Chinese for reports, diagram labels, matrix titles, review findings, and assumption logs.
- Apply `## Scenario Gate Decision` before selecting the workflow depth.
- For simple systems, the `LIGHTWEIGHT` three-view workflow is enough when traceability is explicit.
- For complex operational, combat, enterprise, system-of-systems, or mission-thread scenarios, do not jump directly from requirements to architecture diagrams. Select `FULL_SEMANTIC_MBSE` and run the complex-scenario gate first.
- Treat DoDAF/UAF views as the primary model-delivery discipline only when the DoDAF operational scenario gate applies or the user explicitly asks for DoDAF/UAF-native products. Otherwise, `FULL_SEMANTIC_MBSE` uses MagicGrid and ARCADIA-style traceability without forcing operational DoDAF artifacts.

## Complex Scenario Gate

Use this gate after `## Scenario Gate Decision` selects `FULL_SEMANTIC_MBSE`, and before diagram generation, when the source contains many actors, command chains, operational activities, services, data exchanges, verification metrics, or staged capabilities.

This gate is a semantic MBSE gate, not a diagram-planning shortcut. For complex combat, mission-thread, enterprise, system-of-systems, or staged operational scenarios, `FULL_SEMANTIC_MBSE` requires semantic data continuity before final diagram selection. Use the DoDAF/UAF-style view-product chain as the method backbone only when the DoDAF operational scenario gate applies or the user explicitly requests DoDAF/UAF-native products:

`AV-1 / AV-2 -> CV-1 / CV-2 / CV-6 -> OV-1 / OV-2 / OV-5b / OV-6b / OV-6c -> SV-2 / SV-4 / SV-5a / SV-5b / SV-7 / SV-10b / SV-10c -> SvcV / StdV / PV / DIV / RV -> verification`

Do not mechanically draw every view-product as a final diagram. For DoDAF operational scenario work, keep the underlying data structures, mappings, and traceability for the chain in Markdown tables, matrices, or model inventory before deciding which views deserve rendered diagrams. DoDAF/UAF is data-first: diagram rendering is a selected presentation of the model, not the model itself.

1. **AV / context gate**: capture scenario facts, purpose, assumptions, scope, stakeholders, glossary, and ambiguous terms.
2. **CV / capability gate**: build a capability tree and capability dependencies before defining system functions.
3. **OV / activity gate**: define operational or business activities, performers, nominal flow, alternate flow, decisions, states, and resource exchanges without solution bias.
4. **SV / SvcV / implementation gate**: derive system actors, system functions, logical services, component exchanges, and service/resource flows from the operational activities and resource exchanges.
5. **DIV / data gate**: define conceptual data items, attributes, producers, consumers, and interface payloads before finalizing interfaces.
6. **RV / verification gate**: derive requirements, measures of success/effectiveness/performance, validation cases, and verification evidence from the model chain.

Required view-product and matrix drafts before final diagrams:

- **AV-1 / AV-2**: architecture purpose, scope, assumptions, constraints, glossary, ontology, and term definitions.
- **CV-1 / CV-2 / CV-6**: capability vision/taxonomy/dependencies plus capability-to-operational-activity mapping.
- **OV-1 / OV-2 / OV-5b / OV-6b / OV-6c**: operational concept, performers/resource flows, activity model, state/rule model, and event trace. Map mission threads or vignettes to these operational activities before deriving system functions.
- **SV-2 / SV-4 / SV-5a / SV-5b / SV-7 / SV-10b / SV-10c**: system/resource flows, system functions, function-to-activity traceability, capability-to-system traceability, measures, state transitions, and event traces.
- **SvcV-1 / SvcV-2 / SvcV-4 / SvcV-5 / SvcV-6 / SvcV-7 / SvcV-10b / SvcV-10c** when service architecture matters: service context, service resource flows, service functions, operational-activity-to-service traceability, service resource flow matrix, measures, state transitions, and event traces.
- **DIV-1 / DIV-2 / DIV-3** as needed: conceptual, logical, and physical data models. At minimum, DIV-1 must define shared information concepts, attributes, and relationships that appear in OV/SV/SvcV flows.
- **StdV / PV / RV / verification**: applicable standards, project dependencies/evolution, requirements, measures, verification cases, and evidence.

Required matrix drafts must use the standard view-product identity where possible:

- CV-6 capability-to-operational-activity matrix.
- OV-5b activity decomposition and activity input/output/control table.
- SV-5a / SvcV-5 activity-to-system-function or activity-to-service traceability matrix.
- Activity-to-actor/system/service allocation matrix.
- OV-3 / SV-6 / SvcV-6 interface/resource-flow/data matrix.
- SvcV-7 or equivalent MOS/MOE/MOP measure-to-verification matrix.
- Requirement-to-model-element and requirement-to-verification-case matrix.

Diagram decomposition rules for complex scenarios:

- Let matrices decide diagram boundaries. If one matrix has many rows, split the corresponding view family by mission phase, capability cluster, actor group, data family, or verification concern.
- Prefer several small diagrams in the three view families over one dense "monster" diagram or one token diagram per family.
- For each diagram family, create an index table that explains which matrix rows each drawing covers.
- A diagram is complete only if its covered matrix rows remain traceable to source facts, requirements, interfaces, and verification items.
- If a requested case has complex matrices, do not claim completion with only three diagrams unless the matrices are small enough that each category fits legibly in one drawing.
- If a view product is intentionally omitted from rendered diagrams, add it to the render omission log with why it is not rendered and where its data or matrix is represented.

Complex-scenario review order:

1. Check scenario and terminology coverage first: AV-1/AV-2 facts, glossary, assumptions, and constraints must be sufficient for downstream interpretation.
2. Check semantic traceability: every system/service function and interface must trace upward to an OV activity, CV capability, mission thread/vignette, or scenario fact.
3. Check matrix completeness: CV-6, SV-5a/SvcV-5, resource-flow/data, measures, requirements, and verification matrices must not contain unexplained blanks in the covered scope.
4. Check orphan elements: no actor, function, data item, interface, metric, or requirement should appear only in one view without a justified source.
5. Check diagram separation: classification, connection, and flow/sequence diagram families must stay separate unless the user explicitly asks for a combined overview.
6. Check rendered quality last: only after the semantic chain is sound, optimize layout whitespace, orthogonal routing, arrows, colors, label fit, and crossings. If rendered quality fails, iterate the diagram boundary and routing plan, not only the final coordinates.

## Document → Diagrams

When the user gives you a requirements document:

1. Extract the engineering frame:
   - who uses, operates, verifies, maintains, regulates, or integrates the system;
   - what capabilities are expected;
   - what constraints may shape the architecture;
   - which scenarios prove the system works.
2. Map stakeholders to OA entities, needs to OA capabilities, external interfaces to SA actors, behaviors to SA functions, abstractions to LA components, and deployment to PA nodes.
3. Produce a three-view design proposal before implementation:
   - classification view: "what types and parts exist";
   - connection view: "which instances communicate and what data flows";
   - flow/sequence view: "how a scenario unfolds over time".
4. Keep one naming chain across layers so the same concept is easy to trace.
5. Prefer several small, readable diagrams over one dense diagram.
6. Record assumptions explicitly when a requirement is ambiguous.
7. For complex scenarios, include the complex-scenario gate outputs, required matrices, and diagram-family decomposition plan before generating XML.
8. Organize diagrams by ARCADIA layer: one `.drawio` file with pages (tabs) for OA, SA, LA, PA, or separate files per layer.

## Diagrams → Document

When the user gives you existing `.drawio` files:

1. Read the XML to extract elements, labels, edges, and hierarchy.
2. Map elements back to ARCADIA viewpoints and compare with source requirements.
3. Report coverage, missing traceability, orphan elements, and naming drift.
4. Include concrete fixes, not just observations.

## Draw.io XML Quick Reference

See [drawio-xml-reference.md](references/drawio-xml-reference.md) for the full reference. Key patterns:

## Asset-First MBSE Templates

Use bundled assets when the diagram has more than a handful of nodes or any layered/routed structure:

Do not implement a complex page as raw freehand coordinates from scratch. Start from the closest template and fill placeholders/fragments. If you choose not to use a template, the report must explain why the page is simple enough to be exempt.

| Asset | Purpose |
|------|---------|
| `assets/styles/mbse-style-tokens.json` | canonical color, font, spacing, size, edge, and split-threshold constants |
| `assets/styles/safe-text-styles.json` | CJK/bilingual label thresholds and SVG text-review tolerances |
| `assets/layout/visual-design-profiles.json` | bundled formal MBSE visual profiles including `dodaf_operational` (45 nodes, 40 edges, 10 swimlanes, multi-corridor routing) and `dodaf_ov1_freeform` (freeform bubble-and-arrow, no grid enforcement for OV-1 concept graphics), plus ARCADIA profiles with rails, capacity budgets, and aesthetics thresholds |
| `assets/templates/*.xml` | page skeletons for OA/SA/LA/PA/sequence diagram families |
| `assets/fragments/*.xml` | reusable title, swimlane, node, edge, note, port, and legend cells |
| `assets/templates/la-layered-gutters.xml`, `assets/fragments/legend-table-cjk.xml` | default LA skeleton with reserved gutters and a CJK short-key legend table for externalized edge semantics |
| `assets/fragments/rail-note-panel.xml`, `rail-legend-panel.xml`, `compact-swimlane.xml`, `semantic-column-group.xml`, `routing-gutter-marker.xml` | direct XML fragments for note rails, legend rails, compact swimlanes, semantic columns, and reserved routing gutters |
| `assets/libraries/drawio-mbse-library.xml` | draw.io custom library packaging common MBSE elements |

Asset usage rules:

- Fill placeholders; do not change core style semantics unless the source demands a different view family.
- Use auto-graph solved text annotations for node labels by default. Use external label notes for long Chinese/bilingual edge descriptions that would overload the connector corridor.
- For note/text cells, center titles and single-line simple notes. Multi-line notes or paragraph explanations must use left alignment plus `spacingLeft=20` (about two CJK characters) so the whole paragraph block has a readable indent.
- Keep routing gutters empty except for controlled edge waypoints.
- Place edges before nodes in XML when a rendered diagram shows lines visually masking labels; nodes should render on top of connectors.
- Treat inline edge labels as a scarce resource. If the label is longer than 6 Chinese characters, or if more than two labels share a corridor, move the full description to an `edge-label-note` or matrix/table region and keep only a solved short key near the connector.
- Do not delete edge semantics to make a page look clean. Each semantically meaningful connector must carry a visible short key on or near the route (`e1`, `CM-1`, `n3`, etc.) with `labelBackgroundColor=#ffffff`, while the note/legend rail expands that key into the full Chinese/bilingual explanation.
- A note or legend that lists edge IDs is not sufficient unless those same IDs are visible on the corresponding connectors or in external label cells anchored near the connector route. The geometry gate treats missing connector keys as critical.
- Connector routes must not pass through swimlane/header title bands. Enter a lane below its header, use a side/bottom routing gutter, or split the cross-layer view.
- After every failed validator pass, repair the source `.drawio` and regenerate exports. Editing only the PNG/SVG artifacts is invalid.

### Skeleton

```xml
<mxfile>
  <diagram name="OA-Entities" id="oa1">
    <mxGraphModel dx="1422" dy="762" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1169" pageHeight="827" math="0" shadow="0">
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

### Component box

```xml
<mxCell id="c1" value="IoT Gateway" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#DAE8FC;strokeColor=#6c8ebf;" vertex="1" parent="1">
  <mxGeometry x="40" y="40" width="140" height="60" as="geometry"/>
</mxCell>
```

### Connection with arrow

```xml
<mxCell id="e1" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=blockThin;endFill=1;" edge="1" source="c1" target="c2" parent="1">
  <mxGeometry relative="1" as="geometry"/>
</mxCell>
```

### Swimlane container (preferred for layered diagrams)

```xml
<mxCell id="g1" value="System Boundary" style="swimlane;startSize=32;rounded=0;collapsible=0;whiteSpace=wrap;html=1;fillOpacity=30;fillColor=#F5F5F5;strokeColor=#666666;strokeWidth=2;fontSize=13;fontStyle=1;pointerEvents=0;" vertex="1" parent="1">
  <mxGeometry x="20" y="20" width="600" height="400" as="geometry"/>
</mxCell>
```

Swimlane has a built-in header (`startSize=32`) — the title sits in its own bar, never obscured by fill. Use `fillOpacity` (not `opacity`) to make only the background semi-transparent, keeping text and strokes fully opaque.

### Invisible group (no visual border needed)

```xml
<mxCell id="g2" value="" style="group;pointerEvents=0;" vertex="1" parent="1">
  <mxGeometry x="20" y="20" width="600" height="400" as="geometry"/>
</mxCell>
```

### Custom container (legacy, for non-rectangular shapes)

```xml
<mxCell id="g3" value="Custom" style="shape=ellipse;container=1;pointerEvents=0;html=1;" vertex="1" parent="1">
  <mxGeometry x="20" y="20" width="600" height="400" as="geometry"/>
</mxCell>
```

### ARCADIA layer color scheme

| View family | Fill color | Stroke color | Font color |
|------------|-----------|-------------|------------|
| Classification / OA | `#DAE8FC` | `#6c8ebf` | `#1e40af` |
| Connection / SA | `#D5E8D4` | `#82b366` | `#047857` |
| Flow / Sequence / LA | `#FFF2CC` | `#d6b656` | `#854d0e` |
| Physical / PA | `#F5F5F5` | `#666666` | `#333333` |
| Alerts / Guards | `#F8CECC` | `#b85450` | `#991b1b` |

## Diagram Layout Rules

### Canvas sizing

- **Default pageWidth ≤ 800px** for single-column reports. If a diagram needs more than 800px to stay readable, split it first; only widen the page when the final report/export will preserve native scale.
- `dx` and `dy` must match or slightly exceed page dimensions.
- Container width formula: `pageWidth - 40` (20px margin each side).
- Vertical gap between layers/stages: 30–40px including arrow space.

### Font hierarchy (three tiers)

| Level | fontSize | fontStyle | Application |
|-------|----------|-----------|-------------|
| Diagram title | 16px | bold | Top-level text cell |
| Container / layer header | 13–14px | bold (fontStyle=1) | Swimlane startSize area |
| Component / node name | 12px | bold via `<b>` HTML | value attribute |
| Node detail text | 10–11px | normal | Second line in value |
| Edge label | 9–10px | normal | Edge value attribute |

All node text uses `align=center`. For mixed sizes in one cell, use inline HTML: `<b style="font-size:13px">Title</b><br>Detail`.

### Edge routing

- Use `edgeStyle=orthogonalEdgeStyle;rounded=1` for the first pass.
- Auto-routing is not a guarantee. If the geometry gate or rendered PNG shows edge-through-box, label compression, or crossings, switch to controlled routing: reserve horizontal/vertical gutters, set deliberate connection sides only when needed, and add `<Array as="points">` waypoints that keep lines in routing lanes.
- Do not add ad hoc waypoints directly through content. Waypoints are allowed only when they improve a failed route and can be reviewed by the geometry gate.
- Put cross-layer edges in side gutters whenever possible. Avoid center-to-center long diagonals across dense component grids.
- Multiple edges between the same two nodes must use separate routes, ports, or waypoints. Do not stack bidirectional or repeated semantic exchanges on one centerline; split the diagram if the exchange set is not visually separable.
- Every edge MUST use the expanded form: `<mxCell ... edge="1" ...><mxGeometry relative="1" as="geometry"/></mxCell>`. Self-closing edge cells are invalid.

### Stroke width hierarchy

| Flow type | strokeWidth | Style |
|-----------|-------------|-------|
| Main / inter-stage flow | 2–3 | solid, endArrow=classic |
| Internal / intra-container | 1–2 | solid, endArrow=blockThin |
| Return / loop / async | 2 | dashed=1 |
| Data / information flow | 1–2 | dashed=1, endArrow=open |

### Edge crossing (line jumps)

- `jumpStyle=arc` — arc bridge over the crossing edge (recommended).
- `jumpStyle=gap` — gap cut in the crossed edge.
- `jumpStyle=sharp` — sharp-angle bridge.
- `jumpSize=6` (default). Increase to 8 for more visible jumps.

### Container rules

- **Swimlane** (`swimlane;startSize=30`) — preferred for all layered/zoned diagrams. Has built-in header; the fill never obscures the title.
- **Group** (`group;`) — invisible grouping, no visual border, auto `pointerEvents=0`.
- **Custom** (`container=1;pointerEvents=0`) — any shape as container, but must manually add `pointerEvents=0`.
- **Never use bare `container=1` without `pointerEvents=0`** — the container captures mouse events meant for children.
- Cross-container edges MUST use `parent="1"` (default layer), not any container ID — otherwise they get clipped at the container boundary.
- Children inside containers use coordinates relative to the parent container's top-left.
- For swimlanes, reserve the header explicitly: child `y` MUST be at least `startSize + 8`. Do not place child boxes at `y=0..startSize`; Chinese layer titles will be pressed or hidden.
- Do not "fix" overlaps by simply widening or heightening swimlanes until the page becomes mostly empty. Prefer compact swimlanes, externalized labels, routed gutters, or splitting the view.
- Increase swimlane size only when it improves readable density. If a swimlane becomes visually sparse, split/compress it and rerun visual confirmation.

### Transparency

- **`fillOpacity=30`** — makes only the background semi-transparent; text and strokes stay fully opaque. Use on container fills.
- **`opacity=50`** — makes the entire shape (including text) semi-transparent. Avoid on labeled containers.
- **`labelBackgroundColor=#ffffff`** — adds a solid backdrop behind edge labels so they remain legible over lines.
- Long Chinese edge labels belong in adjacent note/text cells or evidence regions, not centered on the edge. Keep inline edge labels short; when auto-graph returns an `edge-label` solved text annotation, serialize it as a separate draw.io text cell with a white background at the solved coordinate.
- Long labels should be transformed into a two-part label plan, not removed: a short keyed label remains visible near the connector, and the full description is placed in a rail note or edge-label stack.
- Do not accept a connector that leaves a source, travels far across the page, then turns back toward a nearby target. If an edge route is more than about twice the direct source-target distance, realign the source/target columns, pick a closer target, split the page, or route through an explicit intermediate element.
- In layered LA/PA views, assign stable semantic `column` values in `element-inventory.json` across layers. Vertically related UI/service/data nodes should share a column so cross-layer connectors can be straight vertical segments instead of hooked side-entry routes.
- Line jumps are not a license to create a woven mesh. If one page has more than six connector crossings, or a connector crosses more than three other connectors, split the view or introduce explicit routing lanes. The geometry gate treats this as `dense_edge_crossing_page` / `dense_edge_crossing_edge` critical.
- Stable IDs are mandatory. Every semantic node and connector must have a unique non-empty `mxCell id`; missing or duplicate IDs make inventory/XML/review traceability unreliable and are treated as `cell_missing_or_duplicate_id`.
- Container and swimlane title bands are protected regions, not routing lanes. Any route through a layer title/header is a failure (`edge_through_container_header` or `edge_through_swimlane_header`).
- Do not run connectors along container borders as a substitute for a real gutter. Border-hugging lines make the frame ambiguous and are reported as `edge_hugs_container_border`.
- Sequence/activity views must use local message steps. A single long horizontal message crossing three or more lanes is reported as `long_cross_swimlane_message`; split the flow, add intermediate steps, or move the notification to a local lane transition.
- Notes and legends need rail margin. A note/legend touching or exceeding the canvas boundary is reported as `note_or_legend_canvas_margin`; reserve a bottom/right rail instead of placing notes at the page edge. If the margin is below the critical safety margin, this is a delivery failure, not a cosmetic warning.
- Note and legend text must fit inside the visible cell. `note_or_legend_text_overflow` is critical; fix it by increasing the rail/table size, reducing content per page, or using row-based legend tables. Do not shrink text below the font hierarchy to hide overflow.
- Edge legends are UI tables, not prose paragraphs. When a legend describes three or more connector IDs, use a row-based short-key table (`短键 | 业务流 | 说明`) such as `assets/fragments/legend-table-cjk.xml`; free-text sequences like `e1 ... · e2 ... · e3 ...` are reported as `legend_edge_table_unstructured`.
- A short edge key must be visually anchored near its own connector route. A key that appears only in a distant note, bottom legend, or unrelated text block is treated as missing (`edge_visible_key_not_near_route` / `edge_missing_visible_label_key`).

### Density and decomposition gates

- Prefer diagram split over coordinate squeezing. If a page has more than 24 edges, more than 4 swimlanes, or more than 8 cross-layer edges, split by scenario, layer pair, actor group, data family, or verification concern.
- Do not combine classification, connection, deployment, and sequence semantics in one page. Mixed semantics produce unavoidable line crossings and unreadable labels.
- A layered diagram needs one primary reading direction. If edges run both left-to-right and top-to-bottom through the same dense grid, split the view or create a dedicated flow/sequence page.
- Every page must pass `scripts/review_drawio_geometry.py` before final report claims. Warnings can be justified in the report; critical findings require repair or explicit scoped exclusion.
- For generated deliverables, do not publish manually exported `pngs/` unless they came from the same successful `validate_mbse_delivery.py` run. Stale top-level PNGs are not proof of a passed package.

### Beauty gate

- Beauty is readability engineering, not decoration. A page can fail even if every model element is semantically correct.
- UI quality is part of the MBSE deliverable. Treat legends, note rails, table rows, spacing, and overflow as interface design constraints for human review, not optional formatting.
- Swimlanes must look intentionally proportioned. Over-wide or over-tall swimlanes with large empty fields are a visual failure even when collision checks pass.
- Color semantics must be consistent across the diagram family; do not introduce one-off colors without a legend entry.
- Whitespace must be balanced: avoid large blank regions next to cramped label clusters.
- Classification columns must be visually close enough to read as one group. Do not spread two or three semantic columns across the whole page just because the canvas is wide; reserve a note/legend zone and keep the core node cluster compact.
- Legends and notes must use a predictable information layout: title, table header, rows, and enough padding. Multi-edge legends must not be written as wrapped prose because the reader cannot scan key-to-meaning mappings.
- Text must never touch the page boundary, note boundary, folded-corner decoration, swimlane header line, or connector path. If text appears clipped, pressed, or visually crowded in the PNG, the page fails even if XML validation passes.
- Sequence/activity swimlanes must maintain local reading order. Do not use one long horizontal message to cross most lanes; split through intermediate steps or use a separate exception/notification view.
- Aesthetics must be checked as an explicit gate, not inferred from "no overlap". Run `review_visual_aesthetics.py` and inspect the squint sheet. If the main groups disappear under 5/10/20 px blur, the visual hierarchy is too weak.
- Use semantic layout direction: left-to-right for time/data/mission flow, top-to-bottom for layers, center for core elements, edges for support elements.
- Keep style hierarchy bounded: use a small semantic palette, no more than five font sizes in the generated package, and a minimum 2x PNG export for review evidence.
- Font hierarchy must match the table above; do not shrink text to hide density problems.
- Line hierarchy must make the main story traceable within a few seconds: main flows are stronger, auxiliary flows are lighter or dashed.
- Legends must explain non-obvious colors, line styles, and abbreviations.
- If a page has a critical SVG text/layout finding, or if the PNG review shows labels crossing lines or headers hidden behind nodes, beauty status is FAIL.

### Other rules

- Place boxes on a grid: columns at `col * 180 + 40`, rows at `row * 120 + 40`.
- Use semantic color families consistently (see table above).
- Prefer short labels inside boxes; move detail into the report.
- After generating XML, render with `create_diagram` and visually inspect before considering the diagram done.
- Use `light-dark(#RRGGBB, #RRGGBB)` in style values for explicit dark-mode colors when automatic inversion is unsatisfactory.

### Anti-patterns (must avoid)

1. **Fake containment**: placing child shapes on top of a larger rectangle without setting `parent="containerId"` — parent-child hierarchy must exist in XML.
2. **Clipped cross-container edges**: setting an edge's parent to one of the containers when it connects children in different containers — must use `parent="1"`.
3. **Unreviewed manual edge routing**: adding `<Array as="points">` waypoints or `exitX/exitY` overrides without a routing-lane reason and a passing geometry gate.
4. **Overloaded views**: putting every detail on one diagram — split by concern, scenario, or layer.
5. **Self-closing edge tags**: `<mxCell ... />` — edges always need expanded `<mxGeometry>` child.
6. **Opacity on labeled containers**: using `opacity` instead of `fillOpacity` — makes the title unreadable.

### Gotchas

- No XML comments (`<!-- -->`) in output — they break rendering.
- Always include `html=1` in every cell style for proper text rendering.
- Every edge `mxCell` must contain a `<mxGeometry relative="1" as="geometry"/>` child element (not self-closing).
- Cross-container edges must use `parent="1"` (default layer), not the container ID.
- Children inside containers use coordinates relative to the parent container.
- HTML in `value` attributes must be XML-escaped: `<b>` → `&lt;b&gt;`.
- Line breaks in values: use `&lt;br&gt;` or `&#xa;`, never literal `\n`.

## Review Checklist

- **Model coverage**: every major requirement maps to an OA/SA capability or function.
- **Three-view family separation**: classification, connection, and flow/sequence diagram families are not collapsed into one unreadable view.
- **Cross-view traceability**: lifelines, messages, instances, interfaces, and types are mutually traceable.
- **MagicGrid methodology contract**: `magicgrid-methodology.json` exists when `FULL_SEMANTIC_MBSE`, behavior-triad, parametric, MoE/MOP, requirements, or verification-closure evidence is in scope; valid `LIGHTWEIGHT` component diagrams, visual repair, and existing-diagram geometry review are not forced into this contract unless methodology evidence is present.
- **DoDAF operational architecture gate**: when combat, mission-thread tied to operational forces, weapon-system requirement, operational architecture, DoDAF/UAF-native CV/OV/SV evidence, or Chinese DoDAF scenario triggers are in scope, `drawio-mbse-dodaf-operational-architect` or main-process fallback must verify the DoDAF gate decision, view-product register, native matrices, capability-to-activity-to-system traceability, DIV/RV closure, and no collapse into generic ARCADIA three-view families.
- **DoDAF trigger discipline**: DoDAF operational scenario review is only for explicit operational/combat/weapon-system cases. Do not route enterprise, data-platform, SaaS, or business-architecture work into that gate simply because it contains DoDAF/UAF terms or a mission-thread phrase.
- **Evidence integrity**: every cited review JSON/MD/PDF/PNG must exist and be fresh relative to the artifact it summarizes; missing or stale evidence is a hard failure.
- **Behavior triad gate**: activity swimlanes, sequence lifelines, and state-machine owners satisfy `set(activity.swimlanes) == set(sequence.lifelines) == set(state_machine.owners)`; each participant has exactly one state-machine owner; event IDs trace across activity flows, sequence messages, and state transition trigger IDs.
- **Structure-to-parameter provenance**: parametric evidence follows `block/value_property/port/interface/item_flow -> constraint parameter -> moe/requirement/verification_case`.
- **Methodology finding vocabulary**: review and repair named findings including `behavior_participant_set_mismatch`, `behavior_event_untraced`, `parametric_parameter_missing_structural_source`, and `parametric_parameter_missing_forward_trace`.
- **Container quality**: swimlane containers used for layered diagrams; `fillOpacity` (not `opacity`) on containers; `pointerEvents=0` present; children properly nested with `parent=` references.
- **Geometry gate**: `review_drawio_geometry.py` has no critical findings; if warnings remain, they are listed and justified in the report.
- **SVG text/layout gate**: `review_svg_render.py` has no critical findings; if warnings remain, they are listed and justified in the report.
- **UI/legend gate**: no `note_or_legend_text_overflow`, `legend_edge_table_unstructured`, `edge_visible_key_not_near_route`, or critical `note_or_legend_canvas_margin` findings.
- **Evidence freshness gate**: `check_review_evidence_fresh.py` has no critical findings; report/PDF timestamps are newer than the review JSON/Markdown they summarize.
- **Hard delivery validator**: `validate_mbse_delivery.py` was run against the final `.drawio`; non-zero exit means no final delivery.
- **Edge quality**: no spaghetti crossings; `jumpStyle=arc` on intentional non-connected crossing edges; strokeWidth hierarchy (2-3px main flow, 1-2px internal); every edge has expanded `<mxGeometry>` child; cross-container edges use `parent="1"`; manual waypoints only when routed through reserved gutters.
- **Rendered quality**: exported PNG/SVG files exist, are non-empty, and show no edge-through-box defects, overlapping labels, clipped Chinese labels, header intrusion, cramped layout, or unreadable arrow chains.
- **Beauty quality**: visual hierarchy, whitespace, color semantics, line hierarchy, labels, and legends are coherent enough for a reviewer to understand the diagram without zooming or guessing.
- **Anti-pattern scan**: no fake containment (shapes over rectangles without parent=); no clipped cross-container edges; no unreviewed manual waypoints; no overloaded views; no `opacity` on labeled containers.
- **Language consistency**: report and diagrams use the user's requested language unless source labels are intentionally quoted.
- **Engineering plausibility**: non-functional constraints, verification, operations, maintenance, security, and deployment are represented or explicitly scoped out.

## Bundled Resources

Keep this skill lightweight. Generated case studies, rendered PNGs, `.drawio` files, visual reviews, and other delivery artifacts must live under project artifact directories such as `planning/artifacts/drawio-mbse/`, not inside this skill directory.

| File | When to read |
|------|-------------|
| [references/drawio-xml-reference.md](references/drawio-xml-reference.md) | Writing any draw.io XML — full shape/edge/style reference |
| [references/arcadia-viewpoints.md](references/arcadia-viewpoints.md) | Doing doc2model abstraction — ARCADIA layer mapping guide |
| [references/asset-reference-case.md](references/asset-reference-case.md) | Complete asset-first reference case with real PNG visual-confirmation requirements |
| [references/layout-first-generation.md](references/layout-first-generation.md) | Required protocol for inventory, text estimation, layout planning, capacity checks, and pre-XML validation |
| [references/layout_backend_design.md](references/layout_backend_design.md) | Resolved-layout backend architecture and the 7 static validation gates |
| [references/magicgrid-methodology-gates.md](references/magicgrid-methodology-gates.md) | Required MagicGrid methodology contract for behavior triads, participant consistency, event traceability, and structure-to-parameter evidence |
| [references/magicgrid-bok-model-decomposition.md](references/magicgrid-bok-model-decomposition.md) | Required when reproducing or auditing the methodology-split reference; defines the model package and multi-view split instead of five simple diagrams |
| [references/dodaf-operational-scenario-methodology.md](references/dodaf-operational-scenario-methodology.md) | Required when combat, mission-thread, weapon-system requirement, operational architecture, CV/OV/SV, or Chinese DoDAF scenario triggers are present |
| [scripts/review_drawio_geometry.py](scripts/review_drawio_geometry.py) | Required before final export or when reviewing diagrams without multimodal vision |
| [scripts/review_svg_render.py](scripts/review_svg_render.py) | Required after SVG export to catch text/path/header/beauty defects without multimodal vision |
| [scripts/export_drawio_pages.py](scripts/export_drawio_pages.py) | Required for headless PNG/SVG export with draw.io CLI |
| [scripts/make_png_contact_sheet.py](scripts/make_png_contact_sheet.py) | Required when producing visual-review evidence for multi-page diagrams |
| [scripts/validate_mbse_delivery.py](scripts/validate_mbse_delivery.py) | Required final hard gate; combines geometry, export, SVG review, evidence freshness, and contact sheet |
| [scripts/validate_magicgrid_methodology.py](scripts/validate_magicgrid_methodology.py) | Validate `magicgrid-methodology.json` behavior triad invariants, event traceability, and structure-to-parameter provenance |
| [scripts/generate_resolved_layout.py](scripts/generate_resolved_layout.py) | Generate `resolved-layout.json` from inventory and layout plan; default backend is `auto-graph` for solver-backed routing, anchors, port shifting, evidence-region obstacles, and solved text annotations |
| [scripts/auto_graph_layout_backend.mjs](scripts/auto_graph_layout_backend.mjs) | Node helper for the `auto-graph` resolved-layout backend; reads `@crazyhappyone/auto-graph` or `DRAWIO_MBSE_AUTO_GRAPH_MODULE` and preserves auto-graph `textAnnotations` |
| [scripts/serialize_resolved_layout.py](scripts/serialize_resolved_layout.py) | Serialize `resolved-layout.json` into standard draw.io XML without MaxGraph-specific artifacts; solved node/edge text annotations become independent draw.io text cells |
| [scripts/validate_resolved_layout.py](scripts/validate_resolved_layout.py) | Validate resolved-layout schema, parent-relative transforms, text annotation cells, route/text clearance, MaxGraph compatibility, and gate status evidence |
| [scripts/check_review_evidence_fresh.py](scripts/check_review_evidence_fresh.py) | Required when reviewing existing deliverables or reports; catches stale JSON/Markdown/PDF evidence |
| [scripts/export_report_pdf.py](scripts/export_report_pdf.py) | Export final Markdown report to polished A4 PDF with cover, TOC, and print-optimized CSS |
| [agents/drawio-mbse-whitepaper-author.md](agents/drawio-mbse-whitepaper-author.md) | Required when authoring `mbse-report.md` or any final MBSE report Markdown |
| [agents/drawio-mbse-whitepaper-author.toml](agents/drawio-mbse-whitepaper-author.toml) | Codex/Claude subagent configuration for formal whitepaper authoring |
| [agents/drawio-mbse-content-reviewer.md](agents/drawio-mbse-content-reviewer.md) | Required after report authoring to reject shallow content and AI process-log reports |
| [agents/drawio-mbse-content-reviewer.toml](agents/drawio-mbse-content-reviewer.toml) | Codex/Claude subagent configuration for content review |
| [agents/drawio-mbse-dodaf-operational-architect.md](agents/drawio-mbse-dodaf-operational-architect.md) | Required before XML generation when the DoDAF Operational Scenario Gate applies |
| [agents/drawio-mbse-dodaf-operational-architect.toml](agents/drawio-mbse-dodaf-operational-architect.toml) | Codex/Claude subagent configuration for DoDAF operational architecture review |
| [scripts/estimate_text_boxes.py](scripts/estimate_text_boxes.py) | Estimate readable node/note dimensions from Chinese/English labels before layout |
| [scripts/plan_drawio_layout.py](scripts/plan_drawio_layout.py) | Convert element inventory JSON into deterministic layout-plan JSON |
| [scripts/validate_layout_plan.py](scripts/validate_layout_plan.py) | Required pre-XML layout gate for page capacity, containment, node spacing, and sparse swimlanes |
| [scripts/build_asset_reference_case.py](scripts/build_asset_reference_case.py) | Generates the complete asset-first reference case from bundled templates/fragments |
| `assets/styles/` | Style tokens and text-safety thresholds for asset-first generation |
| `assets/layout/` | Page presets, typography constants, and density/capacity thresholds for layout-first generation |
| `assets/templates/` | Page templates for non-multimodal model composition |
| `assets/fragments/` | Reusable mxCell fragments for safe diagram assembly |
| `assets/libraries/drawio-mbse-library.xml` | draw.io custom library for standard MBSE elements |

## Examples

Generated examples should be stored outside the skill, for example:

- `planning/artifacts/drawio-mbse/examples/air-defense-concept-mbse/` — complex scenario diagram-family case study with visual review.
- `planning/artifacts/drawio-mbse/examples/asset-reference-case/` — complete asset-first reference case generated from bundled assets, exported to PNG/SVG, validator-checked, and visually confirmed.
- `planning/artifacts/drawio-mbse/examples/campus-idle-bicycle-system/` — campus idle bicycle detection and transaction case study with source requirements, generated diagrams, and final report.
- `planning/artifacts/drawio-mbse/examples/cspms-case-study/` — campus smart parking management example preserved as an artifact.
