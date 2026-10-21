# CT110 Complete dispatch journal Lease-source compatibility

## Status and ownership

`in_progress / dispatch-journal-source-compatibility`. Three finite phases:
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

## Current result

Audit and finite scope selected. Implementation, actual reproduction/verification,
independent dual review and delivery pending.
