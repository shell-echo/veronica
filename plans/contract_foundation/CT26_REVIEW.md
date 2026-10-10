# CT26 review and validation

`in_progress / validation-and-review`. Scope: [CT26 plan](../CT26_CONTENT_SAFETY.md).
Both independent non-implementing reviews reported **0 blocker / 1 major / 0 minor**:
the same malformed-sequence defect allowed duplicate/noncanonical evidence or
coverage to replace the current decision with an unresolved successor. The correction
prevalidates request sequences and only converts explicitly modeled domain gaps to
unresolved. Invalid encodings and other structural/binding errors reject atomically.
The corrected source is frozen with 25 tests and 25 mapped scenarios. Four targeted
correction tests passed (exit 0), covering first issuance and existing positive heads,
request sequences, duplicate logical identities, malformed upstream rows, and complete
outer/nested owner, history, replay and knowledge state equality after rejection.
Full validation and exact-candidate re-review remain pending.

Initial current/no-Git tests each ran **22 tests, 1 failure**. The damaged-head test
expected a later head-check error but the malformed predecessor was correctly rejected
earlier as `reference-rebind`. Fixtures stopped at that same assertion, without final
scenario/grant results. These failed runs are not passing evidence; the correction
keeps complete state-equality checks. The failed export's 285 source/copy files matched
their recorded hashes, all four processes exited, and the owned export was removed.
Unchanged CT22 regression passed all **32 tests** (exit 0).

Main verified native Darwin arm64, isolated host Python 3.9.6, symlink-free repository,
clean initial trees and the exact execution baseline in task context. Admitted tool
verification and accepted r27 verification passed; no environment or dependencies changed.
Schema/source loading passed. All 83 inherited CT07/CT22 schema definitions expand
exactly to their pinned originals. Repeated schema nodes share local references within
the existing size limit; no upstream resource constraint was relaxed.

Actual CT07 structural validation and CT22/CT15 consumption are distinct from full
BP01/F01 execution, owner authentication or real detector efficacy. The protected
mapping, policy/evidence and normalized privacy/lifecycle/export inputs remain explicit
finite trust premises. Local delivery is authorized; pushing remains deferred.
