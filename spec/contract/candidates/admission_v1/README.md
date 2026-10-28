# Commercial projection and admission finite candidate

CT14 implements F03.1 from accepted r27 as an **unissued partial Contract
candidate**. Immutable commercial facts remain BusinessApplication-owned. BP03
creates exact verified Intent/Grant/GrantStatus snapshots and immutable admission
requests/decisions. Outcomes are `admitted`, `rejected`, `unresolved`.

BP03 does not create execution state. A separate BP01 fixture adapter revalidates
current admission and its sources, then calls the pinned CT06 atomic WorkOrder/root
creation transition. It preserves failed application idempotency, and consumes a
positive admission only on successful creation. Other BP01 predicates remain
protected synthetic inputs; full owner composition is not claimed.

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/admission_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/admission_v1/run.py tests
```

The offline launcher verifies complete accepted r27 and admitted tool bytes before
execution, then rechecks tool bytes. It pins the CT02 bootstrap, CT01 JSON/JCS,
CT02 lineage schemas, CT07 record helpers and CT06 execution code/schema. No new
dependency, external issuer, live policy engine, network, clock, credential or
service is involved. A timestamp, historical admission or capacity reservation
cannot establish current commercial authority. No operational or maturity grant
is issued, including after successful simulated creation.

See [encoding and limitations](ENCODING.md), [implementation plan](../../../../plans/CT14_BUSINESS_PROJECTION_AND_WORKORDER_ADMISSION.md),
[review](../../../../plans/contract_foundation/CT14_REVIEW.md) and [tool admission](../../../../tools/contract/README.md).

CT15 adds an optional `authorization_boundary` to commercial intent/grant source
payloads: exact action/target/source-cut/payload-Digest sets and max uses. The
field is included in source Digest and copied unchanged into verified snapshots.
Existing sources without this field retain admission behavior; they do not
supply the explicit dimensions required for later operation authorization.
