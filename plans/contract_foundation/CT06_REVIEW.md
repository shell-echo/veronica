# CT06 execution-state candidate review

## State

Corrected exact-candidate security and semantic rereviews each returned **0 blocker /
0 major / 0 minor**. Initial security counts were 0/3/0 and semantic counts 0/2/0;
all five findings are closed with no new or open finding. CT06 is accepted and closed
as a Repository slice. Its artifacts remain an unissued partial Contract candidate,
not a Gate, operation permission, live execution engine or complete Contract.

## Delivered scope

Five WorkOrder and thirteen AgentRun rows, with create-root only inside WorkOrder
create; immutable/current revisions, complete atomic phase sets and publication/
claim construction, A/B/C separation, exact replay, parent/child topology and
monotonic controls, Handoff terminal-cut consumption, checkpoint single continuation,
separate ownership/fencing, terminal predicates and cancellation/failure precedence.
Criteria are a documented finite fixture profile with explicit external owner oracles;
Context/Workspace and full BP03/BP04 decision/record schemas remain separate.

## Findings and corrections

- SEC-R1-M1: Digest/decimal regexes admitted trailing LF. All Digests now have exact
  71-character length; revisions/control sequences are bounded and digits-only.
  Opaque refs, decision/proof request Digests and decimal suffix tests reject invalid tokens.
- SEC-R1-M2: reference identity/revision could change Digest across applications.
  Consumed/generated refs now share an atomic immutable binding registry. Predicate
  role/issuer changes and grant/accounting/cut/fencing/result/criteria/wait/checkpoint
  rebinds reject before application; exact same-Digest reuse remains valid.
- SEC-R1-M3: equal denied results could collapse different audit sources. C now binds
  the source application, exact decision, request Digest, disposition and independent
  order. Same audit identity/different source conflicts; exact replay preserves order.
- SEM-R1-M1: propagated cancellation used a new child request identity as its cause.
  Child stop/drain now explicitly binds the committed ancestor cancellation decision;
  propagation retains that origin, while a new cancellation has absent source and
  requires independent control/intervention authority. Actual inherited-cancel traces
  now close parent and child cancelled; independent required-child cancellation remains failed.
- SEM-R1-M2: common negative guards were tested only on representative operations.
  Every applicable positive row now receives wrong identity/Digest/lineage, stale
  decision/current comparison, refused/unknown decision, replay and changed-payload
  tests. Both WorkOrder and AgentRun forbidden phase matrices are exhaustive;
  standalone create-root remains denial-only and its valid atomic create is tested.

## Validation

Corrected current and no-Git isolated executions pass **7 traces / 54 transitions
and 41 tests**. No-Git contains only r27 architecture, not a historical fallback.
CT01-CT05 regressions already passed unchanged against r26 at 78/32, 57/33, 55/28,
56/34 and 58/32; the correction does not change any of those inputs. Scope, UTF-8/LF,
links, Python syntax and standard Git checks pass; owned scratch is removed and
protected sources/tools are unchanged. These remain finite model checks, not real
crash/concurrency/currentness evidence. Initial 46/33 results did not close findings;
only corrected results describe the current candidate.

## Deviation and remaining risk

The reference model uses exact full-tree fixture cuts for deterministic races;
actual CAS scopes remain prescribed by Blueprint. Oracles assert authenticity,
currentness, lawful handling and physical knowledge without proving them. The local
required-child criterion means child success, not a new universal criteria language.
Tool provenance/exclusive filesystem assumptions and CT01 parser limitations remain.
Complete F01, F02-F11, Contract composition/conformance and Application remain open.

## Final independent verification

Both reviewers independently passed 7 traces / 54 transitions and 41 tests on the
corrected exact committed candidate, verified the original findings and protected
input stability, and returned 0/0/0. Standard Git checks pass. The final closeout
only records these results and the remaining scope; implementation bytes are unchanged.
