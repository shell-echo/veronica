# CT41 finite encoding

## Protected identities and distinct owners

`Model` is parameterized by one immutable protected config. Domain `skill` chooses
Skill Lifecycle Authority; `mapping` chooses Interoperability Mapping Authority.
Their requests, command histories, heads, decisions and publication intents are
separate. A complete history and its protected key are the owner-store premise;
constructing a second empty model with the same key is not a new authority or a
restoration path. Cross-instance storage uniqueness is not implemented here. Neither owner calls the other's apply method. An action from the wrong
domain rejects. Config binds actual launcher/oracle/schema/catalog bytes and the
accepted Blueprint tuple, authenticated CT02 actor/lineage, exact Tenant or Principal
scope, environment, policy, clock/epoch, purpose, content purpose and test fixture/
limits/cleanup/reconciliation owners. Mapping config additionally binds an actual
CT09 identity database. Scope identity is not an access grant.

A `skill-lifecycle-input` is a **protected synthetic bridge premise**, not a public
JSON authorization API. Each role has a fixed issuer/authority, exact source identity,
monotone source revision, validity window and preceding bridge-row head. Sources
cannot rebind a subject or outcome. Authorization binds the complete command Digest;
other roles bind the complete action/data, proof cut, actor/scope/environment/purpose,
content purpose and test context. This includes every predecessor, content reference,
mode, source cut, execution boundary, importer, recipient or mapping field. A changed
subject needs a new source revision. Historical source omission cannot roll back a
known high watermark. Unknown/omitted/stale/expired input dominates conclusive denial;
wrong owners, duplicates, equivocation or conflicting Digests reject atomically.

The bridge asserts each owner's complete current domain rules. Access and operation
authorization, Data Handling, Skill Safety, interpretation, provenance, BP01 source
cut, importer Module and executable Provider boundary are independent premises.
The importer role asserts current admitted importer provenance or explicit inert/no-
Module applicability. Execution similarly asserts current exact Module/Provider/
admission or conclusive non-executable applicability. They cannot infer each other.
No live authentication/completeness gateway is implemented. Formal positive paths
remain unresolved; there is no accepted formal Gate Contract to consume here.

## Actual content and safety proof

A Skill positive action carries `safety = {skill_history, history, decision}`.
CT41 reconstructs a new private pinned CT28 model from the full CT13 base and CT28
history. It validates the last event, its exact current decision/receipt, action,
time, actor/scope/purpose/destination/mode and actual CT13 current package, lineage,
manifest Digest and exact closed output reference set. Content Digests, lengths,
provenance and referenced/embedded closure are transitively retained by that package.
A positive result requires the last event to be an actual successful CT28 `consume`;
a current negative `decide` may supply denied/unresolved knowledge. The adapter never
writes a shared CT28 owner or substitutes a caller's receipt for replayed results.
A separate fresh protected safety bridge is still required: replay proves historical
integrity, not external currentness.

The initial CT13 history is fixed after observation. Known CT28 history cannot be
shortened, replaced or rewritten; subsequent CT13 revisions/classifications must enter
through CT28's existing `skill` action. Every upstream immutable ref is also bound
in the consuming owner. The logical Skill identity remains constant through updates;
new revisions retain old content. Invalid owner transcripts reject the staged local
transaction with normalized `safety-*` errors. No validation cache is trusted.

Each installation subject carries exact package/manifest/output closure, protected
importer provenance, optional importer Module package, permitted representation,
BP01 source cut, interpretation mode and optional execution boundary. Declarative
classification still needs the whole safety/access/handling chain. Executable-bearing
content additionally requires exact Module package, Provider activation and purpose-
specific admission references plus their current execution bridge. CT41 does not
reissue those decisions or execute their code. Full live CT39/CT40/BP03/BP04 composition
is a later concern. CT28 supplies its own dependency/dynamic-load closure verification;
CT41 does not reinterpret a filename, importer or wrapper as safe content.

## Installation, activation and reduction

`install`, `update`, `reimport` compare exact current installation and activation refs.
Installation outcomes are installed/denied/unresolved. `install` requires absence;
update/re-import require presence. Update requires a new exact package revision;
re-import may preserve the package but still needs new exact importer/current inputs.
A successful new installation withdraws any earlier active use without retargeting an
old activation. Negative attempts retain historical installation and withdraw new use.

