# Native compiler engineering programme — baseline 1.0

> **Note (30 November 2026).** The current position of the programme is in [docs/STATUS.md](../../docs/STATUS.md), and the proof route in [RFC Amendment 2](../../docs/architecture/NATIVE-COMPILER-ARCHITECTURE-RFC.md#22-amendment-2-the-proof-route-one-semantics-three-verification-roles). The G0 records and the CAP-008 assessment in this folder are records of their dates and are not updated.

Status: proposed control baseline, 2026-11-27. This is a management overlay, not a new language standard. Existing approved specifications govern; unresolved conflicts go to architecture review. RFC #542 is the governing architecture candidate; #544 is a superseded duplicate. #552 and #547/#549 are active implementation/proof work, not completed gates.

## Controlled documents
- CAP-001: [MASTER-REQUIREMENTS](MASTER-REQUIREMENTS.md)
- CAP-002: [SYSTEM-DESIGN](SYSTEM-DESIGN.md)
- CAP-003: [WORK-BREAKDOWN](WORK-BREAKDOWN.md)
- CAP-004: [VERIFICATION-PLAN](VERIFICATION-PLAN.md)
- CAP-005: [CONFIGURATION-MANAGEMENT](CONFIGURATION-MANAGEMENT.md)
- CAP-006: [INTERFACE-CONTROL](INTERFACE-CONTROL.md)
- CAP-007: [SCHEDULE](SCHEDULE.md)

Use the V-model: requirements ↔ acceptance; architecture ↔ system integration; subsystem design ↔ subsystem verification; detailed design ↔ unit tests/proofs. Incremental vertical slices are allowed under frozen versioned interfaces. No 10/10 verdict until all release gates are supported by evidence.

## Baseline evidence
- CAP-008: [Current development assessment](CURRENT-DEVELOPMENT-ASSESSMENT.md)
- [Architecture crosswalk](ARCHITECTURE-CROSSWALK.md)
- [Pinned inventory](A01-INVENTORY.md)
- [Scalar](A01-SCALAR-TRACEABILITY.md), [aggregate](A01-AGGREGATE-TRACEABILITY.md), [native](A01-NATIVE-TRACEABILITY.md), [frontend](A01-FRONTEND-TRACEABILITY.md), [GC](A01-GC-TRACEABILITY.md), [bootstrap](A01-BOOTSTRAP-TRACEABILITY.md), [optimisation](A01-OPTIMISATION-TRACEABILITY.md)
- [G0 review record](G0-REVIEW.md)
