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

## Local policy history

`PolicyStore` uses one dedicated SQLite fixture database for the independently
selected identity, artifact class, and authority. It checks the full selected
change against the observed command, including the authorization reference and
BP03 Authorization Authority policy observation used in this fixture. Writes
require a rollback-capable SQLite journal mode. A successful append, request
claim, and new head derive from one journal row inside one transaction.
An identical retry returns its original
receipt as history. `read_current` uses the independently selected policy and
journal checkpoint and verifies the active policy at the selected fixture tick.
The local read is an input for later verification. Actual authorization,
out-of-band rollback detection, protected disclosure, and publication require
their own services and evidence.

```sh
python3 -B -m unittest evidence_trust_r36.test_model evidence_trust_r36.test_policy_store
```

[CT485](../../../../plans/CT485_R36_EVIDENCE_TRUST_POLICY_LIFECYCLE.md)

## Current verification request

`verify_current` checks the independently selected Handling and authorization
observations for the same fixture request. Each observation binds the reader,
lineage, action, purpose, evidence, representation, destination, environment,
verification reference and local policy checkpoint. Authorization must also
bind the exact Handling reference. The verifier receives both references and
the same request. The local policy read runs before verification and again
before returning a positive fixture result to catch observable policy changes.
Real BP03 authorization, protected reads and cross-owner atomicity require
separate evidence.

```sh
python3 -B -m unittest evidence_trust_r36.test_model evidence_trust_r36.test_policy_store evidence_trust_r36.test_current_verification
```

[CT486](../../../../plans/CT486_R36_EVIDENCE_TRUST_CURRENT_CONSUMPTION.md)

## Inline manifest and bundle

`compare_inline` compares an independently selected manifest and bundle with
observed records for one selected evaluation. It hashes the two envelopes in
separate domains. The profile retains the selected manifest order, verifies
bundle membership and each inline member's actual bytes, and rejects duplicate
logical member identities, mismatched subjects, gaps, or invalid time windows.
Each item retains its selected producer, execution, source, classification,
export and retention references. Authenticating those sources, supplying lawful
protected reads and handling redacted proof require separate verification.

```sh
python3 -B -m unittest evidence_trust_r36.test_inline_closure
```

[CT488](../../../../plans/CT488_R36_EVIDENCE_INLINE_CLOSURE.md)

## Per-artifact inline verification

`verify_inline` checks the selected inline closure before verifying the
manifest, bundle, and each member separately. Each supplied verification frame
binds its artifact, class, issuer, subject, execution, and scope to that closure.
Members use their own execution and producer reference. Every request also binds
the independently selected reader and lineage for this closure. Each frame keeps its
own request, access observations, and test policy. A final pass over the local
policy reads catches observable changes during verification. These independent
reads provide fixture evidence at their respective times.

```sh
python3 -B -m unittest evidence_trust_r36.test_authenticated_inline
```

[CT489](../../../../plans/CT489_R36_AUTHENTICATED_INLINE_EVIDENCE.md)

## Protected member resolution

`resolve_protected` compares the selected protected bundle and manifest before
calling a fixture resolver. Each entry binds one member, immutable locator,
representation and BP03 policy. Every read request binds the protected bundle
digest, the independently selected reader and lineage, and separate Handling
and authorization observations for the resolution action. In this profile each
locator revision and representation names one member. Each request, Handling
and authorization revision binds one member read. A locator revision keeps its
digest across representations. The returned locator,
representation, member reference, length and SHA-256 must match the selected
entry. The checks use fixture access observations.

```sh
python3 -B -m unittest evidence_trust_r36.test_protected_resolution
```

[CT490](../../../../plans/CT490_R36_PROTECTED_EVIDENCE_RESOLUTION.md)

## Redacted evidence proof

`compare_redacted` checks one selected projection against its evidence rule,
source and source cut, transformation reference, and retained proof. Each proof
member must match its selected reference and bytes. The rule and projection
have separate content digests. The original verdict and
reason have a required canonical proof member. A fixture with an erased source
requires a rule that allows the minimum proof and a current retention observation
that permits it. Export, Handling and authorization must cover the selected
purpose before the original disposition is returned. The observations and bytes belong to the
fixture profile.

```sh
python3 -B -m unittest evidence_trust_r36.test_redacted_proof
```

[CT491](../../../../plans/CT491_R36_REDACTED_EVIDENCE_PROOF.md)
