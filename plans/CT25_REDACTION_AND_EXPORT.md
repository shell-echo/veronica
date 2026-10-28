# CT25 Redaction and export

## Status and phases

`accepted / redaction-export-slice-closed`. All three phases are complete; this
slice has **0 remaining items**. Local delivery is committed; pushing is deferred.
Execution and review commit identities remain only in transient task context.

1. Lock r27 authority and finite profile; index this plan (complete).
2. Implement export policy, projection plan, eligibility and consumer (complete).
3. Validate current/no-Git snapshots, close independent reviews and local delivery (complete).

## Authority and ownership

Sole architecture: accepted `veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`, authority
`veronica-repository-owner`, AcceptanceRecord `aa65ed48-1462-4711-990a-7f85ee1ee00a`,
record Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Read member06 authority, classification/handling, Redaction and export and boundary
fixtures; ADR-BP03R2-004-R2; member00 identity; member01 fact ownership; member03
Transformation lifecycle; member08 immutable publication and telemetry non-authority.
CT23/CT22/CT15 and inherited CT02 are pinned executable inputs, not architecture.

Export Governance alone issues immutable policy, projection plans and eligibility.
BP02 alone owns transformed output/completion; BP04 owns delivery attempts/receipts;
external consumption is independent. An execution reference proves only this fixture
consumer ran the exact privacy/handling/authorization checks. It proves neither
physical delivery nor external consumption.

## Scope and alternatives

Reuse admitted JSON Schema/JCS and the actual CT23 -> CT22 -> CT15 models. DLP,
serializer field filters and telemetry processors can transform or suppress fields,
but do not supply Veronica owner identity/currentness and cross-owner consumption.
Policy engines can evaluate rules but do not establish source/output authority.
Only implement the missing finite domain oracle and exact consumer bindings; no
new dependency, package acquisition, service or implementation selection.

The finite profile is same-Principal Memory export (technical read), one immutable
source cut/representation, and a complete field inventory across all source records,
including independently classified metadata. The accepted protected profile fixes
known classes, destination/recipient/backend schema, permitted exact source-field
mappings and forbidden fields. Unknown or partial mappings fail closed. A field's
name, hash, sampling, encryption or metadata status never supplies permission.
Projection is explicit field selection/omission into a flat canonical JSON object;
only identity and projection methods are supported. Other transformations require
a later separately governed profile and remain unresolved here.

Policy, plan and eligibility have separate immutable identities, expected-current
chains and closed outcomes. A logical asset/purpose has a single context identity;
context reuse cannot change owner/asset/purpose. Complete current protected input
and no-export policy must remain visible across retries and failed attempts.
Successful operations commit anti-rollback/identity knowledge; failure is atomic
and does not secretly adopt source state. This inherits CT23's documented premise.

A plan inventories every source field, records exact retained mappings and omitted
fields, and is checked against current policy/profile. Protected BP02 output and
completion inputs bind that exact plan, source cut and complete output; read-only
verification checks complete field/value equality, byte Digest and length. Export
Governance never creates or changes BP02 output or completion. Retention and content
predicates are explicitly protected normalized owner inputs with exact context and
classification coverage, not a claim of full CT24/CT12/content-safety integration.

Eligibility binds policy/plan, exact recipient/destination/backend schema, output,
BP02 completion, expiry, real current privacy, retention/content predicates and
complete canonical current CT22 classifications/outputs. Only unique current
eligible is consumable. Current no-export/denial, source or policy drift, extra
metadata, partial redaction and unknown owner input block consumption.

The directed adapter permits independent privacy/classification issuance. Handling,
final authorization and fresh execution each require the same current eligible
export decision, privacy and exact classifications. CT23/CT22/CT15 run their own
schema/domain validators; no cached nested consume result can become a fresh action.
The exact operation payload commits output bytes, fields, destination, recipient,
purpose, representation and backend schema. A delivery retry key binds the complete
export payload and cannot be reused with changed bytes or routing. Each fresh retry
revalidates current decisions; exact outer replay is historical only.

## Non-goals

No real transformation, DLP/anonymity claim, physical transmission, external receipt
writer, persistent queues, real owner authentication, full CT12/CT24 composition,
cross-Principal export, live storage, distributed/ durable transactions, full Contract,
Application, platform Gate, production grant, Blueprint/tool changes, network,
installs or feasibility reruns.

## Paths and owners

Main owns schema/core/plan/docs/integration. One test writer owns only tests and
fixtures. Two non-implementing reviewers are read-only. No recursive delegation.
Every manual Python launch uses `-I -S -B`.

- STATUS.md
- plans/README.md
- plans/CT25_REDACTION_AND_EXPORT.md
- plans/contract_foundation/CT25_REVIEW.md
- spec/contract/candidates/export_v1/README.md
- spec/contract/candidates/export_v1/ENCODING.md
- spec/contract/candidates/export_v1/catalog.json
- spec/contract/candidates/export_v1/run.py
- spec/contract/candidates/export_v1/validate_export.py
- spec/contract/candidates/export_v1/schemas/export.schema.json
- spec/contract/candidates/export_v1/tests/test_export_contract.py
- spec/contract/candidates/export_v1/fixtures/cases.json

Owned temporary exports: `plans/contract_foundation/.checks/ct25-*`; remove at closeout.
All other tracked bytes remain unchanged.

## Validation, stopping and rollback

Validate closed outcomes, no-export precedence, expiry, current policy and source
revocation, classification/order/coverage, secret/metadata leakage, partial and
conflicting maps, transformed bytes/length, recipient/backend drift and changed
payload retry. Exercise actual privacy/handling/authorization/consume, nested cache
bypass, CAS races, context recycling, immutable references, replay/recovery, failure
atomicity, closed schema and resource bounds. Run current/no-Git tests/fixtures,
unchanged CT23 regression, exact paths/byte/link checks and git diff --check.
Two independent security/reliability and semantic reviewers inspect one exact
committed candidate after writers stop. Source/tool bytes remain frozen at closeout.
Authority gaps, material input/scope drift, open findings, unsafe side effects or
invalid evidence stop affected work. Update plan before changed scope; preserve a
reviewable diff. Committed repairs use new commits, never reset or shared-history
rewrites.

## Deviations and remaining risks

Current and no-Git validation each passed **31 tests and 25 scenarios**. Unchanged
CT23 passed **27 regression tests**. Final security/reliability and semantic reviews
each conclude **0 blocker / 0 major / 0 minor**. The initial semantic documentation
Minor is closed: `consume-export` is explicitly an eligibility predicate, separate
from actual guarded privacy/handling/authorization consumption. All executable,
schema, test and fixture bytes stayed unchanged through that clarification.
The final 277-file source/export audit passed; the owned temporary export is removed
and all related test/review processes have exited. See [review record](contract_foundation/CT25_REVIEW.md).

The profile-coverage issuance defect found in development is corrected; targeted
profile/retry and final full tests passed on the frozen core. Protected complete current field inventory,
BP02 results, retention/content inputs and profile authenticity are synthetic trust
premises. Failure atomicity does not establish durable freshness; finite field
projection does not prove arbitrary content redaction or anonymity. Complete owner
integration, full Contract and Application remain separate work.

## Successor

F06.1 Content safety requires a separately indexed implementation plan locking
accepted r27 member07 and ADR-BP03R3-001-R1. Preserve BP01 role/instruction precedence
and the independent safety, handling and final authorization boundaries. This
closeout does not implement that successor or complete Contract/Application.
