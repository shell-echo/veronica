# r36 ContractRevision content comparison

This finite C3 fixture compares one independently selected ContractRevision
with observed content. `accepted_blueprint` verifies the complete r36 package
and AcceptanceRecord against the existing outside selection. `compare` checks
the Contract branch, exact identity and versions, the ordered Blueprint and
ADR bindings, and each declared Schema, Fixture and Conformance member's
identity, length and SHA-256 Digest against supplied bytes.

The output is a comparison checkpoint for the fixture. Actual Contract member
discovery, filesystem isolation, final encoding, source authority, Conformance,
issuance and Gate evaluation require their own inputs and verification.

From `spec/contract/source_inputs` run the tests with default optimization.

```sh
python3 -B -m unittest contract_subject_r36.test_subject
```

[CT480](../../../../plans/CT480_R36_CONTRACT_SUBJECT_CONTENT.md)
