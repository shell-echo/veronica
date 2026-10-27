# Grant exact-reference and original-owner read interface (unissued)

This B03 candidate checks caller-supplied exact references and untrusted current-read
observations. It neither issues nor authenticates a Grant and has no source service,
storage, network fetch or business consumer. The [plan](../../../../plans/CT162_GRANT_SOURCE_READ_INTERFACE.md)
and [source obligations](../../../../plans/contract_foundation/SOURCE_INPUTS.md) keep
the remaining work separate. The public local functions are `encode`, `decode` and
`assess` in grant_read.py. They consume bytes/dictionaries, never locator paths.

```sh
tools/contract/.venv/bin/python -I -S -B spec/contract/source_inputs/capability_grant/run.py
```

The launcher explicitly selects the complete accepted r30 package and independently
pinned acceptance tuple in source_binding.json. It checks the admitted runtime/wheel
bytes and accepted input before/after related tests. Only generic bounded JSON,
RFC8785, SHA-256 and closed Schema tooling is reused from existing code. Earlier
Blueprint packages and Environment/r29 schemas are not inputs. A relocated no-Git
export uses `--tool-root` for the separately admitted original tools tree. No install,
source-service authentication, Grant transaction, physical test, Witness or Gate runs.

## Exact reference and request

`GrantRef` is a closed native reference carrier for WorkOrderCapabilityGrant or
AgentRunCapabilityGrant, fixed BP03 Authorization Authority, kind-matched version
identity and SHA-256 payload Digest. `namespace_owner` uses the BP03 logical-owner
label in this finite encoding; matching it is not registry or issuer authentication.
Immutable content is not supplied or resolved. Thus this codec cannot verify the
Digest against Grant bytes, identity non-recycling or actual issuance.

`GrantReadQuery` has one grant-domain WorkOrder key with the complete product
BusinessApplication/ClientApplication/Tenant/Principal identity lineage, one requested
target-slot/GrantRef binding, an explicit expected ancestor sequence, and independent
read context. The key domain is distinct from BP01 execution. WO reads have no
ancestors. Run reads list the same WO Grant first, then any declared Run ancestors
from root toward parent, then the requested Run. Target slots and logical Grant IDs
are unique. This checks declared type/identity/order consistency, not true parentage
or completeness; actual Grant content and BP01 sources remain required.

The finite profile supports a same-lineage tenant-principal reader only. Its complete
lineage, purpose, request ID, protected-source-read phase and independent consumer
request Digest are required; there is no default actor or inferred permission.
Other service/broader-scope reader profiles are unsupported here. Full canonical
query bytes determine the response request Digest. Changing any context, lineage,
key, requested Ref or known ancestor invalidates reuse of an old response.

A planned WO/Run target identity is a slot reference, not an existing execution
FactVersionRef. Reading an already issued planned-target Grant does not require
future BP01 current execution, committed creation binding or a second create OAD.
It still needs its own lawful protected read, handling and authentication. No full
Grant content/creation/spawn/side-effect command is encoded by this interface.

## Own-cut and current knowledge candidate

`GrantReadCandidate` binds the independent query Digest, original BP03 issuer, exact
key and all declared observations in that query's order. It cannot silently remove,
add, duplicate or reorder requested/ancestor bindings. Each observation separates its
requested immutable Ref from its reported current head:

| Status | Carrier constraint |
|---|---|
| reported_current | head equals the complete requested Ref |
| reported_noncurrent | head is another revision of the same logical Grant; it cannot switch sibling/identity |
| unknown / unavailable / damaged / multiply_current | head is null; no implicit winner |

One immutable version cannot carry two Digests. A nonnull head requires a typed BP03
own committed-cut candidate under the exact same key and reported-allowed read access.
Read access denied/unknown carries no cut, head or known restriction. Unknown head
knowledge may also retain a known own cut. No encoding invents a missing current head.
The cut token is independent of an immutable content Digest; it is unverified own
knowledge, not a clock, cross-owner snapshot, one-use admission, Lease or physical fence.

Known restrictions reference only an exact requested/head Ref in this observation;
their detail remains original-owner report text. Extra unresolved gaps are explicit.
Restriction and gap sequences are canonical-byte sorted/unique by this encoding;
inputs are rejected rather than normalized, sorted or deduplicated. This does not
define a universal policy/bound comparison, reason set or Grant state machine.

Shapes are closed, bounded and NFC/canonical JSON only: 64 KiB shared payload budget,
16 declared ancestors, 17 observations, 16 restrictions/gaps, bounded text and explicit
nulls. Identities cannot use wildcard/latest/current aliases or edge whitespace.
Schema resolution is local and owned; wire data cannot select a verifier or fetch a
Schema. Cached validators contain owned schema definitions only; every read is
revalidated. There is no current-result, source or permission cache.

## Result boundary and remaining work

`assess(query_bytes, candidate_bytes)` first checks the complete request/key/observation
binding. An unrelated negative response cannot be applied to another query. A missing
response or unknown read permission/current knowledge remains unresolved. A reported denied
source read or noncurrent requested Grant blocks this local candidate match; this
is not an authoritative revocation or execution-state write. Restrictions/gaps remain
unresolved. Even complete matching reported-allowed/current observations always yield
`unresolved / grant-source-authentication-currentness-unproven`, with fixed explicit
remaining proof obligations and `unverified_source_candidate` assurance. There is no
authorized/authenticated/usable/Gate flag or positive permission result.

The protocol validates only declared request/ancestor observations. Omitting an actual
parent jointly from both carriers does not prove closure; the result remains unresolved.
Full immutable Grant fields, creation-lineage and contraction, actual ancestor/source
closure, independent commercial issuer-current/actor/lineage/BP01 creation/BP02 lifecycle/
policy, protected reader/authentication and current ordering remain unimplemented.
Real readers and physical effects belong to later Application work after their complete
Contract relationships exist. No owner may be inferred from a Digest or a matching label.

The original r29 Environment and its Grant/OAD/Handling models are unchanged. This
new standalone source interface is not wired into that old consumer and does not
upgrade its results. Later r30 content/consumer integration requires a separate
scope/dependency audit. Approval-use/Credential/Memory/Provider, C2/U2/C3 overall and
C4–C7 remain open. The offline tests cover this finite codec/binding/unknown boundary;
they do not execute CT161's 320 Grant acceptance requirements or prove real issuance,
revocation/creation races, Conformance, platform integration or production maturity.
