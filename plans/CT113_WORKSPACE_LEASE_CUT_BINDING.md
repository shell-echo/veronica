# CT113 Workspace merge intent and supplied Lease cut binding

## Status, phases and ownership

`accepted / workspace-lease-cut-binding-closed`. Three finite phases: audit/indexed plan;
implementation and affected validation; independent dual review and authorized
commits/nonforce push/remote equality. Principal owns architecture, runtime,
integration, launcher/pins and reports. The delegated test writer exclusively owns
tests/test_suspension.py after handoff. Two uninvolved reviewers read the same
exact source candidate; no child delegates. Execution baseline is locked in the
visible task context, never used as content authority. No historical private
format compatibility wrapper is required for this undeployed project.

## Applicable authority and actual gap

Sole architecture authority is accepted veronica-blueprint-kernel-v1-revision-0027,
Digest sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd,
authority veronica-repository-owner, AcceptanceRecord
aa65ed48-1462-4711-990a-7f85ee1ee00a, record Digest
sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895.
The whole member/ADR package applies, especially member01 ownership/transactions,
member02 Workspace/execution ownership/request-suspend, member08 exact bounded
Lease use, ADR-BP01-006/007-R1 and ADR-BP04-004-R1. Root AGENTS, STATUS, plan index,
CT56 gap register and CT112 current plan/review govern repository work. Native
inputs are the existing CT98/112 owner, CT97/96/92 construction, CT33 Resource and
CT07 Workspace, with unchanged upstream locks. protective_intent_v1 is the sole
direct downstream source-lock consumer.

CT112 enforces one BP01 protective refusal; no Workspace write Lease is consumed.
CT33 check_use alone validates its own current proof, not a Workspace command.
Its only directed consumer is CT32. A Workspace ref is not an admitted CT33
subject kind; CT97's fixed run.activate/run.continue-wait intent cannot be widened.
CT07 merge has independent current predicates/CAS/coverage and no CT33 adapter.

Changing CT33 subject/payload creates a distinct config/journal slot, even with
the same resource/holders. Such a positive cut can coexist with the original
CT97 revoked cut. Native currentness is relative to the supplied complete journal;
it proves neither the globally current resource Lease nor an authoritative
Workspace/physical writer assignment. No recorded joint continuation supplies
that missing assignment. This limits the slice before Contract writes.

The finite value is an explicit exact-intent/source compatibility check for a
separately supplied protected Lease cut, attached to the existing denial entry.
It prevents the old Run-only Lease, a foreign command/owner or a stale proof from
being accepted as this scoped observation. It does not issue a write permission
or close the authoritative Workspace-write-Lease/physical-assignment gap.

## Scope and invariants

Extend only fenced_workspace_merge with optional keyword workspace_lease, exactly
{config, history, proof}. Absence retains the existing independent BP01 refusal
and receipt unchanged; this is not an additional owner or compatibility layer.
All paths still require genuine current suspending parent/ownership, complete
Workspace state, CT92 request binding and a real merged successor on a disposable
native source-owner copy. Actual source, consumer, raw input and envelope stay
unchanged. Native failures never become successful refusal receipts.

For supplied input, derive an exact versioned workspace.merge intent from the
validated {parent, ownership, fencing}, original activation, complete Workspace
seed/fork basis and selected head, full command and envelope digests. Scope,
Principal actor, purpose and Workspace lineage are already checked by the real
CT92 path; retain its lossless encodings. Derive a deterministic native
platform-technical-operation reference from that complete intent and use its
Digest as payload_digest. Every other config field must exactly match the
original protected Resource config, including full lineage, resource, holders,
Capability/profile, Provider/configuration and policy. Require the presented
holder to match the original activation's declared holder; equality is a bounded
identity constraint, never proof of physical Run execution assignment.

Bound the complete supplied input before reconstruction/copy under explicit
MAX_STATE32MiB with owned tuple counting; native schemas still reject unsupported
config/proof/event containers and retain their primitive bounds. Both list and
tuple complete histories are admitted equivalently. Reconstruct one
actual CT33 owner from the complete config/history; require the initial native
plan/activate prefix and preserve its original32-command/native budgets. Validate
the supplied exact-current proof with native check_use. Positive results are
recorded as that supplied cut's native predicate only; only native semantic
lease-not-positive may be recorded as a current negative predicate. Stale or
malformed proof, unresolved positive-use effects, corrupt/duplicate journal,
unrelated errors and config/intent mismatches produce no receipt. No Resource
apply/dispatch or actual Workspace apply is sent to an existing owner.

A supplied-cut receipt additionally binds derived intent, full native config
binding, current proof, complete config/history basis and real native check
result. State currentness explicitly as supplied-journal-only and physical /
authoritative Workspace assignment as unproved. Existing all-false grants,
counterfactual merge validation, actual workspace_applied=False, null old-owner
fence and every original unresolved dimension remain, including
workspace_write_lease_binding. No negative/positive cut bypasses BP01 refusal.
No extra persisted field, owner, Schema, journal, cache, dependency or budget.

## Alternatives and validation

