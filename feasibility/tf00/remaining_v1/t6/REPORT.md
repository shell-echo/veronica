# Initial T6 bounded invocation

Status: independently accepted as a received unknown with owned-residue reconciliation.
This initial invocation remains unknown; the distinct successor result is reported separately.
The reviewed technical candidate had no blocker/major and one stale test-count documentation Minor;
the latter is corrected in the current indexed plan without altering the consumed candidate snapshot.
The invocation is consumed and must never execute again.

It failed during its first read-only container listing because the observer attempted proc_pid_rusage
on the macOS protected /bin/ps binary. Independent bounded read-only diagnosis recorded errno 1
(EPERM) while /bin/ps was live; the installed container CLI was measurable by the same interface.
No reference fixture, compiler, container mutation or VM started. There are zero run records and no
mutating command receipt. Five child invocations were reaped. The raw result honestly records unknown,
cleanup=false, output_eof=false and unavailable foreign/shared comparison, not a successful cleanup.

Subsequent exact-ID read-only reconciliation found no API resource, bundle or matching runtime for
any of the three issued names. The exclusive scratch was empty and was removed with rmdir. This
closes owned residue only. No initial foreign fingerprint was captured, so no before/after equality
is claimed. The old raw records are immutable and are not rewritten to set cleanup=true.

| Record | SHA-256 |
| --- | --- |
| START.json | 37144f423051575b901bcd103305be87686ef0c3a81b5d2eb85fd6901d7d0a07 |
| OBSERVATION.json | 2f5ea187b16afd42927b50c96df9d867a59f55226b598fe196278b950729360f |
| RESULT.json | 9afb68f14ea28fe07015a119a60486160ed397c8a9e6cb2d96c2745528b561c9 |
| CLEANUP_RECONCILIATION.json | ad6372ad4f52177b1da57c966afb4d6631351aee19a0ca490767c4df650f80c7 |

The distinct ../t6_ps_observer/ successor only changes the trusted observer measurement boundary,
retains the original technical/raw package and requires exact independent review before one new
invocation. A corrected observation cannot erase this failed attempt or convert missing fixtures
into a T6 pass. Original execution source/SPEC/DISPATCH_PLAN/INPUTS remain in this directory for
self-contained inspection; the live project plan has advanced, so do not run old default preflight.
No architecture veto, technology selection or BP05 eligibility is established here.
