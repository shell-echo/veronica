# r36 approval-use allocation binding

`allocation.py` compares the exact Operation Authorization authority and
allocation before reservation or OAD issuance. The caller supplies a selected
lineage and operation, independently selected BP03 governance assignment, and
the observations applicable to the same boundary. Comparison requires one
matching current assignment. Missing, multiple, stale, or drifted assignments
give an unresolved or blocked result. The governance reference has a distinct
private role from OAD and reservation references issued by the same authority.

For finite approval, the original grant's selected binding retains its exact
authority and allocation. The reservation and the OAD separately match that
key and the original grant. The finite OAD also matches one exact reserved
reservation and its operation boundary. With an independently selected
non-finite branch, the OAD still uses the same key and carries no finite-use
binding. The compared inputs remain synthetic premises. Real governance,
complete grant authentication and immutable source binding, current read and
claim/consume transactions require their own proof.

A successful result supplies an internal comparison result with unresolved
true and usability and authorization false. Callers must establish capacity,
serial history, source ordering and their action preconditions independently.
Replay repeats the comparison under its supplied inputs.

```sh
mise exec python@3.13.16 -- python3.13 -I -S -B -c 'import sys, unittest; from pathlib import Path; base=Path("spec/contract/source_inputs/approval_use_r36").resolve(); sys.path.insert(0,str(base)); suite=unittest.defaultTestLoader.discover(str(base/"tests")); raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())'
```

[CT448](../../../../plans/CT448_R36_OAD_APPROVAL_USE_ALLOCATION_BINDING.md)

## Owner-local reservation commit

`ReservationStore` accepts an assigned SQLite connection and one selected
Operation Authorization key. The bounded profile stores up to 64 local
events and admits source bounds within the same limit. The caller supplies an
independently selected local history checkpoint, the exact request, matching
grant limit observations, and the allocation premises from CT448. An explicit
creation operation provisions a new empty fixture store. Reopening compares
the complete stored local cut with the latest checkpoint independently retained
by the caller. A live store also requires that history include its latest
observed checkpoint.

The idempotency claim covers allocation, request kind, lineage namespace, and
the full request identity. Grant, reservation, actor, operation, selected
governance revision, request payload Digest and expected watermark are
recorded in the command. Reservation checks compare the current state for
that grant. The journal cut covers recovery while each grant and reservation
has its own current slot. Successful local transactions commit the immutable
request and reservation, use-state, current slots, request disposition, and a
pending publication intent. Changes to a grant revision or limit require a
separate continuity decision.

An exact retry returns the historical result and intent. The read-only
`recover` operation verifies the complete current local cut and the original
command within one transaction. Historical recovery accepts the original grant
limit and original governance ref. New reservations separately require current
observations. Both operations return an unresolved, unusable receipt.
This profile models the reservation branch. Source authentication and grant
currentness proof, consume or release, actual publication, physical durability,
lawful reads and authorization require their independent evidence.

[CT449](../../../../plans/CT449_R36_APPROVAL_RESERVATION_LOCAL_COMMIT.md)

## Finite authorization and consumption

`consume` compares independently selected and observed authorization content,
including the exact OAD Ref and Digest, request namespace/identity, actor,
payload, policy, current input roles and source ordering for this finite
profile. Historical replay checks the canonical decision and consumed successor
before deriving state. The transaction checks
one reserved predecessor and the grant's current watermark. It stores the
authorized OAD, immutable consumed successor, updated use-state and current
slots, request disposition and pending publication. When the selected
authorization requires audit, the commit also retains a pending obligation to
the Audit Append Authority. Earlier reservation events use the same encoding.

`recover_consumption` verifies the independently selected local cut and returns
the immutable original disposition and obligations within one read transaction.
A recovery receipt carries no new use eligibility. Real source ordering,
authentication, release, actual publication, audit append and physical
durability require independent evidence.

[CT450](../../../../plans/CT450_R36_FINITE_OAD_LOCAL_CONSUMPTION.md)

## Explicit release

`release` requires independently selected and observed release content, the
same allocation, the exact reservation, and matching current watermarks. The
owner-local journal must show a still-reserved predecessor. A committed
authorized OAD or previous release closes that predecessor to new transitions.
The commit keeps a released successor, independent current slots, the updated
use-state, the original disposition, and a pending publication intent.

Only the outstanding reservation is returned to local availability. Each new
reservation still requires matching current grant observations. The original
release can be recovered against an independently selected local cut with
`recover_release`. Actual governance, source proofs, authorization, publication,
and physical durability require their separate evidence.

[CT451](../../../../plans/CT451_R36_APPROVAL_RELEASE_LOCAL_COMMIT.md)

## Nonpositive local dispositions

`record_nonpositive` records an exact denied or unresolved OAD against a
still-reserved finite-use input in the selected allocation. It checks the
independently selected outcome and private reason reference. This profile
requires an explicit audit applicability observation of false. The OAD shares
request and identity claims with the authorized OAD workflow and retains
its own local current reference and pending publication. The prior grant and
reservation watermarks remain available to the separate explicit release path.

