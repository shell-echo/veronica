# r36 Workspace merge admission references

`compare_admissions` compares a selected merge and three independently observed
premises. Every exact subject and cut must come from its corresponding owner.
Context supplies the active assignment and selected Lease binding. Execution
supplies an admitted work record for that assignment, merge and execution cut.
Resource Lifecycle supplies the admitted use for that work record, the original
assignment and the exact resource key, allocation, Lease and holder binding.
Each causal reference includes the selected subject and its original source cut.
Each observation binds the same merge, full lineage, actor, purpose, ownership,
current head expectation, contribution cuts, policy and request identity.
The fixture's identity spaces match the typed reference and lineage slots and
require canonical UTF-8 NFC text.

A failed comparison returns blocked or unresolved. Each owner's historical
admission and outstanding obligation are available to that owner's reconciliation.
The comparison returns no mutation grant. It accepts source state as a normalized
fixture premise. Actual issuer authentication, source resolution and action-time
checks of current assignment, applicable predicates and physical ordering require
the corresponding implementations and evidence.

`compare_history` checks a separately selected, exact historical read request
against an allowed fixture admission before calling the receipt reader. It
compares the returned Context source and cut, original merge and idempotency
identity, and the fixture digest of the result and its three causal references.
Replay returns the original committed receipt as historical knowledge. The
caller supplies the observation of current lawful read eligibility for each call.

## Scoped endpoint order

`compare_fence_coverage` compares the independently selected set of writable
endpoints for one Workspace and resource key with one installation per endpoint.
The selection lists acknowledgement sources in the same order as the endpoint
set. Each installation must match its own selected subject, cut, and position,
as well as the selected generation and token. The returned comparison is unresolved if a
required acknowledgement is missing, malformed, or duplicated.

`compare_action` reuses the three admission checks. The observed pending action
must match the selected endpoint, merge, and holder. Its position is compared
with that endpoint's installation under the same local observation cut.
The pending action must follow that installation and use its exact generation
and token. An equal position or an incomparable cut leaves the order unresolved.

`compare_prior_commit` compares a committed action with a later installation
inside the same endpoint cut. It checks the independent original admission
observations at their historical cuts and uses `compare_history` to check the
exact original Context receipt and its three causal sources. Other endpoint
acknowledgements are required to compare complete coverage. The earlier local
commit remains historical knowledge when another endpoint lacks an acknowledgement.

These comparisons use synthetic observations of each authority's evidence.
Physical enforcement, actual current evidence and recovery require the
corresponding implementations and tests.

## Merge action prerequisites

`compare_merge_action` starts with the admission and endpoint-order comparison.
It checks the separately selected final OAD and policy applicability observation
for that exact action. The fixtures carry each required predicate's subject and
source cut. The current policy applicability observation identifies the required
roles. The final OAD binds its original inputs, including the selected Handling
decision. An applicable CredentialGrant consumes that exact OAD and selected
Approval when required.

The Context inputs separately compare the expected head, complete ordered
contribution coverage and merge policy. The fixture digest of each cut binds
its source Workspace, governed head, lineage, visibility and provenance. Source
ClientApplication and Tenant must match the target lineage. A cross-Workspace
contribution requires a separate current Context compatibility source and
sharing.

## Handling coverage

The action comparison checks an independent Handling selection for the exact
merge request, destination Workspace, one representation, environment and
Handling policy. The selected contribution cuts define the coverage order in
this fixture. Each cut requires an ordered, nonempty sequence of classification
decisions with their original source cuts and selected class outputs. The
Handling request must match the selection and its digest must match the exact
Handling reference named by the final OAD. Each classification observation
must match the selected decision, source cut, outputs, representation and
pending endpoint action. Missing, stale and mismatched observations stop the
positive comparison.

The fixture takes the classification requirement and policy order from the
selection. Privacy, lifecycle, export, and applicable content-safety each
bind their selected rule, exact original decision and source cut. Each current
observation covers the same ordered classifications, representation,
destination, environment and action. The optional content-safety slot retains
its selected rule when it is explicitly inapplicable in the fixture.

