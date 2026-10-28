# TF00 F3B2 transfer no-record identity and publication successor r4

## Status

`blocked`. This is a distinct ProjectControl correction successor for the immutable rejected
`f3b2_transfer_diagnostic_norecord_r3` candidate. r3 passed its 60 offline tests and static checks,
but its independent exact candidate review returned `2 blocker / 2 major / 0 minor`. The
publication-order dispatch successor is now accepted after independent exact re-review=`0 blocker /
0 major / 0 minor`. This plan consumed that input and its corrected exact plan re-review reached
`0 blocker / 0 major / 0 minor`. The seven-file r4 candidate was frozen after 82 offline tests and
static validation. Its frozen-manifest independent pre-review returned `1 blocker / 2 major / 0
minor`, so r4 is immutable rejected history and must not be repaired in place. No candidate Commit
was authorized or created; the pre-review is not the formal exact-Commit review required by
`AGENTS.md`, but its non-zero result already rejects r4.

The first independent exact plan review returned `2 blocker / 1 major / 0 minor`: the draft still
allowed a valid final marker to survive a failed post-link rollback; its post-unmask latch was
unimplementable after restoring a caller/default handler; and its F3B1 matrix omitted exact binding
members while adding observation. The plan was corrected before candidate creation and then awaited
independent exact re-review. The corrected-plan re-review returned `1 blocker / 0 major / 1 minor`:
the accepted dispatch still requires post-publication output/self-Digest verification, while this
plan correctly requires commit to be the last operation; its own stop condition is therefore met.
The minor finding was stale TF00 summary wording for marker rollback and post-unmask latch. The
separately indexed publication-order dispatch successor is now accepted and the stale summary is
corrected. At that stop point the r4 namespace remained absent.

The first fresh review against the accepted publication-order successor returned `0 blocker / 1
major / 0 minor`: the required matrix did not enumerate the successor's staged raw-byte proof chain.
The matrix below now covers exact raw-byte verifier use, write/flush and descriptor reread failures,
same-inode byte drift, identical verifier use before and after staging, and every final commit proof.
The correction occurred before candidate creation. Independent exact re-review returned `0 blocker /
0 major / 0 minor`; creation of exactly the seven allowlisted r4 static files was authorized. Those
files remain frozen and no r4 technical write remains.

The candidate pre-review found that lifecycle `mkdir` precedes first identity acquisition and can
adopt a replacement foreign directory as owned; the test-only remover/publication adapter does not
provide the identity-preserving, pinned-byte or atomic-no-replace semantics it purported to
validate; and the offline matrix omitted complete terminal partition, second-verifier false, r4 lock
mismatch, detailed r24 stale/substitution and resource-overflow cases. The separately indexed
ownership-creation successor owns any correction.

This plan does not authorize network access, acquisition, retry, service/worker/workflow execution,
record publication, observation, disposition, report, T2/T3, or F3B3. The consumed transfer r4
runtime authorization remains exhausted.

## Evidenced findings and objective

Create a new `f3b2_transfer_diagnostic_norecord_r4` static candidate that preserves the accepted
dispatch and every unaffected r3 signal, provenance, schema, redaction, deadline and binding
boundary while correcting exactly four evidenced gaps:

1. **Lifecycle setup rollback identity.** r3 reopens and compares a partially created root, but then
   calls pathname `os.rmdir`; a replacement foreign empty directory can be deleted. Every setup,
   normal, emergency and publication removal must use one explicitly provided identity-preserving
   removal capability. Raw pathname `unlink`/`rmdir` is forbidden for owned entry removal.
2. **Publication capability and commit.** r3 can create a temporary and link the final marker before
   default Darwin reports removal unsupported. It can then leave a self-digested marker and
   temporary file. r4 must prove both removal and atomic no-replace publication capabilities before
   creating any publication temporary. Every verifier, self-Digest, deadline, pending-signal,
   signal-restoration and cleanup obligation must finish before publication commit. The final-name
   marker may appear only as the last candidate operation through one atomic no-replace move; that
   move simultaneously removes the temporary name. After commit there is no verifier, rollback,
   unmask, deadline check, cleanup or other fallible candidate obligation. Hard-link-then-cleanup and
   any protocol that can expose a valid final marker before its rollback triggers are exhausted are
   forbidden.
3. **Delivered-signal latch window.** r3 reads the interrupt latch before establishing the final
   signal mask. A signal delivered in that window is no longer pending and can be ignored. r4 must
   reread the latched handler state immediately after mask establishment and combine it with pending
   signal state. r4 must use the complete handler/mask state graph below; it must not claim a
   candidate latch remains observable after caller handlers are restored.