`recover_nonpositive` requires the original inputs and independently selected
local cut. It returns the original historical disposition and obligation.
Real authorization evaluation, actual disclosure, other applicability branches,
external delivery and physical durability require their own validation.

[CT452](../../../../plans/CT452_R36_NONPOSITIVE_OAD_LOCAL_COMMIT.md)

## Authorization without finite approval

`record_standalone` compares the selected and observed decision under the same
Operation Authorization allocation and OAD request claim used by the other
issuance paths. The bounded profile requires an explicitly selected false
finite-approval observation, current policy and applicability observations, and
established source ordering. It records the exact authorized OAD, its own
current reference, the request disposition, and pending publication and
applicable expected-audit obligations. Grant and reservation use state keeps
its prior watermarks, including when the store starts with no use state.

`recover_standalone` compares the original command against an independently
selected local cut. Its historical receipt carries the original obligations
and remains unusable for dispatch. Other outcomes, own OAD restriction
changes, actual consumer checks, original source proof, publication delivery,
and physical durability remain open.

[CT453](../../../../plans/CT453_R36_OAD_WITHOUT_FINITE_APPROVAL.md)

## Nonpositive dispositions without finite approval

The same `record_standalone` and `recover_standalone` entry points also accept
`NonpositiveDecision`. The caller supplies independently selected and observed
decisions, with an exact current applicability observation, a selected
allocation, and a reason reference specific to `denied` or `unresolved`. This
profile requires explicit false for both finite approval and extra expected
audit. It commits the original disposition, its own OAD reference and pending
publication intent under the common OAD claim. Recovery returns the same
historical result and obligation. Policy evaluation, original proof and lawful
disclosure, restriction changes, and actual consumption have separate acceptance
conditions.

[CT454](../../../../plans/CT454_R36_STANDALONE_NONPOSITIVE_OAD.md)

## Owner-local OAD restriction

`restrict_oad` compares an independently selected command, current allocation
assignment, exact issued OAD and operation boundary, and that OAD's current
local watermark. One transaction records the restriction, request disposition,
pending publication and expected-audit obligation. `recover_restriction`
returns the historical receipt for the exact original command and local cut.

`read_oad_disposition` validates the complete committed local journal in one
read transaction. It reports the disposition for one exact Ref as of that
cut. The per-OAD watermark stays independent of unrelated issuance and use
state. Successor changes, actual effect consumption, lawful A/B disclosure,
and source authentication require separate proof.

[CT455](../../../../plans/CT455_R36_OAD_LOCAL_RESTRICTION.md)

## Owner-local OAD successor

`supersede_oad` records an independently selected relation between two exact
OADs already issued in the same allocation and operation boundary. This
bounded profile compares both local watermarks and requires the successor to
have been issued later. A successor with its own restriction or successor, or
one already bound to a predecessor, fails the comparison. The relation carries
its own request decision, pending publication and expected-audit obligation.

The predecessor reads as superseded when unrestricted. A prior restriction
remains visible. `recover_successor` returns the original historical receipt.
Each OAD retains its immutable issuance and original obligations. Source
authentication, lawful disclosure and actual dispatch require separate proof.

[CT457](../../../../plans/CT457_R36_OAD_LOCAL_SUCCESSOR.md)

## Local OAD consumption check

`check_oad_use` compares a proposed use to one checked SQLite read snapshot.
It requires the exact issued OAD, its operation boundary, actor and payload
Digest, an authorized outcome, and the absence of a local restriction or
supersession. It compares independently supplied expected and observed current
inputs and a source-order observation. The current input subjects must match the
exact revisions and order selected by the issued OAD.

Supply independently selected required input references through
`Use.required_current_subjects`. Each required reference must match a member of
the committed OAD's input sequence in full. The ordinary current observation
check still verifies that entire sequence. An empty tuple supports the earlier
bounded profiles that check only their committed inputs. The caller supplies
the applicable input selection, and fixture coverage includes a
DataHandlingDecision reference. This check covers the local composition.

If the selected or committed inputs include a `DataHandlingDecision`, this
profile requires exactly one matching, independently selected Handling reference.
Set `Use.handling_purpose` and supply `HandlingObservation` with the same current
input observation, operation boundary, actor, purpose, and payload Digest.
BP04 preparation compares the request purpose to the selected Handling purpose.
The expected and observed values must agree
and carry `allowed`. Missing selection, missing or conflicting observation, and
unknown outcomes leave the comparison unresolved. `denied` blocks local use.
The fixture caller selects the applicable original decision. The comparison uses
that selection and the inputs committed by the OAD.

The returned cut identifies the local snapshot. Results carry no effect
permission. A dispatch consumer still requires independently authenticated
original current inputs, lawful disclosure and ordering at its accepted effect
boundary. This profile performs no dispatch.

[CT458](../../../../plans/CT458_R36_OAD_LOCAL_CONSUMER_CHECK.md)
[CT528](../../../../plans/CT528_R36_OAD_HANDLING_OUTCOME.md)

## BP04 attempt preparation

