# CT126 completion Inbox reception

## Status and ownership

`accepted / completion-inbox-reception-closed`. Main owns audit, architecture,
implementation/tests, integration and acceptance. Two uninvolved
implementation_agent reviewers independently review exact committed candidates
for authority/security/reliability and semantics/architecture. No child delegation
or concurrent writer. Source acceptance and actual authorized Git delivery are
separate; all prior untracked checks remain preserved.

## Applicable authority and inputs

Root AGENTS, STATUS, plan index, [CT125](CT125_BP04_COMPLETION_PUBLICATION.md),
[gap register](contract_foundation/CT56_COMPOSITION_GAPS.md), existing
completion_publication_v1, original publication_v1 and the pinned CT121/122/123
work/use/Context sources apply. Architecture is accepted
veronica-blueprint-kernel-v1-revision-0028, Blueprint Digest
sha256:459a0a606f5578b01a1415e6fd2f25a9b9d0da086e48512b5f0bece10a436fba,
authority veronica-repository-owner, record247ced43-ce08-470b-953f-957b022ede7d,
record Digest sha256:5c95fdb742268f1e5a680638633ea20d58f89b747339d7a718050e801e202f55.
Members01/02/08/11 and ADR-BP01-010-R1 / ADR-BP04-001-R1 / ADR-BP04-010-R1
separate Inbox attempts, final owner consumption and outstanding obligations.
Blueprint is read-only. Exact original r27 primitive qualification remains distinct.

## Audit and selected scope

CT125 reconstructs actual consumed Context completion/intent, admits exact dual
mapping/Outbox and publication/ack, but rejects Inbox operations. Native CT30
receive writes only an InboxProcessingAttempt under BP04-InboxReliability. Its
generic consume writes a synthetic owner-state, final receipt and watermark;
that synthetic state is not the actual CT121 Execution or CT122 Resource writer.
Those owners currently have no completion-settlement operation. Execution's work
slot still blocks terminal/quiescence transitions; BP04 retains its use and
allocation orphan obligations. No publication receipt can close those gaps.

Select dual-route protected Inbox reception only. Upgrade the one unissued mapper
in place to ct126 inputs/route/command identity and allow commit/publish/ack/receive.
Retain the existing exact isolated native registration qualification unchanged:
three streams, two Context-source routes, Resource destination-only, original
source/module/Schema/ROLE_MAP/all other native AST and protocol unchanged.
The wrapper and restored history continue to reject consume before deep source
reconstruction. No second mapper, copied reducer, owner alias or parallel semantic
owner is introduced. No historical private-format compatibility is needed.

Each receive resolves one exact owned mapping/Outbox and requires a previously
recorded possibly-dispatched native publication attempt for that entry. A history
containing only not_dispatched attempts is ineligible. Independently protected
delivery evidence binds message identity, bytes/Digest/length, source, destination,
consumer and purpose through unchanged native checks. Independent destination
authorization/handling/technical Lease guards and Inbox writer remain mandatory.
This is a bounded local causal profile; it establishes no global time order.
Publication success is not required: delivery may be observed while publication
knowledge remains unknown. An ack never substitutes for protected delivery.

Expose detached per-route Inbox attempt refs beside independent publication
knowledge. Allow at most two distinct receive attempts per route; exact complete
envelope replay adds no attempt. Different identities may record duplicate delivery
without a semantic effect. Before/after commit faults preserve whole attempts and
partial dual-route reception. Final receipts, owner successors and watermarks stay
absent, all three obligations remain unchanged and all permission grants stay false.

## Alternatives and boundaries

Reuse admitted native Inbox/Schema/JCS/AST machinery and existing fixed profile.
A new queue, workflow SDK or generic consumer reducer cannot establish actual
Execution/Resource authority. Opening native generic consume would falsely label
a synthetic state as a real owner successor. Real final consumption must be a
later independently planned extension of each existing owner's current/state,
binding exact completion/admission/command and independently authorized settlement;
its final Inbox receipt/watermark and owner successor must be atomic. Allocation
orphan cleanup is a separate obligation. No dependency, service or Schema is added.

Preserve source26-segment/64KiB primitive bounds, compact4096-byte payload and
native512KiB/48-record/8MiB limits. Increase wrapper history14 to18 only for four
bounded Inbox attempts. Native structural and operation preflight precede deep
source replay. Every successful construction still reconstructs actual CT123 once;
caller receipts/snapshots never seed authority. Complete raw recovery, duplicate
history refusal, full-envelope replay and typed hidden-state sealing remain.

## Validation

Probe unchanged qualified native dual endpoints/Inbox guards before broad tests.
The first component test must traverse actual Context completion -> both mappings
-> possibly-dispatched publication -> protected Inbox attempts, retaining all
obligations and absent final receipts/owner heads/watermarks. Fail fast on this
complete chain before broader cases. Freeze seven component files before final
current and scoped no-Git32-method runs. Retain24 existing cases, adapting the
explicitly extended reception permission/budget; add8 reception/binding/guard/
attempt-bound/fault/ack-independence cases. No positive native mocks.

