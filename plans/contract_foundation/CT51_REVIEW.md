# CT51 review and validation

`in_progress / validation-and-review`. The thirteen-Gate catalog,
independent immutable definition/applicability inputs and conditional result owner
model are implemented. Current/no-Git complete validation and exact-candidate
independent reviews remain. See [plan](../CT51_GATE_DEFINITION_APPLICABILITY_AND_RESULT.md)
and [encoding](../../spec/contract/candidates/gate_v1/ENCODING.md) for authority and limits.

The initial schema/source/accepted-r27 smoke passed. A single actual CT49
ContractArtifactGate issue/inspect/consume development chain passed; this is not
complete slice evidence. No-Git or complete suite pass is claimed yet.

Security pre-review identified two Major issues: predecessor subjects outside the
root physical package lacked their own actual CT49 resolution, and deployment
obligations could declare no environment usage. Both are corrected in the candidate:
external roots require a checked package and deployment-specific obligations bind
that exact environment. Final regression and independent confirmation remain.

Main self-review additionally bound every owner mapping's full content to its Digest,
and every verdict/reason to the corresponding protected evidence projection;
Result Authority now consumes a separate Applicability record rather than creating
one under Result authorization. Complete evidence authenticity/resolution remains
an explicit F10.4 supplied premise, not an implemented service or actual Gate proof.

Semantic pre-review additionally identified conclusive failed inputs being collapsed
to unresolved, and conditional extension tests potentially naming a different
baseline/integration than their Kernel. The candidate now retains failed predecessor
results, binds an unsatisfied EvaluationDecision to an original failed required
verdict, and checks conditional extension inputs against the Kernel composition.
Final targeted tests and independent confirmation remain.

The unchanged CT50 regression completed successfully: 35 tests.

The integration tests exposed a field-name collision: typed Deployment content
uses a source reference named `scope`, which was incorrectly checked as a CT02
principal scope. Actor/scope validation now uses explicit config/request contexts,
while CT49 owns its typed document fields. Four targeted integration/context tests
passed after the correction. The frozen suite has 35 named tests/scenarios; full
current and no-Git executions are running. All 481 exported files matched before
execution, without a Git database. No final complete-suite result is claimed here.

The first complete current/no-Git test runs each ended with 32/35 passing: two
fixture expectations used the wrong CT49 zero-target field / CT50 stale-receipt
error; the third demonstrated that the initial 2 MiB recursive frame budget was
too small for a valid conditional Extension/Kernel chain. Both fixture modes
stopped on the stale-receipt expectation. These are failed development results,
not accepted validation. The plan now explicitly requires that complete positive
chain and an enforced finite budget; measurement and correction precede reruns.

The complete conditional assessment measured 2,431,415 JCS bytes and its actual
request 2,535,770 bytes. The finite frame cap is now 4 MiB; depth 96, original
scalar bounds and total 16 MiB history remain. Actual conditional Kernel application
and both corrected CT49/CT50 paths passed narrowly. Aggregate over-cap rejection also passed after using individually admissible
scalars; the initial oversized-scalar fixture correctly hit the inherited scalar
limit instead. All 35 tests/fixture IDs are frozen again, the 481-file no-Git export
was rebuilt with matching hashes, and all four complete modes are running. Final
complete validation and review remain before acceptance.

Final semantic review found one test-coverage Minor: the consume negative moved
the environment clock forward and only proved clock-rollback rejection. The same
case now also replaces the CT50 assessment at the unchanged tick and verifies that
the old receipt rejects as assessment-current, retaining the clock negative. The
in-flight complete executions were stopped, not counted as passes; verification
will restart from the strengthened frozen candidate.
