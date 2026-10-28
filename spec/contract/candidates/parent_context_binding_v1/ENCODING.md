# Protected parent Context source binding

`Model(context,parent,inputs,history=())` accepts complete primitive constructor
inputs. Context is exactly `{source,assembly,history}` for original CT94, with
an actually issued Context. Parent is exactly `{source,authority_source,inputs,
history}` for original CT83, with a successful required direct child and no
previous continuation. Inputs must equal the current finite contract inputs.
No supplied model, snapshot, seal, checker or callback is recovery authority.

The shared scope and actor must be byte-identical Principal inputs. Original CT94
Context actor is the exact original CT59 actor projection of that actor; Context
lineage equals all four projected parent Run lineage Digests and the projection
of the shared scope. Purpose equals the parent's admitted source purpose. Both
original owners retain and validate their own complete lineage graph; their
additional authenticated/service actors need not be identical. The Context row,
current ref and protected assembly attempt must agree.

The `attempt` in CT07/CT94 is an opaque protected ref. CT65's attempt association
alias and CT32's BP04-issued dispatch attempt are distinct. This profile binds
the opaque ref as part of a Context source used by a parent transition; it does
not issue or infer an actual execution/dispatch attempt-to-parent assignment.

Events are `context(envelope)` for original CT94 source owner/observation events,
`parent(envelope)` for original CT83 source/authority events, or
`continue(transition,consume,binding)`. Continue transition is the unchanged CT83
`{kind,transition,witness}`; consume is original CT94 `{kind:'consume',event}`.
History and idempotency keys have distinct kind domains. Same complete event is
historical and returns no native result, source result or fresh mapping; changed
payload under the identity conflicts. Native historical events cannot qualify.

`prepare(transition,consume)` stages complete cloned owners and actually performs
the current CT94 consume. It returns a detached binding proposal; live owners
remain unchanged and it grants no execution. Apply repeats this native decision
on staged owners and requires exactly the same binding. An old proposal or a
historical CT94 resolver report is insufficient.

The binding commits its version, complete CT95 contract inputs, whole original
parent request Digest, exact
current parent predecessor, original result cut and result-witness Digest, issued
Context/issuance/History/History issuance, opaque attempt, projected actor/lineage,
purpose, full causal consume and actual result Digests, current qualification and
complete source basis. Source basis uses eight fixed named JCS commitments over
the entire original raw producer, governance, safety, inputs, initial History,
assembly, complete current Context journal including this consume, and Context
contract inputs. The root commits that exact map under `ct95.context-basis.v1`.
No component, negative event or repeated material is omitted or flattened into a
native64KiB document.

For a qualified current Context, source_proof creates exactly one BP01
source_cuts predicate bound to the whole request and complete binding under a
separate `ct95` domain. Only that proof is normalized and the original decision
is re-sealed. The original result cut remains `data.cuts=[CT83 result_cut]`;
Context refs do not replace cuts or wait_resolved. Original CT83 rechecks the
current child/result/wait, original CT58 revalidates exact BP03 authorization and
original CT06 decides CAS/A/B/C. Source qualification alone is no permission.

Only A with one original parent successor creates a mapping. Its predecessor,
decision, committed source-proof input and original result cut are checked.
Original CT83 preserves the child and WorkOrder. A committed B/adverse result
retains its complete original owner knowledge and journal, without a mapping.
A fresh unresolved Context read retains negative source history and the outer
event, but never invokes parent application. Malformed/forged operations roll back
both live owners. No wrapper rewrites original input failures or hidden ownership.

Complete staging includes both native owner states and native seals, all mutable
caches and full constructor/journal material, idempotency and committed mappings.
Before-commit fault changes neither; after-commit response loss leaves one exact
outcome and replay is historical. Recovery constructs both original owners and
replays every complete outer event, rejecting duplicate/changed histories.
Snapshots, history, proposals and results are detached private inspection data.

`resolve(bootstrap,cut,inputs)` reconstructs complete `{context,parent,inputs,
history}`, requires one committed mapping for that exact original result cut and
returns historical provenance only. Grants are all false, original cut namespace
compatibility is false, execution-attempt assignment remains unknown and unknown
source dimensions are Workspace/effects/leases/Provider/Provider checkpoint/plan/
step. Source bundle and projection are null. It does not imply complete active
Context, joint CT92 binding, original CT08/61 observation or client release.

Original CT94/93/60/07 and CT83/58/06 limits remain unchanged. New composition has
32 fixed complete segments:9 Context fields plus9 seal fields,3 parent view fields
plus3 seal fields,7 bootstrap fields and1 wrapper. They share16MiB, with a separate
equal-budget outer seal; every segment has at most100000 expanded nodes, depth48
and string262144. Repeated material counts in full. Events2MiB, journal64 events/
16MiB including bootstrap. Bound before copying/JCS; no dynamic partition,
truncation, package, environment or native-limit change. This is a serial protected
in-memory candidate, without durable transport, external latestness or production.
