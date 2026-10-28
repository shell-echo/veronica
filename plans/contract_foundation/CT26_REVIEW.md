# CT26 review and validation

`accepted / content-safety-slice-closed`. Scope: [CT26 plan](../CT26_CONTENT_SAFETY.md).
All three phases are complete; this slice has **0 remaining items**. The delivered
artifact remains an unissued partial Contract candidate, not a platform Gate.

## Final validation

| Check | Result |
|---|---|
| Current isolated tests | 27 passed, exit 0 |
| Current isolated fixtures | 27 scenarios passed, exit 0 |
| No-Git isolated tests | 27 passed, exit 0 |
| No-Git isolated fixtures | 27 scenarios passed, exit 0 |
| Unchanged CT22 regression | 32 passed, exit 0 |
| Independent security/reliability review | 0 blocker / 0 major / 0 minor |
| Independent semantic review | 0 blocker / 0 major / 0 minor |

Both non-implementing reviewers inspected the exact final executable candidate and
confirmed the findings below closed. Both fixture runs reported all external grant
flags false and contract_issued false. All test/review processes exited. All 285
tracked source/export file hashes matched before and after execution; the owned
no-Git export was removed. Final tests and executable bytes match the reviewed
candidate; closeout changes only ProjectControl documents.

Native Darwin arm64, isolated host Python 3.9.6, symlink-free paths, initial trees
and execution baseline were checked. The admitted launcher verified the locked
tools and accepted r27 inputs before execution and the tool environment afterwards.
Source pins, local links, syntax/JSON and git diff --check passed. All 83 inherited
CT07/CT22 schema definitions expand to their pinned originals. Identical schema
nodes share local references within the unchanged size limit; no upstream resource
constraint, dependency, environment or Blueprint was changed.

## Closed findings

- **Major — malformed sequence issuance.** Duplicate/noncanonical request evidence
  or coverage could be stored as an unresolved successor. Request sequences and
  logical identities now reject before issuance; only explicit domain gaps can
  yield unresolved. Tests cover initial and positive-head states, malformed upstream
  rows and complete outer/nested owner, history, replay and knowledge state equality.
- **Major — unresolved head ownership.** Missing or mismatched context ownership
  could reserve a head and block its real owner. Exact current, unexpired context
  and requested-operation ownership is now checked before domain-gap conversion.
  Cross-lineage, same-Tenant cross-Principal, missing/noncurrent/independently expired
  context or operation, and wrong operation lineage reject atomically. The legal
  owner can issue afterwards. A revoked current context or revoked/unknown current
  operation yields unresolved for its proven owner, never a positive predicate.

An initial damaged-head test expected a later head error although malformed expected
references were already rejected as reference-rebind. The exact assertion was corrected
without weakening state equality. Initial failed runs and intermediate passing runs
are superseded by the final four full runs above; they are not final acceptance evidence.

## Remaining boundaries and successor

Actual CT07 structural validation and CT22/CT15 consumption do not establish full
BP01/F01 execution, real owner authentication or detector efficacy. Protected source/
role mappings, policy/evidence, complete current source assertions and normalized
privacy/lifecycle/export predicates remain finite trust premises. Failed observations
are not durable freshness, and serial staging is not a distributed transaction.
Full CT08/CT23/CT24/CT25 composition, real dispatch, complete Contract and Application
remain separate work. No open finding remains in this finite slice.

Next is F06.2 Interpretation safety: index its independent plan and lock accepted
r27 member07 and ADR-BP03R3-002-R1 before writing. Local delivery is authorized;
pushing remains deferred pending explicit authorization.
