# History-backed Context revision — unissued finite candidate

CT94 derives one complete Context from the actual CT93 History producer, a
protected opaque attempt, precedence and target. The same proposed row constructs
the original safety bootstrap. Only a committed History and fresh actual
CT93/CT59/CT60/CT26/27/07 consumption can atomically issue that Context revision,
its current slot and an untransported/non-durable publication intent.

Later consumption requires another current native decision on the exact issued
row. Historical retry and failed reads grant nothing. This is protected serial
in-memory conformance, with no parent Run assignment or BP04 attempt issuer,
real target-selection producer, durable publisher or client release. All grants
remain false; original entries stay unchanged.

See [encoding](ENCODING.md), [tests](tests/test_context_revision.py) and
[plan](../../../../plans/CT94_CONTEXT_REVISION_ISSUANCE_FROM_HISTORY.md).
Existing admitted tools only:

```sh
python3 -I -S -B spec/contract/candidates/context_revision_issuance_v1/run.py smoke
python3 -I -S -B spec/contract/candidates/context_revision_issuance_v1/run.py tests
```
