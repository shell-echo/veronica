# CT46 encoding and trust boundary

The closed JSON schema defines finite candidate wire inputs. CT02 owns actual
identity, actor, lineage and scope parsing; CT07 supplies pinned JCS and immutable
record primitives. Runtime bytes, schema and source catalog form this candidate's
unissued Contract digest. The isolated launcher pins the accepted r27 acceptance
tuple. Exact source sections and all eleven table rows are byte-checked; their
revision-local obligation and source-owner references are derived from that
content. The four additional scope case references encode the paragraph directly
following the table. These are not a permanent scenario/type taxonomy.

## Records and commands

Each reference has explicit kind, logical id, positive decimal revision and Digest.
The record Digest covers kind/id/revision/payload. No alias such as latest/current,
float, extra input field, implicit actor or rebinding of a verified reference is accepted.
A Scenario's id belongs to one Scenario writer; its fixture and branch ids are
distinct. Revision succession requires the exact previous Scenario and command
head. Execution ids and result fields are absent from this design-only schema.

`publish`, `revoke`, `consume_scenario` belong only to the Scenario journal;
`evaluate`, `consume` belong only to the Applicability journal. Requests bind the
configured authenticated actor/scope, policy, clock/epoch, expected command head,
monotonic logical tick, exact input source cut, proof cut and idempotency key.
Exact retries recover their original historical response; they never refresh a
consumption receipt. Changed payloads with the same key reject. New consumption
must use a fresh command and current source inputs. Before-commit failure changes
nothing; after-commit response loss recovers the same decision and publication
intent. These are finite atomic models, not distributed durability or delivery.

Protected guard rows have fixed role owners, exact request/config Digests, distinct
source references, validity windows and predecessor chains. Source subject and
outcome cannot be rebound; observed revisions cannot roll back to a positive
result. Missing, expired, denied or unknown required guards prevent positive
applicability. Design and source-current guards cover the entire exact Scenario
closure, including all declared source/evaluator/cleanup inputs and their semantic
adequacy. They are synthetic premises, not authentication, signature verification,
MinimumTestAdmissionDecision or live BP03 authorization. No opaque reference is
accepted as evidence of an execution or of an owning domain's successful result.

## Scenario and applicability separation

The Scenario contains immutable source and fixture references, exact architecture
and candidate inputs, purpose, Kernel subject class, high-level semantic inputs,
setup order, preselected repetitions/seeds/fault schedule, evaluator, resource/
isolation/handling limits, cleanup/rollback/completion/stopping references and
validity. Each of the fifteen coverage entries binds its accepted obligation and
source-owner declaration. Every branch has an authoritative observation; recording
and telemetry remain distinct, with telemetry required for operability. Negative
and fault branches explicitly declare both intended owner outcome and absence of
unauthorized effects. Full source-table semantics are bound through the obligation
reference; validating these fields does not evaluate opaque branch definitions.

Applicability's exact subject is a protected `kernel-baseline` reference and the
Scenario's exact `environment-revision`. These are not F10 typed GateSubject or
Environment issuance. Unknown subjects/environments cannot be guessed. Rule input
is an ordered subset of the fifteen accepted mandatory bindings: omissions and
wrong rule references become unresolved; duplicate, foreign or reordered obligation
identities reject. No downstream exclusion rule is invented. An unresolved entry
prevents `mapping_complete`; that flag means only design applicability completeness,
never Witness completion or authorization.

The explicit accepted BP02 zero declaration is compared in full. A verified
current declaration gives `extension_members: []`; an absent, changed or unverified
declaration gives `null`. All eleven source obligations plus four scope cases are
retained in either case. An empty target list never removes Kernel obligations.

The Scenario proof is bounded config/history/receipt, replayed through the actual
Scenario model. Its config matches the consumer actor/scope/lineage, clock/epoch
and candidate inputs. Its last command must be `consume_scenario`; the receipt
must be the replayed decision, have the consumer's tick and bind the exact current
Scenario/environment. A consumer cannot change source-writer identity, truncate
or fork an already observed history. Fresh protected currentness remains necessary:
history alone cannot prove that no later external change exists.

Standalone JSON frames are bounded by the reused common reader. A proof has at
most sixteen nonnested Scenario envelopes; each enclosing envelope is at most
2 MiB. A journal holds at most sixteen commands, 16 MiB of charged input and 512
records. Model-owned state is replay-checked; public outputs are detached copies.

Rejected/unresolved requests retain immutable audit records, without asserting
unknown foreign-reference Digests or advancing input currentness. Only published
Scenario payloads and verified applicability subject bindings acquire those facts.
Known verified references still reject conflicting Digests, and catalog references
are bound before any request. A failed Scenario publication does not reserve the
next Scenario revision; a corrected authorized attempt can publish it. Cross-owner
replay merges only the source model's verified bindings, not rejected raw claims.
These are finite validation limits, not production sizing or policy thresholds.
