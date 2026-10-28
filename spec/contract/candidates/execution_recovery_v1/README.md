# Current recovery consumption and BP01 continuation (CT64)

Unissued finite explicit composition of actual CT63/CT62/CT07, actual CT58 current
authorization and native CT06 checkpoint-use/resume. The existing entries keep
their bytes; this version is selected explicitly.

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/execution_recovery_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/execution_recovery_v1/run.py tests
```

No-Git runs use --tool-root for the separately admitted original tool root; no
environment copy. Core fixture methods overlap the full suite.
See [encoding](ENCODING.md), [trace](TRACE.md),
[plan](../../../../plans/CT64_BP01_CONTINUATION_AND_CURRENT_RECOVERY_CONSUMPTION.md),
[review](../../../../plans/contract_foundation/CT64_REVIEW.md).
No physical dispatch, authenticated source issuance, durable backend/global fencing,
full Contract, platform Gate or Application is established.
