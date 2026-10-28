# Settlement — unissued partial candidate

CT21 encodes accepted r27 F04.4 in a bounded offline oracle. It implements distinct
scope inputs, closure requests/decisions, reopen, finalization and no-usage decisions,
with separate exact BP04 application. This is not a complete Contract, Application,
platform Gate, commercial settlement or production accounting system. The indexed
plan is [CT21](../../../../plans/CT21_SETTLEMENT_CLOSURE_REOPEN_AND_ATTESTATION.md).

Actual CT18→CT19 Usage and CT20 Budget histories are independently byte-pinned and
replayed on the same CT15 source/authorization bootstrap. Settlement checks current
accepted but unapplied original/adjustment decisions, pending/unknown applications,
Usage and Budget watermarks, Budget reservations and exact scope/dimension sets.
A protected joint reconciliation cut explicitly binds both histories. It is a
fixture trust input; independently replaying two histories does not create an
atomic snapshot or establish completeness of real collectors.

Closure cannot infer zero from missing sources, possibly dispatched operations,
waiting-window expiry or unknown application. No-usage additionally needs governed
absence under an applicable current policy and no Usage Entry or consumed Budget.
Provider zero, telemetry absence, timeout, empty query and operator assertion do
not attest. Finalization and no-usage are separate from closure and from each other.
They compete with reopen on a shared expected-current successor/hold.

After closure, only an applied `opened` reopen permits a strict accounting-history
successor import. Prefixes are immutable. Reopening preserves the closed predecessor;
new sources must be explicitly reconciled before another closure. The adapter checks
actual upstream journals but does not manufacture CT19/CT20 protected reopen inputs;
complete bidirectional owner composition remains future work. A late original with
no original Entry cannot become a correction. Explicit policy controls reopen after
finalization; neither later evidence nor BP04 rewrites the finalized fact.

Every new application attempt consumes exact current referenced inputs and deadline.
Pending/unknown attempts retain their semantic decision and converge through BP04
observations/reconciliation. Entry-like successor, claim, watermark, publication and
knowledge commit together in the serial oracle; this does not prove durable or
distributed transaction safety. All returned external grant flags remain false.

Using the existing admitted Apple Silicon environment, from the repository root:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/settlement_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/settlement_v1/run.py tests
```

The launcher verifies exact accepted r27 and tool bytes before/after execution.
No network/install or Git database is required. Detached exports may pass
`--tool-root` with the real verified tool directory; never copy virtual environments.
See [ENCODING.md](ENCODING.md) for finite-profile limits and trust assumptions.
