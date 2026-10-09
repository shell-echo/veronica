# Usage correction, reversal and late originals

CT19 encodes accepted r27 F04.2 as an **unissued partial Contract candidate**.
It replays the exact CT18 model and its actual authorization chain, then appends
governed corrections, bounded reversals or reopened late originals. It performs
no live accounting, Settlement issuance, Provider call or commercial side effect.

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/usage_adjustment_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/usage_adjustment_v1/run.py tests
```

The launcher checks the admitted tools before/after execution, the whole accepted
r27 package, exact source projections and pinned CT18 code/schema/launcher; CT18
recursively checks its existing upstream inputs. No dependency or environment is
added. All earlier candidates remain unchanged.

Only Usage Accounting Authority issues an allowed adjustment or late recognition.
BP04 applies its exact immutable Entry, claim and causal watermark atomically.
Settlement closure/reopen inputs remain separately owned and synthetic. Unknown
application never authorizes a replacement decision, duplicate Entry or zero.

This profile uses one exact unit/scale per occurrence, roots adjustments in the
original Entry, and keeps nonnegative bounded net chain quantities. It does not
prove live authentication, complete external knowledge, durable concurrency,
general ledger behavior, commercial balances, full Contract or Application.

See [encoding](ENCODING.md), [plan](../../../../plans/CT19_USAGE_CORRECTION_REVERSAL_AND_LATE_ORIGINALS.md),
[review](../../../../plans/contract_foundation/CT19_REVIEW.md) and
[tool admission](../../../../tools/contract/README.md).
