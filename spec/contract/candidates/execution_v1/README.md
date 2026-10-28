# Execution-state reference candidate

**Unissued partial Contract candidate.** This directory encodes the execution-state
portion of accepted r27 as a deterministic fixture model. It does not issue facts,
permissions, Contract acceptance, GateResult, Evidence or runtime guarantees.
[CT06](../../../../plans/CT06_EXECUTION_STATE_MACHINE.md) defines the exact scope.

## Run offline

From the repository root, using the trusted host interpreter:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/execution_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/execution_v1/run.py tests
```

The launcher verifies the existing admitted interpreter, eight packages, nine
archives and installed tree before/after isolated execution. It separately consumes
r27 with the exact external trust tuple in the plan; no historical Blueprint is
read. No install, network, service, dispatch, cleanup or publication occurs. The
`--tool-root` option supports a separately copied admitted tree for no-Git exports.
Tool input/source integrity assumes a trusted host and exclusive filesystem ownership.

## Delivered behavior

The closed JSON Schema checks requests, complete fixture oracle envelopes and trace
files. The source catalog equals the entire exact member 02, including rules outside
this slice. The model implements all five WorkOrder rows and all thirteen AgentRun
rows; create-root is exclusively inside WorkOrder creation. Operation names carry a
fixture type prefix to distinguish otherwise equal labels, not a new public API.

Every request binds the complete fixture current cut, exact requested atomic phase
set, actor/lineage and idempotency. An A result constructs immutable revisions,
current slots, identity/admission/checkpoint/wait claims where applicable, causal
references, its disposition and publication intents in one detached state replacement.
B preserves execution state; an optional C audit append is separate. Exact replay
returns the original result even after later state changes, without new permission.

Tests exercise finite transitions, absent/current races, arbitrary forbidden edges,
missing/stale/negative/wrongly bound evidence, parent/child atomicity, reduction-only
control, checkpoints and ownership, Handoff wait preservation, cleanup uncertainty,
required/optional child results and cancellation precedence. Crash-before/after
cases compare pure model copies; they do not prove persistence under real crashes.

## Coverage and explicit boundaries

| r27 member 02 source | CT06 encoding / remaining work |
|---|---|
| Execution boundary; State and immutable inputs; Serialization and A/B/C | Closed requests and reference reducer, immutable criteria/current revisions, result phase binding, claims, replay and separate audit. Live authentication/currentness, store CAS and publication are Application obligations. |
| WorkOrder and AgentRun matrices | Every row implemented; create-root only as part of create. All unlisted phase edges reject. Synthetic tree-wide compare schedules fixture races; real compare scope follows the source. |
| Multi-agent and control; Handoff and ancestor restrictions | Direct children only, prebound result roles, exact authority/control-sequence inputs, immutable responsibility/wait, unique terminal-cut consumption and monotonic reductions. BP03 decisions are supplied oracles. |
| Termination, cancellation and recovery races | Sticky required failure/cancellation; all descendants closed; current effects/cleanup/results; fresh ownership/fencing, exact unused checkpoint and retained wait. Required child roles in this fixture profile require success; optional roles do not. General owner-defined criteria evaluation is supplied by the BP01 oracle, not a new closed platform criteria language. |
| Context/Conversation, Context Engineering, Workspace/results | Full source retained; only exact cut/criteria predicate bindings consumed. Detailed schemas, policies, merges, capacity/loss/provenance evaluation remain F01.3/F01.4. |
| Recovery and client observation | Execution checkpoint/continuation reference model delivered. Context/history/Workspace/provider/side-effect cut internals, BP04 migration and snapshot/event/reconnect protocols remain their owning slices. Non-authoritative observations cannot apply state. Conflicting late evidence requires governed result-consumption review; this model does not implement the downstream result consumer/investigation service. |
| Cross-slice boundaries and required cases | BP02/BP03/BP04 inputs remain exact external fixture records. No credential, grant, accounting, physical attempt, Artifact, Gate or platform maturity is issued. End-to-end tests combining the real owners remain required. |

A positive oracle is an explicit test assumption, not evidence that a permission or
physical outcome exists. [Encoding details](ENCODING.md) document this distinction.