`activate` requires current installation, exact preceding activation and fresh safety
for that action, representation, mode and source cut. Outcomes are active/denied/
unresolved; authorized `deactivate` produces inactive. `consume` requires fresh complete
inputs, an active local use boundary and the exact installation/mode/representation/
source cut of that activation. Its local usable outcome is a conjunction check, not
an operation authorization or execution result. Current negative/unknown consumption
withdraws new use; later positive input alone cannot restore it without a new activation.
Historical replay and `status()` report detached facts, never fresh grants.

`share` validates the exact authenticated recipient and scope within the same product/
Tenant lineage, in addition to current BP03 access covering both source and recipient.
A Principal-private to Tenant-shared request does not auto-contract or infer permission;
the exact expansion requires the independent current access and authorization premises.
Its local shared disposition records only the governed handoff of this exact installation.
The actual CT28 predicate covers the source owner's share processing; recipient
installation/consumption requires a separate exact chain. It creates no recipient
installation, access decision, activation or visibility shortcut.
An equally scoped actor without the access premise cannot consume another's content.

`revoke` is independently authorized, retains history and blocks all new use. This
finite profile has no restoration operation. New positive inputs, copies, update,
re-import, uninstall or subsequent install cannot clear its revocation marker.
Restoration would require separately governed semantics and is not inferred here.

`uninstall` binds the current installation/activation and exact protected BP04 cleanup
observation, clear effects, complete disposition, valid time window and current retained-
data input. Each observation ref is immutably bound to the complete installation/effects/
disposition/time payload; renewed bridge assertions cannot rewrite it. A later cleanup
result needs a new observation ref. Unknown cleanup retains the installation and sets pending cleanup; install,
update, activation, share and use remain unresolved until proven uninstall completes.
Cleanup does not require revoked access to become positive. It does not erase usage or
history, and the lifecycle owner does not issue physical destruction evidence. Local
shared/revoked/uninstalled/usable outcomes are finite evaluation dispositions, not new
Blueprint installation or activation enum members.

## Directional mapping

`map` appends an immutable `interoperability-mapping` revision under one owner key.
It binds exact specification, SDK and implementation revisions separately; one of
client/server/adapter/importer/renderer/scoped-gateway; inbound or outbound direction;
actual CT09 input and output Port/Profile; and exact representation, loss, ordering,
completion and error mapping references. Those mapping references denote protected
immutable semantic definitions; this slice does not interpret protocol wire bytes.
The namespace scopes must contain the exact mapping scope. The first revision fixes
role/direction/input/output/scope for this stream; a reverse direction or different
role needs a separate key. Updating semantic revisions compares the exact latest mapping
revision even if the prior registration attempt was negative or incomplete.

Any unknown (null) component yields unresolved, and any new registration attempt
withdraws prior current use until a complete current registration succeeds. `map_consume`
binds the entire exact expected mapping payload, the current registered ref and fresh
current mapping/authorization inputs. Local matched is a bounded equality/currentness
check, not public protocol compatibility. A revoked or uncertain map supplies no match.
`map_revoke` withdraws that direction only. No reverse map, SDK compatibility, shared
payload semantics, role equivalence or protocol success is inferred. An unknown mapping
ref rejects; omitted required components reject closed shape validation. No concrete
MCP or Agent Skills target is chosen and the public target set remains empty.

## Atomicity and bounds

Requests bind the exact sorted role/source current-input set in addition to full data,
proof Digest, actor/scope/environment/purpose/policy/clock epoch, operation, idempotency
and exact command predecessor. The proof Digest composes bounded per-record, request, current-set, lineage and ordered
history-event Digests, preserving every exact field without exceeding the inherited
single-value JCS limit. Source refs avoid a cycle with bridge rows that hash the
request. Decisions and commands also record the exact bridge-row refs. Same complete
envelope replay returns the original historical result; changed content/input/time under
the same key conflicts. Expected-current checks prevent forks and stale predecessor ABA.

Apply stages a copy and atomically commits the local decision, authorized successor,
idempotency receipt, command head and untransported publication intent. Before-commit
failure changes nothing; response loss after commit permits exact replay. Complete history
reconstruction precedes public operations and rejects tampered state/heads/receipts.
This is serial in-memory atomicity, not persistence or distributed concurrency proof.

The model bounds 48 commands, 1024 records and 16 MiB charged history input; each supplied safety
proof bounds 32 CT13 and 32 CT28 events and 8 MiB. Upstream own bounds also apply. JSON
schemas close action fields; floats are rejected, booleans cannot stand for integers,
refs use strict end matching, and identity labels are canonical. Returned data is detached.
No network, parsing, code execution, secret release, Capability registration, Context trust
increase, actual transport, formal admission, qualification, Gate, complete Contract,
Application, deployment or production readiness is provided.
