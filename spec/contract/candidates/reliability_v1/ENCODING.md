# CT38 encoding and consumption boundary

JSON Schema 2020-12 closed objects; admitted JCS for payload Digests and CT07 record
primitives; CT02 validates product-scoped Tenant/Principal lineage. Refs are exact
`kind/id/revision/digest` tuples. Integer revision and SHA-256 lexical encodings consume
the entire string, including rejection of a trailing newline. No coercion, float,
case-folding, alias resolution, external lookup, network `$ref` or unknown fields.

The source catalog is a byte-pinned projection of accepted r27 member08, member00/01
and ADR-BP04-009-R1, never a second architecture authority. Exact candidate input is
`ct38-unissued-reliability-v1` with a JCS Digest of the SHA-256 mapping for core, schema,
launcher and catalog; this name is not an issued ContractRevision. Tests/docs are not
normative runtime inputs. Blueprint revision/Digest and this candidate Digest are bound
in every profile/evaluation and checked on consumption. Tool/helper pins remain separate.

`config` fixes validated scope, nine exact subject fields, profile identity, clock/epoch,
measurement producer and source-owner allowlist. Each `issue_profile` has exact previous
profile or expected absence; global command CAS provides finite local serialization.
Each immutable profile has validity/state and a canonically sorted requirement list.
Previously observed input revisions cannot move backward; same-version Digest conflicts
are rejected. This local high-water mark does not replace an external current resolver.
The categories are availability, rto, rpo, queue, recovery, cleanup, capacity, operability,
fixture. Each requirement payload binds category, definition, unit, comparison and integer
threshold. Availability/capacity are minimum comparisons; time/recovery/queue limits are
maximum. Operability/fixture use minimum one and binary measured values. A definition's
physical meaning and unit compatibility are protected declared input, not inferred here.

`observe` imports one complete source-cut successor with its own exact predecessor. It
binds the current profile, the Digest of that entire profile payload, and exact window.
Measurements bind the same profile/target/body Digest and include a same-clock window,
`measured` integer or `unavailable` null, and sorted source refs. Source record payloads
bind exactly the same measurement; only immutable `source-fact` or governed
`runtime-recording` kinds from configured owners are accepted. Extra unused support,
duplicate identity, borrowed Digest or wrong target/profile is rejected atomically.
A complete successor must include every measurement previously accepted for the exact
profile, including measurements from incomplete cuts. A later subset cannot erase known
conflict. This finite slice has no evidence-withdrawal/correction protocol.
Repeated equal values from distinct observations are consistent; differing values or
partial windows remain unknown. Measured windows cannot end in the future of import.

`evaluate` consumes the exact current profile and measurement cut (or absent cut), using
its own exact predecessor. Inactive/expired profile, open window, incomplete cut, missing,
unavailable, wrong-window or conflicting required data yields `unknown`; otherwise a
failed bound yields `not_satisfied`, else `satisfied`. Append-only evaluation history is
never rewritten. Ingesting a later cut, revoking/superseding the profile or advancing past
expiry invalidates positive consumption immediately. A new evaluation must be issued.

`consume` is read-only and requires the oracle's exact current tick; advancing clock
knowledge is a separate command. It validates current profile/evaluation/cut and all
subject/scope/input/policy/failure/window bindings; only candidate applicability may be
true. Every higher-level grant field remains false. Exact command replay returns only
its historical reference and receipt; it cannot create a fresh decision or restore
positive consumption. Different-payload replay is rejected. Full-history reconstruction
and type-aware state checks precede public APIs. Getter/result data are detached copies.

The single protected clock/epoch prevents global-clock inference. Source/cut retention
and truthful complete input are premises, not measured facts. Invalid input causes no
state change, so a real adapter must retain newly learned revocation/conflict knowledge
outside this oracle and must not later present an older cut as complete/current.
