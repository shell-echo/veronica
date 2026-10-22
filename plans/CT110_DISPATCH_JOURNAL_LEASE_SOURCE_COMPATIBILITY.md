# CT110 Complete dispatch journal Lease-source compatibility

## Status and ownership

`accepted / dispatch-journal-source-compatibility-closed`. Three finite phases:
audit/independent plan; implementation/verification; independent dual review and
authorized commit/nonforce push/local-remote equality. Principal owns architecture,
resolver/runtime, launcher, pins, documents and final acceptance. One test writer
exclusively owns tests/test_suspension.py. Two uninvolved reviewers inspect one
exact source candidate read-only. No subagent creates subagents. Existing private
formats need no historical compatibility wrapper for this undeployed project.
Execution baseline is temporarily locked in task context before writing.

## Applicable authority and actual reach

Sole architecture authority is accepted veronica-blueprint-kernel-v1-revision-0027,
Digest sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd,
AcceptanceRecord aa65ed48-1462-4711-990a-7f85ee1ee00a, authority
veronica-repository-owner, record Digest
sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895.
The full accepted member/ADR package applies, especially members01/02/08,
ADR-BP04-003-R1, ADR-BP04-004-R1 and ADR-BP01-007-R1. Repository scope follows
root AGENTS, STATUS, this indexed plan and CT56 gap register. Actual inputs are
existing CT109/108/107/106/98, CT97 anchored/current Resource, pinned native CT33
and CT32 and the same transitive locks; protective_intent_v1 is the only direct
source-lock consumer and only its three changed hashes will be updated.

CT109 fully replays supplied CT32 config/journal and CT98, but only compares the
last knowledge command's Lease guard to the current revoked Resource. CT32 checks
native shape, command binding, generation monotonicity and same-generation token;
it does not authenticate the separate Resource producer. Earlier native-valid
observations affect current knowledge. After a genuine old positive begin, an
old-generation/same-token observe guard with allowed=False can be native-valid,
although the actual anchored Resource generates allowed=True. A later correct
revoked guard passes CT109's last-only check. An analogous incorrect earlier
begin guard or current-generation interval can also be hidden by a correct tail.
This is a logical source compatibility gap, not proof of physical dispatch.

The actual CT98 source profile already fixes the Resource journal to the exact
plan/activate anchor followed by one revoke, generation=anchor+1. Both real
Resource decisions are recoverable; native CT32 generation order permits at most
one old-to-current transition. Legitimate old positive observe/reconcile must
remain representable. Physical fencing, all-write/Workspace/Lease/effects sets,
checkpoint/confirm-suspend/resume, semantic completion and full Run/global
latestness lack independent inputs and remain outside this slice.

## Scope and non-goals

Change only existing resolve: keep exact raw config/history and complete actual
CT32/CT98 reconstruction. Reconstruct one disposable native CT33 anchored owner
from the already validated CT98 _resource_bootstrap config/history. For every
supplied committed envelope, including every begin, select anchored or current
Resource by the claimed generation, call that actual owner's dispatch_guard with
the real consumer/config, request, full Lease guard revision and verified proof,
and require full native typed guard equality. Generation is only a selector;
complete native validation is mandatory and all other generations fail closed.
Preserve the last-command equality to the current revoked Resource, so an old-only
knowledge prefix remains outside CT109's existing read profile.

No added report field/version, owner, class, state field, stored journal, cache,
wrapper candidate, dependency or copied guard validator. Existing complete raw
history basis and both exact Resource proofs already bind every checked input;
do not duplicate a per-command provenance index. Preserve detached bounded report
shape/digest, unknowns, absent source_bundle/projection, all no-grants, list/tuple,
native limits and original78 CT98 segments/32MiB and19 downstream segments/16MiB.
All pre-existing runtime functions except resolve and all original16 methods/
helpers remain unchanged. No live dispatch/apply, new command/event/attempt,
publication, input or source/native state mutation during the query.

