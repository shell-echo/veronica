# r36 Dispatch Reliability knowledge composition

This finite model encodes the BP04 dispatch boundary from accepted r36 member08.
It consumes protected typed runtime/OAD/Credential/Lease inputs and records an
immutable attempt, protected observations, normalized dispatch knowledge, and an
explicit reconciliation successor.

`begin` records `possibly_dispatched/unknown` knowledge only. `observe` preserves
transport, Provider, and control evidence and derives `not_dispatched`,
`possibly_dispatched`, or `dispatched` knowledge. Conflicting or response-loss
evidence remains `unknown`. `reconcile` requires the exact current head and full
observation cut; only an explicit `safe_action='retry'` permits a later bounded
attempt.

The model performs no network call, Provider invocation, secret read, physical
fence/effect, semantic completion, durable transaction, or runtime/Gate action.
All such flags remain false, and the input authority/currentness values are
protected premises rather than authentication proof.

Run the admitted local launcher:

```sh
/usr/bin/python3 -I -S -B spec/contract/source_inputs/dispatch_r36/run.py --suite all
```

当前定向覆盖为 22 项；这些测试只验证有限知识模型的 typed relation 与 fail-closed
边界，不证明真实 Provider 调用或物理事务。

Late evidence invalidates outstanding retry grants. A new reconciliation consumes the full operation observation cut; old heads remain historical and pending_evidence blocks another attempt.
