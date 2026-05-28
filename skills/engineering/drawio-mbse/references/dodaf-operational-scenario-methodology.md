# DoDAF Operational Scenario Methodology

Use this reference when a `drawio-mbse` task involves combat scenarios, weapon-system requirement argumentation, operational architecture, mission threads, red/blue force interaction, joint operations, or DoDAF operational/system view products.

This reference distills the local DoDAF model-development lab manual into a runtime method for analysis and delivery. It does not replace the hard validators in `SKILL.md`; it defines the semantic chain that those artifacts must represent.

## Purpose

DoDAF 2.0 is a multi-view architecture framework for describing complex systems from different viewpoints. In this skill, use it to capture functional requirements, performance requirements, operational behavior, system realization, and requirement traceability for combat and operational scenarios.

Primary application domains:

- weapon-system requirement argumentation;
- operational system-of-systems design;
- system architecture development for mission scenarios;
- operational-to-system traceability and verification closure.

## MagicGrid vs DoDAF

For operational combat work, DoDAF is the primary semantic delivery framework. MagicGrid remains the front-door reasoning sequence that prevents the agent from jumping directly to components, BDD/IBD, diagrams, or prose.

Use the relationship this way:

- MagicGrid answers: how to reason from problem domain to candidate solution.
- DoDAF answers: what operational architecture products, matrices, and traceability evidence must be delivered.
- ARCADIA-style classification, connection, and flow/sequence diagrams are derived presentation groupings. They must not replace native DoDAF view products and matrices.

The operational reasoning order is:

`operational context -> mission objectives -> capability needs -> operational activities -> operational performers/resource flows/states/events -> system/service functions/interfaces/states -> data concepts -> requirements/measures/verification`

## Operational Scenario Trigger

Select `FULL_SEMANTIC_MBSE` and load this reference when the source or user request includes any of these signals:

- combat scenario, mission thread, joint operation, red/blue force interaction, OODA, operational architecture, command-and-control, reconnaissance, strike, air defense, anti-ship, island seizure/control, or force coordination;
- weapon-system requirement argumentation, equipment top-level requirement argumentation, operational system design, system architecture development;
- DoDAF, UAF, CV, OV, SV, SvcV, DIV, RV, capability view, operational view, system view, service view;
- Chinese triggers such as `DoDAF作战场景分析`, `装备需求论证`, `作战视图`, `能力视图`, `系统视图`, `作战体系设计`, `舰空导弹`, `联合夺岛作战`.

Do not force this path for simple visual repair, local component/interface diagrams, or existing-diagram geometry review unless the user also asks for operational architecture, requirements, view products, or verification closure.

## DoDAF Modeling Chain

### AV: Architecture Frame

Create AV evidence before detailed views:

- purpose, scope, scenario boundary, stakeholders, assumptions, constraints, glossary, and source facts;
- operational objectives and key mission outcomes;
- explicit ambiguity log when the source does not define actors, phases, resources, or measures.

### CV: Capability View

Derive capabilities from operational objectives before defining system functions:

- CV-1: capability vision and operational need;
- CV-2: capability hierarchy/decomposition;
- capability dependencies and capability IDs;
- each capability must trace to at least one operational objective or source requirement.

### CV-6: Capability-to-Activity Mapping

Build CV-6 as a matrix, not as prose:

- rows: capability IDs;
- columns: operational activity IDs;
- cells: support/refine/enable relationship plus source evidence;
- no operational activity should lack capability rationale unless explicitly marked as support/administrative.

### OV-1: High-Level Operational Concept

Use OV-1 to explain the top-level operational concept:

- mission, performers, opposing/partner forces, operational phases, critical objectives, and major resource/information exchanges;
- focus on operational concept, not technical implementation;
- use it as the reader's entry point to the DoDAF package.

### OV-5b: Operational Activities and Performers

OV-5b must decompose the mission into operational activities:

- every activity has an ID, performer, input, output, trigger, and successor/predecessor when applicable;
- activity hierarchy is explicit;
- swimlanes are organized by performer or operational role;
- fork/join and branch/merge semantics must be clear for parallel and alternative activity paths.

### OV-6c: Operational Event Trace

Use OV-6c to model timing and interaction logic:

- every lifeline represents a normalized performer, force element, or operational role;
- messages trace to OV-5b activities and OV-2 resource/information exchanges;
- branch, parallel, and failure/alternate paths are represented explicitly;
- every message chain has a clear start, end, and source event.

