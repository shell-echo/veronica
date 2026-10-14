# CT58 adapter encoding and owner boundaries

## Immutable inputs and finite API

`pins.py` locks every file of the seven reused candidates, including their schemas
and tests. Strict r27 verification and the original source-projection checks bind
their authority. The supported launcher admits the existing locked runtime; there
is no download, network resolver or Git content dependency. Existing source bytes
are never rewritten. This proposed `ct58.execution-authority` surface is
`internal_governed`, unissued and consumed only by its own fixtures/tests.

`Model(execution_history, scope, actor, source_history, history=())` reconstructs the
fixed protected prior CT06 journal and CT14 source journal. Scope/actor are verified
against retained authenticated fixture lineage. Historical execution inputs retain
CT06's protected oracle premise; they are not proofs of live IAM or CT58 coverage.
Recovery replays the complete new journal against the same source inputs. The caller
cannot load arbitrary current heads or replace the source journal after construction.

New events have exactly one of these closed shapes:

- `authority`: `kind`, `owner`, `event`. Authorization owner events admit only
  workorder/run grant issuance or revocation; Approval events admit request, decide,
  reserve, release, revoke, authorize or intervene. Original owner envelope schemas
  and all unchanged policy/use/grant rules apply. External consumer/check commands
  cannot pre-seed a successful consumption replay.
- `transition`: `kind`, `execution`, `database`, `decision`, `command`, `now`.
  `execution` is a complete original CT06 envelope. The others select exact current
  CT16/CT15 input projections and owned decisions; pure convergence requires explicit
  null database/decision/command. Creation is outside this API.
- `audit`: `kind`, `id`, `application`, referencing one recorded B disposition.
  Both identities are nonempty NFC strings of at most 256 characters. It changes
  no execution state and cannot turn denial into success. Same audit identity /
  application replays without a new journal entry; changed content conflicts.

The internal consumer id is `ct58:consumer:` plus the execution idempotency identity;
upstream event identities cannot use that prefix. The original owner role encoding
(`BP04` for the CT15 consumption witness) remains a fixture encoding and does not
transfer BP01 execution ownership or imply physical dispatch.

## Execution projection and exact request binding

`AuthorizationSchemas` derives a new schema identifier
`urn:veronica:ct58:unissued:execution-authorization` from the pinned CT15 schema.
Only the `execution-workorder` and `execution-run` definitions change: their state
enums include the complete r27 phases, and each requires a closed CT06
`execution_source` reference. All other shape, size, type and offline-reference
constraints remain. Unknown and closed current targets cannot satisfy a grant chain.

CT15 grants retain exact immutable topology anchors; operations and CT16 commands
still bind those same anchor refs exactly. The adapter separately finds the one
current projection for the anchor's logical `(kind,id)`, revalidates revision
high-water, identity uniqueness and validity, and requires its source to equal the
actual owned CT06 current ref. Historical and current projection phases must equal
their exact CT06 source facts. WorkOrder/parent topology cannot change. Keeping an
anchor is not declaring its old state current, and grant validity is never renewed
by a newer execution projection. BP01 still checks expected-current, phase, tree,
ancestry, child responsibility, checkpoint and fencing through the original reducer.

The requested operation's target is the existing `resource` reference shape:
identity `ct58-transition:<execution-idempotency>`, revision `1`, Digest of the entire
canonical CT06 request. This covers actor/lineage, targets/peer, expected current,
result phases, control tuple and data. Ordinary continuation additionally binds
action to the exact CT06 operation, payload Digest to that request and purpose to
the acting run's immutable criteria. Spawn is authorized against its existing parent;
the proposed child remains in the bound request. A control's operation payload is
CT16's exact command payload (excluding authorization/subject backreferences), whose
resource binds that complete request. Command idempotency must equal application
idempotency. The CT06 control tuple is exactly the Digest of the original authority
ref plus canonical decimal string of the original integer sequence.

CT06's `authorization`, applicable `grant`, `control` and `intervention` predicates
must equal the adapter's exact source-ref/request-bound encoding and are checked
only after actual current owner consumption. A synthetic satisfied predicate alone
cannot enter A. Legacy CT06 stored grant refs remain provenance inputs, not a cached
authorization result; the current applicable grant is the actual CT15 owned parent
and its revalidated chain. Spawn's separate planned child-grant/accounting/criteria
contraction proofs remain explicit protected inputs, as do lawful handling,
Capability, ownership/fencing, accounting, criteria and reconciliation evidence.
This slice does not claim their complete producer-to-consumer joins.

## Operation classes and transactions

Continuation uses the real CT16→CT15 consume path, which rechecks current decision,
all grant ancestors, commercial sources, policy, predicates and Approval use.
Credential-required operations remain unresolved; this candidate releases no
material. Control uses the real CT16 command/current-authority/sequence/authorization
path. Intervention uses its actual current decision/rule/active grant check and
additionally binds that grant's execution target: `pause` may suspend, `revoke` may
request cancellation; reduce/isolate/quarantine do not implicitly become these
transitions. Intervention never grants continuation or a different target's control.
This finite mapping requires an exact Run grant for Run operations; a WorkOrder
grant maps only to that WorkOrder's cancellation. A matching root Run grant may
also request its WorkOrder cancellation through the original CT06 root check.

BP03 issuance, including committed Approval use, is a separate event from BP01
application. At application the BP01 command-consumer seam and CT06 reducer are
staged together in the serial oracle. Only A retains the new control sequence and
execution successors. B retains no success publication, checkpoint/identity claim
or sequence, and never restores the previously consumed Approval use. Valid observed
adverse input revisions/identity conflicts persist across rejection and recovery;
omitting them later cannot restore a historical positive. Unexpected failures leave
the staged model uncommitted. This is not a cross-owner distributed transaction or
a durable crash/concurrency proof.
An invalid external authority record (including a bad Digest) produces unresolved
B without executing or accepting that record. Malformed execution envelopes and
resource-limit violations reject the whole event before any commit.
Decision kind/Digest, immutable decision identity and existing CT06 reference
bindings are checked before any BP03 failure can record B. B cannot retain a
malformed decision or rebind a prior denied decision for a subsequent audit.

Same execution identity and same request return the recorded historical disposition,
with `historical_replay=true` and `fixture_execution_applied=false`, without new
consumption or state. Changed request conflicts. Prior B remains B even if later
authority improves. A new decision/application is required. Pure convergence and
protective reduction need no fresh business continuation permission, but retain
their exact current BP01 decision and lawful evidence/handling predicates. Any real
cleanup/fencing/dispatch still needs its independently governed authorization.
The same rule covers already-committed protected CT06 source dispositions; these
are returned only as historical outcomes, never fresh CT58 authorization/application.
Authority and audit retries also retain their original outcomes without advancing
time or consuming journal capacity. A full journal rejects new events but can
still return exact historical outcomes.

## Limits

All original per-value, depth, owner-database and source-file limits remain.
The protected CT06 prior journal has at most 64 envelopes/4 MiB. The new journal
has at most 64 events/16 MiB; its nested owner segments each retain their original
separate bounded validation. Recovered state and returned results are detached.
The exclusive trusted code/source-writer premise remains; byte verification is
not an OS sandbox or live external source authentication.