Reuse admitted CT33 reconstruction/proof/check_use and CT07/92/112 validation;
no new framework or service is needed. Reusing the original Run intent widens
bounded use. Treating a new config as the original resource's global current
slot, or trusting a subject label/Worker ref as physical assignment, lacks
authority. A new Lease issuer, generic permission gateway or handwritten native
validator would add unsupported authority/duplicate mechanisms. Only an optional
scope observation is justified; its extra replay cost is not placed on callers
that do not supply the cut.

Keep all21 original methods/helpers and all old runtime functions unchanged except
the explicit optional branch in fenced_workspace_merge. Add one private runtime
helper and at most two test methods/two test helpers. Launcher inventory21 becomes
23, original smoke3 unchanged. Update exactly the three changed CT98 source hashes
in downstream pins; its runtime/launcher/all20 methods remain unchanged.

Fresh current/no-Git selected2 each cover both new methods: actual CT98 A, actual
CT07 disposable merge and actual independently activated CT33 cut, coexisting
original revocation, exact owner/intent/config/proof/basis, unchanged no-keyword
receipt and all no-grants/unknowns, detachment/repeat and full raw reconstruction;
current native revoke, stale/changed proof, original Run-only cut, corrupted or
duplicate journal, native-valid mismatched configs/intent/holder, unexpected
native check results and native failure must reject without actual mutation.
Verify equivalent genuine list/tuple cuts through the public entry and explicit
whole-input bounds before native construction. A structural/budget probe is not
a native-valid large-journal positive or a wider native-capacity claim.
Use real native positives; sentinels/fault injection are negative-only. Test
scope/actor/purpose encodings and native schema rejection independently. Selected
negative helper checks may reuse a genuinely verified immutable source context;
public-entry tests must prove this helper is reached only after genuine binding.

Other21 methods retain prior-scope evidence; no fresh full23 run is claimed.
Fresh downstream genuine lifecycle selected1 each tree validates exact new locks;
no fresh full20 claim. Broaden only on actual changed behavior/failure/unresolved
concern. Use admitted isolated offline Python3.13.16 Darwin arm64 with actual
tool/source and whole accepted Blueprint checks. Check paths/links/AST, exact
pins, whitelist, git diff --check and frozen nonreport bytes/full no-Git export.
Freeze before tests/review; only five closing reports may change afterward.
Principal personally checks all changes, assertions/logs/native-parent-tool exits
and review conditions. Record exact tested bytes/environment in owned scratch;
partial/elapsed output is not a pass. Close reports, commit, nonforce push/fetch,
verify HEAD/origin/FETCH_HEAD equality, ahead/behind0/0, tracked/index clean and
all own processes/writers ended.

## Whitelist, stops, rollback, non-goals and risks

Write only STATUS.md, plans/README.md, this plan,
plans/contract_foundation/{CT113_REVIEW.md,CT56_COMPOSITION_GAPS.md},
spec/contract/candidates/parent_revocation_suspension_v1/{validate_suspension.py,
run.py,tests/test_suspension.py,README.md,ENCODING.md},
spec/contract/candidates/protective_intent_v1/pins.py and owned
plans/contract_foundation/.checks/ct113-20261022*/. The first five reports alone
may close after freeze. Preserve all previous scratch/user work and every
upstream/Blueprint/fixture/AGENTS/tool/config/credential.

Stop affected work on input/authority drift, actual consumer/source mutation,
an unrelated native error receiving a receipt, positive cut becoming permission,
unproved global/physical authority, changed original intent/state/native budget,
ownership conflict, invalid evidence or an unclosed required finding. Material
scope/input/validation changes require a plan update before further source writes.
Preserve a reviewable diff; rollback by explicit new commit/indexed slice, never
shared-history rewriting or unrelated cleanup.

Non-goals: issuing/authenticating or authoritatively assigning Workspace Lease,
physical writer ownership, global currentness/cross-journal arbitration or timing,
live Workspace write, general fork/merge enforcement/all-entry coverage, full
Lease/effects sets, checkpoint/confirm-suspend/resume, complete Run/client
observation, durable transport/concurrency, performance targets or higher
Contract/Application/Gate/production maturity. Full nested provenance checks
remain costly. Protected cut compatibility alone never closes these unknowns.

## Verified result, deviations and remaining risks

All three finite phases are complete; no item remains inside this slice.
Fresh current/no-Git selected2/2 each (880.930s/875.416s), downstream genuine
lifecycle selected1/1 each (674.157s/682.091s), actual native/parent/tool exits0;
uninvolved dual reviews each P1/P2/P3=0/0/0. Principal checked all conditions and
five closing reports. Original21 tests/helpers, no-keyword path, other functions,
limits and no-grants remain; no fresh full23/20 run is claimed.

The audit narrowing to supplied-cut compatibility was made before source writes;
no unrecorded deviation or required finding remains. The
[verification/review](contract_foundation/CT113_REVIEW.md) records current evidence.
All non-goals above remain, particularly authoritative Workspace Lease/physical
writer assignment, global currentness/arbitration, complete coverage and suspension.
