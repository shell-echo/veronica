# CT130 protected cleanup observation consumption and conservative reconciliation

## Status and ownership

`accepted / cleanup-observation-reconciliation-closed`. Main owns audit, architecture,
implementation, integration and acceptance. Two uninvolved read-only
implementation_agent reviewers independently review exact committed candidates
for authority/security/reliability and semantics/architecture. No child delegation.

## Authority and inputs

Root AGENTS, STATUS, plan index, [CT129](CT129_WORKSPACE_CLEANUP_START.md) and
[current gaps](contract_foundation/CT56_COMPOSITION_GAPS.md) apply. Architecture is
accepted veronica-blueprint-kernel-v1-revision-0028, Blueprint Digest
sha256:459a0a606f5578b01a1415e6fd2f25a9b9d0da086e48512b5f0bece10a436fba,
authority veronica-repository-owner, record247ced43-ce08-470b-953f-957b022ede7d,
record Digest sha256:5c95fdb742268f1e5a680638633ea20d58f89b747339d7a718050e801e202f55.
Member08 and ADR-BP04-004-R1 / BP04-010-R1 govern protected observations, explicit
owner reconciliation, exact current and retained unknown effects. Members01/02/11
retain ownership and maturity boundaries. Original r27 qualification remains
distinct; all73 upstream byte pins, Blueprint and tools stay read-only.

## Audit and selected finite scope

CT129 issues a real unknown cleanup start in the Workspace-key BP04 owner but
has no physical cleanup dispatcher or authenticated runtime observation producer.
CT33's generic protected effect records name its own attempt/config and cannot be
relabeled as Workspace evidence. Actual physical producer authentication, endpoint
fence coverage and successful cleanup/absence are not currently reachable.

Implement only protected-input consumption and conservative reconciliation in the
existing resource_completion_v1 owner. The caller supplies a protected runtime
observation and an independent protected BP03 source-authentication/handling
assertion bound to its full bytes, source/policy and original attempt/holder bounds.
These are explicit serial source premises, not implemented process authentication;
issuer labels and hashes alone never prove provenance. Tests fabricate admitted
fixture projections solely within that premise; no real physical producer is claimed.

Accept at most2 immutable observations with exact attempt, stable key, allocation,
resource/scope/holder/ownership, original cleanup command and attempt generation/
token, source identity/revision/sequence, raw Digest and succeeded/failed/unknown
result. Retain conflicting and late observations without changing lifecycle or
issuing another cleanup. Same source identity/sequence cannot rebind bytes;
reference versions cannot rebind Digest. Exact retries require fresh current read
and are historical. The same observation under another identity rejects before writes; a rejected
identity is unclaimed and can later make its first distinct valid submission. Record and unsent intent/idempotency/tail commit together.

One explicit authorized owner reconciliation binds exact current lifecycle/Lease/
Binding/generation/token, immutable cleanup attempt and the complete ordered
observation cut. It can choose unknown, or failed only when every observation says
failed. No succeeded successor, orphan closure, absence or reuse is supported.
Atomically issue reconciliation, same-identity negative lifecycle/Lease successors,
cleanup obligation revision2 still outstanding, idempotency/tail and unsent intent.
Keep original start/admission/use/namespace/Binding and other-owner facts unchanged.
Late evidence after this resolution makes its old cut insufficient: report effective
unknown and cut_unreconciled without rewriting historical owner decisions.
A later profile must reconcile the new cut; this slice issues at most1 resolution.

All native/start/settlement and new knowledge identities share collision checks.
cut_unreconciled describes observation-cut coverage only; even a covered unknown/
failed cut leaves the cleanup obligation and orphan outstanding.
Reuse existing staged owner commit, record/JCS, immutable reference binding and
cleanup command/read authorization logic; factor common packet checks rather than
copy them. Recover from full raw source plus ordered typed results, never snapshots.
Before-commit failure leaves all transaction members absent; after-commit loss
leaves all present. Outputs are detached and hidden typed mutation fails closed.

## Alternatives and non-goals

Existing CT33 provides the semantic primitive comparison, but its independent
resource journal cannot own this Workspace slot. A queue/workflow framework can
transport observations but cannot decide BP04 current or authenticate evidence for
this profile. Reuse admitted owner primitives and a small owner-specific adapter;
no copied generic lifecycle engine, dependency/service or historical private-format
compatibility layer. No upstream schema/lock or Blueprint edit.

No physical observation producer/authentication, cleanup dispatch/automatic retry,
fence acknowledgement, succeeded reconciliation, orphan closure, identity/scope
reuse, ownership transfer, durable concurrency, Outbox publication, global joint
current, full pause or higher maturity. A succeeded observation is retained knowledge
only and cannot produce a positive grant. Negative eligibility never discards late
knowledge or restores new-use permission.

## Validation

First prove the actual pending/allocation/active/work/use/Context/Resource Inbox
settlement/revoke/cleanup start chain into observation and failed reconciliation.
Then cover all source/current/attempt/holder/scope/command/fence bindings, independent
BP03 collection/source/read decisions, same-source rebinding, cross-ID duplicate rejection without claiming failed IDs,
accepted-ID rebinding rejection, conflicting/late success, stale current and incomplete cut, historical/duplicate/conflicting retries,
cross-operation identities, atomic fault windows, complete maximal raw recovery,
tamper/order/duplicate/bounds, typed integrity/detachment and retained owner facts.

