# CT27 finite interpretation-safety candidate

Unissued partial Contract candidate under accepted r27 member07 and
ADR-BP03R3-002-R1. Its independent authority issues immutable `allowed`, `denied`
or `unresolved` ContentInterpretationSafetyDecision revisions for one exact
subject, mode, interpretation intent and complete current input set.

This offline reference model covers mode separation, representations, bounded
content closure, protected inspection evidence, resource/scope ceilings and
acyclic prerequisites. The model_consume technical read adapter consumes actual
CT26 content safety, CT22 handling and CT15 authorization. Other modes supply
predicates only. No real interpretation, resource enforcement or dispatch occurs.

[Encoding and limits](ENCODING.md), [plan](../../../../plans/CT27_INTERPRETATION_SAFETY.md),
[review](../../../../plans/contract_foundation/CT27_REVIEW.md).

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/interpretation_safety_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/interpretation_safety_v1/run.py tests
```

The launcher verifies the admitted native Darwin arm64 environment, dependencies
and accepted r27 before execution. A no-Git export can use `--tool-root` pointing
to the existing admitted tool directory. No environment is copied or installed.
No dependency change, network, live content processing or feasibility rerun is needed.
