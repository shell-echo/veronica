# Active encoding and current-source bounds

Private version is `ct120.workspace-active.v1`. The
[closed Schema](schemas/active.schema.json) reuses pinned CT117 refs/key, CT118
pending bounds/input/source types and CT07 complete merge type. Original native
JCS, primitive/ref tools and budgets remain unchanged.

Raw inputs contain7 original pending segments, one pending event, one allocation
event, one read, at most4 Execution and1 Workspace tail event: maximum15 bounded
segments. Exact shape/count checks precede each segment's native64KiB/depth/node/
string preflight and copies/reconstruction. The BP04 prefix matches the original
claim/plan canonical bytes. Complete Context history has pending plus at most
one active event. Internal lists normalize constructor list/tuple journal inputs;
state sealing serializes every segment/event and other field separately. There
is no unbounded journal, aggregate-source allowance or expanded native limit.

The current context is exactly execution/workspace/read. Execution tail requests
must actually apply in the existing root profile and preserve actor/lineage;
selected native progress/wait/suspend/resume/stop/WorkOrder restriction edges are
allowed as sources, not as activation permissions. Actual can-work and running/
ownership/purpose/fork-cut checks decide eligibility at the resulting current.
Workspace tail must actually merge under the selected scope. The fresh read's
full Workspace record/current sets match that actual owner, and native identity/
proof predicates apply. A fresh changed head still fails pending head equality.

Active request contains operation activate-workspace-writer, idempotency, exact
pending expected ref, owned allocation/Lease/holder-Binding refs, actual current
WorkOrder/Run/ownership and Workspace head. Distinct workspace-active-authorization
uses a per-key identity, positive revision and exact record Digest. Its payload is
BP03-Authorization issuer, key, complete command Digest, closed activation basis,
current and allowed. The basis has ten named Digests (seed/fork/claim/plan/create/
activate/merge/pending/allocation/read) plus bounded Execution/Workspace Digest
arrays. Neither a marker/Digest nor a process object authenticates these premises.

Active workspace-writer-assignment keeps the inherited pending identity, ref
revision/generation2, previous pending and identical immutable bounds, merge,
fork source, Workspace cut, original native Execution/merge Digests and source
basis. It adds CT120 input locks/pending inputs, exact allocation/Lease/Binding,
activation basis, actual current execution refs/ownership, native read Digest and
active command/authorization/publication. Originating Run revision2 remains in
bounds; current running progress may be revision3 with the same ownership1.
Record revision, assignment generation, Lease generation/token and Run ownership
remain distinct. This graph only references already issued facts.

Active/current, idempotency and not-sent publication commit in one Context step.
Result explicitly has workspace_applied=False and bp04_obligation_retained=True.
Only lease_allocated/holder_bound/writer_assigned/active_assignment are true;
all other declared grants remain false. Issuing active is not an operation or
work/use admission, logical Workspace authority transfer or physical fence.

Retry revalidates protected source/current/authorization then returns detached
historical knowledge. It cannot advance a second active, refresh another owner's
obligation or grant fresh use. Pending retry preserves active current/publication.
Changed command, second activation and cross-operation idempotency reject.
Restoration replays complete raw Context and BP04 journals, never output records
or cached heads. Before-commit failure retains pending; response loss after commit
retains active and publication. Public inputs/views/results are detached; typed
seals detect raw-source/history/current/cache drift and boolean/numeric aliases.

Complete protected serial histories and independently current BP03 decisions are
premises. No live/global source authentication/currentness, multi-owner atomicity,
general descendant profile, assignment revocation/consumption, BP04 reconciliation,
work/use admission, actual mutation/physical writer/fence, completed pause or
higher Contract/Application/Gate/production maturity is claimed. Later work
admission must recheck the exact active command and current execution restrictions;
cached active knowledge never bypasses that requirement.
