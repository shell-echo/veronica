# CT67 formal admission and current BP05 proof

Unissued finite explicit `ct67.formal-current-proof-v1` consumer. Actual CT45
subject/package/guard/transaction machinery issues the separate BP02 decision
only after actual CT51/CT52/CT53 current proof consumption. The original CT45
entry remains unchanged and unresolved at its unavailable-proof seam.

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/formal_admission_consumption_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/formal_admission_consumption_v1/run.py fixtures
```

No-Git exports pass `--tool-root` for the separately admitted original tool root;
no environment is copied. Core fixtures overlap the full tests. See
[encoding](ENCODING.md), [trace](TRACE.md),
[plan](../../../../plans/CT67_FORMAL_ADMISSION_CURRENT_PROOF_CONSUMPTION.md) and
[review](../../../../plans/contract_foundation/CT67_REVIEW.md).

Zero public targets remain exact. The inert package declares one explicitly
internal fixture surface and no public Profiles or dependencies; all Kernel and
applicable Module Gate obligations remain required.
No concrete product Module, real Gate/freeze/admission, lifecycle/operation grant,
formal activation set, complete Contract, Application or production is established.
