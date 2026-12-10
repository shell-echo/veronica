# r36 Artifact Scan Predicate and Eligibility Consumption Stores

This package models the two separate authorities defined in accepted r36
`07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md` lines 220–384:

- `ArtifactScanStore` (`BP03R3 Artifact Scan Authority`): records immutable
  `ArtifactScanDecision` (`passed`/`failed`/`unresolved`) under expected-absence
  / expected-current CAS per exact `ArtifactRevision` (`Ref` including
  `owner`/`identity`/`revision`/`digest`; this bounded C3 fixture maintains one
  active purpose head per `ArtifactRevision`). `passed` requires complete
  closure coverage, no unresolved region, no attestation mismatch, no timeout,
  and `valid_from <= issued_at < valid_until` (F5). `ArtifactScanRecord` carries
  a self-verifying digest binding `lineage`, `previous`, and `command`.
- `ArtifactEligibilityStore` (`BP02 Artifact Eligibility Authority`): consumes
  protected `ArtifactScanRecord` and BP03R2 `DataHandlingDecisionRecord` proofs
  together with BP03 `OperationAuthorizationDecision`. `eligible` enforces exact
  subject, content digest, byte length, representation, closure, purpose,
  policy/rule/profile, expiry, and lineage matching (F6/F8) so a source pass
  cannot be reused for transformed outputs or another Principal/Tenant/purpose.

From `spec/contract/source_inputs`, run the tests with default optimization:

```sh
python3 -B -m unittest artifact_eligibility_r36.test_eligibility_store
```

[CT575](../../../../plans/CT575_R36_ARTIFACT_SCAN_AND_ELIGIBILITY.md)
