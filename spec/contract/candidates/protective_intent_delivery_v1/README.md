# Protective intent publication knowledge candidate

The [plan](../../../../plans/CT100_PROTECTIVE_INTENT_PUBLICATION_KNOWLEDGE.md)
governs this finite unissued profile. It reconstructs complete CT99 raw source and
its actual native Outbox, then transfers the complete CT30 owner to the sole
publication adapter. Only native `publish` and `ack` are admitted. There is no
new source commit, execution writer, Inbox or consuming owner.

Original independent authorization, handling, publication Lease/fencing and
protected transport/ack evidence remain required. Each exact event retry is
historical and grants nothing. The route has no external idempotency contract:
only not-dispatched observations allow another fresh guarded attempt. Unknown or
contradictory evidence retains native unknown knowledge. A receipt result cannot
prove physical delivery, consumer application, completed suspension or client
observation. Source Run/intent and CT99 protocol transactions remain distinct.

All sixteen raw source components, full material/mapping, entire mutable native
owner and own control persist in twenty fixed segments, bounded before copies or
JCS, within16MiB plus equal seals. Eight new events at most; native bounds remain
unchanged. Recovery uses full raw input and journals; views are detached. Source
owners are transient full validators, never selective persisted caches.

Run `python3 -I -S -B spec/contract/candidates/protective_intent_delivery_v1/run.py
tests` from the repository with existing admitted tools. Source/guards/observations
are protected premises in serial memory. No real sending, external authentication,
latestness, persistence, issued Contract, Application or platform Gate is claimed.
See [encoding](ENCODING.md) for private representation boundaries.
