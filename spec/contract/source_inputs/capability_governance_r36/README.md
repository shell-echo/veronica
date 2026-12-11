# `capability_governance_r36` (r36 B07 Capability, Offering, Selection, Skill & Transformation)

Normative r36 implementation of B07 (`capability_v1`, `capability_completion_v1`, `offering_selection_v1`, `selection_consumption_v1`, `skill_v1`, `transformation_v1`) following accepted r36 `member03`/`member09` (`BP02`) and `CONTRACT_DECLARATION.md` (`A04`/`A05`/`B07`).

## Five Separate Authority Stores (No Merged Writer)

1. `CapabilityRegistryStore` (`Capability Governance Authority`): immutable `CapabilityDefinition` and `SkillDefinition`.
2. `TransformationAuthorityStore` (`Transformation Semantics Authority`): independent `TransformationDefinition` (member03).
3. `OfferingStore` (`Offering Authority`): `OfferingDeclaration` bound to verified `CapabilityDefinition`.
4. `SelectionStore` (`Selection Authority`): deterministic `(priority, offering_identity)` `SelectionDecision`, revocation, and `verify_selection_consumption`.
5. `CapabilityOperationStore` (`Capability Operation Authority`): `CapabilityCompletionRecord` bound to active, unrevoked `SelectionDecision`; unknown effects stay `unresolved`.

## Non-Goals

- Never activates public extension targets (`public_extension_activated=False`) or writes Lifecycle/Artifact/Dispatch/Provider facts.
- Does not claim C4/C5/C6/C7 exit, Gate pass, or production readiness.