`dispatch_preparation.LocalOADRegistry` composes the checked BP03 snapshot with
the finite BP04 capability invocation journal. Select `consumer.Use` and the
independent BP04 `AuthorityInputs` when constructing the registry. Pass the
expected and observed current inputs to `begin` or `apply` for each new
attempt. Its OAD, operation and actor reference strings are sorted compact JSON
of their complete typed values. Each lineage component uses the same encoding.
The payload Digest must also match the selected use.

For each new ordinary capability attempt, independently select the exact BP03
authorization policy in `Use.handling_policy`. The expected and observed
`HandlingApplicability` must bind the same use and current policy observation.
The selected policy must match the one committed by the OAD. A `required`
observation must name the same Handling reference independently selected for
the use. An `unresolved` observation, a missing selection, and an observation
that claims inapplicability all stop preparation. The fixture consumes supplied
observations and performs local comparisons. Real policy evaluation and source
authentication remain downstream validation work.

[CT529](../../../../plans/CT529_R36_OAD_HANDLING_APPLICABILITY.md)

Construct the registry with an independent `verify_source(owner, material,
message, proof)` and supply the read admission proofs for each new `begin`. The two fixture messages
commit the exact request, selected use, source ordering reference, and the
respective policy or Handling assertion in strict UTF-8. The verifier uses the BP03 owner for
applicability and the Data Handling Authority for Handling. Both results must be
`True`, and the local OAD cut must match after verification. Each coordinated
retry needs its own proofs. Exact history replay still returns the prior attempt.
The same registry rejects nested requests while the verifier runs.
The fixture verifier uses independently selected HMAC keys in tests.

[CT530](../../../../plans/CT530_R36_DISPATCH_SOURCE_PROOFS.md)

Pass `source_trust=(policy_binding, handling_binding)` at construction and
supply `read_trust(binding, now)` through a separate trusted adapter. Each
binding identifies the fixture governance record, original owner's verification
material, exact operation boundary and half-open validity interval. The adapter
supplies a current `TrustCut` for that binding at the request tick. Each proof
includes the corresponding cut and the verifier receives that binding's material.
The registry compares both trust observations after verification and then checks
the local OAD again. A rotated or revoked selection stops the new attempt. Actual
source admission, trusted clock and lawful read remain separate obligations.

[CT531](../../../../plans/CT531_R36_DISPATCH_SOURCE_TRUST.md)

Select a `ReadScope` independently and supply a `read_admission(request, now)`
adapter. Each request binds the selected reader, purpose, representation,
destination and environment to the exact observation target, operation boundary
and dispatch request digest. Each admission carries a current Lineage reader
observation, its own read Handling and final OAD, and the original owner's
disclosure observation. Each decision digest covers the exact read request,
outcome, and predecessor, and each current observation covers its decision and
the request tick. Both admissions must pass before a v4 source proof is
verified. The proof binds its corresponding admission, and the registry rereads
both admissions before recording the attempt. The app must provide authentic
admission evidence and enforce protected disclosure at the source.

[CT532](../../../../plans/CT532_R36_DISPATCH_SOURCE_READ_ADMISSION.md)

Select `admission_trust` independently for Lineage, the Data Handling
Authority and BP03, in that order. Pass two `AdmissionProofs` bundles in
`admission_proofs`, one for each read. Each bundle covers the reader, read Handling,
read OAD, and original owner's disclosure separately. The disclosure uses the
trust binding for that original owner. The registry verifies all eight proofs
using the selected current trust cuts before verifying the two source proofs.
It rereads the admission and source trust cuts before recording an attempt.
The tests use separate fixture HMAC keys and the same verification adapter.

[CT533](../../../../plans/CT533_R36_DISPATCH_READ_ATTESTATIONS.md)

Supply `read_source(request, disclosure, checkpoint)` to resolve each proof.
The registry checks both read admissions and current trust before each call.
The source adapter returns a `SourceResponse` containing the exact read request,
disclosure, trust checkpoint, payload bytes, and signature. The registry compares
the returned context and bytes against the selected current observation before
verification. Each retry performs fresh reads. History replay returns the original
attempt directly. The fixture uses local in-memory responses. The application
must enforce disclosure at each original source and revalidate the actual action.

[CT534](../../../../plans/CT534_R36_DISPATCH_SOURCE_DISCLOSURE.md)

The journal checks its original dispatch and retry premises before consulting
the local store. Missing observations, a changed selection, a blocked local
OAD or damaged history stop attempt creation and leave the request available
for later lawful processing. An exact previous request returns historical
knowledge with `attempt_created=False`. A new attempt, including a retry
allowed by bounded reconciliation, performs the check again.

The successful preparation records `possibly_dispatched/unknown` in the BP04
fixture. The BP03 read and the BP04 in-memory update have separate boundaries.
All effects remain false. The complete application payload mapping and actual
side-effect boundary require their own protected original inputs, lawful
read, currentness and ordering evidence.

Use the same test command above. When importing this composition directly,
include both `approval_use_r36` and `dispatch_r36` on the Python module path.
Use the `dispatch` module for the existing CT350 request and authority types.
[CT465](../../../../plans/CT465_R36_BP04_LOCAL_OAD_PREPARATION.md)
[CT527](../../../../plans/CT527_R36_OAD_REQUIRED_CURRENT_INPUTS.md)
