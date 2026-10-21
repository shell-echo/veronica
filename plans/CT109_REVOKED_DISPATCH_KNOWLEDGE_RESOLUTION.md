# CT109 Read-only resolution of a revoked dispatch knowledge cut

## Status, phases and ownership

`accepted / dispatch-knowledge-resolution-closed`. Phases are audit/plan,
implementation/verification and independent review/delivery. The repository owner
explicitly authorizes finite implementation, verification, independent dual review,
local commits, nonforce push and local/remote equality on the current branch.
An unchanged execution baseline is locked in visible task context before writing.
Principal owns design, resolver/runtime, launcher, pins, documents and acceptance.
The test writer exclusively owns tests/test_suspension.py. Two uninvolved reviewers
inspect the same exact source candidate read-only. Subagents create no subagents.
No historical private-format compatibility is required for this undeployed project.

## Applicable authority and reachable gap

Sole architecture authority remains accepted
veronica-blueprint-kernel-v1-revision-0027,
Digest sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd,
authority veronica-repository-owner, AcceptanceRecord
aa65ed48-1462-4711-990a-7f85ee1ee00a, record Digest
sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895.
The full accepted member/ADR package applies, particularly member01 sole fact
writers, member02 ownership/pause/checkpoint/unknown effects, member08 dispatch
knowledge and bounded Lease use, ADR-BP04-003-R1, ADR-BP04-004-R1 and
ADR-BP01-007-R1. Root AGENTS, STATUS, plan index and CT56 gap register govern
repository scope. Actual inputs are CT98/106/107/108, CT97, native CT33 Resource,
CT32 dispatch, CT58/06 and the same exact transitive locks. The sole direct source
lock consumer is protective_intent_v1; only its three exact source pins change.

CT108 consumes actual old-attempt observe/reconcile under exact logical ownership
and the current revoked Resource guard. Its receipt is not durable recovery input;
the actual native config/journal is the recovery source. Existing resolve only
rebuilds CT98/BP01 provenance and omits the separate native consumer. To recover
joined current knowledge callers currently need another command/replay path or
manually inspect the two independent owners. The missing finite edge is a pure
read of the complete actual native knowledge cut, joined to its current revoked
Resource/parent provenance without sending even an idempotent live command.

There is no existing BP01 suspending consumer that can turn one CT32 outcome into
complete effects, old_owner_fenced or a checkpoint: record-progress excludes
suspending, record-drain requires stopping, and confirm-suspend independently needs
physical old owner fencing/never-active, descendant quiescence and exact cuts.
Unknown effects may remain unknown. The CT97 Resource is scoped to a technical
run.activate/run.continue-wait intent, not Workspace/all writes; physical mapping,
complete Lease/effects sets and checkpoint cuts remain missing. Do not invent them.

## Scope and invariants

Extend the existing resolve(bootstrap, identity, inputs) with an optional
keyword-only dispatch argument. The argument is exactly native {config, history};
no receipt, cached current head, owner flag, supplied projection or synthetic source
can substitute for the complete native raw journal. An omitted argument retains
the existing provenance query. All original14 tests/helpers and all pre-existing
runtime functions except resolve remain unchanged; fenced_dispatch is not modified.
Completeness is relative to the explicitly supplied closed source cut. A valid
earlier native prefix is a different historical cut, not detectable missing-tail
corruption; its distinct basis must remain visible and cannot claim global latestness.

Validate the existing exact CT98 input lock first. If dispatch is supplied,
reconstruct the actual pinned native CT32 Model with its original config/history
schemas, accepted list/tuple journal forms, max32 commands,4 attempts,8 observations
and256 facts. Do not apply a new aggregate primitive limit to its entire raw
config/history or relax any native bound. Require a nonempty native journal whose
last committed operation is observe/reconcile; a pre-revoke begin-only or empty
consumer is outside this finite read profile. Then reconstruct complete CT98 once
and resolve the genuine current A mapping and CT106 ownership/Resource provenance.

Use the actual native CT33 dispatch_guard validator on the last owned native
request and its exact guard revision, with the current revoked Resource proof.
It validates exact operation/payload Digest/scope/actor/Capability/profile/Provider/
configuration/purpose. Require complete equality between that derived guard and
the last committed native Lease guard. This is a source-cut consistency check,
not a new guard issuance or a dispatch denial: positive/pre-revoke, foreign token,
future Resource generation or mismatched source cuts cannot qualify. The guard
was already consumed in the native journal; do not send it to dispatch/apply and
do not infer current business eligibility from its historical request time.

