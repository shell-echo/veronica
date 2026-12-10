# r36 Artifact Scan Predicate and Eligibility Consumption Stores

This package models the two separate authorities defined in accepted r36
`07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md` lines 220–384:

- `ArtifactScanStore` (`BP03R3 Artifact Scan Authority`): records immutable
  `ArtifactScanDecision` (`passed`/`failed`/`unresolved`) under expected-absence
  / expected-current CAS per `ArtifactRevision`. `passed` requires complete
  closure coverage, no unresolved region, no attestation mismatch, no timeout,
  and non-expiry (F5). Receipts keep `artifact_identity_created`,
  `promotion_created`, `eligibility_granted`, `physical_delivery_performed`,
  and `operation_authorized` false.
- `ArtifactEligibilityStore` (`BP02 Artifact Eligibility Authority`): consumes
  protected `ArtifactScanRecord` proofs together with BP03R2
  `DataHandlingDecision` and BP03 `OperationAuthorizationDecision`. `eligible`
  enforces exact subject, content digest, byte length, representation, closure,
  purpose, policy/rule/profile, expiry, and lineage matching (F6/F8) so a source
  pass cannot be reused for transformed outputs or another Principal/purpose.

From `spec/contract/source_inputs`, run the tests with default optimization:

```sh
python3 -B -m unittest artifact_eligibility_r36.test_eligibility_store
```

[CT575](../../../../plans/CT575_R36_ARTIFACT_SCAN_AND_ELIGIBILITY.md)
