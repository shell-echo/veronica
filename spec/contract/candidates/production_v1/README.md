# CT55 deployment and production candidate

Finite conditional F11.3 reference model under accepted r27. It consumes an
actual CT53 current Kernel freeze and CT52 ProductionReadinessGate with the exact
DeploymentQualification/Evaluation predecessors, physical CT49 subjects and CT50
deployment environment. CT48 current Evaluation consumption must match the
profile, full execution coverage, deployment, freeze, application/Contract,
qualification result, environment and formal set.

`Model` owns immutable independent ProductionApprovalDecision outcomes
`approved / denied / unresolved`, serial current-head CAS, exact idempotency,
bounded validity, accountable actor, scope/purpose, policy, traffic/resource caps,
rollback/incident owners and source high-water checks. Readiness alone cannot
create this decision. All public return values retain false operational-grant
flags. `approved` is conditional reference-model eligibility, never real traffic,
commercial authorization or BP03 per-operation permission.

Positive composition requires a protected original Deployment-owner assertion
that the exact deployment needs no Module, with an explicitly empty formal set owned, in this candidate encoding, by
`BP02 Formal Admission Authority`.
CT45/39/40 do not yet issue positive formal chains. Nonempty/unknown formal
closure remains unresolved; public target emptiness is not such an assertion.
Policy/current-source/identity/authentication/clock services remain protected
premises. This model does not implement those services or durable storage.

Run from the repository root with admitted tools:

```
/usr/bin/python3 -I -S -B spec/contract/candidates/production_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/production_v1/run.py tests
```

Fixtures are the lightweight unit subset; the full suite additionally constructs
one actual twelve-Gate finite chain (nine freeze Gates plus three deployment/
evaluation/readiness Gates), under synthetic protected owner services. No Git,
network, real deployment, old launcher or new dependency is used. For an exported
source tree, pass `--tool-root` pointing at the separately admitted environment.

See [encoding](ENCODING.md), [source catalogue](catalog.json), and the
[implementation plan](../../../../plans/CT55_DEPLOYMENT_AND_PRODUCTION.md).
