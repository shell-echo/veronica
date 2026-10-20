# History cut issuance and guarded consumption — unissued finite candidate

CT93 fills the missing BP01 History issuer after one actual original CT08 append
on a protected empty branch. It derives the whole single turn and message from
the native branch, commits an immutable issuance/current slot and untransported
publication intent, then explicitly selects the original CT59/CT60 current
source/privacy/lifecycle/safety/Context consumer.

Original CT08 append issues message, turn and branch. The History row is a new
CT93 issuer output, never relabeled as an original CT08 output. Complete native
inputs and ordered events reconstruct the actual owners; original identity,
binding and replay state is checked at handoff. Supplied proposals and historical
receipts do not establish a new current consumption.

This is protected serial in-memory conformance. The Context and opaque attempt
remain supplied inputs; there is no parent Run assignment, real authentication,
durable publisher, client disclosure or Contract/Application maturity claim.
All grants remain false. See [encoding](ENCODING.md), [tests](tests/test_history_cut.py)
and the [plan](../../../../plans/CT93_HISTORY_CUT_ISSUANCE_AND_CONTEXT_SOURCE.md).

Existing admitted tools only:

```sh
python3 -I -S -B spec/contract/candidates/history_cut_issuance_v1/run.py smoke
python3 -I -S -B spec/contract/candidates/history_cut_issuance_v1/run.py tests
```