Return the real native current knowledge from that complete journal, its exact
config/history source basis, full native write scope, and last owned command/
envelope/Lease guard. Add this scoped knowledge to the original resolver report;
one complete-body digest binds it to the exact actual parent ref, ownership,
fencing/activation/Resource provenance, mapping and all original unknown/grant
fields. Output is detached and bounded by the existing primitive report limit.
The nested version is ct109.revoked-dispatch-knowledge-cut.v1, status
knowledge-observed and no_dispatch_command=true. No native_result is returned:
this query observes current knowledge and acknowledges no command. No input or
BP01/Resource/native state changes, new attempts, publication or journal events.

No new Model class, semantic owner, stored journal/state field, receipt cache,
wrapper candidate, dependency or compatibility shell. Original78 CT98 segments/
32MiB and19 downstream segments/16MiB, native/primitive limits and BP01 transitions
remain. This report is protected construction provenance, not authenticated
Provider/transport evidence, an authoritative BP04 fact/decision, full Run source
bundle, client projection, physical barrier proof or BP01/BP02 completion. Keep
unknown_execution_attempt_assignment, unknown_lease_collection, source_bundle=None,
projection=None, all CT106 unresolved dimensions and all no-grants fields. Single
consumer current knowledge never proves all owned effects or whole-owner fencing.

## Alternatives and validation

Reuse existing resolver, native CT32 complete replay/knowledge, native CT33 exact
binding/guard construction and admitted unittest/JCS/Schema tooling. Sending an
old mutation/replay merely to read knowledge couples recovery inspection to a live
command. Trusting a prior receipt/current-head cache loses later adverse evidence.
A new recovery owner/journal duplicates CT32; synthesizing effects/fencing/checkpoint
would invent missing authority. This finite extension reuses the suitable native
mechanisms without adding a package, service or parallel source validator.

Add exactly two meaningful methods: real read-only knowledge resolution after
late success/conflict/reconciliation/adverse evidence and complete recovery; and
invalid/foreign/corrupt cut rejection. Positive sources must be actual CT108
fenced_dispatch commits from the real pre-revoke native begin plus genuine CT98 A.
Discard old receipts and reconstruct from raw input; assert actual current native
knowledge (not historic success), exact body digest, scope/current guard/owner
bindings, deep detachment and all unknown/no-grants fields. Block/spy actual native
Resource.dispatch and CT32.apply to show the query sends no live command; check
source/native/raw inputs unchanged, no new attempt/event, repeat equality and list/
tuple journal support. Cover a genuine reconciliation cut, pre-revoke/empty consumer,
foreign operation/payload/scope, wrong input/identity/B-only source, extra cached
fields/receipt substitution, malformed/duplicate/reordered/dependency-truncated/
corrupted native journals, source drift and current guard/token/generation mismatch.
Verify a valid earlier knowledge prefix resolves to its own distinct basis and
knowledge without claiming that later adverse events do not exist. Sentinels
are negative-only; no fabricated positive or skipped complete reconstruction.

Fresh current/no-Git CT98 selected3 each: both new methods plus the original
complete-rebuild/resolve/corrupt-journal method, because resolve changes. The other13
original methods/helpers and all other runtime functions remain unchanged and retain
prior-scope evidence; do not claim a fresh full16 run. CT108 command branches are
unchanged, so their full prior targeted evidence remains in its original scope.
Run downstream genuine lifecycle selected1 each with the new exact source pins;
its runtime/launcher/all20 methods remain unchanged, no fresh full20 claim. Broaden
only for actual changes, failures or unresolved concerns, not elapsed time.

Use admitted isolated Python3.13.16 Darwin arm64 with unchanged offline tool and
accepted Blueprint verification. Check git diff --check, actual paths/links, Python
AST, exact source pins, unchanged original methods, frozen nonreport source and
no-Git export. Record actual commands, tested bytes, outcomes/environment and native
child/parent/coordinator exits in owned scratch. Partial output/elapsed time is not
a pass. Both independent reviewers inspect the exact source candidate. Principal
checks the complete diff, call chains/assertions/logs, review conditions and reports.
After source freeze only the five closing reports below may change. Commit closure,
nonforce push/fetch and verify HEAD/origin/FETCH_HEAD equality, ahead/behind0/0,
tracked/index clean and all owned writers/commands ended.

## Whitelist, stops, rollback, deviations and remaining risks

