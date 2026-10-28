# CT86 finite parent-owned result encoding

## Bootstrap and owners

`Model(source, authority_source, continuation_history, source_config, inputs, history=())`
accepts original CT83 constructor inputs and complete wrapper history, a separate
original CT43 parent-source configuration, exact CT86 contract inputs and the new
complete journal. The constructor reduces the original inputs through CT83, requires
exactly one applied continuation with consumed wait, an open WorkOrder, running
root and succeeded/closed required direct child. The initial tree is fully reduced,
never imported. The CT58 writer is transferred once; CT82 remains frozen provenance.
All original immutable criteria and child/wait facts are retained and sealed.
The old CT83 wrapper event identities are reserved, not replayed as CT86 commands.

The independent parent source starts empty with a different operation owner identity.
Every shared canonical reference across child and parent source bindings must have
the same immutable Digest. Shared exact inputs are allowed; conflicting Artifact,
content, source or operation revisions reject the whole staged observation. Its private `capability-invocation`
reference domain is `ct86.parent-invocation.v1`: exact full continuation commitment,
initial whole-tree cut, parent criteria, actor/scope, parent and immutable source
configuration. Equal output bytes do not equate operations or results. Only one
generic operation revision with one required final output and no separate delivery
eligibility requirement is accepted. Native handling/security/accounting/source
premises remain independent; no Dispatch fact or effect permission is produced.

## Closed event union

- `parent-source`: exactly `{kind, envelope}` with original CT43 envelope. The
  original reducer retains complete observations, guards, current/high-water state,
  replay claims and publication intents. Historical wrapper replay creates no new
  native source observation. Further source observations are accepted after parent
  close to retain adverse knowledge without mutating the closed execution facts.
- `authority`: exactly `{kind, envelope}` with original CT58 authorization or approval
  observation only. The new entry exposes no continuation/control execution API.
- `execution`: exactly `{kind, transition, witness}`. Transition has original CT58
  shape and original CT06 envelope, targets only the parent and same WorkOrder,
  and is protective `run.request-stop` (complete/failure), `run.record-drain` with
  no new control, or `run.close`. Only close carries a witness. Original CT58 requires
  database/decision/command absent for these pure convergence transitions. Handling
  still governs evidence; no new business grant is required merely to record cessation.

All wrapper kinds share one idempotency namespace, excluding reserved bootstrap
identities. Exact full-event replay returns detached historical disposition with
all grant flags false and no new application. Changed payload conflicts. A denied
native B is retained and cannot become A under the same identity. Different current
proof/source needs a new request identity. Native expected-current checks include
all three current facts. Only original CT06 applies execution, claims and declared
publication intents; child/criteria/wait invariants are independently checked.

## Parent current-result witness

`witness()` requires stopping parent plus a new native CT43 consume after an applied
parent request-stop. It compares wrapper observation with the actual latest source
journal event. Receipt must be conformant, same current operation/completion, exact
private parent invocation and one final output. The original Artifact owner replays
its complete history/content and requires current, nonempty exact output bytes.
Historical consume, a decide alone, unresolved/denied source, missing/partial/old
Artifact and child-source substitution cannot satisfy the witness.

`ct86.parent-own-current-result.v1` binds exact CT86/CT83 inputs, continuation base,
initial/current whole-tree cuts, parent/criteria/child/wait claim, actor/scope,
parent-source configuration, invocation, complete source journal digest, current
command/consume/operation/completion, source cut, output and Artifact/content.
`ct86.parent-result.v1` supplies a separate BP01 result identity, and the results
predicate binds that result and exact native request. Neither proves independent
parent criteria, failure absence, lawful handling, effects or cleanup. Native
failure precedence remains intact, including when parent semantic output completed.
The new entry never mutates child outcome or closes WorkOrder.

## Atomicity, recovery and capacity

`apply` validates owned state, stages the complete model, reduces the event, seals
all mutable caches and commits once. Before-commit failure leaves the previous
state; response loss after commit recovers by full original bootstrap plus complete
new journal and resolves exact replay without duplicate successors. Caller views,
new replies, historical replies and nested results are detached. No caller seal is
accepted; seal is a corruption check, not authorization or authenticated evidence.

All original owner/event budgets remain. Wrapper limits: 2 MiB/event, 100000
expanded occurrences/depth48/string262144 per event, 64 new events, and 16 MiB
charged full bootstrap plus journal. Retained state has exactly four complete fixed
segments: CT82 provenance/source, CT58 authority/execution, parent CT43 and wrapper
bootstrap/history/claims. Each has 100000 occurrences/depth48/string262144; aggregate
structural ceiling is 400000 occurrences. Their full encoded bytes share one 8 MiB
state limit and another 8 MiB seal limit. Repeated objects are charged each time;
no truncation, dynamic segmentation or proof omission. Bounds run before dependent
copy/encoding. Native CT43 retains its own 16-event limit and all other native limits.

Simulated local atomicity is not physical durable storage. Authentication, true
external currentness, cleanup, general dispute blocking and all broader profiles
remain unproved. No original input or CT56 assembly is automatically relabelled.
