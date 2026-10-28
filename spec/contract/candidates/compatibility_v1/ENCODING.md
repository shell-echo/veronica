# CT54 encoding and consumption boundary

`veronica-ct54-compatibility-jcs-v1` uses admitted JCS, SHA-256 and offline closed
Draft202012 schemas. Records bind encoding, identity and payload. Identities are
explicit, sets are sorted and unique, time intervals are half-open, and no
numeric version, label, successful execution or Provider implies compatibility.
Input documents are bounded to 1 MiB; arrays and source cuts are bounded; a serial
consumer holds at most 1,024 source identities before requiring service handling.

## Content and authority

`support_policy` creates immutable content owned by the named Kernel baseline
authority. It is created before the Kernel, contains no Kernel/future Gate/freeze
reference, and therefore has no self-cycle. The Kernel's exact support reference
and Contract, upgrade, retirement, runtime and environment inputs must match.
Content construction authenticates no owner. A protected original owner service
must supply the policy and source cuts; callers cannot assert policy authority.

Each surface has separate identity, immutable revision, tier, error-policy input,
closed error behavior and explicit directional predecessor relations. All six
tiers are recognized as distinct commitments. Only conditional
`application_facing_stable` surfaces are consumable here. The accepted public
target set is zero, so even a syntactically named `public_extension_stable`
surface is rejected. Private persistence or experimental/internal/Adapter data
cannot enter this stable-support API. No actual business surface is registered
by a fixture.

First baseline requires an explicit first-baseline rule and an empty predecessor
set. Successor policies require exact predecessor coverage for every surface;
each relation binds its source revision, direction, compatibility decision,
migration/coexistence/rollback policies and complete affected-authority set.
Negative evolution, integrity, isolation and replacement remain required in both
modes. Any unknown or breaking relation blocks support even when the request
omits a predecessor. A breaking meaning/new public target returns upstream.

The finite CT51 compatibility mapping currently represents one exact predecessor
or an explicit first baseline. CT54 content can enumerate multiple predecessors,
but current Gate consumption rejects a set not exactly represented by that
mapping. Extending this executable boundary needs a separate indexed slice;
no implicit aggregation or compatibility claim is made.

## Protected assessments and current consumption

`assessment_projection` binds the full request Digest, scope, purpose, same-tick
obligation results and original Contract compatibility owner. It is a protected
source projection, not a policy engine or arbitrary caller input. Upgrade and
rollback requests include the original BP03 authorization and BP04 operation,
fencing, checkpoint and reconciliation facts; the trusted assessment service
verifies their exact meaning, owner, request/actor lineage, result and complete
affected-authority coverage. CT54 checks explicit normalized owner/role labels
and joins. These are CT54 projection encodings, not direct CT15/CT33/CT36 records.
It neither authenticates those services nor performs the operation. Missing,
stale, failed, unknown or partially reconciled operations cannot produce support.

`evaluate` is only a pure conditional predicate. Its `supported` string is not a
fresh-use token. `Consumer.consume` alone checks an actual CT53 Model at this tick,
its latest receipt and actual CT52 live evidence, the exact freeze decision and
Kernel, and the integrity-replayed CT51 compatibility mapping. Arbitrary stored
Gate/freeze metadata cannot substitute for those model instances. The adapter's
snapshot shape and CT53 cut implementation are byte-pinned internal reuse; they
are not a new public Application API.

Current cuts cover all current policy/request/assessment/freeze inputs and reject
wrong issuer, incomplete closure, same-serial equivocation, reference rebinding,
older revision or source serial, expired observations and clock rollback.
Historical predecessor Kernel/source revisions are deliberately excluded only
at their declared positions. Their exact content identity remains in the policy
and request; this permits multiple immutable revisions of one logical identity.
Current authorization/fencing/trust are independently required, so old bytes
never supply current permission.

Every unresolved assessment (including stale observation), expiry,
changed/revoked/missing current input or failure of actual freeze
consumption latches a conservative local stop. Negative required conditions or
failed/unknown operational convergence also require a new consumption context.
The local disposition retains Kernel/freeze identity and returns an
untransported `narrow-and-reconcile` requirement, never erased history, cleanup
proof or rewritten source facts. This local latch is not an owner revocation
decision. Recreating it cannot bypass CT53's current-head checks; unique owner
instances, persistent stop knowledge, authoritative current services and trusted
clock remain service premises. Re-freeze/upgrade/rollback need new exact baseline
and decision chains, while CT53 enforces no resurrection of invalidated freeze.

`policy_action` explicitly distinguishes `return-upstream` for breaking meaning
from ordinary `reject`/`block`. Breaking meaning also stops this consumer; owner
routing is declarative and does not perform publication or external work.
Unknown currentness always takes priority and reports `block`, even when the
immutable policy also contains a breaking relation.

An invalid request raises a bounded Contract rejection; noncurrent inputs produce
`unresolved`; complete negative compatibility produces `unsupported`. Within the
support window, deprecation is reported explicitly and does not itself end the
stated promise. There is no silent fallback, widening, migration dispatch, data
deletion, physical publication, or operational/production grant. All inherited
maturity flags remain false, including on a conditional positive result.
