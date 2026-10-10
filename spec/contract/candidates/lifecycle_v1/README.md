# Retention, hold and deletion — unissued partial candidate

CT24 implements a bounded F05.3 profile under accepted r27 member06 and
ADR-BP03R2-003-R2. See the indexed [plan](../../../../plans/CT24_RETENTION_HOLD_AND_DELETION.md).
This is a partial Contract artifact, not a complete Contract, Application or
production deletion mechanism.

Lifecycle owns separate immutable policy, hold, retention, semantic deletion and
completion chains. A deletion request grants nothing. One shared expected-current
cut serializes hold/deletion updates while preserving each chain's identity.
Every decision binds the exact protected context, copy inventory, classifications,
policy-permitted minimum causal fields and integrity assessment. Release and
no-retention alone cannot authorize deletion.

The deletion adapter requires an owned current authorized semantic decision before
actual CT23 privacy -> CT22 handling -> CT15 authorization/consumption. This finite
path supports same-Principal technical writes. Its execution reference is a fixture
consumption receipt. BP04 must separately supply exact physical observations for
every copy before Lifecycle may issue completion. Partial or unknown inventories,
recoverable backups, shared cryptographic keys and unconverged restoration never
complete. A restore fixture rechecks the current completed disposition and its
replay before reporting a fence; it grants no visibility.

Protected input authenticity, inventory completeness/currentness, policy authority
and causal-integrity assessment are explicit premises. Payload, metadata, digest
and key sources have independent classification refs and are explicitly covered by
the selected retention disposition. Different policies/cuts require distinct
contexts/decisions. No identity or proof is automatically retained forever. The
synthetic journal models causal evidence; it is not a business retention store.
No real object, key, backup or source state is deleted or restored.

Successful transactions preserve anti-rollback knowledge. A rejected consumer does
not commit newly supplied source knowledge; callers must still supply complete,
monotonic current inputs from their owners, including after failure. This inherited
finite boundary does not prove durable freshness or distributed atomicity. Every
external grant flag is false, including physical deletion and restored visibility.

Use the admitted native Apple Silicon environment:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/lifecycle_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/lifecycle_v1/run.py tests
```

The launcher verifies accepted r27 and locked native tool bytes, offline and without
Git. Detached source exports use `--tool-root` pointing to the verified tool tree;
never copy the environment. See [encoding](ENCODING.md) for the finite boundaries.
