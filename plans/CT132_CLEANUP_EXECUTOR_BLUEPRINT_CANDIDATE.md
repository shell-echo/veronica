# CT132 cleanup executor and protected-boundary architecture candidate

## Status and ownership

`in_progress / cleanup-executor-blueprint-candidate`. Main owns authority audit,
all normative content, portable verifier adaptation, integration and acceptance.
Two uninvolved read-only implementation_agent reviewers independently assess
exact committed candidates. Main is sole writer; no child delegation. Repository
acceptance of this slice does not accept the Blueprint candidate.

## Applicable authority and actual reach

Root and Blueprint AGENTS, STATUS, plan index,
[CT131](CT131_CLEANUP_DISPATCH_BASIS.md) and
[current gaps](contract_foundation/CT56_COMPOSITION_GAPS.md) apply.
Architecture remains accepted veronica-blueprint-kernel-v1-revision-0028,
Digest sha256:459a0a606f5578b01a1415e6fd2f25a9b9d0da086e48512b5f0bece10a436fba,
acceptance authority veronica-repository-owner, record247ced43-ce08-470b-953f-957b022ede7d,
record Digest sha256:5c95fdb742268f1e5a680638633ea20d58f89b747339d7a718050e801e202f55.
Its complete local member/ADR set applies, especially members01/02/03/04/08/09/11,
ADR-BP03-001/002-R1 and ADR-BP04-003/004/010-R1. Original r27 primitive qualification
is distinct and unchanged. No external project supplies authority.

Audit confirms: CT131 is a no-grant read projection. r28 requires exact current
BP03 authorization for every real cleanup effect and prohibits treating reduction
metadata as effect permission. Its technical holder Binding identifies the original
Workspace work allocation. It does not define the cleanup executor Binding,
negative-current cleanup admission producer, or binding of those facts to the
actual cleanup endpoint. CT32 has no physical transport; CT33 cannot select this
Workspace's authority key; CT123 covers the merge reference boundary. A lower-layer
helper or fabricated source assertion cannot decide these missing authority rules.

## Scope and invariants

Create standalone veronica-blueprint-kernel-v1-revision-0029 as an unaccepted
candidate, containing all fifteen canonical members and a local portable verifier.
Preserve all58 existing effective ADR payloads byte-for-byte and append two new
local decisions: ADR-BP03-004-R1 and ADR-BP04-011-R1. Define scoped cleanup executor
identity/authorization and BP04 technical Binding/admission/endpoint interfaces.
No AcceptanceRecord or trusted tuple, mutable current pointer, accepted package
edit or Contract/Application lock/implementation change.

BP03 alone authorizes the exact cleanup action under its existing lawful current
authority chain, actor/lineage and applicable Credential/handling policies. Service
identity, old holder Binding, durable intent, revocation and the read basis grant
no cleanup authority. No independent administrative grant branch or business-grant
bypass is invented; absent/revoked lawful authority blocks cleanup.

BP04 Resource Lifecycle alone issues a distinct bounded cleanup executor Binding
and one-use cleanup admission under the existing stable resource key, exact current
negative cleanup decision, attempt/command, authenticated sources and policy.
The old holder and logical Run ownership remain causal facts, not the cleanup
actor's authority or a new BP01 Workspace writer. Cleanup is bounded retirement
of the exact governed allocation/resource; Workspace content/head mutation and
reassignment require their own owner protocol and remain outside this profile.

Binding issuance and admission issuance are two separate local BP04 commits,
with final BP03 effect authorization between them. Each commits its own fact,
claim/idempotency and publication. An unused Binding is not executable permission;
source/current/policy drift between stages blocks the later step.

This finite profile requires an existing governed cleanup Capability Port/Profile,
current applicability/eligibility and exact Provider Binding/configuration from
their BP02 owners, carried through proposal/Binding/final authorization/admission/
dispatch. It does not invent an inapplicable branch for ADR-BP04-003's mandatory
fields. A direct private endpoint without that governed route is outside scope.