4. **Complete inherited offline matrix.** r4 tests must prove the accepted dispatch matrix rather
   than globally injecting a successful synthetic remover. Default unsupported behavior and every
   capability-dependent branch require explicit tests.

r4 remains candidate-private and non-authoritative. It cannot retroactively classify or explain
the consumed `exit code 2 + no record` invocation.

## Capability selection and fail-closed direction

The Python/Darwin standard pathname APIs (`os.unlink`, `os.rmdir` and `unlinkat`-style dir-fd
selection) do not atomically compare the named entry with an already pinned inode. Darwin
`renameatx_np` flags do not supply compare-by-inode deletion, and a repository-local lock protocol
cannot constrain a foreign pathname replacement. Linux-specific lookup hardening does not provide
the required cross-platform compare-and-delete contract and is outside the locked Darwin runtime.
Adding a package, helper daemon or native extension would introduce a new dependency and supply
chain surface without an accepted input or version lock, so it is excluded from this correction.

Therefore the bounded r4 direction is an explicit filesystem-safety capability interface with
separate regular-file removal, directory removal and atomic no-replace publication support.
Capability discovery itself must be side-effect-free. The default Darwin implementation is
unsupported and must fail closed before creating a lifecycle root, scratch child, publication
temporary or marker. Offline tests may inject a controlled identity-preserving removal and atomic
publication implementation, but that synthetic capability is validation-only and is not a runtime
compatibility claim. A future usable Darwin adapter or primitive requires a separately indexed
dependency/implementation decision and review.

The capability contract must accept the pinned parent and exact owned identity, preserve that
identity through the removal linearization point, distinguish file from directory removal, and
return a checked proof outcome. A repeated immediate identity/type check is necessary but is not a
substitute for the primitive. Unsupported, mismatched, replaced or uncertain outcomes preserve the
foreign path, retain explicit ownership state where applicable, and terminate
`unobservable_fail_closed`.

The publication side of the same capability accepts canonical bytes plus pinned publication parent,
temporary and final names. Before it is called, the candidate completes canonical construction,
self-Digest verification, candidate verifier, final deadline check, listener/global proof, cleanup,
handler restoration and signal-mask handoff. The capability may stage only under the non-record
temporary name. Its single commit linearization point is an atomic no-replace move from that exact
owned temporary to the previously absent final name, so success leaves exactly one final marker and
no temporary name. A pre-commit failure may leave only an explicitly unpublishable temporary
residue; it must leave the final name absent. If the atomic no-replace property or source ownership
cannot be proved, publication support is unavailable and r4 never creates or links the final name.
The candidate must not use a hard link as publication commit.

## Signal ownership and publication state graph

The r4 runner must use these states and no shortcut:

1. `candidate_handlers_active`: candidate SIGINT/SIGTERM handlers own the latch while the inherited
   caller mask is active. Cleanup, descriptor closure and child reaping complete before leaving this
   state; final listener/global proof, verifier and envelope construction have not started, and no
   publication temporary exists.
2. `candidate_signals_blocked`: block both control signals while candidate handlers remain installed,
   then immediately reread the candidate latch and pending set. A latched or pending signal selects
   the fail-closed terminal path before publication. Tests inject delivery inside mask establishment
   and between establishment and latch read.
3. `caller_handlers_restored_under_block`: restore the exact caller handlers while both signals stay
   blocked. No candidate latch claim is made after this transition.
4. `caller_mask_restored`: restore the exact caller mask. This syscall is the signal-ownership
   handoff linearization point. A default/caller handler may terminate, raise or return during the
   syscall; because no publication temporary or final marker exists, termination or escape leaves no
   candidate record. If it returns normally, later signals belong to caller semantics and are not
   retroactively represented by the candidate latch.
5. `publication_precommit`: only after normal mask restoration may the candidate perform final
   listener/global proof; construct canonical envelope bytes and validate their self-Digest; run the
   complete candidate-private verifier against those exact raw bytes; and check the deadline, in
   that order. It may then stage the already verified bytes through the capability, pin/reread the
   exact source descriptor/identity/bytes and rerun the same complete verifier before its final
   deadline/identity check. All remaining precommit errors, including a caller-handler exception,
   leave the final marker absent. There is no additional signal restoration after the handoff and no
   proof, verifier or deadline obligation after commit. The atomic publication capability receives
   the unchanged absolute deadline and may commit only while it remains valid.
6. `publication_committed`: atomic no-replace publication is the last candidate operation. On
   success, return the already fixed exit code without any post-commit validation or rollback. The
   final marker is valid because every accepted-dispatch obligation was completed precommit.

If accepted dispatch interpretation requires a fallible post-publication self-Digest verification,
post-commit deadline check or rollback, this state graph cannot satisfy its no-record-on-uncertainty
rule; stop r4 and establish an indexed dispatch successor rather than weakening either requirement.

