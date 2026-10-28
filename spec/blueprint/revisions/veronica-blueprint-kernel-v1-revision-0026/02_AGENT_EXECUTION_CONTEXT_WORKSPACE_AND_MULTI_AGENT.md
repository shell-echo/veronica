# Agent Execution Context Workspace and Multi-agent Architecture

## Scope and authority

This document is a normative member of
`veronica-blueprint-kernel-v1-revision-0026`. It refines BP01 execution,
Context, Workspace, Recovery, and multi-agent semantics inside the accepted BP00
boundary. It makes no lifecycle, acceptance, Contract, Application, Gate,
Evidence, implementation, or maturity claim.

This standalone snapshot does not read a base package, historical package, Git
object, repository state, registry, `current`, `latest`, directory scan, or
implicit fallback. The complete applicable architecture content and ordered
Decision Revision payloads are local to the selected package.

## Execution boundary

The governing execution relation is:

```text
accepted admission decision
  -> WorkOrder
  -> root AgentRun
  -> explicit child AgentRuns and governed capability interactions
  -> explicit terminal or unresolved outcome
```

WorkOrder and AgentRun remain separate fact boundaries. An AgentRun has one
role/topology within an execution tree. A Runtime, model, scheduler, workflow
engine, callback, or provider observation may be recorded as protected input but
cannot supply a current state, an authorization decision, a transition, a
recovery choice, or a terminal outcome.

Applied state change uses one current predecessor, a decision binding,
compare-and-write, one new immutable revision, and durable publication intent.
Creation uses expected-absent; later application uses expected-current. Denied
comparison, denied decision audit, and applied state update are distinct outcomes.
No denial simulates a successful state change, and no audit order is presumed to
be a state-generation order.

`WorkflowRun` is Adapter-private-or-removed unless a later BP00-owned decision
admits it after independent consumer, writer, transaction, compatibility, and
migration evidence. It is not an alternate execution identity or a state-machine
alias.

## Multi-agent and control boundary

Spawn and Handoff are governed decisions. A successful spawn binds the parent,
creates one child, establishes its initial state, narrows its capability and
Accounting Authority-issued references, and records publication intent together.
Handoff only targets the source's direct child. Requests involving self,
ancestor, sibling, unrelated descendant, cross-branch, cross-WorkOrder, stale,
or unresolvable lineage fail closed.

The AgentRun tree alone carries execution responsibility, grant consumption,
reduction-only cancellation, and result ownership. A separate collaboration or
dependency topology may describe coordination but never grants authority,
control, Workspace write permission, grant expansion, accounting responsibility,
or result ownership.

Control commands bind final authorization, ControlAuthority, lineage, and
idempotency. Exact commands reject drift or seek a new decision. Cancellation is
monotonic: it can shrink permitted work but cannot enlarge scope, state, grant,
capability, budget, capacity, or continuation rights.

## Context and Conversation

Conversation, Context, Workspace, and Memory concepts remain accepted Platform
Governance refinements. BP01 assigns their execution meanings, but no exact type
is promoted to Kernel Core or moved to another admission category here.

Conversation distinguishes creator/owner, participants, visibility, author/actor,
and authorized read, append, branch, share, and revoke operations. Tenant lineage
does not imply same-Tenant Principal access. Conversation history enters an
ExecutionContext only through an immutable authorized source cut. Revocation or
policy drift is evaluated before future consumption; historical material cannot
restore visibility by being copied into Context.

Memory concepts have an explicit fact authority, scope, provenance, execution or
Context role, source-cut use, and cross-session reuse meaning. BP03 independently
owns privacy, consent, retention/deletion, classification, retrieval
authorization, export, isolation, and audit predicates. BP01 consumes them and
does not duplicate their lifecycles.

## Context Engineering

An active ExecutionContext records the exact immutable sources selected for one
attempt. It preserves provenance and trust classification, orders conflicting
instructions under explicit precedence, projects content into a selected target
representation, and allocates bounded context capacity. Content, representation,
media type, and capability are distinct; an opaque retained object does not gain
parse, render, execute, model-consume, or control authority.