Writes only STATUS.md, plans/README.md, this plan,
plans/contract_foundation/{CT109_REVIEW.md,CT56_COMPOSITION_GAPS.md},
spec/contract/candidates/parent_revocation_suspension_v1/{validate_suspension.py,
run.py,tests/test_suspension.py,README.md,ENCODING.md},
spec/contract/candidates/protective_intent_v1/pins.py and owned
plans/contract_foundation/.checks/ct109-20261021*/. The five reports are STATUS,
plan index, this plan, CT109_REVIEW and CT56 gap register. Preserve prior scratch,
upstream code/fixtures, Blueprint, AGENTS, tools, configuration and credentials.

Stop affected work on authority/input drift, incomplete source accepted as a full
cut, native validation bypass, live command/new attempt/event during query, source
or raw-input mutation, new aggregate/native bound drift, discarded adverse knowledge,
physical/complete-effects/whole-owner overclaim or an unclosed required finding.
Material scope/input/validation changes require updating the plan before further
implementation. Preserve reviewable diff; rollback uses an explicit new commit or
indexed slice, never history rewriting or user cleanup. No authority/scope deviation
is accepted.

No BP01 state consumer/confirm-suspend/checkpoint/resume/stop transition, physical
executor producer, Workspace write gate, complete Lease/effects/write-boundary set,
authenticated transport, real sending, persistence/concurrency, client observation,
full Run/global latestness, issued Contract/Application/platform Gate or production
qualification. These independently governed sources remain required for later
maturity or complete suspension; this private scoped query supplies none of them.

## Verified current result and deviations

All three finite phases are complete; no item remains within this slice.
The existing resolver reconstructs the complete supplied native config/history cut
and complete CT98 source, joins the actual current A/ownership/fencing provenance
to the real native current knowledge, and calls native CT33 dispatch_guard for the
last owned observe/reconcile request. Its whole Lease guard must exactly match the
current revoked Resource-derived guard. No live dispatch/apply command is sent.
The outer bounded detached body digest commits both sources, scope, last command/
envelope/guard and actual knowledge while retaining all unknown/no-grants fields.
A valid earlier prefix produces its own historical basis; it does not prove the
absence of later events or global latestness. Only the last Lease guard is matched
to Resource; all earlier physical dispatches are not independently proven.

Fresh selected CT98 current/no-Git each passed3/3 in 3029.686s/3037.261s: both new
read-only resolution methods and the original complete-rebuild/resolve/corrupt-raw-
journal method. Actual CT108 native begin/late success/conflict/reconciliation/
later cancellation produce the input cuts. Tests verify actual current unknown
knowledge rather than a corrupted old receipt; real source reconstruction, native
guard validation, no live command sentinels, exact whole-body digest/scope/basis,
unknown/grants, list/tuple equivalence, deterministic repeated reads, deep detachment,
source/raw/native state and attempts unchanged. Reconciliation and valid earlier
success cuts resolve distinctly. Cached-head/receipt substitution, empty/begin-only,
broken/duplicate/reordered/corrupt raw native histories, wrong inputs/identity/B-only/
drifted source, actual pre-revoke positive guard and native-valid foreign scope/
different guard sources fail closed.

All original14 test methods/helpers remain unchanged. Only resolve changes among
pre-existing runtime functions; fenced_dispatch, BP01 transitions and original
restore behavior remain. Other13 methods retain prior-scope evidence, not a fresh
full16 run. Downstream genuine lifecycle passed fresh1/1 each tree in 662.256s/
662.190s under exact updated pins; its runtime/launcher/all20 methods remain unchanged,
not a fresh full20 run. Actual native children, parents and coordinators all exited0.
Paths/links/Python AST, unchanged functions/tests, exact pins, frozen nonreport bytes
and git diff --check passed. Original78 CT98 segments/32MiB,19 downstream segments/
16MiB and native config/command/journal/fact/attempt/observation limits remain;
no new aggregate raw limit, authoritative owner/class, journal, state field, cache
or dependency was introduced.

Both uninvolved independent exact-source reviewers, security/reliability and
semantics/authority, reported P1/P2/P3=0/0/0. They wrote nothing, ran no tests/scripts
and ended all commands. Principal personally checked all changes/call chains/
assertions, actual logs/exits, source/pins, full closing reports and all review
conditions. No required finding, source repair after review, authority or scope
deviation remains.

This remains a protected private source-cut query. Provider/transport evidence is
not authenticated here; the digest is no signature or platform fact. Current
knowledge belongs to the given native cut, not a full Run/global current view.
The report is no durable restore input, physical fence, complete effects/Lease
collection, checkpoint source cut or BP01/BP02 completion. Physical executor mapping,
all-write/Workspace coverage, full effects sets, checkpoint/confirm-suspend/resume,
full Run/global latestness and higher maturity remain open. A later consumer needs
its independently governed source/authority boundary; one technical outcome cannot
supply BP01 suspension completion.
