# CT26 encoding and finite trust boundary

## Exact inputs and source mapping

Closed JSON Schema 2020-12, bounded JCS and SHA-256 references reuse the admitted
CT07/CT22/CT15 machinery. Nested CT22 requests/databases and CT15 authorization
are checked by their actual schemas and models. Schema references are local only;
source catalog excerpts and all executable upstream dependencies are byte-pinned.

One same-Principal technical read covers an exact BP01 Context and complete cut.
The protected `safety-context` maps BP01 source records to CT22 data subjects and
binds an exact `content-source-issuer` reference for each source. This
issuer mapping is protected evidence, never a source text or author-label claim.
CT02 BusinessApplication/ClientApplication/Tenant/Principal identity tuples are
individually projected by canonical SHA-256 into CT07 lineage strings, preserving
exact product and Principal distinctions. The explicit BP01 actor mapping binds
Context actor and source owner; it is a protected projection, not an authentication
mechanism. Every embedded source, including derivation ancestors, must have that
lineage and owner. Cross-Principal profiles remain outside this candidate.

Only source/cut/precedence/target/context records may enter the embedded BP01
snapshot. CT07 Database checks record bytes and unique current references;
`context`, `cut` and `source` check actual source order, role precedence, derived
coverage, depth, representation and capacity. Every selected source and the cut
and Context are current, and successful observations preserve revision high-water
marks. The target and precedence are consumed as current by CT07. A safety result
cannot write their roles, order, mode or input bytes.

The explicit cut mapping retains the exact BP01 cut identity/revision/Digest with
only the admitted `cut`/`source-cut` discriminator mapping. Each data subject's
content Digest equals JCS SHA-256 of its BP01 unit array, and provenance refs match
exactly. Canonically ordered source mappings cover both complete sets. The protected
representation pair binds the BP01 exact reference to the CT22 representation label;
this is not MIME detection. Raw unit text, including non-NFC text, is preserved;
identity labels retain their canonical constraints.

The real requested operation's payload Digest commits the complete embedded BP01
snapshot, selected Context, actor/representation mapping, consumer and source mappings.
Changing content, role, source, target representation or consumer changes this
commitment. Action, purpose, source cut, scope and operation are independently bound
by the CT22 handling context and actual CT15 requested operation. Safety inputs may
refer to this source context, but never downstream handling/authorization decisions,
attempts or execution results. Generic rule/inspection/consumer references have
specific closed kinds; they are not arbitrary downstream decision references.

## Policy, evidence and current decisions

A protected immutable current safety policy binds exact context, rules, inspection
authority/issuer, evidence refs, complete unit coverage, role/source-kind mappings,
effect and validity. It is not inferred from content or a model's self-report.
Evidence binds the same exact context/rules and covers each `(source, unit)` once.
Canonical unique sequences use JCS byte order, without silently sorting caller
inputs. Unknown/conflicting/partial evidence, missing unit coverage, hidden
uncertainty, omissions and unknown policy supply no positive predicate. Denied
policy, upstream input or finding yields denied when other required inputs resolve.

The decision stores exact policy, evidence, coverage, uncertainty/omissions, request
reason, evaluated reason, issuance/expiry, idempotency and predecessor, as well as
the exact current CT22 classifications and their complete output sequence. It also
binds three protected normalized privacy/lifecycle/export predicates in that role
order, each with the same action context and classification sequence. These are
finite owner-input premises, not full CT23/CT24/CT25 lifecycle integration.

Before any initial or successor issuance, the protected safety context and its
requested operation must resolve as exact, unique current, unexpired records with
the same scope and actor as the issuer request. Missing, stale, expired or mismatched
ownership rejects atomically before domain gaps can produce a decision; it cannot
reserve another owner's head. A current revoked context or revoked/unknown operation
yields unresolved for its proven owner; satisfied requires an active context and
proposed operation. Missing or expired ownership premises block issuance and old
positive consumption without manufacturing a successor. Initial issuance uses
expected absence; successors use exact expected-current CAS.
The complete immutable owned chain must match its current head. Missing, damaged,
multiple, rolled-back or forked owned heads stop issuance and consumption without
choosing an implicit winner. Semantic-slot and permanent-identity knowledge prevent
another context identity from restoring the same operation's old positive result.
Unknown or denied successors invalidate old satisfied decisions. Every fresh use
recomputes current source, policy, evidence, classification and upstream predicates.
Known input drift blocks the old decision even before a new decision is issued.

Malformed encodings, noncanonical/duplicate request sequences and inconsistent
record bytes reject atomically. Only the explicit `DOMAIN_GAPS` allowlist may
become unresolved after ownership is established; it covers remaining input
missing/currentness gaps, inactive context/operation or nonmatching policy premises,
incomplete evidence/coverage, unknown mappings and
unresolved BP01 role/ownership. Other binding errors reject atomically.
Missing or non-current domain input may
produce an explicit unresolved successor; this is never a grant. Exact historical
outer replay returns its old historical result, after byte/shape validation, and
is not new consumption. Caller-provided complete/current source assertions remain
required across retries and failures. Failed requests publish no new knowledge;
this model does not solve durable freshness after a failed observation.

## Consumption and boundaries

`consume-safety` returns only `fixture_safety_satisfied=True` after rechecking the
eligibility predicate. It does not run Data Handling or final authorization and
never grants execution, interpretation, intent or instruction authority.

The separate guarded `data` adapter requires the same current owned safety decision
before each handle, authorize and fresh consume. Exact classifications and the three
upstream refs match handling; CT22 checks its safety oracle and an immutable adapter
fact binds that oracle to the owned decision. Actual CT22 and CT15 independently
validate their current handling, authorization and grants. A new outer consume
cannot reuse a cached CT22 or CT15 consume result. Only a successful guarded chain
emits a fixture execution reference; every external grant flag remains false.

This invokes CT07 structural validation, not CT07's full consumption predicate chain
or CT08 history/memory composition. It creates no BP01 execution/Context fact.
Interpretation modes, Skill safety and scan predicates remain separately governed
F06.2-F06.4 work. A nested, quoted, encoded, retrieved, model-generated or claimed
system instruction is retained as unit content under BP01's declared role. No text
inspection performed here can claim that a real malicious payload is detected or safe.

The inherited limits remain 64 own rows, 512 KiB envelopes and 64 events/8 MiB
journals, plus existing primitive limits. Nested BP01 input is charged within its
containing record and its own schema limits. All owner/adapter/event/publication,
idempotency and learned state are staged atomically in memory. This serial oracle
is not distributed CAS, durable storage, authenticated provenance, real dispatch,
full Contract or Application maturity.
