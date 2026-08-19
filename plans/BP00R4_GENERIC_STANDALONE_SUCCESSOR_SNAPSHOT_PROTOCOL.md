# BP00R4 通用独立后继快照协议

## 状态与阶段

`in_progress`。BP00R4 是 BP00-owned ProjectControl slice，目标是在任何下游 Blueprint
writer 选择 future standalone successor package/member boundary 之前，准备一个有限、可
独立审查的 architecture-decision envelope。本文件本身只是 P0 plan-only candidate：它不
授权 B0 architecture execution、B1 canonical writing、revision/ADR/protocol identity
issuance、AcceptanceRecord、trusted tuple 或 BP01 recovery。

BP00、BP00R1、BP00R2 与 BP00R3 保持 `accepted`。r7 是 current selected accepted
Blueprint input；r5/r6 是 immutable unaccepted historical Candidates。BP01 保持
`blocked`，BP02-BP05 保持 `planned`。

## 背景与问题

r7 以 repository-shaped `standalone_snapshot` 消除了 r4 `base_plus_delta` 的 recursive
resolution input。它的 accepted authority 只绑定
`veronica-blueprint-kernel-v1-revision-0007`：固定 package path、固定 four-member
canonical list、r7 metadata 与 `veronica-blueprint-snapshot-c14n-v1` physical resolution。
该 authority 没有定义一个 future successor 如何拥有不同的 revision identity、package path、
canonical-member list、metadata/canonicalization version 或 verifier mapping。

BP01 因而不能把 r7 的 exact package boundary 推断为自己可以创建 future `02_...` member
或其他 successor topology 的授权。这个缺口属于 BP00 revision packaging authority，不是
BP01 reconciliation 或 writer 可以修补的事项。

## Scope

B0 在单独 owner authorization 后只能准备并锁定下列 BP00 architecture decisions；本 P0
不决定其具体答案：

1. future successor BlueprintRevision 的 authority-issued opaque identity issuance rule，
   candidate boundary 与 immutable identity binding；不得预分配、重用或以数字连续性推导
   identity。
2. standalone successor package 的 exact selected-tuple, package-path, canonical-member-key
   与 physical-resolution model，以及是否和如何保持 repository-shaped portable export。
3. future canonical member list 是否可以 revision-specific、其 ordering/member-count/Digest
   inclusion rule，以及 downstream slice 可以提出 member purpose、但不能自行改变 packaging
   protocol的 boundary。
4. metadata schema、canonicalization identity、Digest framing、compatibility and versioning
   rule；不得悄悄扩展 r7-specific
   `veronica-blueprint-snapshot-metadata-v1` 或
   `veronica-blueprint-snapshot-c14n-v1`。
5. explicit revision selection、no-Git/no-discovery/no-base/no-historical-authority input、
   portability/export 与 rollback semantics。
6. complete ordered effective ADR declaration and binding model：future Decision Revisions
   必须有 independent immutable identity，且 effective set 不得通过 family/name, numeric
   suffix, `latest`/`current`, directory order 或 Git 推断。
7. AcceptanceRecord 与 package-external trusted tuple 对 exact successor identity, Digest
   及 final complete ordered effective ADR set 的 revision-scoped interaction；integrity,
   review, Git and ProjectControl 不得替代 lifecycle/trust authority。
8. noncanonical verifier boundary、positive/negative fixture contract，以及 B1 exact
   writable path set 的 locking rule。

B0 必须先判断上述规则应是受限的 successor protocol，还是可被 future BP01-BP05 slices
消费的 general protocol；P0 不预先假设其适用范围，也不使任何 downstream slice 获得
canonical writing authority。

## B0、review 与 B1 boundary

- 在 P0 independent review 通过且 owner 单独授权前，B0 不得开始。获得该授权后，B0 只能
  修改 `STATUS.md`、`plans/README.md` 和本计划；不得修改 BP01 plan、任何其他
  ProjectControl path 或 `spec/blueprint/**`。
- B0 只创建 architecture-decision preparation and resolution candidate。它不创建 canonical
  Blueprint bytes、AcceptanceRecord、trusted tuple、verifier 或 fixture files，也不宣告
  accepted。
- B0 完成后必须冻结新的 immutable Repository candidate。未参与 B0 writer 的 independent
  reviewer 只能对该 exact candidate 做 read-only architecture review；mutable worktree 或
  general B0 state 不能替代 review target。只有 `0 blocker / 0 major / 0 minor` 才能通过，
  否则 fail closed。
