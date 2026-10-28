# CT19 finite causal adjustment encoding

## Composition and protected inputs

`Model(source_history, authorization_history, usage_history, history)` first runs
the actual pinned CT18 replay, including CT15/CT14/CT02 checks. CT18 is a fixed cut;
the separate CT19 journal cannot edit its originals or mint ordinary originals.
The CT19 base Digest includes that cut. Recovery replays both histories without
Git or caller-supplied mutable heads. A Digest binds bytes, not authentication.

Closed Schema 2020-12 and admitted JCS encode typed exact references. The database
retains CT18 source records and nested authorization database. `register` reuses
CT18 source identity, version, duplicate and conflict checks. Projection and
ordinary recognition are not CT19 commands. The inherited principal-only profile,
explicit Provider tuple and no Approval/Credential-required operations still apply.

Additional synthetic protected inputs are:

- `adjustment-source`: governed correction source with exact authority, root
  target, current head, registered source set, scope, dimension, unit, signed delta
  or reversal magnitude, kind and source cut. Only active current input is usable.
- `settlement-closure`: Settlement-owned exact projection/scope/scope revision,
  prior usage watermark, outcome and reason. Only closed is a reopen predecessor.
- `settlement-reopen`: Settlement-owned exact closed predecessor and expected
  current, scope revision, Settlement status, new source set, prior watermark,
  policy reference, outcome, reason and idempotency. Only opened permits usage.

Unique current heads, source byte binding, high-water and semantic identity
conflict checks apply to every consumed protected input. Closure/reopen have
projection-scoped identity continuity. A previously observed closed status or
closure cannot be forgotten by omitting rows or changing status back to open.
This finite profile consumes a closed status plus a distinct reopen decision;
it does not implement the complete Settlement lifecycle or authenticate issuers.

## Decisions and causal chains

Every occurrence has at most one original root. `adjust` requires that exact
existing root, the exact current applied predecessor and current watermark. The
projection, actor, scope, occurrence, dimension, unit and scale must match. A
forward/missing/fabricated predecessor cannot resolve; a stale head cannot win.
All new links point to already applied Entries, so no cycle can be created.

`correction` takes a canonical nonzero signed integer coefficient; `reversal`
takes a strictly positive magnitude. Scale is 0 through 9 and exactly the original
unit scale; coefficients are at most 12 digits. Entry delta equals the correction
or the negative reversal magnitude. The chain's remaining applicable quantity is
the original plus its applied signed deltas. Over-reversal and a correction outside
the nonnegative 12-digit net profile reject. No float, negative zero, implicit unit
equivalence, conversion or aggregate/cross-occurrence arithmetic is accepted.
Targets other than the original root and broader signed-ledger policies are deferred.

The exact governed source binds all selected registered observations; they must
remain in the same projection/scope/occurrence/unit/source cut. Its explicit delta
can correct earlier observational quantities. This is not last-write-wins source
selection: raw observations alone cannot choose a delta. The current Usage authority
and exact request policy must also permit it, and operation commitment must be known.

`adjust` issues `usage-adjustment-decision`; `late-original` issues
`usage-recognition`. Both have allowed/denied/unresolved outcomes. Negative outcomes
produce no Entry or usage watermark and may gain an exact expected-decision
successor. Late recognition cannot bypass a CT18 denied/unresolved current decision: that
head is inherited, expected/previous bind it exactly, and the same recognition
identity advances by one revision. Its successor updates the original-recognition
head; an allowed successor also establishes the single original authorization.
An allowed decision reserves its occurrence until applied. A competing
decision fails even when the first is pending, unknown or proven not-applied; retry
continues the same allowed decision. The decision retains its full semantic binding,
policy, derived signed delta, predecessor decision and exact request event.

Adjustments in an initially open scope need no reopen. Closed knowledge requires
an exact opened reopen with its closed predecessor, scope revision, source set and
prior watermark. Denied, unresolved, expired, stale, wrong or conflicting reopen
inputs cannot produce allowed usage; they never change closure or usage watermarks.

## Late-original recognition

`late-original` requires no prior allowed original decision or Entry, including
an accepted but unapplied/unknown CT18 original. It always requires an exact opened
reopen, known commitment and the complete registered source set for the occurrence.
Each source must agree with the exact nonnegative quantity/unit. Missing/conflicting
sources remain unresolved. Quantity zero is not a no-usage attestation.

Its Entry kind is late-original, with no target or predecessor. If an Entry already
exists, the adjustment path must be used. Arrival timestamps never choose the kind.
After that late original applies it becomes the root of ordinary causal adjustments.
Settlement closure/reopen decisions are consumed as immutable protected inputs;
CT19 cannot issue them, erase closure, finalize usage or assert no usage.

## Exact application and recovery

BP04 application slots are per decision, while usage watermarks are per occurrence.
`begin-application` requires an exact CT19 allowed decision, expected application
and watermark. It records only an attempt and pending state. CT18 decisions cannot
be smuggled into this application path. Pending/unknown cannot begin a new attempt.
Only an absent or proven not-applied slot can begin a new attempt of the same decision.

`report-application(applied)` is the synchronous synthetic A-path commit point.
It atomically appends the exact signed Entry, application claim, causal watermark,
applied application and publication intent. Quantity, kind, predecessor, root,
sources and reopen references are derived only from the accepted decision. BP04
requests cannot edit them. The original and all earlier Entries remain unchanged.
The new watermark references the exact prior watermark; storage position is not
semantic order. The allowed occurrence reservation is released only in this commit.

Unknown requires `reconcile-application` binding the same decision, attempt,
application and original observation. Still-unknown remains quarantined; not-applied
permits same-decision retry; applied uses the same atomic Entry path. Reapplying
an already applied decision resolves to its historical Entry/claim/watermark even
after later chain growth, without adopting the newest watermark as its own result.

Same-owner/idempotency/same-payload replay validates the complete request and nested
input byte binding before returning a detached historical result. It does not consult
newer lineage/current state. Changed request or input bytes and payload conflicts
reject. New requests still perform all currentness and observed continuity checks.
BP03R1 and BP04 idempotency spaces remain separate. All operational/maturity flags
remain false.

Staging includes facts, root/head/net state, pending reservations, claims, observed
knowledge, replay state, publication and journal. A late failure leaves all unchanged.
Serial CAS/replay does not prove physical crash safety or distributed concurrency.
CT18 primitive/input limits remain: 64 own database rows/current refs, 512 KiB
envelope with nested CT15 256 KiB, eight sources/provenance refs, 64 CT19 events and
8 MiB journal plus separately bounded upstream histories. No schema network resolver,
raw payload, callback, hidden side effect or extra dependency is admitted.
