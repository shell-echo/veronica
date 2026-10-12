# CT42 Offering and deterministic selection candidate

Unissued finite F08.4 Contract candidate over accepted r27 member09 and
ADR-BP02R3-002-R1. Separate BP02 Offering and Selection owners govern immutable
Capability/Model offerings, tool operation capabilities, explicit selection policies,
deterministic eligible sequences and reselection. No actual Provider is routed or run.

The admitted offline launcher verifies tools and the accepted Blueprint package:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/offering_selection_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/offering_selection_v1/run.py fixtures
```

For a source export without Git or a local environment, pass `--tool-root` pointing
at the separately admitted original `tools/contract` directory. Do not copy a venv.

The model consumes actual pinned CT40 histories, which validate CT10/CT09 and the
package-based CT39 boundary where applicable. Protected bridge assertions remain
explicit synthetic premises for external authenticity/completeness/currentness,
BP03 authorization, BP01 Context and BP04 reconciliation. History replay alone
is not fresh authority. Positives are restricted synthetic tests only; no formal
admission, protocol compatibility, full Contract/Application or production claim.

[Encoding and limits](ENCODING.md), [schema](schemas/offering_selection.schema.json),
[authority excerpts](catalog.json), [plan](../../../../plans/CT42_OFFERINGS_AND_DETERMINISTIC_SELECTION.md).
