# ARCADIA Viewpoints Reference

ARCADIA (ARChitecture Analysis and Design Integrated Approach) is a model-based engineering method with 5 perspectives arranged in a layered architecture.

## Layer Overview

```
┌─────────────────────────────────────────────────────┐
│ OA - Operational Analysis      │ WHAT the users need │
│    "What" perspective           │ and why             │
├─────────────────────────────────────────────────────┤
│ SA - System Analysis           │ WHAT the system     │
│    "What for the system"       │ must do             │
├─────────────────────────────────────────────────────┤
│ LA - Logical Architecture      │ HOW the system      │
│    "How" perspective           │ works (abstract)    │
├─────────────────────────────────────────────────────┤
│ PA - Physical Architecture     │ WITH WHAT the system│
│    "With what" perspective     │ is built            │
├─────────────────────────────────────────────────────┤
│ EPBS - Product Breakdown       │ WHAT to buy/build   │
│    "What to build" perspective │                     │
└─────────────────────────────────────────────────────┘
```

## Layer 1: OA (Operational Analysis)

**Purpose**: Understand user needs, operational context, stakeholder goals. Independent of the system being designed — describes the world AS-IS.

**Key concepts**:
- **OperationalEntity**: An organization, group, or external system (e.g., "Flight Operations Center", "Passenger")
- **OperationalActor**: A role within an entity (e.g., "Pilot", "Dispatcher")
- **OperationalCapability**: A goal or ability desired by an entity (e.g., "Navigate from A to B", "Communicate with ground")
- **OperationalActivity**: An action performed (e.g., "Plan route", "Check weather")
- **OperationalProcess**: A sequence of activities with temporal order
- **CommunicationMean**: Info exchange between entities (e.g., "Voice communication", "Position report")

**Document → OA mapping cues**:
- "users need to..." → OperationalCapability
- "the operator does X" → OperationalActivity
- "department Y is responsible for" → OperationalEntity
- "communicates with Z" → CommunicationMean

## Layer 2: SA (System Analysis)

**Purpose**: Define what the system must do to meet operational needs. First layer that describes the system itself — the boundary between "the system" and "the rest of the world".

**Key concepts**:
- **SystemCapability**: What the system provides (realizes operational capabilities)
- **Mission**: A specific operational scenario the system supports
- **SystemFunction**: A function the system must perform
- **SystemActor**: External entity interacting with the system (NOT part of the system)
- **FunctionalChain**: Ordered sequence of functions for a specific scenario
- **FunctionalExchange**: Data/control passing between functions
- **CapabilityRealization**: Links system capabilities back to operational needs

**Document → SA mapping cues**:
- "the system shall..." → SystemCapability or SystemFunction
- "under condition X, the system must Y" → Mission
- "external interface to Z" → SystemActor + FunctionalExchange

## Layer 3: LA (Logical Architecture)

**Purpose**: Define HOW the system works internally — logical decomposition into subsystems/components. Implementation-agnostic (no technology choices yet).

**Key concepts**:
- **LogicalComponent**: A subsystem or software component (e.g., "Flight Management System", "Navigation Database")
- **LogicalFunction**: A function performed by a logical component
- **ComponentExchange**: Interface/data flow between logical components
- **PhysicalLink**: Abstract connection carrying exchanges (e.g., "AFDX Network")
- **FunctionalChain**: Cross-component function sequence

**Document → LA mapping cues**:
- "X subsystem/module is responsible for" → LogicalComponent
- "X sends Y to Z" → ComponentExchange
- "the architecture decomposes into A, B, C" → LogicalComponent set

## Layer 4: PA (Physical Architecture)

**Purpose**: Define the physical implementation — hardware nodes, deployment, physical connections. Technology-specific.

**Key concepts**:
- **PhysicalComponent** (NodePC): A physical compute node, equipment box, or device
- **PhysicalFunction**: Behavior executing on a physical node
- **PhysicalLink**: Actual cable, bus, or network
- **Deployment**: Allocation of logical components to physical nodes
- **ComponentExchange**: Physical interface realization

**Document → PA mapping cues**:
- "runs on server/hardware X" → PhysicalComponent + Deployment
- "connected via Ethernet/CAN/..." → PhysicalLink
- "redundant pair of..." → PhysicalComponent with multiplicity

## Layer 5: EPBS (End Product Breakdown Structure)

**Purpose**: What to build or procure — configuration items, hardware/software items.

**Key concepts**:
- **ConfigurationItem**: A deliverable unit (HWCI, CSCI)
- **PhysicalArtifactRealization**: Links PA components to CI items

## Document-to-Model Mapping Rules

1. **Top-down flow**: OA → SA → LA → PA. Each layer refines the one above.
2. **Naming consistency**: Same concept across layers shares a recognizable name prefix.
3. **Traceability**: Every SA function should trace to an OA capability; every LA component should realize SA functions.
4. **Boundary clarity**: SA layer is where "inside system" vs "outside system" is decided. Everything below SA is inside the system.
