# Dispatch knowledge candidate (CT32)

Unissued finite Contract candidate for F07.3, locked to accepted r27 member08 and
ADR-BP04-003-R1. BP04 owns immutable attempts, disposition, normalized outcomes
and explicit dispatch reconciliation. Protected observations never become BP02
semantic completion or current authorization by themselves.

Run with the admitted Apple Silicon macOS toolchain:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/dispatch_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/dispatch_v1/run.py tests
```

`--tool-root` may select the separately admitted tool root in a no-Git export.
No environment is copied, dependency installed or network contacted.
See [encoding](ENCODING.md), [plan](../../../../plans/CT32_DISPATCH_KNOWLEDGE_AND_RECONCILIATION.md)
and [review](../../../../plans/contract_foundation/CT32_REVIEW.md).
This oracle proves finite in-memory behavior, not real dispatch, persistence,
concurrency, cryptographic source authenticity, complete Contract or Application.
