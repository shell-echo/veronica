# Consent and privacy — unissued partial candidate

CT23 implements a bounded F05.2 owner profile under accepted r27 member06 and
ADR-BP03R2-002-R2. See the indexed [plan](../../../../plans/CT23_CONSENT_AND_PRIVACY.md).
This is a partial Contract artifact, not legal compliance, complete Contract,
Application or production access control.

BusinessApplication consent sources remain protected external facts. Consent
Projection verifies exact source/current-cut claims and emits snapshots; it never
writes original consent. Privacy Access separately emits policy revisions, basis
decisions and action-specific Conversation/Memory decisions with immutable heads,
expected-current and idempotency. Verified withdrawal and allowed revocation create
lifecycle-evaluation obligations without writing lifecycle or BP01 state.

All five Conversation actions (read, append, branch, share, revoke) and five Memory
actions (store, retrieve, merge, reuse, export) bind exact owner, requesting actor,
purpose, source cut, representation and destination. Real CT22 classification refs
and outputs must completely cover the sources. Consent is one possible basis;
a different accepted profile basis must name its exact source authority/projection.
It does not inherit or silently lose applicability merely from consent withdrawal.

The same-Principal adapter feeds an owned current privacy decision into actual CT22
handling and CT15 authorization/consumption. The adapter keeps an immutable exact
binding and checks privacy again at each boundary. Same-Tenant cross-Principal
privacy predicates can be explicitly allowed, but the unchanged CT22 profile does
not supply their full handling/execution path. Protected BP01 contexts stand in for
source collection; no CT08 Conversation/Memory mutation is implemented here.

The profile assumes authentic complete protected source cuts, verification inputs,
accepted governing profiles and BP01 contexts. Serial in-memory staging, synthetic
actors and source observations do not establish live trust or durable transactions.
Every external grant flag is false, even when a fixture predicate is consumable.
Anti-rollback knowledge covers successfully committed observations. Failed consumers
do not remember newly supplied source cuts; callers must still obtain the complete
current cut from its protected owner. Replaying older database bytes after such a
failure is outside that premise and can reproduce an earlier fixture predicate.
Durable source freshness across failed attempts remains a full owner-integration
obligation, not a guarantee of this finite model.

Using the admitted native Apple Silicon environment:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/privacy_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/privacy_v1/run.py tests
```

The launcher checks accepted r27 and locked tool bytes, without network or Git.
Detached exports may use `--tool-root` with the real verified tool directory;
never copy an environment. [Encoding](ENCODING.md) states the finite boundaries.
