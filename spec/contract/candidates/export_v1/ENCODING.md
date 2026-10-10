# CT25 finite encoding and trust boundary

## Authority and reuse

The exact accepted r27 package, member06 and ADR-BP03R2-004-R2 define meaning.
Byte-pinned CT23, CT22, CT15 and inherited identity/lineage primitives implement
actual privacy, classification, handling and authorization consumption. Schema
sharing uses local refs only and preserves the expanded upstream definitions.
No remote schema loading, new dependency or upstream byte change is allowed.

Export Governance writes policy, projection plan and eligibility, each with its
own immutable identity, payload Digest, expected predecessor and successor chain.
It never writes BP02 transformation completion, BP04 receipt or external consumption.
Repository acceptance only closes this finite slice; all grant flags remain false.

## Protected inputs and field representation

One same-Principal Memory export context binds logical asset, owner/actor, purpose,
source cut, complete sources, representation, destination, recipient, backend schema,
environment and the technical read operation. Context identity cannot be recycled
for another asset, owner or purpose. One asset/purpose has one logical context slot,
shared across destination revisions; conflicting identities fail closed. The other
export input kinds have one current identity chain per context. All input refs are
exact, immutable and checked for currentness, validity, rollback and collisions.

The protected source inventory enumerates every payload and metadata field as an
exact source ref, field name, category and string value. Names are local to a source;
metadata is not inherently safe. Every source is independently covered by actual
current CT22 classification and the complete canonical output sequence. One source
cut/representation and flat string-valued canonical JSON are deliberate finite
bounds, not a general data format or arbitrary-content DLP implementation.

The accepted profile binds context/inventory, known classes, exact route/backend,
permitted source-to-output field mappings, forbidden field keys and methods.
Permitted plus forbidden fields must cover the inventory exactly without overlap;
unknown/partial mappings do not silently become safe omissions. A plan records an
explicit partition of retained mappings and omitted source fields. Duplicate source
fields/output names, reorder, omission gaps, unknown keys, forbidden retention or
conflicting maps cannot produce a ready plan. Identity retains all fields under
unchanged names; projection may explicitly omit and rename permitted fields.
Hashing/encryption/sampling/aggregation/pseudonymization/metadata-only labels do not
prove anonymity; these methods remain unresolved even if supplied in a profile.

The profile and complete current inventory are synthetic authenticated-input
premises. This checker cannot detect an owner who withholds a field or lies about
source content. It does not infer legal permissions or content safety from labels.

## Policy, output and eligibility

Policy effect is allow/no-export/unknown with exact expiry and accepted profile.
The policy record's active outcome means a valid policy exists, not export permission.
Plan outcomes are ready/denied/unresolved. Export eligibility outcomes are exactly
eligible/denied/unresolved. Only unique current eligible is a positive predicate.
No-export, explicit negative predicates and unknown inputs never supply a grant.
Every consumed policy/plan/eligibility recursively checks its current source inputs;
a new policy invalidates old plans and decisions even without an eligibility update.

BP02 output and completion are protected normalized assertions owned by BP02.
They bind exact current plan, source cut, context, representation and one output.
Completed plus complete is necessary; partial output cannot substitute. The checker
compares every output name/value with the exact planned source-field projection,
then verifies raw SHA-256 and length of JCS of the flat object. Any extra field,
changed value, incomplete redaction or metadata expansion fails closed. This is
read-only validation of a bounded projection; it neither executes transformations
nor claims to replay the full CT12 owner model.

Eligibility additionally binds real current CT23 Memory/export privacy, exact
canonical CT22 classification decisions/outputs, and current normalized retention
and content assertions. These assertions are separately scoped BP03R2-Lifecycle and
BP03-Safety inputs with their own exact policy refs and allowed/denied/unresolved
outcomes. They are not CT24 deletion completion or a general safety evaluator.
Their authentic full-owner decisions and mappings remain protected premises pending
complete integration. No final authorization or handling decision is an eligibility
input; the authorization direction remains acyclic.

## Directed consumption and retries

`consume-export` only checks the current export eligibility predicate. Its
`fixture_export_consumable=True` result means that this predicate is satisfied;
it does not check Data Handling or final operation authorization and is never an
execution or delivery permission. The positive issue/consume test covers this
predicate boundary. Actual fixture execution is tested separately and is available
only through the guarded `privacy` adapter with a nested `data`/`consume` request,
which runs CT23 -> CT22 -> CT15 and emits an execution reference. All external
grant flags, including `export` and `operation_authorized`, remain false on both paths.

Independent CT23 privacy and CT22 classification issuance are available through a
strict filtered database and their actual schemas/models. Each root handling,
authorize and consume call first revalidates owned eligibility and its exact privacy
binding. Handling must use exactly its classification sequence and outputs. A
current immutable adapter binding prevents cached handling from being rebound to a
new eligibility decision. CT23/CT22 in turn enforce privacy/handling/authorization
binding and actual CT15 action checks.

The checked execution payload includes source cut and sources, purpose, representation,
destination, recipient, backend schema, complete output fields, raw byte Digest and
length. Its JCS Digest must equal the actual CT15 operation payload Digest before
handling, authorization or execution. The payload omits owned plan/eligibility refs
to avoid an input/authorization cycle; separate adapter facts bind those exact refs.

Every fresh consume requires new nested CT23, CT22 and CT15 idempotency identities.
An exact outer replay returns a historical receipt after byte/schema checks and
never authorizes fresh execution. A scoped delivery key commits the entire checked
payload: a fresh retry still revalidates current eligibility and authorization and
cannot change content, recipient or backend schema under that key. The emitted
execution reference is a fixture consumer result, never a BP04 delivery receipt,
physical transmission result or evidence of external consumption.

## Recovery, resources and limits

All request, input, state and returned facts are detached. The inherited staged
serial model commits owner facts, knowledge, adapter/retry bindings and publication
intents together; failure commits none. Successful observations preserve reference
bindings, input revision high-watermarks and conflicting identity knowledge.
Failed attempts do not durably record a newly seen revocation. The same protected
complete/monotonic current-input premise as CT23 must hold across requests and
failures; this model cannot discover unseen or deliberately omitted newer input.
Replay reconstructs accepted events and rejects duplicate history; it is not a
durable database, concurrent transport or production recovery proof.

Inherited bounds stay unchanged: 64 input rows, 512 KiB envelope accounting,
64 accepted events and 8 MiB history, plus primitive structural/string limits.
No symlink source/tool path, network lookup, external effect or tool installation is
introduced. Full CT12/CT24/content-owner integration, cross-Principal export,
arbitrary transformations, real delivery, full Contract and Application remain open.
