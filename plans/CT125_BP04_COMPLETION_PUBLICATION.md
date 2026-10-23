# CT125 BP04 completion publication adaptation

## Status and ownership

`in_progress / bp04-completion-publication-implementation`. Main owns requirements,
audit, architecture, all implementation/tests, integration and final acceptance.
Two uninvolved implementation_agent reviewers independently inspect exact committed
candidates for authority/security/reliability and semantics/architecture. No child
delegation; no concurrent writer. Source acceptance and actual owner-authorized
Git delivery/ref equality are separate.

## Applicable inputs

Root AGENTS, STATUS, plan index, [CT124](CT124_CONTEXT_COMPLETION_PUBLICATION.md),
[CT123](CT123_PROTECTED_CONTEXT_BOUNDARY.md), [gap register](contract_foundation/CT56_COMPOSITION_GAPS.md),
existing completion_publication_v1 and exact original publication_v1 inputs apply.
Accepted architecture is veronica-blueprint-kernel-v1-revision-0028; Blueprint Digest
sha256:459a0a606f5578b01a1415e6fd2f25a9b9d0da086e48512b5f0bece10a436fba;
authority veronica-repository-owner, record247ced43-ce08-470b-953f-957b022ede7d,
record Digest sha256:5c95fdb742268f1e5a680638633ea20d58f89b747339d7a718050e801e202f55.
Members01/02/08/11 and ADR-BP01-010-R1 / ADR-BP04-001-R1 / ADR-BP04-010-R1
separate Context, Publication, Inbox and Resource Lifecycle writers and explicitly
require publication to both admission owners. Blueprint is read-only. Original
r27 primitive/tool qualification and source locks remain exact and distinct.

## Audit and chosen finite scope

CT124's actual source reconstructs consumed assignment/merged Workspace, completion,
unsent intent and all three outstanding obligations, then maps only Execution.
Original CT30 excludes all guard issuers from synthetic state stream ownership.
That profile restriction prevents registering Resource Lifecycle as destination,
whereas accepted r28 explicitly requires this consumer. It is not a new Blueprint
authority gap or permission to relabel a guard writer.

Original CT30 has no registration policy hook; its constructor hardcodes the gate
and its integrity reconstruction calls the same module-global Model. A constructor
subclass alone cannot preserve reconstruction. Mutating ROLE_MAP/need, disguising
owners, changing old pinned source or copying the protocol are unsuitable.

Select an explicit isolated r28 registration specialization of exact original CT30
bytes. Before compilation verify the original source SHA and the unique precise
Model.__init__ owner-role AST condition. Replace only that condition with a named
fixed profile eligibility policy. Verify that restoring that one condition yields
the entire original AST. Every other native method, Schema, ROLE_MAP, guard issuer,
state machine, outbox/replay/receipt/current/fence mechanism remains unchanged.
The independent module's global Model is its own specialized class, so native
integrity/restoration retain the policy. Original CT30 module/source/consumers stay
unchanged and still reject BP04 registration. This is a separately qualified private
profile, not a claim that original CT30 has acquired r28 semantics.

The exact endpoint profile contains context(BP01-Context), execution(BP01-Execution)
and resource(BP04-ResourceLifecycle), with exactly two context-originating routes,
explicit purposes, distinct route identities and no external-idempotency exemption.
Resource is destination-only. Publication/Inbox/other guard owners, aliases, resource
source routes and extra registration are ineligible. Only the protected completion
wrapper is the delivered API; its raw-history preflight and apply allow only
commit/publish/ack. The specialized native primitive is not a generic admitted
resource-state API. Native receive/consume mechanics are unchanged but cannot be
entered through this profile, including restored history.

Upgrade the existing private unissued completion_publication_v1 in place to a new
ct125 input/command/route identity, retaining one completion mapper instead of a
second wrapper. No historical private-format compatibility is required. CT124's
recorded evidence retains its earlier scope; it is not reused as proof of this
changed profile. Original CT123 source semantics and all old native locks remain.

## Invariants, limits and alternatives

Reconstruct original CT123 source once; caller rows/receipts never seed authority.
Reuse sealed actual consumed completion/intent and exact active/work/use/command/
Workspace/allocation/obligation bindings. Explicit independently current BP03 bridge
binds native actor/lineage to full typed transport config, exact completion/source
and new inputs. Original per-action authorization, handling and technical publication
Lease guards stay independent. Publication Lease is not Workspace write Lease/fence.