Cover unknown publication with real delivery, no-attempt/not_dispatched refusal,
ack without delivery, cross-route entry/consumer/bytes/Digest/purpose/interval
conflicts, independent destination guards/wrong writer/current fencing, duplicate
delivery/exact replay/count bounds, partial-route faults, raw recovery including
attempts, consume refusal in apply/history before invalid source replay, hidden
integrity and unchanged three obligations. Run original CT30 targeted3 cases for
publication/Inbox separation, attempt-before-final crash and delivery bindings,
with exact original fixtures and tools. Check accepted r28/original r27/source/tools
at launch, after child return and independently after each final root.

Check exact source/pins/export, paths/syntax/local links/whitespace, git diff --check
and candidate git show --check. Prior CT125 wrapper24 coverage is not reused as
proof of new ct126 behavior; unchanged upstream/native evidence has only its exact
scope. Main inspects all changes/assertions and actual exits. Both independent
exact-candidate reviews must close required findings before nonforce push and
HEAD/tracking/FETCH_HEAD/actual remote equality checks. Source changes invalidate
affected evidence. Material scope/input/verification changes update this plan first.

## Whitelist, stops and rollback

Only STATUS.md, plans/README.md, this plan,
plans/contract_foundation/CT126_REVIEW.md,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md;
spec/contract/candidates/completion_publication_v1/{run.py,pins.py,native_profile.py,
validate_completion.py,README.md,ENCODING.md,tests/test_completion.py}; and owned
untracked plans/contract_foundation/.checks/ct126-20261023*/.
Keep qualified native_profile.py byte-identical unless this plan is revised first.
Preserve CT30/CT121/CT122/CT123/other source and locks, Blueprint, tools, AGENTS,
configuration, credentials, user work and all earlier scratch.

Stop affected work on authority/input/source/tool drift, native qualification
changes, guard/owner bypass, unchecked consume access, fabricated real owner
successor/settlement, lost obligation, invalid evidence, open required finding or
uncontrolled effect. Preserve reviewable diff and record restoration conditions.
Rollback uses an explicit new commit/indexed slice, never shared-history rewriting.

## Deviations and remaining risks

No scope deviation occurred. No final Inbox receipt/owner watermark, Execution work or
BP04 use/orphan settlement, original merge-to-Outbox atomicity/recovery scanner,
real credentials/transport/write/physical holder authentication/fence acknowledgement,
global latestness/durable concurrency, complete pause or higher maturity is delivered.
Normalized source/bridge/delivery/guard assertions remain protected serial fixture
premises. Source implementation, validation and necessary independent source reviews are
closed. Final report-candidate review checks unchanged tested source and evidence;
actual authorized Git delivery/ref equality is separate.

## Results and successor boundary

Final complete current and scoped no-Git runs passed32/32 each with actual
child/launcher/coordinator exit0. The first method traversed real Context source,
both mappings/possibly-dispatched publication and protected Inbox attempts while
retaining three obligations and absent final owner heads/receipts/watermarks.
Launch/after-child guards and independent final checks passed accepted r28,
original r27, exact source and admitted tools on both roots. Seven component files
remained frozen;60 upstream pin values and105 export files were checked. The
registration qualification and pin file themselves retain their original bytes.

The32 methods comprise24 prior cases adapted to intentionally extended reception
permission/history capacity, plus8 new dual reception, causal eligibility,
delivery binding, destination guards/fencing/writer isolation, duplicate/count/
exact replay, fault/partial reception, late/conflicting ack independence and
ack-without-delivery cases. Complete recovery includes Inbox attempts and rejects
duplicate history. Valid consume envelopes are rejected both in apply and before
deep restoration of an invalid source. No positive native mocks are used.

Qualified-native dual Inbox probe passed within registration/reception scope;
it alone was not Context-source proof. Original CT30 targeted3/3 passed with exact
original fixtures and admitted tools before/after: publication/Inbox separation,
attempt-before-final crash and delivery interval/consumer binding. Earlier CT125
wrapper24 results are not coverage of changed ct126 behavior. No fresh old full
suite or final owner settlement is claimed.

Main inspected all changed code,32 test methods and their assertions, and the final combination. Source/
pin/export/path/syntax/local-link/whitespace checks, git diff --check and source
candidate git show --check passed. Both uninvolved exact-source reviews returned
P1/P2/P3=0/0/0, zero writes and ended commands; source findings remaining0.
Only five reports close after source freeze. Final report-candidate review checks
unchanged tested source/evidence; actual authorized remote equality is separate.

Next independently plan a real completion-settlement operation on one existing
owner, binding exact completion/admission/command/current state and permitted
source consumption. Its final Inbox receipt, actual authoritative successor and
watermark must commit atomically. The other owner's outstanding obligation and
allocation orphan cleanup stay distinct; neither follows from reception. Source
Outbox/recovery, physical authentication/fencing, complete pause and higher
maturity remain open under the protected serial fixture assumptions.
