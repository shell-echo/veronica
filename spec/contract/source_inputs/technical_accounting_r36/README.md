# r36 BP03R1 Technical Usage, Budget, and Settlement Stores

This package models the three distinct BP03R1 logical accounting authorities
defined in accepted r36 `05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md` lines
1–324, each backed by its own SQLite store, fact identity namespace,
idempotency namespace, current watermark, and BP04 `Accounting Application
Executor` application authorization:

- `UsageLedgerStore` (`usage_store.py`): `PlatformTechnicalOperation`,
  `TechnicalUsageSourceObservation` (preserving conflicting observations
  without recognizing usage), `TechnicalUsageRecognitionDecision` (including
  reopen-gated `late_original` without fabricated predecessors), and
  append-only `TechnicalUsageAdjustmentDecision` (`correction` / `reversal`
  with strict causal head CAS and over-reversal rejection).
- `BudgetLedgerStore` (`budget_settlement_store.py`):
  `BudgetAuthorizationDecision`, `BudgetTransitionDecision` (`reserve`,
  `consume`, `release` where unknown dispatch/timeout strictly blocks release),
  and append-only `BudgetLedgerAdjustmentDecision`.
- `SettlementStore` (`budget_settlement_store.py`):
  `SettlementClosureDecision` (pending/unknown/unapplied/conflicting/open
  reservations block `closed` even after waiting-window expiry),
  `SettlementReopenDecision` (immutable successor preserving prior closure),
  `UsageFinalizationDecision` (separate from closure), and
  `NoUsageAttestationDecision` (separate from closure/finalization; rejects
  missing telemetry, Provider zero, empty query, timeout, waiting-window
  expiry, Audit text, and operator assertion).

All receipts and outbox publications keep `commercial_fact_mutated`,
`dispatch_authorized`, `capacity_modified`, and `billing_invoiced` false.

From `spec/contract/source_inputs`, run the tests with default optimization:

```sh
python3 -B -m unittest technical_accounting_r36.test_technical_accounting
```

[CT572](../../../../plans/CT572_R36_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md)
