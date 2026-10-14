# Actual Resource Lifecycle handoff and Provider migration (CT63)

Unissued finite single-resource producer profile extending CT33's fixed Binding
profile, and an explicit consumption seam into actual CT34/CT62/CT07. Original
candidates keep their bytes and are not automatically upgraded.

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/resource_handoff_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/resource_handoff_v1/run.py tests
```

No-Git runs use `--tool-root` pointing to the separately admitted original tool
root; no environment copy. Core fixture methods overlap the full suite.
See [encoding](ENCODING.md), [trace](TRACE.md),
[plan](../../../../plans/CT63_RESOURCE_HANDOFF_AND_PROVIDER_MIGRATION_CONSUMPTION.md),
[review](../../../../plans/contract_foundation/CT63_REVIEW.md).
No physical migration/cleanup/allocation, authenticated source issuance, global
fencing, distributed durability, BP01 continuation, full Contract or Application.
