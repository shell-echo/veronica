# Technical usage recognition and Entry application

CT18 encodes accepted r27 F04.1 as an **unissued partial Contract candidate**.
Technical-operation projection, registered source observation, recognition
decision, Entry, application state, idempotency claim and watermark are distinct.
It invokes no Provider, SDK, billing system, database or external service.

The actual CT15 model replays the authorization chain and evaluates its current
decision before an operation projection can be issued. Source registration does
not recognize usage. Only BP03R1 outcome `allowed` authorizes one original Entry;
only the BP04 application transition writes that exact Entry and its claim/watermark.
Unknown application remains quarantined until exact BP04 reconciliation of the
same decision. No retries replace semantic decisions or infer zero usage.

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/usage_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/usage_v1/run.py tests
```

The offline launcher checks admitted tool bytes before/after execution, the entire
accepted r27 package, source projections and pinned CT15 code/schema. No dependency
or new environment is introduced. Earlier candidates remain byte-identical.

This finite profile uses synthetic protected sources, principal actors, one exact
dimension/unit per operation occurrence and direct nonnegative scaled integer
quantities. It admits only CT15 operations without Approval/Credential requirements.
No real authentication, complete source knowledge, physical dispatch, durable
application, commercial balance, no-usage attestation or platform maturity is proven.

See [encoding](ENCODING.md), [plan](../../../../plans/CT18_TECHNICAL_USAGE_RECOGNITION_AND_APPLICATION.md),
[review](../../../../plans/contract_foundation/CT18_REVIEW.md) and
[tool admission](../../../../tools/contract/README.md).
