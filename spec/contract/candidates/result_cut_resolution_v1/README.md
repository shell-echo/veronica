# Committed result-cut provenance — unissued finite candidate

CT91 reconstructs complete original CT83 inputs and resolves a cut only to an
actually committed A parent continuation, its original predecessor, child/result
and witness commitment. This is protected construction inspection, not a client
read, current source qualification, continuation or result-use permission.

The report explicitly marks the CT08 source-bundle mapping unavailable and all
execution/observation/grant flags false. CT83 result cuts cannot match original
CT08 bundle cut IDs. Actual result/Artifact provenance supplies no inferred
Context/History/Workspace null or missing lease/effects/provider mapping.
No original entry is modified or upgraded, no owner escapes and no writer is added.

See [encoding](ENCODING.md), [plan](../../../../plans/CT91_RESULT_CUT_PROVENANCE_RESOLUTION.md)
and [tests](tests/test_result_cut.py). Existing admitted tools only:

```sh
python3 -I -S -B spec/contract/candidates/result_cut_resolution_v1/run.py smoke
python3 -I -S -B spec/contract/candidates/result_cut_resolution_v1/run.py tests
```

Full Run observation, owner-qualified Context source mappings, CT87/88/89 full
integration, historical proof disclosure and full Contract/Application remain open.