- 只有 B0 candidate review 为 `0/0/0` 后，repository owner 才能另行明确授权 B1。B1 的
  exact writable path set 必须由 B0 locked decision 给出，future B1 writer 不得自行决定。
  本计划不预授权 B1。

## BP01 recovery dependency

BP01 继续 `blocked`。只有 BP00R4 accepted 后，才允许产生新的 BP01 reconciliation
candidate。其恢复顺序固定为：

```text
BP00R4 accepted
  -> BP01 reconciliation candidate
  -> independent read-only review of that exact candidate at 0/0/0
  -> owner-authorized blocked -> ready
  -> separate owner dispatch
  -> ready -> in_progress
  -> new clean/no-lock/no-drift writer baseline
  -> BP01 canonical writer
```

reconciliation 不恢复 `ready`，review verdict 不执行状态转换，`blocked -> ready` 不构成
dispatch，旧 readiness verdict、dispatch 与 writer baseline 不得恢复使用。BP01 的 future
writer boundary 必须由 BP00R4 accepted authority 和 post-BP00R4 reconciliation 共同锁定，
不得在本 P0、B0 或 BP01 当前计划中预设。

## Non-goals

- 不创建、修改、预发或暗示 `veronica-blueprint-kernel-v1-revision-0008`、任何后继
  BlueprintRevision、ADR identity、metadata identity 或 canonicalization identity。
- 不修改 `spec/blueprint/**`、r2-r7、verifier、fixture、AcceptanceRecord、trusted tuple、
  Contract、Application、Module、TF00、Gate/Evidence 或 implementation。
- 不修改 BP00R3 accepted plan、BP02-BP05 plans、README 或 `docs/**`。
- 不执行 BP01 reconciliation、`blocked -> ready`、dispatch、execution-baseline lock 或
  canonical writer。

## Applicable inputs and ownership

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划、BP01 plan、
  `spec/blueprint/AGENTS.md`。
- accepted r7 [snapshot README](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0007/README.md)、
  [Decision Revisions](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0007/DECISIONS.md)、
  revision-scoped [AcceptanceRecord](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0007/ACCEPTANCE_RECORD)
  与 noncanonical [verifier](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0007/verify_revision.py)。
- r7 has Blueprint Digest
  `sha256:b9ced7debc0b6e9350e0215f0f54827405d8a84a3bbc7314d1452b363c814fd2` and trusted
  tuple `veronica-repository-owner` /
  `9f02210e-3a17-45ce-a542-21fc30eed1f5` /
  `sha256:308e823b9066ffbb0fb3bd21d2973113ce32cc3fa9a7145e47586021565499a9`.

BP00 owns successor packaging, snapshot identity, canonicalization, verifier boundary and
acceptance interaction. BP01 owns its future execution/context/workspace/multi-agent
semantics only after an accepted upstream package permits a revision-scoped writer boundary.
This plan is ProjectControl, not Blueprint authority.

## Validation

Before freeze, validate branch/worktree/index/untracked, single worktree, no Git lock, no
second writer, exact changed paths, Markdown relative links and `git diff --check`. Re-run
r7 strict accepted-consumption with its exact trusted tuple and r4 strict accepted-consumption
as a protected historical regression. Confirm `spec/blueprint/**`, r2-r7, BP02-BP05, README
and `docs/**` are unchanged.

The P0 candidate may modify only:

1. `STATUS.md`
2. `plans/README.md`
3. `plans/BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md`
4. `plans/BP00R4_GENERIC_STANDALONE_SUCCESSOR_SNAPSHOT_PROTOCOL.md`

## Stop conditions and rollback

Stop immediately if accepted r7 input, its trusted tuple, its strict accepted-consumption,
the BP00/BP01 ownership boundary, the exact four-path scope, or the clean single-writer
environment drifts. Do not repair r7 or choose successor architecture from this plan.

Before commit the plan-only candidate can be discarded. After commit, corrections require a
new explicit ProjectControl candidate; accepted packages and shared history are never
rewritten. A plan/review/commit does not accept BP00R4 or authorize B0, B1, BP01 recovery, or
any maturity conclusion.

## Remaining risks

The required successor protocol may expose an incompatibility between r7's exact four-member
model and a future revision-specific member list. It may require a new versioned metadata or
canonicalization identity, but that is a B0 decision and must not be inferred from this plan.
Until the architecture decision, review, canonical candidate, acceptance, and separate BP01
reconciliation chain all close, BP01 canonical implementation remains prohibited.
