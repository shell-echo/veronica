# CT44 Restricted tests and qualification candidate

Unissued finite F08.6 Contract candidate over accepted r27 member09 and
ADR-BP02R3-003-R1. Test Admission and Compatibility Qualification use separate
owner journals. Actual CT39 package content and CT10/CT09 identity checks are reused.

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/test_qualification_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/test_qualification_v1/run.py fixtures
```

The isolated launcher verifies the admitted tools and accepted Blueprint package.
A byte-identical no-Git export can use `--tool-root` pointing at the original admitted
`tools/contract`; do not copy local environments.

Admission allows only a bounded synthetic test, followed by fresh independent BP03
operation authorization at the local use-intent boundary. Nothing executes here.
The accepted public target set is explicitly empty: per-Profile qualification cannot
be positive and no extension Witness rows, qualified candidate or public port are created.
Exploratory fixture reports do not prove real implementation independence.

[Encoding and limits](ENCODING.md), [schema](schemas/test_qualification.schema.json),
[authority excerpts](catalog.json), [plan](../../../../plans/CT44_RESTRICTED_TESTS_AND_QUALIFICATION.md).
Full Contract and Application remain unfinished.
