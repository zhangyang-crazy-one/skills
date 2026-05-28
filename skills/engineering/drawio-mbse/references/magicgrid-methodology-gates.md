# MagicGrid Methodology Gates

This reference is the runtime method contract for REQ-20, REQ-21, and REQ-22.
It converts accepted MagicGrid audit findings into deterministic skill
requirements that can be represented in `magicgrid-methodology.json` and checked
by `scripts/validate_magicgrid_methodology.py`.

These gates cover semantic method truth only. Layout routing, SVG geometry, and
production layout optimization remain governed by the existing layout-plan,
resolved-layout, geometry, SVG, aesthetic, and delivery validators.

## Audit Consolidation Gate

Accepted findings from `planning/optimize_drawio_mbse_skill.md`,
`reference/magicgrid-bok-model-style/review/drawio-mbse-skill-review-2026-05-25.md`,
and `reference/magicgrid-bok-model-style/methodology-corrections.md` are
first-class skill requirements.

The bundled skill must not rely on external review notes to remember these
methodology rules. Any generated FULL_SEMANTIC_MBSE package, behavior triad, or
parametric model evidence must preserve the accepted method findings as
machine-readable evidence rather than prose-only claims.

## magicgrid-methodology.json Evidence Contract

The methodology evidence artifact is `magicgrid-methodology.json`. Its exact
top-level keys are:

- `behavior_clusters`
- `structure_parameters`

### Behavior Clusters

Each `behavior_clusters[]` entry defines one white-box or solution-domain
behavior cluster. It must include:

- `id`
- `scope`
- `participants`
- `activity.artifact`
- `activity.swimlanes`
- `activity.flows[].id`
- `sequence.artifact`
- `sequence.lifelines`
- `sequence.messages[].id`
- `state_machines[].owner`

The hard participant invariant is:

`set(activity.swimlanes) == set(sequence.lifelines) == set(state_machine.owners)`

Each participant must have exactly one state-machine owner. Activity flow IDs,
sequence message IDs, and state trigger IDs must be traceable across the same
behavior cluster.

### Structure-To-Parameter Evidence

Each `structure_parameters[]` entry defines one parametric constraint parameter
that is grounded in the structure model. It must include:

- `parameter_id`
- `source_kind`
- `source_owner_id`
- `source_id`
- `constraint_id`
- `forward_trace`

Allowed `source_kind` values are exactly:

- `block`
- `value_property`
- `port`
- `interface`
- `item_flow`

Compact list: `block`, `value_property`, `port`, `interface`, `item_flow`.

Allowed `forward_trace.kind` values are exactly:

- `moe`
- `requirement`
- `verification_case`

Compact list: `moe`, `requirement`, `verification_case`.

Parametric diagrams must not introduce free-floating parameters. The required
trace is:

`structure block/value property/port/interface/item flow -> constraint parameter -> MoE/requirement/verification case`

## Required Critical Finding Types

The methodology validator must emit these critical finding type names exactly:

- `behavior_cluster_missing_activity`
- `behavior_cluster_missing_sequence`
- `behavior_cluster_missing_state_machines`
- `behavior_participant_set_mismatch`
- `behavior_state_machine_count_mismatch`
- `behavior_event_untraced`
- `parametric_parameter_missing_structural_source`
- `parametric_structural_source_missing_from_inventory`
- `parametric_parameter_missing_forward_trace`