Avoid circular message dependencies that have no operational trigger or termination condition.

### OV-2 and OV-6b: Resource Flow and Operational State

OV-2 captures operational performers and resource/information flows. OV-6b captures operational state transitions.

For OV-2:

- define resource type, source, sink, direction, and operational meaning;
- mark data, command, control, sensing, engagement, logistics, and status flows distinctly when relevant.

For OV-6b:

- build a separate state model for each major operational unit or performer when behavior matters;
- states use noun or adjective phrases;
- each state model has exactly one initial state;
- transition triggers align with OV-6c messages or OV-5b activity events;
- dead-end states require explicit terminal or failure rationale.

### SV and SvcV: System and Service Realization

System/service views must be derived from operational activities and resource flows:

- SV-1/SvcV-1: system/service context and participating systems/services;
- SV-2/SvcV-2: system/service resource flows and interfaces;
- SV-4/SvcV-4: system/service function decomposition;
- SV-5a/SvcV-5: operational activity to system/service function mapping;
- SV-6/SvcV-6: interface/resource-flow matrix;
- SV-7/SvcV-7: performance and measure matrix when quantitative requirements exist;
- SV-10b/SvcV-10b: state transitions for relevant systems/services;
- SV-10c/SvcV-10c: system/service event traces.

System functions must not appear only because they are plausible. Each function must trace upward to an operational activity, capability, interface, or requirement.

### DIV, RV, and Verification

DIV defines shared information concepts used by OV/SV/SvcV flows:

- DIV-1 at minimum: conceptual data items, attributes, relationships, producers, consumers, and related interfaces;
- DIV-2/DIV-3 when logical or physical data details are required.

RV and verification evidence close the chain:

- requirements trace to capabilities, operational activities, system/service functions, interfaces, and measures;
- MOE/MOP/MOS or equivalent measures are explicit when performance matters;
- verification cases identify method, expected evidence, pass/fail criterion, and covered requirement.

## Required Minimum Artifacts

For a DoDAF operational scenario package, create or update these before final report acceptance:

- `review-evidence/semantic-gate-decision.md` with `DoDAF operational scenario: yes`;
- `view-product-register.md` or `view-product-register.json`;
- `matrices.md` with native DoDAF sections;
- `diagram-design-brief.json`;
- `element-inventory.json`;
- `layout-plan.json`;
- `resolved-layout.json`;
- `magicgrid-methodology.json` when behavior, parametric, requirements, measures, or verification methodology evidence is in scope.

Minimum DoDAF coverage:

- AV-1 / AV-2;
- CV-1 / CV-2 / CV-6;
- OV-1 / OV-2 / OV-5b / OV-6b / OV-6c;
- SV-1 / SV-2 / SV-4 / SV-5a / SV-6 where systems are in scope;
- SvcV equivalents where service architecture is in scope;
- DIV-1;
- RV / verification closure.

If a view product is not rendered as a diagram, it must appear as a matrix/table artifact with `matrix_only`, or as `omitted` with a clear rationale in the view-product register and semantic gate evidence.

## Review Checklist

Block delivery when any required item fails:

- operational objectives have no capability coverage;
- capabilities do not map to activities through CV-6;
- OV-5b activities lack performers, inputs, outputs, triggers, or hierarchy;
- OV-6c lifelines do not match OV-5b performers or messages do not trace to activities/resource flows;
- OV-6b states do not align with OV-6c events;
- OV-2 resources or information flows are missing from SV/SvcV interfaces;
- SV/SvcV functions are not derived from OV activities;
- SV-2/SvcV-2 interfaces do not match SV-10c/SvcV-10c messages;
- DIV-1 data concepts do not appear in operational/system/service flows;
- requirements and measures cannot trace to capabilities, activities, functions, interfaces, or verification cases;
- the report collapses AV/CV/OV/SV/SvcV/DIV/RV into generic three-view families.

## Source Basis

This methodology is based on the local `DoDAF模型开发实验手册2.0.html` summary concepts: DoDAF 2.0 has eight viewpoints, uses a top-down capability-driven modeling logic, maps capability needs to operational activities and then to system realization, and validates the resulting architecture through view consistency, state/event behavior, interface matching, requirements, and verification evidence.