The comparison checks the Handling body and outcome against its digest before
interpreting a denial. A complete, current, consistent denial blocks the
comparison. Incomplete or conflicting evidence yields an unresolved result.
Class registry lookup, classification evidence, original rule evaluation,
issuer authentication and protected reads require their corresponding sources.
The applicable content-safety observation uses an exact `ContentSafetyDecision`
reference and its native outcome. `satisfied` is positive. The decision digest
binds its identity, revision, selected scope and classification coverage, and
the exact privacy, lifecycle, and export decision references and their cuts.
For this fixture those three references are a `PrivacyBasisDecision`, a
`DataRetentionDecision`, and an `ExportEligibilityDecision`. Their observed
outcomes are normalized inputs. The decision digest also covers each
contribution's BP01 role, the instruction-precedence reference, issuance and
expiry. The separate evidence input compares the current BP01 bindings and
the single exact decision head at the selected Content Safety cut. The
fixture checks the pending action observation at or after issuance and before
expiry. Source authentication, actual clock and head resolution, lawful reads,
and the complete native payload require their corresponding implementations.

Supply `safety_reads` to exercise the protected source path. The pending
merge selects separate Context and Content Safety reads. Both chains must
pass reader, Handling, final authorization, and disclosure checks before any
source adapter call. Each authority signs its current admission checkpoint
and each successor binds the exact predecessor and its cut. Each signed
response binds its query, disclosure and cut, current admission checkpoint,
payload, and trust checkpoint. Admission and trust are read again before each disclosure
and before a positive result. Time ticks are nonnegative integers through
`2**63-1`. The test adapter and verifier exercise the protocol locally.

Set `require_context_disclosure=True` on `compare_merge_action` to require the
expanded BP01 representation for the profile with applicable Content Safety.
The Context read adapter receives a `ContextReadRequest`. Its merge command
names the ordered contribution cuts, and its target references name each role
and the instruction precedence. The adapter marshals the records resolved from
one BP01 query with `context_contribution_payload`. The signed envelope binds
the single disclosure cut and all returned records. The merge input checks the
selected contribution digests, including each source governed head, and the
response must match the canonical bytes of those same typed records and the
role and precedence observations. The existing Context comparison reuses
these typed records through exact equality with its observation. It separately
checks the current target head, coverage, policy, and applicable compatibility.
The Content Safety decision read retains its separately authorized query. Local
tests use separately supplied BP01 records and also compose with the SQLite
decision store. The target environment still requires its BP01 adapter, actual
read and trust configuration, and action-time evidence.

The expanded profile also requires the `ReadAccess.confirm_source` callback.
After both disclosures, each owner receives its own `SourceCheck` with a fresh
random challenge, the exact query and disclosure, the current admission
checkpoint, and the verified trust observation. It queries its current local
records and returns their payload digest and a proof over
`source_confirmation_message`. The comparison checks both proofs and
rechecks admission and trust around the confirmations. Each owner supplies
evidence for its own query snapshot. The actual mutation endpoint still
requires its action-time checks and fencing.

Supply `endpoint_access` with `require_context_disclosure=True` to check five
original observations after the merge prerequisites and expanded source checks.
`EndpointAccess` independently selects the exact Resource holder Binding source,
BP03 holder authentication policy, and endpoint with its verification material.
The Context owner confirms the assignment and its exact authentication policy.
The Execution and Resource owners confirm both
admissions. Resource also confirms the holder Binding for the exact Lease,
Run ownership, and endpoint scope. The selected endpoint confirms its own
installation and pending action, authenticated submitting holder, and applied
authentication policy. Each digest is signed against the selected action,
source, trust observation, and a distinct challenge. The tests supply
normalized source records and fixture verification materials. The original
credential and Binding lifecycle, native endpoint authentication, and physical
ordering remain requirements for actual execution.

`ContextSourceStore.read_payload` implements the local BP01 lookup inside an
already admitted CT546 read adapter. Construct the reader with the independently
selected merge scope, environment, endpoint, and SQLite file. Each read opens
a new read-only connection so an earlier cursor cannot supply a stale snapshot. An owner
fixture populates `bp01_context_current(binding, cut)` and
`bp01_context_records(binding, cut, payload)` in the same database. All three
fields are UTF-8 canonical JSON blobs using the existing compact sorted encoding.
The binding object has kind `workspace-context-source-v1` and fields `scope`,
`environment`, and `endpoint`. The cut object carries the SourceCut reference
fields and its envelope has kind `workspace-context-source-cut`. The cut's
digest is SHA-256 of the exact CT546 contribution payload.

