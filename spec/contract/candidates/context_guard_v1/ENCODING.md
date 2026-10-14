# CT60 finite composition encoding

`Model(governance, safety, history=())` constructs actual CT59 and CT27 owners from
closed keyword dictionaries. CT27 holds actual CT26/22/15 models. It does not accept
an arbitrary duck-typed source checker or a caller-owned runtime object. Original
models, schemas, helpers and fixture inputs are byte-pinned in `pins.py`; the
launcher checks the accepted r27 trust tuple and admitted tool bytes. No Git is
required. History is bounded to 64 events / 16 MiB and each event to 1 MiB, in
addition to every stricter native schema/value/history bound.
Large safety envelopes use the original CT27 per-request/record/database admission;
the wrapper charges all components plus outer framing. It never flattens that
already validated envelope into CT01's separate 64 KiB single-value profile.
Consumption identity hashes the small vector of separately validated complete
source and Context digests plus every outer field; no proof bytes are omitted.

The four closed event shapes are:

- `governance`: an exact CT59 `owner` issuance or `observe` event. Consumer events
  cannot be smuggled through this path.
- `safety-owner`: actual CT27 `decide` or upstream-only `content` issuance. Its
  native adapter excludes downstream handling or authorization consumption.
- `observe-safety`: a schema-valid CT27 `consume-interpretation` shaped envelope.
  This validates the source-base/input-cut, immutable reference bindings, lineage,
  semantic slot conflicts, identity claims, classification retirement and revision
  watermarks. It records knowledge, not a positive interpretation or read result.
- `consume`: `idempotency`, a CT59 consume event in `source`, a CT07 envelope in
  `context`, exact CT26 `safety` and CT27 `interpretation` refs, and the current
  stored safety `observation` ref. Consumers cannot supply another safety database.

Both source observations use the current outer timestamp. Advancing one clock
requires refreshing the other observation before use. Newly observed adverse
policy/evidence/source knowledge persists independently of failed consumption.
Recovery replays the complete ordered outer journal and its protected bootstrap;
it cannot use a state-only dump as a substitute for negative knowledge.

`consumer_ref` and `destination_ref` bind the complete native source request and
CT07 request. The latter includes the exact Context ref, whose payload includes
its target/attempt/source cut. These are local typed projections, not physical
routes or new owner facts. CT27 independently verifies its source subject/cut,
representation, closure, resource/scopes, destination and intent-to-CT26 operation
payload. The complete safety BP01 database must exactly match the Context's BP01
records/current set. CT08's original lossless projection is recomputed; each
projected row and every native source ancestor is compared in full. Multi-source
projections reject, including multiple message occurrences; none is silently lost.

`bind_source` binds the two native CT08 safety predicate identities to actual
owner refs. `bind_context` binds the Context source predicate to the complete
source request/current governance refs and its safety predicates to the same
CT26/27 refs. Both preserve protected outcomes and rebuild the ordered predecessor
links; runtime compares the exact encoding and separately runs the real owners.
Bindings are not permission producers. All required native predicates still need
unique current positive rows and native validation.

A fresh query calls CT59's actual current privacy/retention/hold consumption on a
detached model, so it produces no persisted CT59 read receipt. Within the same
serial snapshot CT60 stages actual `consume-safety` and `consume-interpretation`
receipts, revalidates current decisions and runs actual CT07 validation. Only then
may `fixture_context_consumable` and `fixture_source_consumable` be true. Failure
returns no source, Context or records and commits none of those staged receipts.
It may journal the failed outer identity. `check_read` performs the same current
checks without committing any receipts/history. Exact `apply` replay returns
historical metadata with no source/Context and cannot renew access; altered payload
under an existing identity rejects. A fresh use needs a fresh identity or a fresh
read-only query, both subject to current observations and decisions.

CT59 classifies full native source payloads; CT26 separately classifies projected
unit bytes. Both maps are validated by their actual owners; they are not aliased.
CT26 normalized privacy/lifecycle/export inputs remain protected policy inputs;
this slice adds an independent mandatory CT59 current read of the identical
original source, not a general CT23/24-to-safety predicate producer. CT07 other
predicates and native CT08 handling/final authorization/export remain protected.
Role/target selection, capacity/quality, authentic complete owner inputs,
source currentness and serial ownership remain explicit premises. Real detection,
physical export, resource enforcement, durable multi-owner transactions, other
modes and all remaining owner joins are outside this finite result.
