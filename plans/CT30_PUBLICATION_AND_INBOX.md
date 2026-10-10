# CT30 Transactional publication and Inbox application

## Status and phases

`accepted / publication-inbox-slice-closed`. F07.1 is independently indexed
before Contract writes. Clean execution baseline is retained in task context only.
Implementation, validation, necessary reviews and local commits are authorized;
push is not authorized.

1. Lock authority, finite profile, reuse and paths (complete).
2. Implement schema, serial reference model and adversarial fixtures (complete).
3. Verify current/no-Git combinations, independently review and close (complete).

All three phases are complete. This slice has zero remaining items.

## Authority inputs and ownership

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Read member08 Scope, Immutable append, Publication and incoming application,
resource/fencing boundary and failure obligations; ADR-BP04-001-R1; member01
matrix, writer exclusions and transaction/convergence rules; member00 canonical
identity; member04 authorization and member06 handling boundaries. CT01/CT02
encoding and CT07 record helpers are byte-pinned executable inputs, not authority.
The full accepted package is verified at launch.

Source and consumer fact owners alone write their own successors/current heads.
Source successor plus one Outbox are atomic. Publication Reliability alone appends
publication attempts/receipts; Inbox Reliability alone appends processing attempts.
Consumer owner alone commits final receipt, successor, scoped watermark and
optional new Outbox together. BP03 authorization, BP03R2 handling and BP04 resource
lifecycle remain independent protected input owners.

## Scope, reuse and finite profile

Reuse admitted JSON Schema/JCS, CT02 lineage/actor checks and CT07 exact record
primitives. Existing SQL transactions, queue transports and workflow engines can
implement persistence/transport but do not encode Veronica's owner separation,
exact bindings or final consumer transaction. No infrastructure/dependency is
selected or installed. Custom code is limited to the missing finite protocol
oracle; durable storage and framework adapters require later qualification.

Protected immutable configuration declares synthetic same-Principal streams and
routes, semantic owners, purpose, strict contiguous per-route sequence policy and
whether an exact-entry external idempotency contract exists. Explicit owner
proposals carry opaque canonical state values; BP04 never invents domain
transitions or counts receipt as semantic completion. This normalized synthetic
owner adapter does not compose actual CT06/CT15/CT22 or accounting decisions.
Requests bind configuration, expected head, full payload and protected current
authorization/handling/resource projections. Exact identity, scope, actor, action,
intent, lifetime and generation/token are checked; known newer input cannot be
hidden by pointer rollback or omission. Complete fresh protected cuts remain a
trust premise, including after rejected requests.

Outbox payload is canonical JSON bytes with checked Digest/length. Append facts
have distinct immutable identities, causal refs and observation time. Transport
observations/acknowledgements bind exact entry, destination and bytes. Response
loss stays unknown. Non-idempotent routes cannot blindly retry possibly dispatched
attempts. Contradictory receipt evidence stays unknown. Inbox attempts precede
consumer commit. Final receipt resolves exact retries without reapplying state;
changed semantic proposals conflict. Gaps/stale input are rejected; independent
routes impose no global ordering. History replay reconstructs state/dedup/watermarks. Every public action/replay
and knowledge read verifies all derived facts and indexes against that bounded
history with typed equality, rejecting corruption/partial loss without repair.
Named fault hooks model pre-commit rollback and post-commit response loss, not
real process-crash durability. Consumer may create at most one new Outbox.

## Non-goals

No real transport, broker, SQL store, service, network, authentication, Lease
issuer, fencing infrastructure, domain semantics, accounting application, actual
DataHandling/authorization composition, cross-Principal delivery, reconciliation
authorization, distributed transaction, production concurrency/durability, new
dependency, Blueprint change, feasibility rerun, complete Contract or Application.

## Paths and writers

Main owns core/schema/launcher/catalog/docs and final integration. A delegate may
own only tests/fixtures after explicit handoff. Reviewers are read-only and receive
exact committed candidates; no recursive delegation.

- STATUS.md
- plans/README.md
- plans/CT30_PUBLICATION_AND_INBOX.md
- plans/contract_foundation/CT30_REVIEW.md
- spec/contract/candidates/publication_v1/README.md
- spec/contract/candidates/publication_v1/ENCODING.md
- spec/contract/candidates/publication_v1/catalog.json
- spec/contract/candidates/publication_v1/run.py
- spec/contract/candidates/publication_v1/validate_publication.py
- spec/contract/candidates/publication_v1/schemas/publication.schema.json
- spec/contract/candidates/publication_v1/tests/test_publication_contract.py
- spec/contract/candidates/publication_v1/fixtures/cases.json

Owned temporary paths: plans/contract_foundation/.checks/ct30-* only. All previous
slices, accepted Blueprint and tool/dependency bytes stay unchanged. All manual
Python uses -I -S -B; reviewed launcher verifies the admitted runtime.

## Validation, stops and rollback

Test writer separation, exact record/Digest/length/lineage, canonical JSON,
same/different payload idempotency, source/consumer CAS, transaction fault windows,
independent attempt/final receipt, immutable publication unknown/conflict, no unsafe
retry, scoped gaps/duplicates/stale messages, new Outbox atomicity, guard
expiry/negative/currentness/fencing and replay restoration. Run current/no-Git
tests/fixtures, unchanged CT02 regression, schema/source/tool preflight, path/link/
whitelist and git diff --check. Independent security/reliability and semantic
reviews inspect final exact committed bytes after all writers stop.

Authority gaps, input drift, unclosed findings, invalid evidence or unsafe effects
stop affected writes. Material scope/validation change first updates this plan.
Preserve reviewable diff; rollback uses explicit new commits, never reset/history
rewrite. At most two concentrated post-delivery repair rounds.

## Deviations and remaining risks

One security/reliability Major concerning unchecked owned records in historical
receipt, retry and knowledge reads was closed in one concentrated correction.
Whole-model bounded reconstruction and exact typed comparison now reject damaged
or missing facts/indexes/caches while preserving legitimate later successors.
Final security/reliability and semantic independent reviews both report
0 blocker / 0 major / 0 minor; no open finding or authority/scope deviation.

Current and no-Git final combinations each passed 54 tests and 54 scenarios;
unchanged CT02 passed 33 regression tests. All 317 source/export runtime input
files matched before and after execution. Paths, pins, schema, local links and
git diff --check passed; owned exports were removed and all commands ended.
See [review record](contract_foundation/CT30_REVIEW.md).

Protected owner proposals, current projections and observations remain synthetic
trust premises. Serial atomicity/replay do not prove durable storage, concurrency,
real authentication/transport or complete owner composition. Complete Contract
and Application remain unfinished.

## Successor

F07.2 accounting application requires its own plan, member08 and ADR-BP04-002-R1
with exact BP03R1 semantic decisions. Publication cannot recreate recognition or
infer ledger application from a timeout.
