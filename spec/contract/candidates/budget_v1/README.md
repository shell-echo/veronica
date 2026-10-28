# Budget authorization and ledger — unissued partial candidate

CT20 encodes the accepted r27 F04.3 Budget boundary in a bounded offline oracle.
It does not issue a complete Contract or establish Application, Gate, production,
commercial balance, capacity or dispatch eligibility. The independent implementation
plan is [CT20](../../../../plans/CT20_BUDGET_AUTHORIZATION_AND_LEDGER.md).

`validate_budget.py` replays actual CT15 admission/authorization history through
byte-pinned CT18 infrastructure, then its own immutable journal. BP03R1 Budget
decides exact authorization, reserve/consume/release and corrections/reversals;
BP04 separately applies the accepted decision with Entry, claim, watermark,
application outcome and publication intent in one simulated atomic step.

An authorization reference alone cannot reserve Budget. Final-amount competitors
use account-wide expected-current checks; one allowed transition holds the account
until that same decision applies. Pending or unknown application never releases
the hold. Consumption needs governed quantity evidence; release needs governed
non-consumption proof. Every new BP04 attempt rechecks the original decision's
current inputs and deadline, including a retry after proven not-applied. Failed
checks retain observed knowledge without starting an attempt; already pending or
unknown attempts still converge their exact original effect. Dispatch, telemetry, capacity and commercial
entitlement do not supply either fact. Historical retries return the original
Entry and watermark even after later ledger growth.

The profile supports principal-scoped accounts with one exact dimension/unit,
direct fixed-scale quantities and append-only adjustment of original transition
Entries. Settlement status/reopen are protected inputs only; F04.4 must implement
their owner. CT15's protected Budget applicability predicate is not a CT20 Budget
authorization/reservation and is not generated from CT20 outputs. This finite
composition does not solve the complete owner integration protocol.

From the repository root, using the existing admitted Apple Silicon environment:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/budget_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/budget_v1/run.py tests
```

The launcher verifies native tool bytes and the exact accepted r27 package before
execution and checks tool bytes again afterward. No download, install, network or
Git object database is needed. A no-Git export may pass `--tool-root` pointing to
the verified real tool directory; do not copy virtual environments. Read
[ENCODING.md](ENCODING.md) for limits, currentness, arithmetic and failure rules.
