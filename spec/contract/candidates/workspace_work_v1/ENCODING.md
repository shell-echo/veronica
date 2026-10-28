# Work admission encoding and owner transaction

Private version is `ct121.workspace-work.v1`. The
[closed Schema](schemas/work.schema.json) references pinned CT117 primitives,
CT120 complete merge/execution types and their original dependency schemas.
Native JCS, reference identity and raw limits remain unchanged.

Source shape is exactly sources/allocation_history/current/history. CT120's
maximum15 bounded raw segments plus its active event produce16; up to four local
native events and one admission give maximum21 raw event/source segments. Exact
count/shape preflight precedes copies/reconstruction. Every raw segment and
normalized journal entry/owned field retains native64KiB/depth/node/string bounds.
No aggregate-source allowance expands a native budget. Native/work mixed journal
has at most5 entries, normalizes list/tuple input and stores event plus expected
result. Result is only compared with actual replay; it cannot create facts.

Work request contains operation admit-workspace-merge, idempotency, assignment,
full merge request, current_workorder, current_run and ownership. Complete merge
bytes equal the active intent and the source envelope Digest equals its immutable
CT118 bound. Request command Digest is distinct from the full native envelope,
proofs and database Digest; both are retained. This includes target/head,
contribution, policy, actor, purpose and full lineage. Key is actual WorkOrder
identity/full lineage, independent of caller payload, holder or config.

workspace-work-authorization has a per-key identity, positive ref revision and
exact record Digest. Payload is BP03-Authorization issuer/key, entire command
Digest, source Digest, CT121 inputs, actual native grant/accounting refs, closed
independent predicate flags, current and allowed. All flags must be true; required
unknown/false/missing/extra fields reject. The protected source commitment covers
all original/allocation/activation raw bytes. Current native refs belong to the
complete command and are checked against this owner at first admission.

workspace-work-admission identity is derived from the WorkOrder key, exact active
ref and full merge Digest. Its payload retains input locks, exact active and
allocation/Lease/holder-Binding refs, originating/active/current Execution sources,
merge intent, merge_command_digest over that request, the original merge_digest
over the native envelope, source/command/auth Digests and request identity. One owner slot
claims this assignment/operation irrespective of request idempotency. The same
transaction stores workspace-work-obligation with that admission/current
ownership/command and state outstanding, plus a not-sent publication intent.
Native WO/Run current refs remain phase facts; admission does not fake a phase
transition. Admission and obligation are added to the same Execution history.

Native operations use the original candidate reducer and permission proofs.
Every new A advances actual native current. B results preserve denial/unresolved
knowledge. A subclass predicate at the candidate transition blocks confirm-suspend,
run.close and wo.close while this obligation is unresolved. It never commits a
native completion and then attempts to undo it. Restrictions/progress/waits keep
the slot; no observation, timeout or retry clears it. There is no completion
producer here. Before/after-commit faults apply to work and local native steps.

Exact work replay revalidates protected command/authorization and returns the
same original fact with historical=True/fresh=False, even after restrictions.
It does not re-run current eligibility as a new admission. Native exact replay
is original historical knowledge. Neither appends a journal entry or starts
new work. Restore checks one new entry and exact actual result for every supplied
entry; duplicate, outcome-changing reordered or output-only entries reject.
Trailing history omission is not detectable global latestness; protected complete
serial histories are a premise and earlier prefixes describe earlier cuts.

All public values are detached. Typed seals cover source, active/input/key caches,
full ordered journal, native state/dispositions/decision bindings/audits and the
work slot, including byte distinctions for boolean/numeric aliases. No other
entry point consumes this slot automatically. No live authentication, global
currentness, physical execution, resource-use/actual-write permission, complete
effects/checkpoint/fence/suspension or higher maturity follows.