This checks compatibility of the supplied complete journal with two validated
Resource decision cuts. It authenticates no producer and proves neither actual
CT33 dispatch nor physical execution/permission or cross-owner timing relative
to revoke. Matching old positive guards does not claim they physically ran before
revocation. It proves no complete effects/Lease/write set, old_owner_fenced,
checkpoint, suspension completion or global latestness. A valid earlier prefix
is still a distinct historical cut, not detectable omitted later-tail corruption.

## Alternatives and validation

Reuse existing resolver and actual pinned CT33 dispatch_guard/CT32 replay. Keeping
the last-only check misses earlier contributing records; checking only knowledge
misses begin. Requiring all knowledge guards current would discard legitimate
old positive histories. A new producer journal/order proof is necessary for a
stronger physical/temporal claim but is not invented for this compatibility query.
Custom guard/schema validators, caches and provenance indexes duplicate existing
native mechanisms. No external dependency or service is introduced.

Reproduce the native-valid mixed-source history against an isolated exact baseline
source export using admitted offline Python3.13.16 before changing the resolver;
test preparation may proceed independently during that run. Add exactly two
meaningful methods: genuine old positive observe/reconcile followed by revoked
knowledge accepts with every guard actually checked, including begin and both
Resource cuts; and native-valid hidden mismatches in begin, old knowledge and an
earlier revoked knowledge row are rejected despite a correct tail. Bad histories
must pass real CT32 replay first; no fabricated positive or skipped validation.
Use negative-only no-live-command sentinels and a real dispatch_guard spy; assert
actual knowledge, unchanged inputs/source/native/attempts and no added report
index. Keep all16 original methods/helpers byte/AST unchanged.

Fresh selected CT98 current/no-Git each4: both new methods and both CT109 methods.
The change is strictly inside the existing dispatch-present branch; the original
no-dispatch complete rebuild/resolve/corrupt-journal path is unchanged and retains
its actual CT109 evidence. The other14 original methods retain prior-scope
evidence; do not claim a fresh full18 run. Downstream genuine
lifecycle selected1 each tree uses exact updated pins and actual lifecycle; its
runtime/launcher/all20 methods remain unchanged, not a fresh full20 claim.
Use admitted isolated offline runtime with actual source/tool/accepted Blueprint
checks, git diff --check, paths/links/AST, exact pins, unchanged functions/methods,
frozen nonreport source bytes and no-Git export. Record real commands/tested
state/environment/outcomes and native child/parent/coordinator exits in owned
scratch. Partial output/time is not success. Principal inspects all changes,
call chains/assertions/logs/exits and review conditions. Broaden tests only for
new changes, failures or unresolved concerns.

Both uninvolved exact-source reviewers cover safety/reliability and semantics/
authority. Freeze all nonreport bytes for verification/review; only five closing
reports below may then change. Accept after actual tests/exits and all required
findings close. Commit report closure, nonforce push/fetch current branch and
verify HEAD/origin/FETCH_HEAD equality, ahead/behind0/0, tracked/index clean and
all owned commands ended. Preserve pre-existing untracked checks.

## Whitelist, stops, rollback, deviations and risks

Writes only STATUS.md, plans/README.md, this plan,
plans/contract_foundation/{CT110_REVIEW.md,CT56_COMPOSITION_GAPS.md},
spec/contract/candidates/parent_revocation_suspension_v1/{validate_suspension.py,
run.py,tests/test_suspension.py,README.md,ENCODING.md},
spec/contract/candidates/protective_intent_v1/pins.py and owned
plans/contract_foundation/.checks/ct110-20261022*/. Five closing reports are STATUS,
plan index, this plan, CT110_REVIEW and CT56 gap register. Preserve upstream files,
fixtures, Blueprint, AGENTS, tools, configuration, credentials and prior scratch.

Stop affected work on authority/input drift, native-valid mismatch escaping full
comparison, new guard validator/cache/owner, lost legitimate old prefix, live
command/new attempt/event or input/state mutation, budget drift, physical/temporal
or full-effects/completion overclaim, failed applicable test or unclosed required
finding. Material scope/input/validation change requires updating this plan before
further implementation. Preserve reviewable diff; rollback uses an explicit new
commit/indexed slice, never history rewriting or user cleanup. No authority or
scope deviation is accepted. Higher Contract/Application/Gate/production maturity,
authenticated producer/transport, real sending, persistence/concurrency and all
non-goals remain open.

