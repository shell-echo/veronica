# Context completion publication and Inbox reception

Private unissued ct126 profile under accepted
[r28](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0028/README.md),
members01/02/08/11. The single existing completion mapper now serves both exact
admission owners and records protected Inbox attempts for both. This private
input/route/command revision replaces the earlier publication-only encoding;
no old private-format compatibility is supplied.

`Model(source, config, bridge, contract_inputs(), history=())` restores actual
[CT123 Context](../workspace_boundary_v1/README.md) from complete raw source, inputs
and history. Require real consumed/merged completion, original unsent intent,
active/work/use/command/Workspace and all three retained obligations. Caller rows,
receipts and snapshots cannot seed this authority. Independently current normalized
BP03 bridge joins source actor/lineage to the typed transport config/inputs; each
native publication action still requires independent auth/handling/technical Lease.
These are protected fixture premises, not authenticated network endpoints.

Original [CT30](../publication_v1/README.md) excludes BP04 guard owners from stream
registration. Its exact source and old callers stay unchanged. The isolated
[native profile](native_profile.py) checks the pinned original bytes, locates the
single exact constructor owner-role AST condition and specializes only that
condition to a fixed r28 registration policy. Restoring that condition must yield
the complete original AST. Schema, ROLE_MAP, all guards, protocol methods, retries,
Outbox, receipt, native integrity and reconstruction stay unchanged. This is a
qualified profile difference; original CT30 still rejects Resource registration.
The existing registration qualification is byte-identical in this slice.
No copied reducer, global patch, owner alias or suppressed guard exception.

Registration is exactly context(BP01-Context), execution(BP01-Execution),
resource(BP04-ResourceLifecycle), with two exact Context-originating routes/purposes.
Resource is destination-only; Publication/Inbox/other guard owners and aliases
remain ineligible. The isolated native class is a private primitive, not a generic
admitted Resource state API. Only this wrapper is delivered; its apply/history
boundaries allow commit/publish/ack/receive and reject consume before source replay.
No native generic consumer state is claimed as a real BP04 domain successor.

`prepare('execution'|'resource')` returns exact mapping fields. `apply(envelope,
fail_at=None)` reuses native transactions with before_commit/after_commit hooks.
Each mapping owner-state/Outbox is atomic; two destination mappings are independent.
Partial fanout, unknown/failed/conflicting per-attempt acknowledgement and missing
mapping remain visible. Historical exact envelopes add no operation; changed
payloads conflict, and possibly-dispatched non-idempotent retry remains blocked.
`knowledge()`, `history()` and `snapshot()` are detached knowledge. Technical
publication Lease is distinct from Workspace write Lease/fence.

`receive` requires an exact owned mapped entry with a known possibly-dispatched
publication attempt; not_dispatched-only history is ineligible. Independent
protected-delivery evidence and destination-stream guards are validated by the
unchanged native Inbox path. Acknowledgement success never replaces delivery;
unknown publication may coexist with a protected Inbox attempt. Each route has
at most two distinct attempts; exact complete-envelope replay adds none.
`knowledge()['routes'][destination]['inbox_attempts']` exposes their detached refs.
Before/after commit faults preserve whole attempts and partial dual reception.
Inbox Reliability records attempts only. Actual Execution work/BP04 use owners
still lack completion-settlement operations; native generic consume would write
a synthetic state and cannot substitute for those real owners. Final receipt,
owner successor and watermark remain absent; three obligations remain outstanding.

Original Context merge/intent and later mapping are separate transactions. No
original source-Outbox atomicity or automatic recovery scanner is delivered.
Transport success is not final Inbox, work/use/orphan settlement, physical delivery,
fencing, new Workspace permission or pause completion. No live transport/write,
durable concurrency, real credential/Run-process attribution, global latestness
or higher Contract/Application/Gate maturity. Three obligations remain outstanding.

```sh
tools/contract/.venv/bin/python -I -S -B spec/contract/candidates/completion_publication_v1/run.py tests
```

The launcher checks accepted r28/native r27 authority at launch and after the
child returns, as well as pinned sources and original admitted tools. No dependency
is added. See [encoding](ENCODING.md) and [plan](../../../../plans/CT126_COMPLETION_INBOX_RECEPTION.md).
