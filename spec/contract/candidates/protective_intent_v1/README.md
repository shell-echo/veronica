# Unified protective intent lifecycle candidate

The [lifecycle plan](../../../../plans/CT103_UNIFIED_PROTECTIVE_INTENT_LIFECYCLE.md)
and [configuration preflight plan](../../../../plans/CT104_NATIVE_CONFIG_PREFLIGHT.md)
govern one current private implementation for source mapping, publication
knowledge, Inbox/final consumption and minimal client observation. Four earlier
implementation directories are replaced; no compatibility wrapper or historical
bootstrap parser remains. This unissued candidate is not an Application service.

A native CT30 owner first validates configuration. Bounded raw scope/actor/lineage,
streams and fixed route metadata can reject a mismatch before expensive source
replay. Missing required raw config leaves reject explicitly. These checks do not
authenticate raw input: a complete genuine CT98 source is still reconstructed once
on every potentially successful construction, with route identity checked against
its validated Run only afterward. All live
stages share one full native CT30 owner and its canonical envelope journal.
`Model(source, config, inputs, history=())` supports `prepare()`, `apply(envelope)`,
`prepare('consume')`, `history()`, `bootstrap()`, `snapshot()` and `knowledge()`.
Config lineage/scope/actor must match that exact source. Bootstrap restoration
replays all source and native envelopes through the same lifecycle checks.

One source mapping commit precedes bounded native publish/ack and receive/consume.
Every operation keeps independent current writer, authorization/handling/Lease,
fencing and protected observation checks. First receive requires a real publication
attempt/receipt and freezes the consumer's publication prefix; receipt success is
not a consumer permission. New publish stops after first receive. Protected late
ack for an existing attempt remains appendable before or after final consumption;
its independent knowledge cannot change the fixed prefix, consumer plan or final.
The fixed consuming plan binds that complete prefix and raw source. Final
receipt/state/watermark share the actual native consuming transaction.
Historical queries use a disposable whole owner; live state/claims do not grow.

Only actual final consumption enables `view()` and `reconnect(envelope)`. Client
responses contain exact minimal suspending progress, snapshot and anchor after
all eleven original CT07 predicates and full cut/source/request/current checks.
Unknown full Run fields stay omitted. Cursor gap is an observation; it grants no
execution or result-use permission. Fresh native Inbox knowledge requires newly
bound read proofs. Reads are pure and all outputs are deeply detached.

Nineteen complete segments, thirteen raw, retain full source/material/mapping/final,
every mutable native field and complete presentation/own inputs. Aggregate16MiB
plus equal typed seals; original64KiB client/native documents,128-record and native
history/budget limits stay unchanged. No second wrapper journal/claim index or
selective source cache is persisted. See [encoding](ENCODING.md).

Run `python3 -I -S -B spec/contract/candidates/protective_intent_v1/run.py tests`
with the existing admitted tools. `smoke` selects three meaningful integration
methods. The full suite contains18 unique methods covering the replaced32-method
functional scope plus configuration preflight. Fast negative-only sentinels prove
zero source replays for rejected profiles; genuine success, native B rejection,
trusted route identity and restore still use actual native source validation.

This observes a closed source cut. Full Run/global latestness, physical owner
fencing, completed suspension/checkpoint/resume, original Run transaction repair,
real policy/transport/persistence and Contract/Application/Gate qualification
remain open. Derived client records do not join an earlier native transaction.
