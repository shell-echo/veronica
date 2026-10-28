# Capacity reservation candidate (CT35)

Unissued finite F07.6 candidate locked to accepted r27 member08 and
ADR-BP04-006-R1. Atomic multi-bucket admission and current reservation lifecycle
are separate from Budget, authorization, Lease, fencing and execution success.

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/capacity_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/capacity_v1/run.py fixtures
```

No-Git validation uses `--tool-root` with the separately admitted original tool
root; no environment is copied. See [encoding](ENCODING.md),
[plan](../../../../plans/CT35_CAPACITY_RESERVATION_AND_FAIRNESS.md) and
[review](../../../../plans/contract_foundation/CT35_REVIEW.md).
This is a finite in-memory oracle with actual CT34/CT11 directed consumption,
not a physical capacity service, distributed scheduler, full Contract or Application.
