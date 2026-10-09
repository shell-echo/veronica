# CT22 Data classification and handling

## Status and phases

`accepted / data-classification-handling-slice-closed`. All three phases are
complete, this slice has zero remaining items, and both independent reviews
concluded 0 blocker / 0 major / 0 minor. Execution baseline is held only in
task context. Owner authorized implementation, verification, independent reviews
and local commits; push remains deferred.

1. Lock F05.1 authority and index this finite profile (complete).
2. Implement classification/handling and actual CT15 adapter consumption; validate
   current/no-Git fixtures and tests plus CT15 regression (complete).
3. Review the exact committed candidate independently and close this slice (complete; no repair required).

## Authority and ownership

Sole architecture: accepted `veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`, authority
`veronica-repository-owner`, AcceptanceRecord `aa65ed48-1462-4711-990a-7f85ee1ee00a`,
record Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Inputs: member06 data authority map and Classification and handling;
ADR-BP03R2-001-R1; member00 canonical identities and lineage; member01 fact ownership
and one-way composition; member08 immutable current decisions and action-boundary
consumption. Pinned CT18 infrastructure, CT15 authorization and inherited CT02
lineage supply executable validation, never architecture authority.

Classification and Handling remain separate BP03R2 authorities. Privacy, lifecycle,
export and safety remain protected independent owner inputs; CT15 alone issues
final operation authorization. BP04 performs the finite consumption check.

## Design, alternatives and scope

Reuse admitted JSON Schema/JCS and existing immutable replay/currentness machinery.
Generic policy engines and DLP classifiers can supply algorithms or observations,
but do not own Veronica lineage, governed registry, decision issuance or final
operation authorization. The finite oracle adds only that domain validation;
no dependency or live classifier/storage implementation is introduced.

Principal-scoped logical data identities retain owner, lineage and representation;
exact current revisions carry source cut, provenance and Digest. Equal bytes never
merge identity. A protected accepted registry governs open DataClassRef tuples;
classifier policy locks registry/classifier revisions, complete required evidence,
coverage, mapped output combinations and deterministic JCS total order. Evidence
binds exact subject/source/representation/issuer/authority/revision/Digest. Classified
outputs are unique, nonempty and known; unresolved outputs are empty.

A protected operation context enumerates complete data/representation coverage,
actor/action/purpose/source/destination/environment. Handling consumes canonical
exact current classification refs and outputs plus independent privacy/lifecycle/
export/safety predicates binding that same complete sequence. Negative successors
advance decision heads and block prior positives. Issuance and consumption both
revalidate all inputs; classification never consumes handling/final authorization.

An explicit adapter binds one exact allowed handling to an actual CT15 decision.
The adapter gates CT15 authorize and consume separately and records the binding;
a bare CT15 handling predicate cannot stand in for it. The original CT15 owner
retains all grant/policy/predicate checks. No upstream schema is changed; standalone
CT15 outside this adapter does not prove F05.1 composition. Atomic staging is a
fixture transaction model, not a distributed transaction or durable executor.

## Non-goals

No F05.2 consent/privacy owner implementation, lifecycle/deletion/export authority,
live classification, authentication, storage, dispatch, general policy language,
Blueprint/upstream/tool changes, dependency installation, network, feasibility
reruns, full Contract, Application, Gate or production readiness.

## Allowed paths and writers

Main owns core/schema/docs/integration. Test implementation agent may own only
its explicitly handed-off test and fixture files. Independent reviewers are
read-only; no recursive agents. Manual Python always uses `-I -S -B`.

- STATUS.md
- plans/README.md
- plans/CT22_DATA_CLASSIFICATION_AND_HANDLING.md
- plans/contract_foundation/CT22_REVIEW.md
- spec/contract/candidates/data_handling_v1/README.md
- spec/contract/candidates/data_handling_v1/ENCODING.md
- spec/contract/candidates/data_handling_v1/catalog.json
- spec/contract/candidates/data_handling_v1/schemas/data_handling.schema.json
- spec/contract/candidates/data_handling_v1/fixtures/cases.json
- spec/contract/candidates/data_handling_v1/run.py
- spec/contract/candidates/data_handling_v1/validate_data_handling.py
- spec/contract/candidates/data_handling_v1/tests/test_data_handling_contract.py

Owned temporary exports: `plans/contract_foundation/.checks/ct22-*`; remove at
closeout. All other tracked bytes stay unchanged.

## Verification, stop conditions and rollback

Test complete and canonical evidence/output/decision sequences; duplicate identity,
reorder, source/issuer/representation/revision/Digest drift; registry/classifier
unknown/currentness; equal-byte independent identity; classification cardinality;
privacy/lifecycle/export coverage drift; handling outcomes; actual final auth
without handling; classification/handling/auth races and action revalidation;
CAS, idempotency, replay, knowledge rollback, detached recovery and atomic failure.
Run current/no-Git tests and fixtures, relevant CT15 regression, path/link/source
checks and git diff --check. Two independent reviewers inspect the exact candidate
commit after writers stop. Stop affected work for authority gaps, scope/input drift,
invalid evidence, open findings or unsafe effects; update this plan before material
changes. Preserve reviewable diff; committed repairs use new commits, never reset.

## Deviations and remaining risks

No scope deviations. Implementation and current/no-Git validation are complete:
each passed 32 tests and 20 scenarios. Unchanged CT15 regression passed 61 tests.
All 253 source/export files matched before/after; the owned export is removed and
all test processes exited. Independent security/reliability and semantic reviews
of the same exact committed candidate each concluded 0/0/0, with no open findings.
Security independently ran 20 scenarios; semantic independently ran 32 tests and
20 scenarios. Both verified clean trees and all their processes exited. The final
closeout changes only ProjectControl documents, not the reviewed candidate bytes.
Protected registry/evidence/predicate completeness is a synthetic trust assumption;
no live issuance or production qualification is implied. Next: independently plan
F05.2 Consent and privacy against accepted r27 member06 and ADR-BP03R2-002-R2,
preserving BusinessApplication source, Consent Projection and Privacy Access
ownership. Later Contract slices and full Application remain separate future work.
