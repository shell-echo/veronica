# New parent Workspace binding — unissued finite candidate

CT92 owns one native CT07 fork and a fresh current-head read, then binds their
complete provenance to a new successful-required-child CT83 parent continuation.
The original CT58/CT06 successor commits that relationship through the existing
BP01 source_cuts predicate. Original result cut, wait proof and execution writer
are preserved. Old committed continuations cannot be backfilled.

This is protected, serial in-memory construction with supplied seed records and
normalized predicates. It proves a historical Workspace relationship, not real
authentication, a persistent owner registry, a full Context/source bundle or a
client read. All grants/current-observation flags remain false. Original CT08/61
still reject CT83 result cuts; other source dimensions remain unknown.

See [encoding](ENCODING.md), [plan](../../../../plans/CT92_PARENT_WORKSPACE_SOURCE_BINDING.md)
and [tests](tests/test_workspace_binding.py). Existing admitted tools only:

```sh
python3 -I -S -B spec/contract/candidates/parent_workspace_binding_v1/run.py smoke
python3 -I -S -B spec/contract/candidates/parent_workspace_binding_v1/run.py tests
```
