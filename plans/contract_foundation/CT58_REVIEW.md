# CT58 non-creation authority consumption review

## Scope and ownership

The [independent plan](../CT58_NONCREATION_AUTHORITY_CONSUMPTION.md) locks r27 and
the unchanged CT06/15/16 owners. Main owns the finite adapter, core tests and
integration. One implementation agent owns only the adversarial test file.
Two nonwriter reviewers inspected the exact committed candidate for security /
reliability and authority / semantic correctness. Repository review is not a Gate.

## Evidence status

Focused tests have exercised continuation, control, reduction-only intervention,
pure convergence, actual execution revision advancement, currentness failures,
Approval retention, BP01 CAS rejection, recovery and output detachment.
The initial current/no-Git runs each passed 25 tests and 12 core scenario methods
(overlapping, not additive). Unchanged upstream regression commands passed CT06
41, CT15 61, CT16 53 and CT14 51 tests. The 540 original source/tool files were
unchanged; all 549 runtime/source files and the 1,493-file no-Git export matched
before/after. Corrected current/no-Git commands each passed **30 tests and 17 core
scenario methods**, again overlapping rather than additive. All four commands
exited zero with strict accepted r27 verification and admitted tool checks before
and after. Original regressions are reused only because their source/tool inputs
remain unchanged. The corrected 549-file runtime set and 1,493-file export again
matched before/after; all 540 original files were preserved. Actual paths, syntax,
local links and `git diff --check` passed.
No complete Contract or production authorization is claimed.

## Review status

Initial security/reliability review: **0 Critical / 0 Major / 1 Minor**.
Initial semantic review: **0 Critical / 2 Major / 1 Minor**.

| Finding | Correction / new regression |
|---|---|
| Major: missing authority short-circuits immutable CT06 decision validation before B | Validate decision kind/Digest, identity reuse and existing reference bindings before BP03 consumption; malformed missing-authority case rejects atomically |
| Major: duplicate C audit appends another journal event | Return historical audit outcome, preserve journal and reject changed application |
| Minor: full journal blocks exact no-write replay | Apply journal capacity only to genuinely new events; exercise transition, authority and audit replays at 64 entries |
| Minor: non-string audit identity raises unnormalized TypeError | Require bounded nonempty NFC identities before dictionary access |

Main additionally found that protected prior CT06 outcomes could be reported as
fresh application and authority retries could append duplicate journal events.
Seed immutable source dispositions and explicitly recognize owner retries. Five
new regression methods reproduced the failures before correction and passed
afterward, including denied-decision rebinding and time rollback on retries.
Final security/reliability review: **0 Critical / 0 Major / 0 Minor**.
Final semantic review: **0 Critical / 0 Major / 0 Minor**.
Both nonwriters reviewed the same exact corrected commit, closed their findings
and inspected the related replay corrections. They used main's integrated test
evidence without rerunning the full suites. All their commands completed; the test
agent has also stopped writing and returned file ownership. No review finding or
delivery action remains. Acceptance changes only project-control documentation;
the tested/reviewed runtime bytes stay unchanged. Local commits only; no push.

## Residual boundaries

Protected prior execution/source journals, authenticated complete external owner
inputs, planned child-grant and criteria/accounting facts, handling/data/safety and
BP04 ownership/fencing remain explicit premises. The serial model does not prove
distributed atomicity, durable recovery, real execution or Application maturity.
