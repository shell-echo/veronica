# CT09 independent review record

## Subject and boundary

Unissued F02.1/F02.2 Capability identity, scope binding and checkpoint candidate.
Exact candidate commits are supplied only in reviewer task context. Independent
security and semantic final reviews each returned **0 blocker / 0 major / 0 minor**.
All findings are closed; repository review creates no platform
Gate, real registration, operation authorization or dispatch permission.

## Writer verification

Current isolated execution passes 14 scenarios and 63 tests. Scenarios cover five
identity/classification/binding checks and three outcomes at each of three distinct
checkpoints. Adversarial tests cover namespaces, exact Profile and compatibility,
current native cuts, scope lineage, every channel/owner predicate, immutable request
identity, one-head races, source drift, history claims and bounded envelopes.
CT02 regression passes 57 fixtures and 33 tests; CT08 passes 72 tests. Inputs remain
unchanged. No-Git export with only r27 architecture also passes 14 scenarios and 63 tests.
Exact twelve-path scope, text, syntax, links and Git checks pass; owned scratch
has been removed.

The candidate retains the admitted primitive size limits per segment and explicitly
bounds the aggregate multi-stage envelope. No dependency or generic parser was
modified. Resource rejection remains atomic and has direct tests.

## Initial findings and correction

- Namespace validity: validate every allocation's canonical identity, uniqueness,
  reserved-prefix rule and scope in both creation and current namespace snapshots.
  A later namespace cannot repair an invalid original allocation.
- Semantic revisions: encode each immutable PortRevision under its own exact
  PortId/semantic-revision key and bind Profile identity to that revision. Multiple
  supported revisions coexist; removing one still blocks its use. Explicit
  cross-revision resolution and dispatch now have positive coverage.
- Current facts: one classification per exact surface; one compatibility record
  per exact directional relation/Decision/policy/conditions key. Different policies
  and multiple legitimate scope bindings are not globally prohibited.
- Supplied history: validate complete per-subject linear checkpoint chains and
  reject a current pointer before the terminal head at initialization and use.
- Imported checkpoints: reconstruct each original owner-bound current cut and
  validate lineage, namespace, proofs, history, expected boundary and full context.
  Invalid discovery/resolution cannot become a downstream prerequisite. The issuer
  also rejects a missing expected-current pointer before producing a record.

These changes address SEC-R1-M1 through M4 and SEM-R1-M1 through M4 within the
existing slice. The first security re-review closed those four initial findings
and returned 0 blocker / 2 major / 0 minor; semantic re-review returned
0 blocker / 1 major / 0 minor. The overlapping target finding and conservative
Profile encoding clarification are addressed as follows:

- Target governance closure: explicit target classification and target-to-scope
  binding are required for resolution and dispatch, independently of compatibility.
  Unchanged targets retain the source references; changed targets require their own
  current facts. Dispatch must preserve the references selected by resolution.
- Immutable Profile encoding: Profile record revision is now fixed to 1 and a
  semantic change needs a distinct canonical identity. PortRevision record revision
  was already fixed to 1 in the first correction; the initial re-review's statement
  that it still allowed a counter was incorrect. Tests reject revision 2 for both.

Target missing/stale/conflicting classification, missing/stale/cross-scope binding,
source substitution and dispatch target-fact drift are directly exercised. Final
exact-candidate independent reviews both passed at 0/0/0.

## Validation environment deviation

A full admitted runtime comparison found three generated encodings cache files
with changed bytes; the local locked runtime archive and all other entries matched.
A reviewer confirmed an interpreter diagnostic without bytecode suppression caused
the cache writes. Only those three cache files were restored to their archive bytes, using the narrow
repair exception in the plan. No dependency version, source, lock or package changed.
Full admission verification passed before and after the corrected current/no-Git tests.

## Final review and closeout

Corrected current/no-Git execution passes 14 scenarios and 63 tests, including all
finding regressions. Final security and semantic reviews each returned 0/0/0;
both independently reran the 14/63 isolated checks. There are no open findings or
remaining actions in CT09. The final repository status/index/plan update only records
these established results and the F02.3 successor entry; its text/path/link/Git
checks are self-reviewed. Local commits are authorized and complete; no push.

The candidate remains unissued and finite. It provides no live authorization,
physical dispatch, durable concurrency guarantee or Contract acceptance.

## Remaining risk

Namespace/currentness, BP03 and BP04 inputs are synthetic owner assertions. No live
policy/trust, durable serialization, Provider lifecycle, physical dispatch, complete
owner composition or Contract acceptance is established by these tests.