The current slot and its matching observation are read together in one statement.
The adapter receives bytes only after matching the admitted cut, verifying
payload integrity and the query's ordered contribution and role references,
and checking the existing contribution digests and precedence. Each payload is
bounded to 131,072 bytes. The caller supplies the independently trusted database
path, read admission and signing. The local snapshot is evidence for
that read. The target environment still needs its BP01 source lifecycle and
the actual merge-boundary checks.

The Content Safety source adapter can resolve an exact committed head with
`ContentSafetyStore.read_head_payload`. The dedicated SQLite store binds one
decision identity and merge request. An atomic write checks absence or the
exact predecessor and commits the immutable event, request identity, and
current head. An exact retry returns the original historical receipt. The
read path checks the selected reference and source cut in one snapshot, along
with the selected environment and decision validity interval. The end-to-end
fixture uses this database read behind the CT543 admission and verification
callbacks. The source owner, trusted database selection, and deployment trust
configuration still require their corresponding verification.

The local fixture admits up to 128 events per key and 131,072 bytes per event.
At the event limit, the store can still read the valid current head and replay
an exact historical request. Subsequent revisions require capacity to be available.

## Context merge transaction

`ContextMergeStore` binds a dedicated SQLite file to one selected action and
one selected merge receipt. Initialization seeds the expected Workspace head
and the active assignment. `consume` locks the local write transaction before
checking the head, assignment, and full CT548/CT549 comparison. A successful
transaction stores the receipt, idempotency claim and publication intent and
updates the current head and assignment together. `revoke` serializes the
exact assignment predecessor against consumption. The `history` path opens
a read-only snapshot under the independent CT536 admission fixture and checks
the complete stored result before returning the selected receipt.

The caller supplies the trusted database path, preselected merge revision,
and the fixture observations. The transaction orders only the local Context
state. The native reducer, live source resolution, physical endpoint
fencing, and actual delivery of the publication intent require their
corresponding implementation and evidence.

Set `require_local_fence=True` when creating a Context merge fixture to bind
the file to the endpoint watermark profile. Reopen it with the same profile.
`install_fence` compares the selected local acknowledgement, exact persisted
predecessor, and increasing generation and order for the fixed scope, endpoint,
and cut. Missing acknowledgements from other endpoints do not prevent a local
installation. The constructor and installation premises come from fixture
configuration.

The installation and merge use the same SQLite write order. The merge requires
the exact local watermark before running the CT537, CT548, and CT549 checks.
A later local installation blocks a delayed older action, and an earlier
committed merge retains its original protected history. Scope-wide comparison
still requires each selected endpoint. The fixture tests a single local
transaction boundary. Actual independent endpoint order, authenticated
installation commands and effect enforcement require target-environment evidence.

## Completion settlement

`CompletionStore` consumes the committed Context completion through a protected
local snapshot. Bind each receiving owner to its selected obligation, admission,
and Context read request. Initialization takes the original outstanding
obligation and its admission as a separate owner fixture record, then stores it
for comparison with the settlement selection. The two routes bind their own
reader identity and read purpose. The Context reader checks the persisted merge
and publication intent before the recipient compares the original admission.

Execution and Resource Lifecycle each hold their own SQLite transaction. A
successful settlement records the obligation state, final Inbox receipt, source
watermark, and new publication intent together. An unavailable or mismatched
source leaves the obligation outstanding. An exact duplicate makes no second
write. A separate current fixture admission enables historical receipt reads.
Reopen with revised Handling and authorization references for the same local
reader and purpose to recover the same receipt under a new read admission.
An outstanding route also accepts newly selected Context read and settlement
decisions for the same persisted scope. Its final receipt retains the decisions
that actually authorized the successful settlement.

This slice uses a local pull of the original Context snapshot. Target-environment
authorization, protected publication and delivery, and actual domain lifecycle
convergence require their corresponding producers and evidence.

### Publication and Inbox attempts