Prompt, conversation/history, memory, retrieval, tool/provider output, model
output, skill/artifact, and external content never become final control input just
because they appear in Context. Model action intent is not an operation
authorization decision. Every side-effecting dispatch revalidates the current
final authorization and applicable grant, policy, credential, scope, and
Accounting Authority-issued reference.

Selection, ordering, projection, allocation, pruning, explicit truncation,
compaction, offloading, retrieval, invalidation, recovery, and quality are
separate operations. Derived results retain lineage, omissions, uncertainty,
transform reason, and depth; they do not overwrite sources or silently discard
content. Lossless and lossy compaction are not conflated. Source revocation,
authorization drift, classification drift, and model/window/target changes
re-evaluate whether a result may be consumed.

BP02 owns exact offering compatibility, selection, reselection, and fallback
results. BP01 consumes that result to assemble Context and cannot turn target
selection into Context authority or accounting authority.

## Workspace and results

A Workspace contribution is read through one immutable source cut and governed
head. Fork, sharing, merge request, merge decision, merge policy, and conflict
outcome are explicit. Only an authorized `merged` decision writes an
expected-current successor. Cross-ClientApplication and cross-Tenant merges fail
closed; cross-Workspace merging requires policy and compatible lineage.

No filesystem arrival order, provider handle, Runtime session, collaboration
edge, or unrecorded shared write can decide a merge. BP01 may surface an
ArtifactRevision source or ArtifactPromotionRequest; BP02 owns Artifact lifecycle
and delivery eligibility.

Complete and partial model outputs retain their exact invocation, source-cut, and
content provenance. An observed output is consumed only under a current
authorization/policy decision; a partial or unknown result never becomes a
successful outcome by inference.

## Recovery and client observation

A RecoveryCheckpoint binds an AgentRun source, Context/History source cuts,
optional plan/step watermarks, Workspace head, side-effect watermark, provider
binding observation, protected provider checkpoint reference, and old fencing or
lease. Resume creates a new execution ownership boundary and fresh fencing; it
does not resurrect a stale owner. One checkpoint has at most one successful
continuing successor.

Potentially dispatched side effects remain unresolved until governed
reconciliation. BP01 consumes a BP04-reconciled migration outcome when one is
required but does not own transport delivery, attempt reconciliation, migration
lifecycle, delivery reliability, or operational convergence.

BP01 defines the semantics of client-visible state, outcome, snapshot, and event
relationships. Client cursors, receipts, transport sessions, and rendered state
are not authoritative state. BP04 owns delivery, ordering, gap/replay, cursor
handling, disconnect/reconnect reliability, and operational convergence. A
reconnect is reauthorized, detects gaps, and converges from governed
snapshot/event sources without silently losing progress or duplicating effects.

## Cross-slice boundaries

BP01 does not own the Accounting Authority's budget/capacity ledger, entries,
reservations, consumption, returns, corrections, settlement, or closure. It binds
execution to a current, same-lineage, non-expanding Accounting Authority-issued
reference and fails closed when that reference is missing, revoked, stale,
forged, cross-WorkOrder, or otherwise unresolvable.

BP02 owns capability, provider, module, offering, model, artifact, and operation
completion lifecycles. BP03 owns security, tenancy policy, credentials, usage,
and data governance predicates. BP04 owns reliability, attempt/reconciliation,
delivery, migration, and operability. BP05 owns witness, freeze, and Evaluation.
No ownership is transferred by this document.

## Boundary checks

The architecture requires positive and negative future validation for transition
CAS, A/B/C separation, Spawn/Handoff lineage, grant contraction, control
monotonicity, source-cut provenance, instruction precedence, explicit context
loss, revocation and target drift, Workspace conflict handling, checkpoint
single-successor behavior, unresolved side effects, and client reconnect gaps.
These requirements are architecture obligations, not committed fixture files,
Contract schemas, Gate/Evidence results, or implementation evidence.
