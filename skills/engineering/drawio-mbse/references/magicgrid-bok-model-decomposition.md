# MagicGrid BOK Model Decomposition

Use this reference when the target resembles `reference/magicgrid-bok-model-style/generated/methodology-split/`.

The reference images are not five ordinary diagrams. They are five review sheets that combine multiple model views, method-stage anchors, traceability evidence, and matrix/document evidence. A correct reproduction must first build the model package, then select rendered views. Do not treat "five PNGs" as the model boundary.

## Required Model Package

A MagicGrid BOK reproduction must produce these non-rendered evidence artifacts before final SVG/PNG export:

- `magicgrid-methodology.json`: behavior cluster and structure-parameter contract.
- `matrices.md`: full textual matrices, verification rows, trace rules, and parameter extraction tables.
- `view-product-register.md` or `methodology-view-register.md`: rendered/non-rendered view list with traceability IDs.
- `element-inventory.json`: physical render inventory plus matrix-only evidence entries.
- `diagram-design-brief.json`: page/rail/decomposition policy.

Large textual matrices use `render_policy: "matrix_only"` and must not be forced into SVG unless the user explicitly asks for table-heavy diagrams. The SVG should show compact anchors such as `B1`, `T1`, or `P1` that point to the full evidence in `matrices.md`.

## Sheet-To-Model Decomposition

### 01 Method Chain

Reference sheet purpose: demonstrate MagicGrid progression from problem domain black box, through problem domain white box, into solution domain.

Minimum rendered model views:

- `01A-blackbox-requirements-context`: stakeholder needs, black-box system context, external actors, black-box interfaces.
- `01B-blackbox-usecase-behavior`: use cases, black-box activity, sequence, and state summary.
- `01C-whitebox-subsystem-behavior`: conceptual subsystems, allocated activity, subsystem sequence, subsystem states.
- `01D-solution-logical-architecture`: system requirements, logical architecture BDD/IBD, solution activity/sequence/state.
- `01E-method-trace-spine`: compact method-stage trace spine across needs, functions, behavior, architecture, and verification.

Document evidence:

- Needs to functional/system requirements mapping.
- Problem black box to white box transition rationale.
- White box to solution-domain allocation rationale.

### 02 Behavior Triad Consistency

Reference sheet purpose: prove that the same participants appear across activity swimlanes, sequence lifelines, and state-machine owners.

Minimum rendered model views:

- `02A-activity-swimlanes`: activity diagram with four physical swimlanes and decisions/actions.
- `02B-sequence-lifelines`: sequence diagram with the same four lifelines and message IDs.
- `02C-state-machine-pack`: one state machine per participant.
- `02D-consistency-summary`: compact bottom strip showing `4 swimlanes = 4 lifelines = 4 state machines`.

Document evidence:

- `behavior_clusters[]` in `magicgrid-methodology.json`.
- Participant consistency matrix in `matrices.md`.
- Event trace mapping from activity flow IDs to sequence message IDs to state triggers.

### 03 Subsystem State Pack

Reference sheet purpose: prove that state machines are owned by subsystems and triggered by item flows/messages from the central IBD.

Minimum rendered model views:

- `03A-central-subsystem-ibd`: central subsystem IBD with boundary ports and item flows.
- `03B-hmi-state-machine`: HMI state machine and mapped triggers.
- `03C-processing-state-machine`: processing state machine and mapped triggers.
- `03D-cooling-state-machine`: cooling state machine and mapped triggers.
- `03E-heating-state-machine`: heating state machine and mapped triggers.
- `03F-trigger-source-summary`: compact trace anchors from item flow/message IDs to state trigger IDs.

Document evidence:

- State owner matrix.
- Trigger source table.
- Port/item-flow inventory.

### 04 Traceability Spine

Reference sheet purpose: prove traceability across stakeholder needs, system requirements, functions, behavior, interaction, logical architecture, and verification.

Minimum rendered model views:

- `04A-requirement-chain`: stakeholder needs and system requirements with refine/derive links.
- `04B-functional-structure`: function BDD/package and allocation to behavior.
- `04C-functional-activity`: allocated activity swimlane view.
- `04D-interaction-and-state`: sequence messages plus state-machine ownership summary.
- `04E-logical-architecture-ibd`: logical components, ports, and item flows.
- `04F-traceability-spine-summary`: compact spine with anchors to `matrices.md`.

Document evidence:

- SN -> SR coverage matrix.
- SR -> function allocation matrix.
- Function -> activity swimlane matrix.
- Sequence message -> state trigger matrix.
- State/subsystem -> architecture matrix.
- Verification case -> SN/SR/activity/state/block matrix.

### 05 Structure Parameter Extraction

Reference sheet purpose: prove that parametric parameters come from structural value properties, ports, interfaces, or item flows and trace forward to MoE, requirements, and verification cases.

Minimum rendered model views:

- `05A-structure-bdd`: blocks with value properties and ports.
- `05B-structure-ibd`: internal item flows and boundary ports.
- `05C-parameter-source-catalog-summary`: compact rendered summary of source types, not the full table.
- `05D-parametric-constraint-blocks`: constraint blocks, binding connectors, and parameters.
- `05E-moe-requirement-verification-chain`: parameter -> MoE -> requirement -> verification case chain.

Document evidence:

- Structure -> value property/port/item flow -> parameter extraction table.
- Constraint parameter to MoE/requirement/verification matrix.
- `structure_parameters[]` in `magicgrid-methodology.json`.

## Completion Bar

A package does not satisfy this reference if it only renders five simple diagrams. It must either render the decomposed views above or explicitly justify a smaller rendered subset while keeping the full method evidence in `magicgrid-methodology.json`, `matrices.md`, and the view register.

SVG/PNG review is still mandatory, but SVG success alone is not enough. The model package must prove:

- activity swimlanes, sequence lifelines, and state-machine owners use the same participant set;
- state machines are owned by blocks/subsystems and triggered from item flows/messages;
- requirements, functions, behavior, interaction, architecture, and verification are traceable;
- parameters are sourced from structure and trace forward to MoE/requirements/verification cases;
- diagram labels, anchors, and route keys point to the document evidence instead of hiding it.
