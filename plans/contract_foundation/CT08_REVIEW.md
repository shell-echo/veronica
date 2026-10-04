# CT08 independent review record

## Subject

The unissued Conversation/Memory records, detached model and finite CT06/CT07
composition candidate. Exact candidate commits are supplied only in reviewer task
context. Required independent security and semantic reviews are pending. No review
result is a platform Gate or authentic owner decision.

## Writer verification

Current isolated execution passes 10 action scenarios and 61 tests. Checks cover
all ten operations, every required predicate, source/identity binding, history and
Memory ancestry, replay/currentness, and actual CT06 execution/checkpoint projection.
The source consumer explicitly rechecks current state rather than relying on a
historical read replay. Prior candidates and accepted r27 remain unchanged.

No-Git export also passes 10 scenarios and 61 tests with only r27 architecture.
CT06 regression passes 54 transitions and 41 tests; CT07 passes 12 scenarios and
78 tests. All owned export scratch is removed. Exact fourteen-path scope and
protected-input checks pass.
Text, syntax and local-link checks pass. The first export attempt omitted cached
files included in the admitted runtime; the strict tree verifier rejected it. The
correct export preserves the complete admitted tree and does not relax verification.

## Initial independent findings and corrections

Security: **0 blocker / 1 major / 0 minor**. Semantics:
**0 blocker / 2 major / 0 minor**. Three distinct findings:

- CT08-SEC-R1-M1: fresh read validation discarded the original idempotency-to-request
  Digest binding along with the cached result. Fresh predicate identities could
  authorize a changed payload under the old request identity. Preserve that Digest
  check before re-evaluating current heads/predicates. Direct and full composition
  tests use new proof identities and cover changed-payload refusal and same-payload
  fresh-current success. Historical read replay remains incapable of renewing access.
- CT08-SEM-R1-M1: externally supplied Memory ancestry was checked more weakly than
  newly generated merge results. Put minimum-two-parent and exact ordered source
  union invariants in the record validator too. Retrieval/reuse/export and projection
  negatives cover missing parent sources and one-parent records; valid merges pass.
- CT08-SEM-R1-M2: Memory history could not preserve distinct messages sharing one
  source. Add an explicit ordered history_entries message-to-source mapping; the
  cut stores unique sources in first-occurrence order while the mapping preserves
  every message occurrence. No-history records require empty entries. A full
  append/store/retrieve/project/consume test covers repeated content, plus reversed,
  missing and mismatched mapping failures.

These corrections remain inside CT08's indexed records and composition scope;
previous candidates and architectural inputs are unchanged. Corrected current/no-Git execution passes 10 scenarios and 72 tests. All owned
export scratch is removed. Independent exact correction rereview remains pending.

## Remaining risk

All owner/currentness decisions remain finite fixture inputs. These tests do not
prove live permissions, storage durability, distributed atomicity, actual effects,
complete F01 integration or full Contract acceptance.