## Applicable authoritative inputs

The applicable publication authority is the accepted base
`plans/TF00_F3B2_TRANSFER_NO_RECORD_TECHNICAL_DISPATCH.md` as narrowed only by the accepted
`plans/TF00_F3B2_TRANSFER_NO_RECORD_PUBLICATION_ORDER_DISPATCH_SUCCESSOR.md`. The successor replaces
postcommit output/self-Digest verification with exact raw-byte/source-identity precommit
verification and atomic no-replace last commit; every other base dispatch requirement remains. The
accepted no-record assessment,
accepted F3B1 successor r4 helper, F3A artifact lock, F3B2 transfer-diagnostic r4 runner/lock and
accepted r24 package/verifier/trusted tuple remain read-only inputs. r1, r2 and r3 are immutable
rejected implementation references only. `AGENTS.md`, `STATUS.md`, `plans/README.md` and this plan
govern Repository ProjectControl; Git history and external projects are not authority inputs.

## Non-goals and protected inputs

- Do not modify, copy back into, execute, rename or repair r1, r2 or r3; accepted helper/r4 runner,
  locks, F3A, r24, legacy F3B2, observations and records also remain unchanged.
- Do not introduce a dependency, native extension, helper process, lock convention or platform
  compatibility claim in this slice.
- Do not expose raw exceptions, URLs/queries, headers, response data, credentials, paths, PIDs,
  sockets, timestamps or host-specific tracing. Do not infer remote, DNS, TLS, network, artifact,
  cleanup or system cause from the historical no-record outcome.
- Do not access the network, acquire artifacts, retry F3B2, start a service/worker/workflow, run
  T2/T3, create an observation/disposition/report, or dispatch F3B3.

## Exact ownership and allowlists

The ProjectControl writer owns only this plan, `plans/README.md`,
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`, and `STATUS.md`.

Only after this plan receives independent exact `0 blocker / 0 major / 0 minor` review may the
technical writer create exactly these seven static paths:

- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r4/README.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r4/TERMINAL_REASON_CONTRACT.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r4/NO_RECORD_DIAGNOSTIC_LOCK.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r4/execute_no_record_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r4/verify_no_record_diagnostic_unit.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r4/tests/test_execute_no_record_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r4/tests/test_verify_no_record_diagnostic_unit.py`

`NO_RECORD_TERMINAL_REASON.json`, legacy records, bytecode and caches must remain absent during
plan/candidate review. The future r4 verifier must bind only its own namespace and frozen seven-file
Digest map; it must not rebind r1-r3 identity.

## Required offline matrix

The r4 suite must retain all 60 r3 cases and add explicit, individually attributable coverage for:

1. default unsupported regular-file and directory capability before all filesystem creation;
2. setup-root open failure plus pathname replacement, proving the foreign directory is preserved;
3. setup entry/root, recursive file/directory, normal/emergency and publication removal through the
   same capability, including mismatch, replacement, false, exception and persistent residue;
4. the pre-stage complete verifier consumes the exact canonical raw bytes after construction; a
   parsed mapping, self-Digest-only check, path-absence check or `expect_envelope=False` call cannot
   substitute. Missing, different or partial verifier calls fail closed before staging;
5. exclusive temporary create, exact write, flush, descriptor pin and same-descriptor reread success
   and every failure/short-write/exception; exact byte mismatch, same inode with mutated bytes,
   descriptor/inode replacement and parent drift all leave the final name absent. The identical
   complete raw-byte verifier must run once before staging and again on the exact reread bytes;
6. final pinned parent, source fd/inode/bytes, final-name absence and unchanged absolute deadline are
   all checked after the second verifier and immediately before atomic commit. Capability absent,
   lost, false, exception, source/final replacement or deadline crossing prevents commit; no valid
   final marker appears on any precommit failure, no operation follows success, and hard-link
   publication is rejected;
7. final verifier false/exception, self-Digest failure, deadline crossing, pending signal, handler
   restoration false/exception, mask restoration termination/raise/return and removal failure,
   proving all triggers occur before temporary creation or final-name commit;
8. signal delivery during mask establishment, after mask establishment, immediately before caller
   handler restoration and during caller-mask restoration; candidate latch/pending checks end at the
   explicit ownership handoff and are never asserted afterward;
9. parser and every terminal region/code/`unknown` partition; handler install/partial rollback;
   helper trace/no-trace; descriptor close/retry, child reap, parent identity, listener/global drift,
   deadline/resource overflow and persistent residue;
10. missing, extra, duplicate and reordered envelope fields; self-Digest; each of seven candidate
   Digests; each exact F3B1 helper, contract, runtime-lock, verifier, test-execute and test-verify
   Digest; F3A lock; transfer r4 runner/lock; and every r24 decision/ADR/record-Digest/binding stale,
   mismatch and substitution case. F3B1 observation is not an envelope binding and must not be added
   to the schema;
