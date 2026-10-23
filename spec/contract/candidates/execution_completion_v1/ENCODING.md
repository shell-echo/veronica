# Finite encoding and transaction boundary

Source keys are exactly source/config/bridge/inputs/history from immutable CT126.
Original segmented source26/64KiB, history18, native512KiB/48records/8MiB bounds
remain; local source and event segments additionally use existing JCS bounds.
The successor history is an ordered list of at most5 typed event/result entries:
at most4 native events (also subject to inherited total native4) and1 fresh
settlement. Replay outcomes must match, and duplicate/reordered entries reject.

A settlement event has exactly request/inbox/authorization. Request fields are
operation/idempotency/attempt/completion/work/command/expected_obligation/
current_workorder/current_run/ownership/inbox_digest. The Inbox envelope uses the
original consume Schema, with Execution issuer, original outstanding obligation
as expected, deterministic fixed-effect value, no forward, matching idempotency
and exact envelope Digest. It is checked against owned CT126 records; native
consume is never executed. Native destination guards are checked on a disposable
native reconstruction. Execution's separately owned transaction writes real facts.

Separate `read_authorization` binds the entire event, raw source basis, inputs,
actual current WorkOrder/Run/ownership and obligation. It is needed for both fresh
and historical responses; it may change across retries. Fresh settlement checks
current references and original ownership. Historical same identity requires the
whole original event; a different valid attempt/identity may resolve the fixed
prior effect with the original effect/current plan and fresh read. Neither adds a
history entry. Domain authorization binds every request field independently.

The original admission slot stays occupied forever. Completed revision2 retains
revision1 and exact completion/message/current-settlement bindings. Only its own
current slot advances, with receipt/watermark/idempotency/unsent intent in one
stage. Source ordering is one exact route/sequence1, never a global watermark.
Fault hooks before-commit and after-commit expose whole transaction absence or
presence. BP04 obligations, Context head, original intents and native phase stay
unchanged. Every generic grant remains false. The scope is a protected serial
fixture model, not durable storage, actual credential verification or physical
Workspace fencing.

Work obligation current is obligation_current inside the original workspace_work
slot. The native current map and its closed WorkOrder/Run Schema stay unchanged.

Authorization IDs bind complete payload bytes. Fresh commits bind settlement and
read references; historical responses check both against known bindings. Changes
in current/effect/read decisions therefore use distinct canonical identities.
Native workspace_completion stores only refs/identity/event Digest. Full packet
and result are encoded once in the segmented successor tail; native state retains
its original aggregate64KiB limit, including four native events plus settlement.
