# CT26 finite content-safety candidate

Unissued partial Contract candidate under accepted r27 member07 and
ADR-BP03R3-001-R1. This bounded offline reference model issues immutable
`satisfied`, `denied`, or `unresolved` ContentSafetyDecision revisions. It is not
a detector, parser, execution engine, platform Gate or Application.

Actual CT07 validators check exact Context/source/role/precedence structure.
The directed adapter then requires current safety before actual CT22 handling
and CT15 final authorization/consumption. It emits only a fixture execution
reference. Content cannot supply missing authority or become execution intent.

[Encoding and limits](ENCODING.md), [plan](../../../../plans/CT26_CONTENT_SAFETY.md),
[review](../../../../plans/contract_foundation/CT26_REVIEW.md).

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/content_safety_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/content_safety_v1/run.py tests
```

The launcher verifies the admitted native Darwin arm64 runtime/dependencies and
accepted r27 package before executing. A no-Git export may use `--tool-root`
pointing to the already admitted tool directory. No environment is copied or
installed; no network, services, real content processing or feasibility reruns occur.
