# CT11 finite Artifact candidate

Unissued partial Contract candidate for accepted r27 F02.4. It separates Artifact
identity, exact immutable content revision, promotion, eligibility and physical
delivery. This offline reference model makes no real authorization or delivery.

From the repository root, with the already admitted local tools:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/artifact_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/artifact_v1/run.py tests
```

The launcher verifies the complete accepted r27 package and admitted tools before
execution, and tools again afterward. No install, network or Git database is used.
A no-Git copy includes r27, identity_v1, lineage_v1, context_v1, artifact_v1 and
the exact complete admitted tools with original caches and internal symlinks.

See [encoding](ENCODING.md), [plan](../../../../plans/CT11_ARTIFACT_IDENTITY_AND_ELIGIBILITY.md)
and [review](../../../../plans/contract_foundation/CT11_REVIEW.md).
The next domain slices are F02.5 Transformation and F02.6 Skill; complete Contract
composition, owner decisions and Application remain further work.
