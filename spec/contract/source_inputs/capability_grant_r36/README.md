# r36 BP03 Two-Tier Capability Grant Store

`grant_store.py` models one BP03 `Authorization Authority` SQLite store bound
to a single BP03 grant-authority key `(scope, authority, lineage,
work_order_identity)` as defined in accepted r36
`04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md` lines 92–140 and 510–650:

- Enforces reduction-only contraction along
  `CommercialGrantSnapshot -> WorkOrderCapabilityGrant -> AgentRunCapabilityGrant`
  across capabilities, operations, targets (no empty wildcard), `max_uses`, and
  `[valid_from, valid_until)`.
- Serializes WorkOrder and Run grant slots (root + independent sibling slots)
  under one BP03 grant key with expected-absence / expected-current CAS and
  durable outbox publication intents.
- Revocation or narrowing of a parent does not rewrite child history; later
  derivation and `read_current_consumable` walk the current ancestor chain and
  commercial source status, failing closed on revocation, expiry, or parent
  revision drift while `recover` still permits lawful historical reads.
- All receipts and publications keep `execution_created`,
  `operation_dispatched`, `capacity_reserved`, `credential_minted`, and
  `commercial_fact_mutated` false.

From `spec/contract/source_inputs`, run the tests with default optimization:

```sh
python3 -B -m unittest capability_grant_r36.test_grant_store
```

[CT574](../../../../plans/CT574_R36_TWO_TIER_CAPABILITY_GRANT.md)