`CompletionDeliveryStore` selects one authorized Context read, original
admission, destination, and consumer. It derives the expected message identity,
payload digest, and length from that exact scope. Its publication path resolves
the committed Context receipt and intent, checks the selected technical Lease
and protected transport observation, and appends an immutable attempt with its
Publication Reliability authorization.
Retain the selected journal identity in the fixture configuration and pass it
when reopening the writer. The route configuration independently selects the
journal location and identity. Each new publication reads the currently
selected Lease through the configured source callback.
After a possible dispatch, a new attempt requires an explicitly idempotent
route. The exact attempt remains replayable after a Lease change under its
applicable authorization and observation checks.

The Inbox path checks the recorded publication attempt, independently
verified delivery evidence, and Inbox Reliability write authorization.
A known non-dispatch cannot supply that delivery. Pass the selected journal's
read-only `inbox_reader()` at settlement initialization and the exact Inbox
attempt to `settle`. The receiver binds to that file and journal identity.
It persists the Inbox attempt digest and message identity
with the settlement. Its separately admitted final receipt remains available
from the consumer store after a cold restart using `delivery=None` for history
and the original stable read scope. Existing CT552 fixtures retain their
original profile and encoding.

Verifier callbacks consume fixture observations. Target-environment transport,
authentication, and backup restoration remain later verification boundaries. Journal identity detects
replacement by an independently initialized file. An older snapshot of the
same journal requires an authoritative restore checkpoint.

### Publication acknowledgement

`record_acknowledgement` appends a confirmed observation under the selected
Publication Reliability writer, exact original publication attempt, and the
configured verifier. Same-identity replay compares the stored observation.
`publication_knowledge` uses a distinct current read admission and reports
unknown for an unacknowledged attempt, or conflicting for incompatible
confirmed outcomes. Receipt knowledge and Inbox evidence have separate
verification paths. The local test writes exact message bytes to an
independent mailbox file and recovers a missing response from its saved bytes.
New publication rows retain the original Context read authorization for
independence checks after authority rotation. CT553 rows without that provenance
continue to support exact publication replay and Inbox settlement. The
acknowledgement and publication-knowledge entries require the original
Context-read provenance.

### Delivery journal recovery checkpoint

For a newly initialized journal, pass a `DeliveryCheckpointStore` backed by
a separate SQLite file as `checkpoint_store`. Retain its location and
initialization identity alongside the selected journal configuration for
reopening. The checkpoint binds the route and journal to the count and
digest of its sorted attempt records. Reuse requires an exact match. Each
append advances the checkpoint before the journal commits. If the journal
commit fails after that advance, subsequent operations report unresolved
until the journal and checkpoint match again. A receiver's already committed
final receipt remains available through its own history admission.

The local tests cover restoration of only the journal and failures at the two
commit boundaries. Recovery authorization, operation records, and simultaneous
restoration of both files remain open. Entries initialized without a checkpoint
continue to use the CT553/CT554 format.

### Committed Context Outbox entry

Initialize the Context store with an `OutboxRoute` for one exact Execution or
Resource endpoint. The `outbox_entry` helper derives the selected entry from
the merge receipt and route. Context consumption requires an exact, separately
supplied `OutboxAdmission`. The Context write commits the entry, receipt,
idempotency claim, consumed assignment, and Workspace head together.

Pass that entry as `outbox_entry` when initializing or reopening the delivery
journal. The publication message binds the entire entry. Recording a publication
attempt requires a separate Context read admission and the committed entry.
Settlement requires the matching Inbox evidence. The receiver retains a separate
admission for cold recovery of its committed final receipt. Both destination owners
have an isolated test. A complete two-destination publication plan and target
environment enforcement remains open.

### Two destinations for one Context commit

Initialize Context with `outbox_routes` containing one Execution route and one
Resource route, and a `verify_outbox_read` callback. `completion_outbox` orders the routes and derives one entry
with two destination-specific payloads. Supply their two `OutboxAdmission`
records in Execution, Resource order at consumption. Each delivery journal
selects its route's `OutboxEntry` and binds the complete committed entry in its
message identity. For `record_publication`, pass the exact `OutboxReadAdmission`
issued for that message identity by the configured read premise. Each receiver settles
against its own journal. A missing route stays outstanding while the other
can settle. The owner's separate history admission can recover its committed
receipt when the source or delivery journal is unavailable.

### Delivery observation comparison

