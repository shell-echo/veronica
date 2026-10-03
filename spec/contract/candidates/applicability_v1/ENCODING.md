# CT05 bounded applicability encoding

Use only the isolated run.py entry point. Exactly two local Draft 2020-12 schemas
form an offline Registry. CT01 strict JSON/NFC enforces the 65,536-byte file/value
budget, bounded depth, duplicate-key rejection and no coercion, normalization, BOM,
invalid Unicode or non-JSON numeric values. Digest tokens are exactly 71 characters:
lowercase sha256: and 64 lowercase hex digits; suffixes including newlines reject.

## Catalog

catalog.json contains encoding, blueprint_revision, sections, witness_inputs,
witness_outputs and witness_phases. Each section has id, member and full content.
Thirteen unique source sections preserve order and exact text after trimming only
the section's final blank lines and restoring one final LF. The eight Witness inputs,
nine outputs and seven phase rows preserve exact cell/text content and order; only
Markdown table delimiters/padding and list prefixes are omitted in these projections.
Every source member is independently byte-pinned; the full accepted package is
verified before supported execution. Catalog or source drift rejects.

## Detached fixture snapshot

The context has exactly consumer, contract, profiles, scopes, subjects, predicates
and implementations. Registries are deep copies; evaluation does not mutate them.
An id/revision can occur only once within each declaration kind, even if Digests
differ. Lookup requires equality of all three ref components. Ref Digests are
synthetic oracle labels, not a codec for hashing arbitrary domain dictionaries.

| Declaration | Fields and meaning |
|---|---|
| ref | id, revision, digest; nonempty NFC labels and exact Digest token |
| profiles / scopes | Finite arrays of refs; presence asserts fixture knowledge, not authority |
| subject | ref, profile, scope, consumer; Profile/scope must resolve; the complete declared tuple is immutable within this snapshot |
| predicate | ref, subject, role, current, positive; exact known subject; at most one current predicate for each subject/role, regardless of positivity |
| implementation | ref, role, source, build, dependencies, state_engine, transport_model, lifetime_model, adapter_mapping, failure_behavior, owns_state_lifetime, executed_required_work, consumer, contract |

Implementation source/build/state_engine/adapter_mapping/consumer/contract use refs; dependencies
is an explicit unique ref array (empty is permitted, not an actual dependency lock).
The three transport/lifetime/failure fields are nonempty descriptive fixture labels. All
metadata is required, but authenticity/completeness and real execution are unproved.
state_engine.id denotes the fixture's engine identity across versions: another
version of the same declared engine is not a second independent implementation.
Identical engine Digests under renamed IDs also reject. These local necessary
conditions are not platform identity or sufficient independence rules.

## Checks

| Check | Required input | Result boundary |
|---|---|---|
| source | id, member, content | Exact selected catalog section |
| witness | inputs, outputs, phases | Exact full high-level catalog projections; not actual observations |
| checkpoint | subject, checkpoint, inputs, access | Exact subject and ordered role/ref sequence; every ref must match the unique current positive predicate for that subject/role |
| baseline | target_declaration, target_members, kernel_obligations, provider_claims | Exact r26 target declaration, empty members and all seven required Kernel groups; claims never change the result |
| pair | implementations (exactly two refs) | Two distinct real declarations, true work/state ownership and exact context consumer/Contract; no known same engine |
| probe | kind | One source-bound symbolic forbidden inference rejects with its named code |

Checkpoint input roles, in order:

- Discoverability: lineage, visibility_policy, classification, consumer_type.
- Resolvability: candidate_address, namespace_resolution, lifecycle_admission,
  scope, compatibility, classification.
- Dispatchability: resolved_binding, eligibility, operation_authorization,
  budget_capacity, lease_fencing, side_effect_policy, classification, scope.

Each input has role and ref. Prior checkpoint success is not an input substitute.
The ui/headless/internal/cache/direct access labels all apply identical checks.
These role names aggregate finite source obligations; they do not issue or evaluate
the underlying domain decisions. Unknown/missing/stale/negative inputs fail closed.

baseline.target_declaration binds blueprint_revision, member and source_digest to
the exact accepted member-09 declaration. kernel_obligations is the ordered seven
groups documented in README, each with obligation and classification. Only required
passes this exact whole-Kernel baseline; unresolved and not-applicable reject.
provider_claims is an observation array and cannot add, waive or select obligations.

The pair output explicitly says runtime-proof-still-required. Role labels other
than IndependentRealThinImplementation reject, including reference/probe/mock/
replay/wrapper. Required metadata alone cannot discharge the preserved BP05 tests.

## Envelope and source binding

boundaries.json has fixture_format=ct05-fixtures-v1, context and nonempty cases.
One compact object per case keeps the complete fixture below the unchanged file
limit; JSON whitespace has no semantic role. Each case has unique id, check, source,
raw input and an exact pass value or rejection layer/code. Raw input permits negative
shapes. Schema/fixture filenames are closed, and external refs cannot cause retrieval.

| Check/probe family | Required source |
|---|---|
| source / witness | ct05.source / bp00.witness |
| checkpoint / baseline / pair | bp02.checkpoints / bp02.targets / bp05.independence |
| missing rule, unknown Profile, self-declared exemption | bp00.applicability |
| unrelated Profile modality | bp05.applicability |
| empty targets waive T7 | bp02.targets |
| classification/scope grants, checkpoint inference, historical cache | bp02.checkpoints |
| report scope/veto/missing/stale/inconclusive, selection/Gate, retrospective criteria | bp00.feasibility |
| implicit text/model/UI assumptions and private Context/Provider authority | bp00.witness |
| failed/missing/cleanup branch, security score, formal test authority, Evaluation stage | bp05.execution |

Source keys and probe kinds are checked outside the expected-rejection catcher;
an expected failure cannot hide an unknown or known-but-wrong source. Envelope
errors likewise cannot be expected check results. Shape errors distinguish schema,
identity/closure/reference and unknown checks; semantic errors distinguish source
drift/binding, duplicate/unknown declaration, exact ref/subject/predicate binding,
currentness, checkpoint closure, target declaration/Kernel obligations, pair role/
work/consumer/engine and each named forbidden inference. Dependency drift raises
RuntimeError before loading changed helper bytes.

The three report flags operation_authorized, platform_gate and qualification_issued
remain false. Nothing in the checker changes a domain fact or grants an operation.