Each route maps once with native atomic mapping state/Outbox; two routes are separate
transactions. Partial fanout, absent mapping/ack and unknown/conflicting attempts
remain explicit. Original Context merge/intent and later mapping are not atomic;
source-Outbox/recovery scanner remains open. Ack creates no final Inbox, Resource
Lifecycle/Execution successor, obligation settlement, reuse or pause/fence success.
Before-commit preserves all prestate; after-commit retains the whole transaction;
exact complete-envelope replay grants nothing and adds no native action. Different
payload/identity, stale guard, unsafe retry and cross-route observations reject.

Retain original source maximum26 segments and64KiB/depth/node/string limits. Native
history maximum14 (two mappings plus two attempts/four ack each); every event retains
CT30 segmented512KiB/48records and native8MiB total limits. Compact canonical payload
at most4096bytes. Preflight raw shape/count/native Schema and allowed operation before
source reconstruction. Restoration executes all actual producers/native operations;
duplicate historical entries reject; valid earlier prefixes are protected cuts,
not global latestness. Typed sealing covers all native indexes/reference/replay state.

Reuse admitted Python AST/compiler, native protocol and Schema/JCS tools; no package
or service is added. A new queue/workflow/storage framework cannot establish domain
writers or exact source binding. The finite specialization is necessary because the
locked native profile lacks an extension point; it is deliberately fail-closed on
source/AST drift, without broad code generation, monkeypatching or a duplicate reducer.

## Validation

First probe actual Context completion -> resource mapping/outbox -> publish/ack plus
partial fanout/fault. Freeze seven profile files before final current and scoped
no-Git complete24-method tests; only five reports close afterward. Preserve the16
existing behavioral cases adapted to both destinations, and add8 qualification/
resource/two-route tests. Cover exact base SHA/unique AST gate/full unchanged AST,
original module rejection, specialized fixed registration/other-role/alias/source/
route rejection, native Model restoration, independent guard/writer rejection,
resource payload/source binding, no Inbox via apply/history, dual route unknown/
late/conflicting ack, partial fanout faults, exact replay and typed hidden state.
No positive native mocks; fixture bridge is checked against actual reconstructed source.

Run three targeted original CT30 transaction/unsafe retry/observation tests with the
original module and admitted tools before/after. Run authority guards at launch and
again independently after each final root, with source/tool checks. Compare seven
source files/pins/export, syntax/path/local links/whitespace, git diff --check and
candidate git show --check. Reuse earlier CT123 evidence only after exact unchanged
seven-source/tool comparison; no new old-full-suite claim. Do not reuse CT12416/16
as coverage of changed wrapper/native eligibility. Main personally inspects all
changes/assertions, actual child/launcher/coordinator exits and final combination.
Both uninvolved exact candidate reviews must close every required finding; verify
actual nonforce push and HEAD/tracking/FETCH_HEAD/remote equality separately.

## Whitelist and rollback

Only STATUS.md, plans/README.md, this plan,
plans/contract_foundation/CT125_REVIEW.md,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md;
spec/contract/candidates/completion_publication_v1/{run.py,pins.py,native_profile.py,
validate_completion.py,README.md,ENCODING.md,tests/test_completion.py}; and owned
untracked plans/contract_foundation/.checks/ct125-20261023*/.
Preserve original CT30/CT123/other source/locks/Blueprint/tools, AGENTS/config/
credentials, prior scratch and user work. Rollback by a new explicit commit/indexed
slice, not rewriting history or reverting unrelated work.

## Stops, non-goals, deviations and remaining risks

Stop affected work on source/AST/input drift, authority gap, extra native changes,
aliased owner/changed ROLE_MAP/guard suppression, second semantic writer/copied
protocol, unchecked native receive/consume access, lost obligations, invalid evidence,
required open finding, uncontrolled side effect or physical/maturity promotion.
Update this plan before material input/scope/verification changes; preserve a
reviewable diff and state restoration conditions. No scope deviation yet.

No final Inbox/Execution work/BP04 use/orphan settlement, original source-Outbox
atomicity/automatic recovery scanner, durable concurrency, global latestness,
authenticated external endpoint, live transport/write, physical fence or Run-process
attribution, full pause/checkpoint, reuse/cleanup or higher Contract/Application/Gate/
production maturity. Normalized current sources/bridge/transport observations remain
protected serial fixture premises. Implementation, tests, reviews and acceptance pending.
