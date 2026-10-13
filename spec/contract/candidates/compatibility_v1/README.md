# CT54 Compatibility and invalidation candidate

Finite F11.2 content and current-consumption oracle under accepted r27.
The [plan](../../../../plans/CT54_COMPATIBILITY_AND_INVALIDATION.md) and
[encoding](ENCODING.md) define scope and protected premises.

Run with the existing admitted offline tools:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/compatibility_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/compatibility_v1/run.py tests
```

Fixtures run the lightweight predicate suite. Tests also construct one physical
CT49/CT51/CT52 nine-Gate composition, issue and consume the actual CT53 freeze
model and test revocation. Synthetic policy, issuer, current-source and original
assessment services remain protected test premises. The expensive composition
does not execute a real platform Gate or demonstrate Application readiness.

No download, feasibility rerun, external side effect, actual freeze, public
activation, formal admission, authorization or production permission occurs.
The declared r27 public target set remains empty. F11.3, full Contract composition
and Application remain separate work.