## Verified current result, deviations and remaining risks

All three finite phases are complete; no item remains inside this slice.
The exact isolated baseline reproduced a native-valid earlier old-generation
observe Lease guard with allowed=False, followed by a correct revoked tail. CT32
replay and the old resolver both accepted; current unknown knowledge retained the
earlier observation. This established the actual logical-source gap before the
resolver change, with actual native child/parent/coordinator exits0.

The same resolver now reconstructs one disposable native anchored Resource from
the validated CT98 prefix and checks every complete journal Lease guard exactly
once with actual CT33 dispatch_guard, real request/revision/config and selected
verified proof. Earlier rows may match anchored or revoked generation; the final
knowledge row must match current revoked Resource. Full typed equality rejects
other generations, allowed/interval or any complete guard mismatch. Native CT32
still owns journal/current knowledge, native validity, generation order and token
consistency. All original no-grants/unknowns remain, including unresolved physical
attempt assignment/Lease collection and absent source_bundle/projection. No live
dispatch/apply or caller/source/native mutation occurs during the query.

Fresh current/no-Git selected CT98 each4/4 passed in 3261.018s/3251.429s: the two new
methods and both CT109 dispatch-present methods. Genuine old positive success,
conflict and reconciliation followed by actual revoked observations resolve;
a real guard spy checks every command in order once, including begin and both
Resource cuts. Negative-only dispatch/apply sentinels, unchanged inputs/source/
native state/attempts and existing unknown/no-grants/report shape are asserted.
Three hidden mismatches (begin interval, old knowledge allowed=False, earlier
revoked knowledge interval) each pass actual native apply/full CT32 rebuild and
carry a real current Resource tail, but resolution rejects their full guard.
Existing CT109 tests cover late knowledge, full rebuild, valid earlier cuts,
wrong/corrupt histories, source binding, detachment, tuple/repeat and failures.

All16 original methods/helpers remain unchanged; other14 keep prior-scope evidence.
The change is entirely within the existing dispatch-present block; actual AST
comparison proves the no-dispatch resolver path unchanged, retaining CT109's
complete rebuild/resolve/corrupt-journal result. No fresh full18 run is claimed.
Downstream genuine lifecycle passed fresh1/1 each tree in 534.711s/535.758s under
three exact updated source pins; its runtime/launcher/all20 methods are unchanged,
not a fresh full20 run. Actual native children, parents and coordinators all0.
Paths/links/AST, exact three pin delta, frozen nonreport bytes, no-Git export and
git diff --check passed. Original78 CT98 segments/32MiB,19 downstream segments/16MiB,
all native limits and bounded detached output stay. Report shape/version/body
binding remain; no new owner/class/state field/journal/cache/dependency or per-
command report index is introduced.

Two uninvolved exact-source reviewers independently covered safety/reliability
and semantics/authority; each reported P1/P2/P3=0/0/0, zero writes, no tests/scripts
and all commands ended. Principal personally checked complete changes, actual
call chains/assertions/logs/exits, frozen source, pins and five closing reports,
and closed all review conditions. No required finding, post-review source repair,
authority or scope deviation remains.

This proves only compatibility of the complete supplied journal's Lease guards
with two actual Resource decision cuts. Neither claimed generation nor matching
guard authenticates a producer, actual Resource dispatch, physical execution/
permission or cross-owner timing relative to revoke. Legitimate old positive
prefixes remain representable without asserting they physically ran before revoke.
The complete-history digest and both exact Resource proofs already bind checked
sources; no extra index or cached verdict is needed. Provider/transport evidence
remains protected input; the digest is no signature or BP04 fact. An unseen later
tail/global latestness, all-write/Workspace and complete effects/Lease sets,
physical old-owner fencing, checkpoint/confirm-suspend/resume, full Run/client
observation and higher Contract/Application/Gate/production maturity remain open.
No single technical outcome or this report supplies BP01 suspension completion.