11. a pre-existing legacy record outside the candidate namespace is ignored and byte-identical
   afterward; candidate namespace legacy names remain rejected; complete redaction scans every
   prohibited value/category; UTF-8/LF, exact-tree/current/no-Git and bytecode/cache absence.

No module-wide fixture may silently replace the default unsupported capability. Success-path tests
must opt into the synthetic capability explicitly so default fail-closed behavior remains covered.

## Staged gates and validation

1. The corrected-plan re-review returned `1 blocker / 0 major / 1 minor`. The required separately
   indexed publication-order dispatch successor is now accepted with re-review=`0/0/0`, and this
   plan's applicable input is updated. The fresh plan review found `0/1/0`; after completing the
   staged-byte matrix, exact re-review=`0/0/0`. Candidate creation may proceed.
2. After plan approval, create and freeze exactly seven r4 files. Before helper load, filesystem
   creation, scratch access, network or artifact access, the runner/verifier must validate the
   frozen candidate manifest, accepted input Digests/bindings and side-effect-free capability gate.
   The candidate contract and tests must freeze the exact state graph and prove publication commit
   is the last operation.
3. Run the complete offline matrix, verifier CLI with `--envelope absent`, in-memory compilation,
   UTF-8/LF, redaction/residue, exact-tree/current/no-Git and `git diff --check`. Record the exact
   final test count and seven SHA-256 values. This gate is complete with 82 tests; marker, legacy
   record and bytecode/cache remain absent.
4. Frozen-manifest independent pre-review returned `1 blocker / 2 major / 0 minor`; r4 is rejected.
   No exact candidate Commit exists, no formal acceptance review is claimed, and no in-place repair
   is allowed. The distinct ownership-creation successor is the only correction path.
5. Static acceptance, if achieved, does not authorize runtime. Any future invocation requires a
   separately indexed runtime plan, a usable reviewed removal capability, an independent entrypoint
   trust root and new owner authorization. F3B2 remains blocked.

## Frozen candidate evidence

The immutable seven-file manifest is:

- `README.md`: `sha256:57c8c20f8ad8b10f5e299bf16b54d4e1adc2625b2f8978579f38e1f7b036b022`
- `TERMINAL_REASON_CONTRACT.md`: `sha256:4d1f645c89c94a0bdddc7e9942277d6c6e8b7a15af0cfbc67dddd071ab8494e1`
- `NO_RECORD_DIAGNOSTIC_LOCK.md`: `sha256:d9a55c98d05d84967deba047b0eff30330f64693b6717ea3dc50913797127816`
- `execute_no_record_diagnostic.py`: `sha256:1cd4d907f092ce947ec5e650d9545a662fc8a2caf5109268304fdff726727c8f`
- `verify_no_record_diagnostic_unit.py`: `sha256:f9776db8ad1b9ecb99d1003d3e8126b21dd04f661288d4222d6a0379cc07bf9a`
- `tests/test_execute_no_record_diagnostic.py`: `sha256:b014b08a68baae58d1a9a6dd6d0fd0b09a0cf18551bc47f44b43d9a52b3e7ab2`
- `tests/test_verify_no_record_diagnostic_unit.py`: `sha256:73d06a4d6a27c47846c31ab1c988966b488897af940844e84de975a6facac72b`

The 82-test offline suite, current and no-Git verifier CLI with envelope absent, in-memory
compilation, exact-tree, UTF-8/LF, marker/legacy/bytecode/cache absence and `git diff --check` all
pass. No candidate runtime was executed.

## Stop, rollback, deviation, and remaining risk

Stop on protected-input drift, extra paths, raw owned-entry `unlink`/`rmdir`, capability uncertainty,
foreign-path mutation, signal-mask/latch uncertainty, any final-name marker before commit or after a
precommit failure, temporary residue treated as a record/success, ownership-state loss, deadline
escape, failed verifier/Digest, network/process side effect, incomplete matrix evidence or any
non-zero review. An explicitly unpublishable precommit temporary residue remains a fail-closed
outcome and prevents runtime closeout; it is never evidence of success. Preserve a reviewable diff.
Before commit, rollback is limited to this plan's ProjectControl allowlist; after commit, correction
requires another indexed successor.

The default locked Darwin runtime currently lacks the required identity-preserving removal
capability, so the safe r4 behavior may terminate before filesystem setup and publish no envelope.
That limits runtime diagnostic utility but prevents a static candidate from claiming safety it
cannot provide. Even a future successful candidate can classify only its own invocation and cannot
explain the consumed historical exit-2/no-record result.
