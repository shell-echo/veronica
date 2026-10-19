# CT78 private root-result/current-source encoding

Original CT06/CT11/CT43 references and CT77 result/witness identity remain unchanged.
A CT78 WorkOrder witness is a private versioned BP01 value, not a new result kind
or public Kernel registration. It binds the exact owning execution base and CT78
input locks, current WorkOrder and closed-root refs, one-root tree cut/outcome,
immutable criteria, actor/scopes/invocation, original close application/request/
decision and full original result-source witness. The native closed-root record's
application/decision and applied successor prove this is an actually committed
root result, rather than a caller-supplied terminal projection.

The shared protected journal must contain a new source consume after that close.
Its native operation/completion and output must equal the original root bindings;
its full native journal commitment, command and consumption refs enter the witness.
Actual CT11 replay checks current Artifact/version/content and original Digest,
length, lineage and source payload. Native CT43 independently checks its fresh
semantic/physical/current guarded inputs; an old receipt or a reference-kind change
cannot replace these checks. Journal ordering is local owner ordering, not wall-
clock time, cross-owner atomicity or external latestness.

`ct78.workorder-results-proof.v1` domain-separates the mapped predicate identity,
committing the whole witness and exact close-request Digest. The body remains the
unchanged CT06 BP01 results predicate with its ordinary JCS body Digest. The caller
issues a separate full decision; both are compared exactly before native apply.
The witness refers to the existing root result, so there is no future WorkOrder
result/request Digest cycle or manufactured WorkOrder result alias.

The extension adds one WorkOrder event branch and constructor input lock while
retaining the pinned parent source/root reducers, detached staging/seal and shared
application map. Its complete view includes the new lock. Recovery dispatches
all source/root/WorkOrder events in order through the same derived model; no parent
snapshot or caller seal is imported. Native B dispositions stay B under their id.
Before-commit failure discards staged changes; after-commit loss replays the same
receipt, revision and publication. Adverse source history is independent of later
WorkOrder refusal. Late conflicts after closure cannot rewrite terminal history
or produce a new qualifying witness.

All parent/native budgets remain unchanged. Additional CT78 inputs are charged
inside the same aggregate input/journal budget and complete retained view/seal.
64 events, 2-MiB seed/event, 16-MiB aggregate encoded inputs/journal, depth 48,
100000 expanded nodes per value, 262144 characters per string and separate 8-MiB
retained-view/seal limits remain independent ceilings, not guaranteed capacity.
The original bounded prewalk counts all repeated occurrences and escaped UTF-8
before whole-value JCS allocation; native lower limits still apply. No observation,
proof or log is truncated or omitted. No resource limit, package or environment is
changed to make a positive pass.

The API accepts exact JSON Python primitives with explicit private shapes and
native Schema checks; witnesses are recomputed and compared type-exactly. It does
not parse untrusted text, offer persistent storage or claim public compatibility.
The process and protected owner inputs remain trusted. Source/path byte checks
require exclusive local ownership; they are not binary attestation or an OS sandbox.
