# CT03 bounded encoding and predicate rules

This unissued profile defines fixture structure and consistency, not a production
surface registry. Source and trust bindings are in README.md. JSON parsing/limits
reuse pinned CT01: strict duplicate-key/scalar handling, 65,536-byte files and the
existing depth/traversal bounds. No coercion, silent normalization or online schema
resolution. Exactly two local Draft 2020-12 schemas form the closed registry.

## Source catalog

catalog.json has exactly encoding=ct03-source-tables-v1, blueprint_revision and
three ordered arrays: audit (55), admission (34), tiers (6). Each row uses the exact
source column headers and full cell text. Runtime equality to the pinned source
projection rejects missing/extra fields, rows, reordered rows or changed wording.
The catalog preserves reasons and future obligations, not only short enum values.
It provides no automatic mapping from a grouped source label to production types.

## Fixture context and labels

Exactly surfaces and primitive_mappings. Each surface is {id, binding, consumers}.
Its binding has exactly concept, tier, owner, boundary, version, validation,
compatibility and migration. Every value is a nonempty NFC string; tier is one of
application_facing_stable/public_extension_stable/internal_governed/persistent_internal/
experimental/adapter_private. IDs and all policy/version values are synthetic labels,
not actual FactVersionRefs, issued namespaces, decisions, policies or credentials.
Case and whitespace are preserved. A consumer is {id, boundary}; IDs are unique
within its surface's declared consumer list. Surface IDs are unique in the context.

An adapter_private surface can declare only consumers in its own boundary. Other
tiers may have separate consumer boundaries but still require exact declared use.
The entire context is detached from caller input; returned rows/surfaces are copies.

Each primitive mapping is {primitive, mappings}; mappings has at least two distinct
surface IDs and each one's full binding. Primitive IDs are unique in the context.
Each surface already declares its concept and tier. Different surfaces of the same
concept may have independent implementations or share only some primitives; the
context may have no primitive mappings. Only actual declared reuse is checked.
A reuse input must name a known primitive and match its entire ordered mapping
list, including each exact surface binding. Local private mappings remain private:
code reuse never permits an external consumer or platform-fact use.

## Checks

| Check | Exact input | Result and limit |
|---|---|---|
| audit | candidate, outcome, disposition | Compare exact known source row/outcome/full disposition. No fuzzy alias interpretation. |
| admission | audit_set, category, basis | Category must equal source; accepted_blueprint/database_presence/component_test/implementation_success/public_tier cannot alter it. Consistency is not an admission decision. |
| use | surface_id, consumer {id,boundary}, binding, use_kind | Resolve declaration, compare full binding and exact consumer; governed_surface use of adapter_private rejects. No actual access or permission granted. |
| reuse | primitive, mappings [{surface_id,binding}, ...] | Resolve an already declared primitive and require its complete ordered mapping list; reject unknown names, subset/superset/reordering or substituted metadata. Equal policy labels do not merge surfaces. |
| durable | surface_id, storage_surface_id | Known governed source plus persistent_internal representation of the same fixture concept; preserve original tier. An already persistent surface may name itself. Local private storage lifecycle is outside this probe. |
| promotion | surface_id, requested_tier, observation | Same tier returns unchanged/non-grant flags; every changed tier requires separate authority, regardless of any listed observation. No positive promotion/demotion API. |
| boundary | closed kind-specific union below | Source-required negative probes or retained obligation only. |

Boundary alternatives:

- private_identity_substitution: kind, private_id, target (WorkOrder or AgentRun).
  Always reject substitution. This symbolic negative probe is not a domain resolver;
  a future real governed mapping needs its own owning Contract.
- core_from_telemetry: kind, exact audit_set for a Kernel Core row. Reject because
  the authoritative fact is unresolved; another category is not silently treated as Core.
- empty_extension_targets: kind, targets=[]; retain Kernel portability obligations.
  This does not issue extension applicability or waive a Gate.
- mandatory_plan: kind only; reject imposing a mandatory plan on every Runtime.

All checks reject missing/extra fields. Binding labels are explicit oracle inputs;
matching them does not verify policy authenticity, compatibility or lifecycle
completion. There are no real side effects, state mutation, promotion decisions,
authorization decisions or production acceptance outputs.

## Envelope, outputs and errors

boundaries.json has fixture_format=ct03-fixtures-v1, context and nonempty cases.
Each case has a unique id, a closed check/source key, raw input and exact expected
pass value or rejection layer/code. The runner checks the exact fixture filename
set and never skips an unknown/malformed case. Source keys bind to check/probe kind:
audit -> bp00.audit; admission -> bp00.admission; use/reuse/durable/promotion ->
bp00.tiers; private_identity_substitution -> bp01.workflow; all other boundary
probes -> bp00.admission. A wrong known source rejects the entire envelope before
evaluating the case, even if its expected result is rejection. The source trace
is in README.md.

| Layer | Representative codes |
|---|---|
| parse/canonical/resource | Existing CT01 duplicate-key, unicode, nfc, size and depth codes |
| shape | schema, schema-identity, schema-closure, schema-reference, unknown-check, fixture-closure |
| semantic/source | source-projection-drift, source-table, source-vocabulary, unknown-source-row, fixture-source, audit-disposition, category-change |
| semantic/binding | unknown-surface, duplicate-surface, duplicate-consumer, consumer-substitution, binding-substitution, duplicate-mapping, duplicate-primitive, unknown-primitive, primitive-mapping-substitution |
| semantic/non-promotion | private-boundary, private-fact-promotion, persistent-governance-unresolved, storage-concept-mismatch, private-storage-outside-probe, promotion-requires-authority |
| semantic/negative probe | private-identity-not-platform-fact, authoritative-fact-unresolved, not-core-row, optional-plan-not-mandatory, duplicate-fixture |

Dependency/source path or hash drift raises a runtime error before dependent code
is imported. A passing fixture report always has platform_gate=false,
surface_issued=false and operation_authorized=false. It is a local artifact check,
not a GateResult or EvidenceBundle.