Run eight new methods plus original00/13/16/20/22/23/24 on current and scoped no-Git
roots:15 selected of36 total. The original28 test method ASTs stay unchanged.
Unselected prior evidence retains only its original scope, not a fresh whole36
claim. Compare actual code/dependencies before reuse and expand if another path
is affected. Freeze six component files; check all73 pins and117 scoped export
files, no Git metadata in export. Tail permits at most6 entries: revoke1,
settlement1,start1,observation2,reconciliation1; each original canonical/raw/native
budget and BP04 original history5 remain unchanged. No aggregate limit is raised.

Check source/accepted-r28/original-r27/admitted tools at launch, child exit and
independently postrun. Check paths/links/syntax, git diff --check and exact candidate
git show --check. Two independent reviews close required findings; final report-only
candidate preserves tested source and evidence. Then authorized nonforce push and
HEAD/tracking/FETCH_HEAD/actual remote equality verification.

## Whitelist, stops and rollback

Only this plan, STATUS.md, plans/README.md,
plans/contract_foundation/CT130_REVIEW.md,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md; existing
spec/contract/candidates/resource_completion_v1/{run.py,pins.py,validate_completion.py,
README.md,ENCODING.md,tests/test_completion.py}; and owned untracked
plans/contract_foundation/.checks/ct130-20261023/.
Main is sole writer. Preserve user work, earlier scratch, all upstream candidates,
Blueprint, tools, AGENTS/configuration/credentials.

Stop affected work on input/tool drift, unknown/ambiguous current or owner,
synthetic source substitution, treating projection/hash as physical authentication,
false absence/quiescence, lost evidence/obligation, invalid verification or unclosed
required findings. Material scope/input/verification change updates this plan first.
Preserve reviewable diff and resume conditions. Rollback uses a new explicit
commit/indexed slice; no shared-history rewriting.

## Results, deviations and remaining risk

Corrected frozen source passed15/15 selected methods on current and scoped no-Git
roots, with actual child/launcher/coordinator exit0: eight new methods plus original
00/13/16/20/22/23/24. Original28 method ASTs and all73 upstream pins are unchanged.
Unselected CT128/129 and original native6 evidence retain prior scope only; no fresh
whole36 or native-suite claim. Both-root source/accepted-r28/original-r27/admitted
checks passed at launch, child exit and independently postrun. Six frozen files and
117 scoped export files match; no-Git execution had no Git metadata.

Initial review found cross-ID historical duplicates left the new identity unbound.
Cross-ID duplicates now reject before writes, without reserving failed identities
or adding alias state. Tests prove A/obs1 accepted, B/obs1 rejected without writes,
B/obs2 first accepted, then B/obs3 rejected. Two wording issues were also corrected:
current protected observation/reconciliation capability is explicit, and
cut_unreconciled names cut coverage only. Covered unknown/failed cuts still leave
cleanup obligation and orphan outstanding. Both older runs were intentionally
interrupted after review before any method completed; they are preserved and
counted neither as passes nor completed test failures. Final15 runs restarted on
corrected source. The pre-freeze developmental probe is not final-source evidence.

Actual source reconstructs pending/allocation/active/work/use/Context merge,
Resource Inbox completion, original revoke and unknown cleanup start. Protected
observation/source assertions bind exact bytes, source/policy/sequence and original
attempt fence; command/read binds actual current owner fence and complete cut.
Late success/conflicts persist, and the older resolution remains immutable while
effective knowledge becomes unknown. One explicit unknown/all-failed reconciliation
advances negative lifecycle/Lease and real cleanup-obligation current revision2 in
the same staged transaction as resolution/idempotency/tail/unsent intent. Original
start/Binding/namespace/use/claims and other-owner facts remain intact. All grants
are false, orphan retained, no succeeded resolution/absence/reuse inferred. Faults
show all-or-none commit; maximal6-event raw recovery, order/result tamper, duplicates/
limits, typed integrity and detached values are covered. BP04 original history5 and
raw/native budgets remain. No new dependency or historical compatibility adapter.

Main inspected full diff, critical owner/source chain, assertions, actual exits and
final combination. Both uninvolved exact-source reviewers closed P1/P2/P3=0/0/0,
zero writes and ended commands. Five report-only files are separately reviewed for
unchanged tested source and faithful evidence. Actual nonforce Git delivery/ref
equality is separate from Repository source acceptance.

Source-authentication/handling projections, complete journals and BP03 decisions
remain explicit serial fixture premises, not physical provenance or authenticated
runtime producers. Physical dispatch, endpoint fence acknowledgement, succeeded
reconciliation, orphan closure/reuse, another resolution after a late dirty cut,
durable concurrency/global current, Outbox publication, full pause and higher
maturity remain open. A successor must establish protected physical dispatch/
observation producers and complete fencing/currentness before success/closure/reuse;
no issuer label, Digest, failed or unknown result replaces these missing sources.
