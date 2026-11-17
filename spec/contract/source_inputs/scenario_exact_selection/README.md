# r36 exact Scenario selection content relation

This unissued finite C3 candidate is independent of the r34 Witness content codec.
It is a private in-memory Adapter, not a wire protocol or public Contract API.
It adds no head/current store, registration service or dependency. The exact
[authority and coverage mapping](../../../../plans/contract_foundation/R36_SCENARIO_SELECTION.md)
selects accepted r36, including its independent acceptance inputs.

`compare(actual, expected=..., expected_key=..., actual_key=..., known_claims=...)`
requires frozen typed values: each content has the full claimed Scenario Ref and
whole byte string. Expected content and routing key must be independently selected
before actual content arrives. The function cannot establish that independence.
The private flat Ref separates logical identity from revision; it does not alter
existing native Ref codecs. Full key identity includes space, namespace owner and
local identity, under the sole owning authority; neither revision nor Digest is
in the key. An alternative key cannot silently select another writer.

Every Ref must declare the Scenario type/issuer and namespace role. Exact matching
of these labels is structural only. The whole actual and expected bytes must each
hash to their own Ref and match one another, with no latest/family lookup, version
sorting, prefix comparison or normalization. Opaque bytes here are comparison
objects: **no native Scenario/branch/coverage parsing or closure is performed**.
Even a non-Scenario byte string can match; this result never admits it as a Scenario.
Native validation must be independently connected in a later C3 slice.

Known claims are bounded claimed records, not trusted store contents. Full version
identity has at most one supplied Digest; exact duplicate records reject in this
finite profile. A conflict with the selected version rejects, as does a conflict
between other supplied records. Distinct revisions under the same logical key
can coexist without supersession. Absence of the selected claim stays unknown,
including an empty collection; it does not prove absence, permit registration or
establish a fresh authority. A present claimed record does not prove global
permanence, recovery, authentication or completeness. No mutation occurs.

Every returned comparison has `content_matches=True`, `unresolved=True`, eight
explicit unproven obligations and all seven source/current/read/use/execution/
Witness/Gate flags false. Replaying it refreshes none of those properties.
A disagreement raises local `Rejection`, never a domain verdict. Required native,
trust, current, window/time, lawful disclosure/Handling/final OAD, applicability
and actual-use checks cannot be replaced with this result. A/B grants no Scenario
read exemption. Future consumption needs its own exact original-owner checks.

Inputs use exact frozen dataclass types, immutable bytes and a tuple of at most
128 claims. Each content is 1 byte through 2 MiB inclusive, identity/revision
strings 1–200 Unicode code points, NFC with no Cc/Cs characters. No casing,
whitespace or version-order interpretation is performed. These private finite
comparison bounds are not platform policy, OS isolation or runtime hard limits.
Tests are repository structural/content models using standard-library Python;
they do not execute a Scenario, SDK, crypto verifier or protected source service.
See the [plan](../../../../plans/CT317_R36_SCENARIO_SELECTION.md) for validation,
independent review and the remaining C3 work. Real installation/execution remain
closed. The old CT281/282 artifacts/pins/fixtures retain their original r34 scope.
