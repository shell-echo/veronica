# Initial allocation encoding and source limits

Private version is `ct119.workspace-allocation.v1`. The
[closed Schema](schemas/allocation.schema.json) reuses pinned CT117 key/ref/input
types and CT118 complete pending request/CT07 merge types. Native JCS/primitive
bounds and reference framing remain unchanged; no new generic validator is added.

Sources are the exact seven CT118 segments plus its one raw pending event.
Container/count checks precede independent native64KiB/depth/node/string preflight
for each of the eight segments. The BP04 journal contains precisely claim, plan
and at most one allocation event, separately preflighted. Owned state seals encode
each raw segment/event and other field separately; no large aggregate source,
expanded native limit or unbounded journal is accepted. Internal pending history
is a JSON list; constructor list/tuple journal inputs normalize before sealing.

The request has operation allocate-workspace-writer, idempotency, exact planned
expected ref, scope/pending/Resource/holder/holder-policy refs. The real pending
owner supplies all other immutable bounds, Run ownership, full merge and source
commitments. The existing BP04 key selects one lifecycle slot; a new holder,
command, Run or config cannot create another currentness namespace.

Distinct allocation and holder decisions use workspace-allocation-authorization
and workspace-holder-authorization record kinds and per-key identities. Both
bind issuer BP03-Authorization, owned key, complete command Digest, eight-entry
source basis, current and allowed. Holder decision additionally binds the full
pending request as bounds, a positive holder-credential ref and authenticated.
Wrong kinds/ids/Digests, denied markers or full-shape rehashed mismatches reject.
These protected records remain fixture inputs, not an implemented BP03 issuer.

The BP04 workspace-holder-binding record contains version/issuer/key, scope,
pending/planned source, full pending bounds, governed credential, holder-decision
ref, command/source commitments and exact lease generation/token1. The positive
workspace-write-lease contains those immutable bounds and complete merge, the
issued Binding ref, both independent decision refs and generation/token1. Binding
does not reference a future Lease/allocation hash; Lease references Binding.
The allocated workspace-resource-lifecycle record keeps its inherited identity,
advances ref revision/generation to2 and references exact planned previous,
pending, Lease and Binding, input locks/independent decisions/source/command,
publication and orphan_obligation=True. The entire package is one BP04 commit.

Result includes actual lifecycle, Lease, Binding and unsent publication records,
current/key/historical plus workspace_applied=False. lease_allocated and
holder_bound are true; every other declared grant remains false. Lifecycle
revision2, Lease generation/token1 and Run ownership1 are distinct quantities.
Allocation does not create an active assignment or a work/use admission.

The inherited claims table returns exact historical results after validating
sources and both current protected decisions. A renewed authorization input does
not rewrite the historical Binding/credential or issue another Lease. Cross-
operation idempotency reuse and second allocation reject. Original scope/plan
replay stays historical and cannot reset the allocated current. Full restoration
replays actual producers; precommit failure preserves planned current and
postcommit response loss retains all allocation facts/orphan obligation. Public
views, inputs and results are detached; typed seals detect numeric/boolean, raw
source, history/current/cache or hidden-field corruption.

No BP01 activation, operation permission, new work/use, actual merge, physical
writer/fence, global source authentication/currentness, completed pause or higher
maturity follows from this package. Future Context activation and owner-local
admissions must independently check their current predicates before any protected
effect. Reconciliation of an unactivated allocation remains a BP04 obligation.