`DeliveryObservationVerifier.verify` can supply the transport, acknowledgement,
and delivery callbacks. Configure the three independently selected source cuts
and a reader for the protected observation. The comparison checks the exact
reference, cut, action digest, and payload bytes. A local test passes each
route's payload through a child process into a separate SQLite file. One child
exits after committing the bytes, transport action digest, receipt identity,
observation time, and outcome. A separate read recovers those facts and verifies
acknowledgement and Inbox observations for the original attempt. The selected
source cuts are fixture inputs. Target-environment authentication, transport,
and recovery authorization remain open.

Run the finite tests from the repository root using the existing CPython 3.13
environment and default assertion mode.

```sh
mise exec python@3.13.16 -- python3.13 -I -S -B -c '
import sys
import unittest

sys.path.insert(0, "spec/contract/source_inputs")
suite = unittest.defaultTestLoader.loadTestsFromNames((
    "workspace_writer_r36.test_merge_admissions",
    "workspace_writer_r36.test_endpoint_order",
    "workspace_writer_r36.test_merge_preconditions",
    "workspace_writer_r36.test_safety_source_access",
    "workspace_writer_r36.test_content_safety_store",
    "workspace_writer_r36.test_context_disclosure",
    "workspace_writer_r36.test_context_source_store",
    "workspace_writer_r36.test_endpoint_authority",
    "workspace_writer_r36.test_context_merge_store",
    "workspace_writer_r36.test_completion_store",
    "workspace_writer_r36.test_completion_delivery",
    "workspace_writer_r36.test_publication_receipts",
    "workspace_writer_r36.test_delivery_checkpoint",
    "workspace_writer_r36.test_context_outbox",
    "workspace_writer_r36.test_outbox_destinations",
    "workspace_writer_r36.test_delivery_observations",
))
raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
'
```

[CT536](../../../../plans/CT536_R36_WORKSPACE_MERGE_ADMISSIONS.md) · [CT537](../../../../plans/CT537_R36_WORKSPACE_ENDPOINT_ORDER.md) · [CT538](../../../../plans/CT538_R36_WORKSPACE_MERGE_PRECONDITIONS.md) · [CT539](../../../../plans/CT539_R36_WORKSPACE_HANDLING_COVERAGE.md) · [CT540](../../../../plans/CT540_R36_WORKSPACE_HANDLING_PREDICATES.md) · [CT541](../../../../plans/CT541_R36_WORKSPACE_CONTENT_SAFETY.md) · [CT542](../../../../plans/CT542_R36_WORKSPACE_CONTENT_SAFETY_CURRENT.md)

[CT543](../../../../plans/CT543_R36_WORKSPACE_SAFETY_SOURCE_READS.md) · [CT544](../../../../plans/CT544_R36_WORKSPACE_SAFETY_DECISION_HISTORY.md)

[CT546](../../../../plans/CT546_R36_WORKSPACE_CONTEXT_DISCLOSURE.md)

[CT547](../../../../plans/CT547_R36_WORKSPACE_CONTEXT_SOURCE_STORE.md)

[CT548](../../../../plans/CT548_R36_WORKSPACE_SOURCE_CURRENT_RECHECK.md)

[CT549](../../../../plans/CT549_R36_WORKSPACE_ENDPOINT_AUTHORITY_CHECKS.md)

[CT550](../../../../plans/CT550_R36_WORKSPACE_CONTEXT_MERGE_COMMIT.md)

[CT551](../../../../plans/CT551_R36_WORKSPACE_LOCAL_FENCE_ORDER.md)

[CT552](../../../../plans/CT552_R36_WORKSPACE_COMPLETION_SETTLEMENT.md)

[CT553](../../../../plans/CT553_R36_WORKSPACE_DELIVERY_EVIDENCE.md)

[CT554](../../../../plans/CT554_R36_WORKSPACE_PUBLICATION_RECEIPTS.md)

[CT555](../../../../plans/CT555_R36_WORKSPACE_DELIVERY_CHECKPOINT.md)

[CT556](../../../../plans/CT556_R36_WORKSPACE_CONTEXT_OUTBOX.md)

[CT557](../../../../plans/CT557_R36_WORKSPACE_OUTBOX_DESTINATIONS.md)

[CT558](../../../../plans/CT558_R36_WORKSPACE_DELIVERY_OBSERVATIONS.md)
