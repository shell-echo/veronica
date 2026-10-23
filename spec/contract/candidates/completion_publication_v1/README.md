# Context completion publication mapping

Private unissued reference profile under accepted
[r28](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0028/README.md),
members01/02/08/11. Reuses actual [CT123 Context source](../workspace_boundary_v1/README.md)
and unchanged [CT30 publication](../publication_v1/README.md); no copied message reducer.

`Model(source, config, bridge, contract_inputs(), history=())` accepts source exactly
`{source, inputs, history}` for the original Context owner. It actually restores the
complete source and requires consumed assignment/merged Workspace plus the original
completion and unsent intent. Receipts cannot seed this source. The independently
current normalized BP03 bridge binds native actor/lineage, exact completion and
source commitments to CT30 typed transport config and this profile inputs. A name
match is insufficient. Original per-action CT30 authorization, handling and technical
publication Lease remain independently required. The bridge and all transport
observations are protected fixture premises, not external authentication.

`prepare(destination)` returns exact mapping command fields for `execution`. `apply(envelope, fail_at=None)` accepts only native CT30 `commit`,
`publish`, `ack`, with before_commit/after_commit fault windows. Source stream owner
is BP01-Context; the single destination is explicitly BP01-Execution, with exact
route/ordering key/payload/idempotency.
Each native mapping owner-state and its Outbox commit atomically. This owner-state
is post-commit publication mapping knowledge, never a second Context assignment,
Execution state or BP04 resource decision. The original CT30 owner-role rules reject BP04-ResourceLifecycle as a stream
owner. BP04 destination adaptation remains a successor; no alias bypasses it.
Missing mapping remains explicit knowledge, recoverable from exact raw history.

The original CT123 merge/intent transaction precedes this mapping. This profile
does not retroactively make its thin intent a full transactional Outbox, promise
atomic source-Outbox delivery, or supply an automatic durable recovery scanner.
Already merged with the route unmapped retains the unsent intent and unknown
publication. That source-Outbox/recovery gap remains open alongside final Inbox.

`knowledge()`, `snapshot()` and `history()` are detached reference-model knowledge.
Per-attempt unknown/failed/success observations cannot substitute
for one another. Exact replay adds no event; changed envelopes conflict. Native
possibly-dispatched non-idempotent retry is blocked. Technical publication Lease
is distinct from the Workspace write Lease and physical fence acknowledgement.

Work/use obligations and original orphan fact stay unchanged. No receive/consume,
final Inbox, source watermark, semantic settlement, real physical delivery, new
Workspace write, physical fencing or higher Contract/Application/Gate maturity is
provided. Source histories/current decisions are complete protected serial fixture
cuts, without global latestness, durable concurrency or real identity verification.

```sh
tools/contract/.venv/bin/python -I -S -B spec/contract/candidates/completion_publication_v1/run.py tests
```

The launcher checks accepted r28, unchanged original r27 inputs and admitted tool
closure before/after. No new dependency. See [encoding](ENCODING.md) and
[indexed plan](../../../../plans/CT124_CONTEXT_COMPLETION_PUBLICATION.md).
