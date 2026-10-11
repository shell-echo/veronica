# Provider convergence candidate (CT34)

Unissued finite F07.5 candidate locked to accepted r27 member08 and
ADR-BP04-005-R1. It retains protected Provider observations, validates physical
receipt closure and owns bounded Provider migration results. These do not write
Artifact eligibility, dispatch outcomes, BP02 completion or BP01 recovery.

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/provider_convergence_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/provider_convergence_v1/run.py tests
```

No-Git validation uses `--tool-root` with the separately admitted original root;
no environment is copied. See [encoding](ENCODING.md),
[plan](../../../../plans/CT34_PROVIDER_OBSERVATIONS_DELIVERY_AND_MIGRATION.md) and
[review](../../../../plans/contract_foundation/CT34_REVIEW.md).
This is a finite in-memory oracle with actual CT32/CT11 directed seams, not a
network, storage, migration or recovery service, full Contract or Application.
