# Transformation finite Contract candidate

CT12 implements the F02.5 fixture boundary from accepted Blueprint r27. This is
an **unissued partial candidate**, not a full Contract, Application, semantic
quality evaluator or live execution service. All authorization, invocation,
eligibility, delivery and platform grants remain false.

The oracle binds logical operations to immutable revisions and exact sources,
targets, result semantics, order, omissions, declared lossiness, Capability
Port/Profile, Provider binding and current directed BP03 inputs. BP02 completion
decisions are separate immutable facts with `completed`, `failed`, `cancelled`
or `unresolved` outcomes. It consumes a BP04 normalized outcome; a callback,
timeout, stream close or delivery receipt cannot issue completion.

Run with the admitted local tools (no network or Git object database required):

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/transformation_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/transformation_v1/run.py tests
```

The launcher verifies the exact accepted r27 package and the admitted tool bytes
before execution, and checks tools again afterward. It reuses the reviewed CT02
launcher boundary. The model replays actual CT11 Artifact events and calls CT10
binding-use validation, preserving existing candidate bytes. Installation and
platform admission remain governed by [tool instructions](../../../../tools/contract/README.md).

See [encoding](ENCODING.md), [plan](../../../../plans/CT12_TRANSFORMATION_LIFECYCLE_AND_COMPLETION.md)
and [review record](../../../../plans/contract_foundation/CT12_REVIEW.md).