The protected boundary authenticates the actual submitting actor and endpoint,
revalidates the exact admission/current scope/fence and BP03 inputs, and orders
acceptance/effect against fencing across all applicable endpoints. BP04 Dispatch
Reliability owns the unique attempt and possible-dispatch knowledge committed
before any call. The finite profile permits one attempt, no automatic resend,
including after response loss or crash. Distinct owners retain local atomic claims,
idempotency and publication; no cross-owner atomic snapshot or hidden dual write.
Observations bind the exact execution/source/bytes/sequence and preserve late
actual success without restoring eligibility. Only Resource Lifecycle decides
reconciliation; no observation/ack alone closes orphan or establishes absence/reuse.

## Alternatives and non-goals

Reuse existing sole writers, expected-current serialization, exact governed
references, current BP03 decisions, BP04 dispatch uncertainty and scoped fencing.
A workflow/queue/lock/IAM product can implement mechanics but cannot select this
authority or grant cleanup by configuration. No dependency or product selection.
The complete standalone architecture snapshot and verifier are required portable
packaging, not duplicate runtime engines or historical compatibility layers.

No direct cleanup route without the required Capability/Profile/Provider inputs,
physical executor/authenticator/dispatch/result producer, runtime schema,
Contract conformance, deployment, actual cleanup success, orphan closure/reuse,
complete effect/fence collection, full pause, new Kernel admission or higher
maturity. Candidate delivery is the finite implementation here. Formal acceptance
is a separate exact owner decision; only then can a new indexed Contract slice
lock this candidate's meaning.

## Validation

Recompute canonical member/ADR Digests; verify all58 prior payloads unchanged,
60 effective declarations, paths/identity and local links. Run selected current
and candidate-only no-Git integrity plus adversarial self-tests; both explicit
accepted-consumption checks must reject the absent candidate record. Verify the
unchanged accepted r28 exact trusted tuple independently. Architecture positive/
negative cases cover identity, authority, eligibility, applicability, Kernel
admission and maturity; they are reviewed prose, not executed domain conformance.

Check actual whitelist, Python syntax, git diff --check and exact show --check.
Freeze16 package files before review; verify tested bytes/no-Git export. Main
personally checks cross-member authority, failure ordering and raw results. Two
independent exact-source reviews close findings; only five final reports may change
later and receive a final exact-candidate review. Authorized nonforce push follows,
then HEAD/tracking/FETCH_HEAD/actual remote equality. Contract/tool/accepted inputs
remain byte-identical; no long native runtime suite is rerun or claimed fresh.

## Whitelist, stops and rollback

Only STATUS.md, plans/README.md, this plan,
plans/contract_foundation/CT132_REVIEW.md,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md; the15 canonical members and
nonmember verify_revision.py under
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0029/; owned untracked
plans/contract_foundation/.checks/ct132-20261023/. Preserve all previous scratch,
accepted packages, Contract/Application/modules, tools, AGENTS, config and credentials.

Stop affected work on input/tool drift, ambiguous ownership, cleanup granting
business work, authority derived from hash/label/old holder, hidden cross-owner
transaction, lost unknown effect, partial fence promoted to full proof, candidate
acceptance/maturity promotion, invalid evidence or unclosed required finding.
Update this plan before a material scope/input/verification change. Preserve a
reviewable diff and resume conditions. Rollback uses a new explicit commit/indexed
slice; no shared-history rewrite or unrelated cleanup.

## Results, deviations and successor

Authority audit selected an upstream candidate rather than a Contract/runtime
change. Initial review found two P2 issues: ambiguous combined Binding/admission
transaction wording, and missing inherited Capability/Provider dispatch bounds.
The scope above now requires separate commits and the existing governed route;
19 reviewed prose cases include missing/mismatched route rejection. A verifier
r28-specific diagnostic/fixture naming P3 is also being corrected. Corrected
candidate validation and independent review remain pending.
Accepted r28 and CT131's physical-path restrictions remain current. Formal r29
acceptance and its later producer/consumer implementations remain separate work.
