# CT52 Evidence and trust candidate

Finite, unissued F10.4 Contract candidate under accepted r27 member11 and
ADR-BP05-002-R1, with the BP03 boundaries recorded in the
[implementation plan](../../../../plans/CT52_EVIDENCE_AND_TRUST.md).
Read [ENCODING.md](ENCODING.md) for the verification and trust premises.

`validate_evidence.py` resolves actual ordered EvidenceManifest/Bundle closures,
authenticates producers with a policy-selected protected HMAC adapter, consumes
current BP03 handling and authorization, and projects separate checks into CT51.
`policy.py` owns only the serial EvidenceTrustPolicy lifecycle and fresh inspection.
`GateAdapter` requires current evidence again at CT51 issue, inspect and consume,
including predecessor frames. Bare historical CT51 projections remain protected
inputs to the older finite candidate; applications must not treat them as CT52
verification or bypass this adapter.

Run from the repository root on the already admitted Darwin arm64 tool environment:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/evidence_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/evidence_v1/run.py fixtures
```

For a source export without `.git`, pass `--tool-root` with the absolute, separately
verified original `tools/contract` location. The launcher verifies locked tools
before and after execution and checks accepted Blueprint bytes. No download,
installation, network, actual credential service or live Gate is involved.
Fixtures dispatch the same named tests and are not an additional independent test
population. Tests create and remove exclusively owned `ct52-*` temporary children.

All operational and maturity grants remain false. Synthetic keys, protected owner
inputs and an in-memory serial model do not prove real source facts, real trust
roots, full Contract passage, durable transactions, Application or production.
