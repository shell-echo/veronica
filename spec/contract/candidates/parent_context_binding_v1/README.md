# Issued Context bound to a new parent continuation — unissued finite candidate

CT95 consumes an actually issued CT94 Context under a fresh native current
decision, binds the exact Context/History/opaque attempt and complete source
commitments to one CT83 parent request, and lets original CT58/CT06 alone apply
the parent successor. Its source_cuts proof is committed in successor inputs;
the original CT83 result cut and wait proof remain unchanged.

The relationship belongs to this new continuation. It is not a CT32 dispatch
attempt or physical parent-attempt assignment, a retroactive old-commit binding,
a full Run/client observation, or a Contract/Gate/Application maturity claim.
All grants remain false. Source and execution native predicates remain independent.

See [encoding](ENCODING.md), [tests](tests/test_context_binding.py) and
[plan](../../../../plans/CT95_PARENT_CONTEXT_SOURCE_BINDING.md).
Existing admitted tools only:

```sh
python3 -I -S -B spec/contract/candidates/parent_context_binding_v1/run.py smoke
python3 -I -S -B spec/contract/candidates/parent_context_binding_v1/run.py tests
```
