# `module_lifecycle_r36` (r36 B08 Module/Skill Lifecycle & Test Admission)

Normative r36 implementation of B08 (`module_lifecycle_v1`, `skill_lifecycle_v1`, `test_qualification_v1`) following accepted r36 `member03`/`member09` (`BP02`/`BP02R3`) and `CONTRACT_DECLARATION.md` (`B08`).

## Three Separate Authority Stores (No Merged Writer)

1. `ModuleLifecycleStore` (`BP02 Module Lifecycle Authority`): `registered → restricted_test ↔ suspended → retired` (no pre-freeze formal activation; `retired` is irreversible).
2. `SkillLifecycleStore` (`BP02 Skill Lifecycle Authority`): consumes protected B07 `SkillDefinition` and B08 `ModuleLifecycleState` (`active` requires `module.state == 'restricted_test'`).
3. `TestAdmissionQualificationStore` (`BP02 Test Admission Authority`): issues/revokes `MinimumTestAdmissionDecision` (`admitted`/`denied`/`unresolved`) under zero public-target baseline.

## Non-Goals

- Never grants post-freeze formal admission (`formal_admission_granted=False`) or qualifies public extension profiles (`public_extension_target_qualified=False`).
- Does not claim C4/C5/C6/C7 exit, Gate pass, or production readiness.
