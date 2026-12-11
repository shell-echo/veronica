# `safety_guards_r36` (r36 B14 Content Interpretation Safety & Skill Safety)

Normative r36 implementation of B14 (`interpretation_safety_v1`, `skill_safety_v1`) following accepted r36 `member07` (`BP03R3`) and `CONTRACT_DECLARATION.md` (`B14`).

## Two Separate Authority Stores (No Merged Writer)

1. `ContentInterpretationSafetyStore` (`BP03R3 Content Interpretation Safety Authority`): issues/revokes `InterpretationSafetyDecision` (`safe` / `blocked` / `unresolved`); forbids `safe` when `risk_flags` is non-empty or scanner evidence is self-issued.
2. `SkillSafetyStore` (`BP03R3 Skill Safety Authority`): consumes protected B07 `SkillDefinition` and issues/revokes `SkillSafetyDecision`; enforces `allowed_operations <= skill_definition.declared_operations` and forbids `safe` when `risk_flags` is non-empty.

## Non-Goals

- Never substitutes B03 authorization or B13 data handling (`authorization_granted=False`, `data_handling_substituted=False`, `skill_activated=False`).
- Does not claim C4/C5/C6/C7 exit, Gate pass, or production readiness.
