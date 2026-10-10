# CT31 accounting application candidate

Finite, unissued F07.2 reference model for accepted r27 member08/member05 and
ADR-BP04-002-R1. See [encoding](ENCODING.md), [plan](../../../../plans/CT31_ACCOUNTING_DECISION_APPLICATION.md)
and [review](../../../../plans/contract_foundation/CT31_REVIEW.md).

This model composes the real CT18 Usage, CT19 Adjustment, CT20 Budget or CT21
Settlement application path with a common application record and Outbox. Each
model instance has one fixed owner cut; it does not merge four ledgers or issue
accounting decisions. No Blueprint, tool lock, dependency or earlier model changes.

Run from the repository with the admitted local tools:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/accounting_application_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/accounting_application_v1/run.py fixtures
```

No-Git exports pass `--tool-root` pointing to the admitted environment's original
tools/contract directory. The launcher checks the accepted Blueprint tuple and
pinned bootstrap/tool bytes before execution and rechecks tools afterward.

All records are synthetic protected fixture inputs and finite in-memory outputs.
Passing these tests proves neither production persistence/concurrency nor complete
Contract, authorization, delivery, commercial accounting or Application readiness.
