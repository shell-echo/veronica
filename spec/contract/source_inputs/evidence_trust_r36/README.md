# r36 Evidence Trust policy and issuer binding

`compare` takes independently selected fixture expectations, an observed policy
and artifact, and a same-tick fixture trust observation. It matches the artifact
class, scope, issuer, key, verification reference, BP03 policy and revocation
references before asking the supplied verifier to check a tag over the exact
policy and evidence context. The fixture verifier uses HMAC-SHA256 with a fixed
test key. Failed or unavailable checks yield an unresolved result.

Each comparison uses supplied fixture references and observations. Real trust
root enrollment, current policy/key services, lawful reads, item closure,
policy issuance and formal Gate results require their own inputs and tests.

Run from `spec/contract/source_inputs` in default Python mode.

```sh
python3 -B -m unittest evidence_trust_r36.test_model
```

[CT484](../../../../plans/CT484_R36_EVIDENCE_TRUST_BINDING.md)
