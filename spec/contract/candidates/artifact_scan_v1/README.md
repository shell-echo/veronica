# CT29 finite Artifact-scan candidate

Unissued partial Contract candidate under accepted r27 member07 and
ADR-BP03R3-004-R1. The independent Artifact Scan Authority issues immutable
`passed`, `failed` or `unresolved` for an exact ArtifactRevision, scan intent,
policy/rules/engine inputs, representation and complete content closure.

Real CT11 history and source validation establish owned Artifact identity, raw
content Digest/length and lineage. Scanner observations and upstream safety/data
predicates are explicitly protected finite inputs, not real engines or complete
owner composition. A scan pass creates no promotion, eligibility, authorization,
physical delivery or execution. No parser, extraction or scanner is run.

[Encoding and limits](ENCODING.md),
[plan](../../../../plans/CT29_ARTIFACT_SCAN_AND_DIRECTED_CHAIN.md),
[review](../../../../plans/contract_foundation/CT29_REVIEW.md).

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/artifact_scan_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/artifact_scan_v1/run.py tests
```

The isolated launcher checks the unchanged admitted native Darwin arm64 runtime
and complete accepted r27 package before execution, and tools afterward. A no-Git
export uses `--tool-root` with the existing admitted directory. No environment is
copied and no dependency acquisition, network action or feasibility rerun occurs.
