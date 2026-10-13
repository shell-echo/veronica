# CT49 typed subject content candidate

Finite unissued F10.1 Contract candidate for the nine accepted GateSubject branches.
See [encoding](ENCODING.md) and the [indexed plan](../../../../plans/CT49_TYPED_SUBJECT_CONTENT.md).
It resolves exact typed canonical content and its complete local file/dependency
closure before checking a protected current-source snapshot. Successful resolution
leaves applicability unresolved and every Gate, permission and maturity flag false.

Use the admitted environment, without downloading or installing anything:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/subject_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/subject_v1/run.py fixtures
```

For a no-Git relocated export, supply `--tool-root` pointing to the separately
admitted original `tools/contract`. Tests write only owned temporary fixture packages
and clean them after each case. No old environment or real package is executed.
