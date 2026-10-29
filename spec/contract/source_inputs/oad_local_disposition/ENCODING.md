# Finite local OAD journal encoding

Unissued internal candidate; exact accepted r31 input and boundaries are in
[README](README.md). The normalized wire-like values are bounded canonical JSON,
not SQLite rows. IDs, tags and limits below select this local representation;
they do not allocate new domain writers, types, services or public compatibility.

## Reference, command and cut

`Ref`: exact `OperationAuthorizationDecision` type, original
`BP03 Authorization Authority`, versioned identity (`space`, `namespace_owner`,
`local_identity`, opaque `revision`) and SHA-256 payload Digest. This validates a
reference declaration, not actual issuance, original payload contents, identity
registration or producer authentication. Fixed namespace labels grant no authority.

`Command`: encoding `veronica-oad-local-command-jcs-v1`, exact `context_digest`,
`action`, idempotency identity, independently expected full previous cut Digest,
target Ref, nullable successor Ref and reason. Supersede requires an exact successor;
other actions forbid one. Reasons are audit descriptions, not interpreted policies.
No command contains trusted/authenticated/current/authorized/Gate booleans.

`Cut`: encoding `veronica-oad-local-cut-jcs-v1`, original authority, context Digest
and all ordered events through this snapshot. An event contains its contiguous
local sequence, exact command, SHA-256 canonical command Digest and an unsent intent
bound to the SHA-256 canonical event base (sequence/command/request Digest). A
separate `expected_audit` obligation binds the same event base, names the original
`Audit Append Authority` as destination, and remains `pending`. It cannot be absent,
redirected, declared appended or rebound to another event. The local domain event
and this expected obligation are not an AuditRecord or its acknowledgment; actual
append/reconciliation is not implemented. The cut has no self-referential Digest field;
its Digest is computed from complete canonical bytes and independently expected.

Each command's expected previous cut must equal the canonical prefix Digest. The
first command compares against the explicit empty cut for this context; this is
local empty-history comparison, not a platform-wide OAD absence or Grant claim.
Sequence numbers order these local commits only. Revision strings are never sorted
or treated as a counter. Exact reference version/Digest bindings cannot change.

One target can have at most one explicit successor in this finite profile; no
successor may reuse a previously recorded exact reference. Same-logical revisions
must be linked explicitly, not registered as unrelated records. These constraints
reject competing/damaged histories; they do not select a universal BP03 identity or
upstream authorization algorithm. A late restriction of an old superseded Ref is
retained too. A requested unknown Ref remains unknown, never an absence proof.

Every object is closed under [local.schema.json](local.schema.json), UTF-8/NFC,
canonical JCS, duplicate-key rejection, finite exact integer domain and the existing
64KiB parsing limit. Full cuts have at most64 events and must also fit64KiB. A budget
failure occurs before storage changes. Booleans/integral floats are not sequence
integers. A caller cannot select a schema, checker, URI or Python path through JSON.

## Internal storage and independent inputs

The SQLite adapter uses an original-owner-assigned connection with explicit
transactions. Every transaction checks read-uncommitted is OFF, synchronous is FULL
or EXTRA, and the main journal mode preserves rollback. Disk stores accept DELETE,
TRUNCATE, PERSIST or WAL; MEMORY is only for ephemeral in-memory databases, and OFF
is always rejected. SQL explicitly names main tables. A new store requires an empty
database. Context/codec and internal
committed sequence/cut anchor are preserved with every event in one transaction;
the anchor is a storage integrity/comparison aid, not a Grant head or new Kernel fact.
Snapshots validate all stored events, idempotency bindings, publication intents,
expected-audit obligations and the anchor. Neither a prefix-only store nor a missing
publication/audit obligation is accepted as complete state.

For an exact retry, the original prefix is a historical receipt even if later
restrictions exist. `check_current` compares against the actual owner-local snapshot
in the same read transaction. The snapshot can become old immediately afterward.
Actual disclosure and effect ordering remain separate requirements.

The internal `read_current(exact_ref)` method accepts the existing closed Ref and
uses the same actual snapshot, full-history verification and disposition rules.
It fixes that input before accessing the transaction and returns just the existing
local disposition and cut Digest, without requiring or returning journal bytes.
No encoding/Schema, wire response or new outcome is added. The result is owner-
internal knowledge only; it is not a lawful minimal A proof or confirmation of
native OAD issuance. Independent trust, current read policy and reader/disclosure
admission must precede any external exposure, including the Digest or existence.

Independently expected context/cut/Ref cannot be derived as trusted facts from
the candidate. Digest equality is content integrity only. Fully rewriting the DB
and its anchor, source authentication, legitimate provisioning, policy/read admission,
lawful minimal disclosure, native OAD outcome and external-owner currentness remain
outside this local encoding. Full snapshots are not A/B disclosure representations.

There is no positive business permission result. Local result labels distinguish
unknown, known restriction, known successor and absence of local restriction
knowledge at the specified cut. They cannot substitute for one another, the native
`authorized`/`denied`/`unresolved` outcome, Handling, original input proofs or physical
fencing. No operation, publication delivery or actual protected read is performed.

## Private acquisition worklists

`source_plan.acquisition_order` adds no JSON/wire encoding or Schema. It accepts
only an exact plain dict of node labels to prerequisite tuples, plus nonempty
unique required and blocked tuples. Labels match `[a-z][a-z0-9-]*`, at most 64
ASCII characters. At most 64 graph nodes and 256 dependency edges are admitted
by this local candidate budget; input is never truncated. Every dependency must
be explicitly declared, reachable from required inputs, and outside the blocked
set. No unused node, duplicate edge/selection or implicit missing root is accepted.

The tuple result orders only this finite declared graph, with deterministic
label tie-breaking. It is not a source cut, dependency-completeness proof,
authenticated/current/allowed state, OAD outcome or lawful response. Empty
prerequisites declare a scheduling terminal only; they do not establish trust.
The helper cannot detect concealed edges, aliases or omitted real predicates.
An independent complete, query-applicable acquisition manifest and the real
governance/reader/source proofs remain unavailable; a caller's graph cannot
bootstrap them. There is no callback/fetch or positive A/B disclosure path.
