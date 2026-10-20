# Protected History issuance and consumption

`producer` is exactly `{seed, append}`. Seed contains exactly one current source,
Conversation and empty parentless branch with no predecessor/decision. Their
bytes and the original append predicates are protected inputs. The one-message
append addresses that exact branch and Conversation with the full Principal
lineage, exact projected actor and original purpose. It must actually apply on
the unchanged CT08 owner and produce message/turn/branch. Supplied owned
successors, History and extra sources are rejected.

`prepare_history(producer, scope, actor)` returns a detached proposal only:
`history` is a complete CT08-compatible History row, `append_result` is the actual
native response and `producer_cut` commits the complete producer document with
the admitted JCS encoder. History identity is the digest of the versioned
`ct93.history-id.v1` domain, scope, actor, actual branch and producer cut; its
payload is the complete native lineage/Conversation/branch/turns/messages. No
caller-provided History payload or ID is accepted by this issuer.

`Model(producer, consumer, inputs, history=())` takes consumer exactly
`{governance, safety}`, the complete original CT60 constructor inputs; inputs
is exactly `{scope, actor}`. Governance must use the exact original pre-append
seed and matching scope/actor. Its initial journal contains only owner/observe
events. Original CT60 also restricts initial safety history to owner issuance.
The new entry retains plain protected inputs and its full ordered journal, with
no caller owner/snapshot/checker or selectively copied state. On construction
and every context operation it constructs actual original owners, applies the
same raw append on CT59's original CT08 owner, compares its entire retained
state except schema machinery (including identities, bindings and replays), then
replays all preceding original CT60 events in order. Schemas are freshly loaded
from the pinned original sources; private reconstruction returns detached owners.

`prepare(identity)` returns only an issue request with idempotency, scope, actor,
purpose, exact Conversation and current branch, and expected null. `apply` accepts
exactly `issue(request)` or `context(event)`; no arbitrary native writer is added.
One issue atomically commits History, a `history-cut-issuance` record containing
the exact request, History ref, complete producer cut and causal append request
digest, a current issuance slot and a `history-publication-intent`. Intent fields
`transported` and `durable` remain false; no actual publication is performed.

Context events are the original CT60 governance owner/observation, safety owner/
observation or consume events. A new consume requires the committed issued
History row and exact append branch/Conversation/lineage/actor/purpose. The
original CT59 current read then verifies native whole-turn provenance, privacy,
retention/hold/lifecycle and original independent predicates. Original CT60
checks the exact Context/source projection and safety observation, actually
consumes CT26/27 and validates CT07. Source/predicate binding, current owners and
adverse observations remain independent requirements. Refusal is journaled with
no qualified History; observations and prior adverse knowledge survive replay.

Identical outer retries return only historical replay, no native response,
qualified History or fresh fixture flag. Changed payload under the same identity
is rejected. Native historical responses cannot become new wrapper commits.
Atomic staging covers the complete plain owner inputs/journal and issuer state.
Before-commit failure changes nothing; after-commit response loss retains one
commit, reconstructed from the original event journal. Inputs and all public
outputs are detached, and a bounded exact seal detects retained-state mutation.

Four fixed segments (producer, governance, safety, wrapper) share8MiB; a separate
equal seal is counted. Each segment has100000 expanded occurrences, depth48 and
262144 characters per string. Outer events remain2MiB, journals64 events/16MiB
including the complete bootstrap. Bounds run before copying, count repeated
occurrences, reject cycles and non-plain JSON, and never truncate/discount data.
The original per-native-document64KiB and CT59/60 component/journal limits remain
unchanged. No dynamic segmentation, package, storage service or new environment.

`snapshot()` includes `issued={history, issuance, publication_intent, current}`
after issue; `history()` returns the full ordered events. `resolve(bootstrap,
inputs)` accepts bootstrap exactly `{producer, consumer, inputs, history}` and
requires the same inputs and a genuinely reconstructed issue. Its complete
64KiB-bounded report contains History/issuance refs, producer cut,
`historical_provenance=true` and `unknown_context_assignment=true`. It grants no
new read or source-use permission. Omitted issuance cannot qualify; reconstruction
does not attest external completeness/latestness of a supplied protected journal.

Every operation/dispatch/execution/client-observation grant remains false.
`fixture_history_issued` and `fixture_context_consumable` describe only the
actual finite action. The original caller Context and opaque attempt have no
parent assignment issuer here. CT92 Workspace and CT83/08/61 full Run observation
are unchanged; their future joint source mapping, multiple sources/messages,
durable concurrency, real authentication/latestness, full Contract, Gate,
Application and production remain open.
