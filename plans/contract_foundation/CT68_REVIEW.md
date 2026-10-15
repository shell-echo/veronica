# CT68 verification and review

`in_progress / final-fixture-combined-verification`. Authority/reachable
scope are locked; source revision repair, final combined verification and local
acceptance remain open. This record is Repository ProjectControl, not platform
Gate/Evidence or an issued Contract.

Main owns architecture, core and integration. Scoped tests ownership has returned
to main with all three test files frozen. That implementation work is not an
independent review. Required security/reliability and semantic reviewers will
inspect exact candidate commits and report their own scope and evidence.

## Evidence available

| Check | Actual result |
|---|---|
| Unchanged CT39 native suite | 44 tests passed; launcher exited 0 |
| Unchanged CT40 native suite | 35 tests passed; launcher exited 0 |
| Unchanged CT67 native suite | 18 tests passed; launcher exited 0 |
| Current/no-Git core fixture entry points | 3 overlapping methods each passed, 2309.378 / 2313.147 s; both launchers exit 0 and ended |
| Full current/no-Git suites | Both failed at boundary method 6 with fixture request-counter/idempotency collision; correction/retest pending |
| Independent security/reliability review | Prior source review 0/0/0; corrected exact-candidate review pending |
| Independent semantic review | Earlier P2 closed; subsequent main inspection and independent recheck confirmed one open P1 source revision substitution |
| Protected source/path/pins/link/whitelist checks | 1,592 protected files, 9 runtime files and 1,606 export files checked; repeat after final documentation |

An early development diagnostic was interrupted during upstream Kernel fixture
construction before a new result. A subsequent diagnostic failed on the first
new observation because the implementation confused native `_resolve`'s payload
with a record. The reader now reconstructs the exact record from its owned
reference/payload and compares the reference. Neither run is passing evidence.
The corrected combination must still be executed and independently reviewed.

A further development diagnostic reached the first combined observation and
failed the unchanged native small-record resource bound. The selected observation
now has an explicit separate aggregate codec over the complete bounded payload;
native record encodings/limits remain unchanged. This run is not passing evidence.
The first independent security/reliability review found 0/0/0; the first semantic
review found one P2 missing new-combination negative coverage. Lease/fencing,
expiry and configuration/environment/Principal/purpose counterexamples are being
added. Final independent semantic source/fixture review closes that P2 and reports
0/0/0. Both reviews distinguish static correctness from final running evidence:
the older current/no-Git 22-method suites and 3 overlapping core methods were
interrupted after the subsequent P1 was confirmed; none is passing evidence.
The new positive-source-revision regression ran against the old core and failed
with incorrect permit instead of unknown (1 method, 501.176 s; launcher exit 1).
That is a reproduced defect, not passing evidence. The corrected consumer retains
new source heads/outcomes and marks changed exact references unknown; final
24-method current/no-Git suites and 3 overlapping core methods remain pending.
An old formal decision must become unknown for changed exact source refs while
retaining the newer source head/outcome; a new formal owner decision is required. Both exact-candidate reviews must be renewed.

Prepublication inspection also identified source-record/reference correspondence,
inherited CT67 prefix/invalid-result knowledge, and Module's uncommitted adverse
observation versus its old native usable response as necessary boundaries. The
candidate contains explicit checks and dedicated counterexamples; only final
executed results may establish those checks as verified.

The corrected-version combination reached five passing boundary methods in each
current/no-Git suite but remained in its full positive lifecycle construction
after over thirty minutes. All four runs were interrupted and all eight parent/
child processes ended before the next edit; they are not final passing evidence.
Static call-graph inspection and an independent nonwriter assessment confirmed
that the wrapper was re-running native `apply` integrity/deepcopy inside each
complete wrapper replay. The sole private staged/new-object call now reuses
native `_execute`, retaining its business checks and outer complete pre/post
reconstruction/fault/publication. A corruption/detached-view counterexample
ensures public operations still reject tampered native state before execution.
Both exact-candidate reviews and all four combined runs must be renewed.

The selected runtime passes both full positive core chains and the other two
core methods. The full suites reached five passing methods each, then the
disabled-Module case failed with idempotency-conflict (2619.710 / 2620.311 s,
launchers exit 1). clone_ready reconstructed the completed Module history but
retained the registration builder counter, reusing the first install request key
for disable. Repair the fixture clone, not the valid idempotency rejection.
Only clone_ready restores its builder counter; the run/pins/core bytes and the
standalone core methods/called setup functions are unchanged. Reuse those
standalone core results; full suites must execute the final
fixture combination, including the three overlapping core methods. All eight
current/no-Git parent/native processes ended.

## Limits and remaining work

The finite profile is one inert internal package, zero public Profiles/targets,
and one exact package-based Provider binding. The actual CT67 decision identity
must survive installation, enabling, configuration and activation. Independent
BP03/BP04 protected inputs do not become issued or physically enforced through
this composition. Their authentication, freshness/completeness and physical
producers remain explicit premises.

Formal activation-set/current deployment consumption, nonempty deployment, full
Contract, Application and real production maturity remain independent work. No
push or external side effect is authorized or performed by this slice.
