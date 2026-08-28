# TF00 F3B1 successor technical design and dispatch

## 状态

`accepted`。这是首轮 candidate 被独立审查发现三项 Major 后形成的 distinct
ProjectControl correction successor。它只冻结后继技术候选的边界、验证和一次真实 acquisition gate；
本候选已通过未参与修改者的 independent `0 blocker / 0 major / 0 minor` review，至此完成 ProjectControl
closeout。后继 technical candidate 尚未创建；本计划本身不获取 artifact、不访问网络、不启动
service/worker/workflow，也不生成 observation。

## 目标与已知缺口

- legacy F3B1 的 `RUNTIME_OBSERVATION.json` 没有 helper、failure-phase contract 或 verifier identity，
  不能为新 helper 提供 attestation。legacy `feasibility/tf00/f3/` 树保持 immutable，并继续由现有
  exact-tree verifiers 消费。
- 新 helper 需要在受限下载器自身的控制流边界记录有限、脱敏的本地 phase；它不得把一次 I/O failure
  外推为 DNS、TLS、远端、网络或 Temporal 根因。
- 新 observation 必须同时绑定 successor helper bytes、phase contract bytes 和 successor verifier
  bytes，并且只能在完整受限 acquisition、runtime/version inspection、cleanup 与适用验证成功后
  独占发布。失败、超时、中断或部分运行不得产生 observation。

## Scope

1. 冻结独立 successor namespace：后继技术候选的精确根为
   `feasibility/tf00/f3b1_successor/`，不得复用或覆盖 legacy `feasibility/tf00/f3/` 文件。
2. 冻结后继技术候选的初始 exact allowlist：
   - `feasibility/tf00/f3b1_successor/README.md`
   - `feasibility/tf00/f3b1_successor/FAILURE_PHASE_CONTRACT.md`
   - `feasibility/tf00/f3b1_successor/RUNTIME_LOCK.md`
   - `feasibility/tf00/f3b1_successor/acquire_runtime.py`
   - `feasibility/tf00/f3b1_successor/verify_runtime_unit.py`
   - `feasibility/tf00/f3b1_successor/tests/test_acquire_runtime.py`
   - `feasibility/tf00/f3b1_successor/tests/test_verify_runtime_unit.py`
   - `feasibility/tf00/f3b1_successor/RUNTIME_OBSERVATION.json`（仅成功 gate 后由 runner 独占生成，
     technical candidate 阶段必须缺失）
3. 冻结有限、脱敏 phase model 与可验证 transition graph。稳定 phase identity 仍为
   `preflight`、`connect`、`request`、`response-headers`、`redirect-validation`、`response-body`、
   `artifact-validation`、`archive-inspection`、`archive-extraction`、`runtime-probe`、
   `dependency-probe`、`cleanup`。run-level graph 为
   `preflight -> artifact-loop -> archive-loop -> runtime-probe -> dependency-probe -> cleanup`；其中
   `artifact-loop` 与 `archive-loop` 是 verifier 内部的非发布概念节点，不属于 observation phase enum；
   每个 artifact 的 graph 为 `connect -> request -> response-headers -> response-body ->
   artifact-validation`，若 response 是受允许的 redirect，则唯一额外边为
   `response-headers -> redirect-validation -> connect -> request -> response-headers`，随后才可进入
   `response-body`。每个 archive 的 graph 为 `archive-inspection -> archive-extraction`；artifact/archive
   的重复只允许发生在递增的明确 ordinal 上；redirect hop 受 artifact lock 限制，最多一次 302，`hop-ordinal`
   只能从 0 递增到 1，禁止第二次 redirect。verifier 使用严格字典序比较
   `(scope-rank, item-ordinal, hop-ordinal, phase-rank)`：run-level scope rank 为 0，artifact 为 1，archive
   为 2，runtime 为 3，dependency 为 4，cleanup 为 5；artifact 的每个 redirect hop 递增 `hop-ordinal`
   后才允许重新进入 `connect`，新 artifact 递增 `item-ordinal` 并将 hop 归零，archive 同理递增 item ordinal。
   对未知、跳跃、非法回边、重复 ordinal 或无法判定一律 fail closed 为 `unknown-phase`，不得回退到更宽标签。
4. 冻结脱敏 failure code 集合：`deadline`、`io-error`、`protocol-error`、`validation-error`、
   `resource-limit`、`cleanup-error`、`unknown-phase`。failure record 只允许 artifact stable ID、
   已锁定 initial host、phase identity、code 和是否完成 cleanup；不得写入 raw exception、URL/query、
   response headers/body、credential、临时绝对路径、DNS/TLS 结论或供应商私有输出。
5. 冻结 provenance binding：successor verifier 必须在同一 verification pass 中计算并绑定
   `acquire_runtime.py`、`FAILURE_PHASE_CONTRACT.md`、`RUNTIME_LOCK.md`、静态测试与自身 verifier 的
   SHA-256；成功 observation 必须包含这些 digest、successor namespace/contract identity、exact
   artifact-lock digest、受限版本事实和 cleanup proof。observation 还必须包含 `observation_sha256`，其值
   固定为 canonical sorted UTF-8 JSON（最终 LF）中移除 `observation_sha256` 字段后的 SHA-256，并固定
   `observation_digest_basis=canonical-json-with-observation_sha256-omitted`；verifier 与未来 F3B2
   successor 必须重算并比较该 digest，同时显式比较 `RUNTIME_LOCK` digest 与 observation digest。任何
   digest、identity、namespace、phase 或 observation schema mismatch 均拒绝消费。
6. 冻结未来 F3B2 successor 的消费顺序：只有 successor observation、helper/contract/lock/verifier
   digests、observation 自身 digest 重算、完整性验证、技术 candidate review 与运行后独立 observation/closeout
   review 全部闭合后，新的 F3B2 verifier 才能显式消费该 exact input；
   legacy F3B2、legacy observation 与 F3B3 不得消费 successor input。
7. 冻结测试矩阵：技术候选必须覆盖每个 phase 的正向转移、每种脱敏 failure code、deadline/interrupt/
   partial transfer、phase skip/duplicate/unknown、raw-error/secret/path/header/body redaction、
   helper/contract/verifier/lock/observation digest mismatch、stale or pre-cleanup observation、
   observation-on-failure、无 observation 的 cleanup 与 no-Git exact-tree projection。测试必须使用
   synthetic fixtures；测试阶段不得访问网络、启动 service 或创建持久产物。
8. 冻结一次性 actual acquisition gate。技术候选完成独立 `0/0/0` review、pre-acquisition verifier
   通过、工作树和锁定输入无漂移、task-local scratch parent 可用且观察目标不存在后，才可由后继单独
   dispatch 授权一次完整 F3B1 successor acquisition/runtime/version-inspection。该次运行继续复用
   legacy 已锁定 artifact/version/deadline/resource/security 边界，只允许受限 HTTPS acquisition，
   不启动 service/worker/workflow，不运行 T2/T3，不修改上游输入。运行无论成功或失败都必须完成
   lifecycle-root、PID、socket、listener、temporary-file、global-state 与工作树核对；只有全部成功
   且 cleanup evidence 完整时才可独占创建 observation。
9. 冻结 post-run closeout gate。observation 创建后，必须由未参与 technical writer 的独立 reviewer 对
   observation 自身 digest、helper/contract/lock/verifier digests、phase graph、exact artifact binding、
   cleanup evidence、输入/工作树/监听/进程/temporary-root/global-state 无漂移和 no-Git projection 做一次
   immutable post-run review；该 review 必须为 `0 blocker / 0 major / 0 minor`，且记录为 successor
   closeout。review 未通过或缺失时，observation 不得被新的 F3B2 verifier 消费，F3B2 successor 与 F3B3
   均保持 blocked。
10. 冻结 rollback：候选或测试失败时保留可审查 diff，使用新的 successor 修正，不原位修改 legacy
   文件；实际运行失败时不得重试、复制或手工补写 observation。成功 observation 一旦发布即 immutable，
   后续修正必须另建 successor namespace 和计划。

## Non-goals

- 不修改、重写、复制或重新解释 legacy F3A/F3B1/F3B2、r24、F1/F2 输入、artifact URL/Digest、版本、
  deadline、资源上限、TLS policy、host、retry policy、cache、package manager、credential 或 service flags。
- 不定义 DNS/TLS/连接/请求/远端/Temporal/架构根因，不把 phase label 提升为 Veronica 领域事实、Contract、
  compatibility promise、Gate/Evidence、selection、BP05 input 或 maturity conclusion。
- 不在本候选内创建 `feasibility/tf00/f3b1_successor/**` 技术文件、获取 artifact、访问网络、创建
  scratch、启动 service/worker/workflow、绑定 socket、运行 T2/T3、发布 observation/report 或形成 disposition。
- 不派发 F3B2 successor、F3B3 或任何 Application/Contract/Module writer；F3B2 继续 `blocked`。

## 适用输入

- 根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、本计划、
  `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`、
  `plans/TF00_F3B1_SUCCESSOR_PROVENANCE_CONTRACT_READINESS.md`、
  `plans/TF00_F3B1_F3B2_OBSERVABILITY_SUCCESSOR_READINESS.md`、
  `plans/TF00_F3B2_TIMEOUT_OBSERVABILITY_RECOVERY.md` 与
  `plans/TF00_F3B2_TRANSFER_ATTRIBUTION_CAPABILITY_ASSESSMENT.md`。
- current selected accepted r24 tuple、已接受 F1/F2/F3A/F3B1 输入、legacy F3B2 technical candidate 与
  `feasibility/tf00/f3/` 的 lock/helper/verifier/tests/observation；全部只读。

## 所有权边界与阶段

### ProjectControl technical-design/dispatch candidate

本候选的 writer allowlist 恰为：

- 本计划
- `plans/README.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- `STATUS.md`

本候选已通过 independent `0/0/0` review，现接受上述技术设计和后继 dispatch。该接受不创建技术
文件或 observation；它只允许后继技术候选在下列 exact allowlist 内独立写入并接受审查：

### 后继 technical candidate

后继 writer 的 exact allowlist 恰为 Scope 第 2 项八个路径。writer 必须从 review 后未漂移的 HEAD
锁定 transient execution baseline；技术 candidate 完成前不得 acquisition、network、service 或
observation。后继 technical candidate 自身必须另行取得 independent `0/0/0` review；该 review 不等同
于一次 actual acquisition 的授权，也不等同于运行后 observation/closeout review。运行后 closeout review
必须由未参与 technical candidate 修改的独立 reviewer 执行，并在 F3B2 consumption 前闭合。

## 验证

- ProjectControl：branch/HEAD、三棵树、四路径 scope、计划索引一致性、`git diff --check`、regular
  UTF-8/LF、链接、secret 与禁止路径核对；不得出现 successor technical file、observation、listener
  或持久 scratch。
- Design：检查 phase enum、failure code、脱敏字段、单调顺序、digest-bound provenance、legacy
  isolation、F3B2 consumption order、一次性 acquisition gate、rollback 与停止条件之间无矛盾。
- 后继 technical candidate：exact-tree/no-Git verifier、静态 digest、自测与上述 synthetic matrix；所有
  tests 必须无网络/无 service，失败时 observation 必须缺失。
- Actual acquisition：仅在后继 technical candidate 独立 review 与单独 owner dispatch 后执行一次；
  成功/失败均须核对 cleanup、listener、进程、temporary root、global state、输入和工作树，且不得把
  运行结果直接写成 feasibility disposition。成功发布 observation 后必须再取得独立 post-run
  observation/closeout review=`0/0/0`，否则 F3B2 不得消费。

## 停止条件

- 任一 protected input、legacy path、allowlist、phase/code/schema、digest、版本、安全或资源边界漂移；
  review 非 `0/0/0`；出现 secret、raw error、网络/service 副作用、持久 failure artifact、残留进程/端口/
  scratch；立即停止并保留可审查 diff。
- successor helper、contract、verifier 与 observation 不能形成同一 digest-bound provenance；不得复用、
  复制、重写或重新解释 legacy observation，successor 保持 blocked。
- actual acquisition 任一阶段失败、超时、中断或 cleanup evidence 不完整；不得重试、创建 observation、
  派发 F3B2 successor 或 F3B3。
- actual acquisition 虽成功但 post-run observation/closeout review 缺失或非 `0/0/0`；不得让 F3B2
  消费 observation，不得派发 F3B3，必须保留 observation 和 finding 供新的显式 successor 处理。

## 偏差与剩余风险

phase label 只会缩小新 helper 的本地 failure boundary，不能证明 timeout 的系统或远端原因。新 successor
还会承担一次受限 artifact acquisition 的网络、供应链、时间和 cleanup 成本；即使 acquisition 成功，也
只提供 digest-bound runtime observation，不形成技术选型、正式支持或成熟度结论。

## 首轮 candidate review

首轮 candidate 的 independent review 为 `0 blocker / 3 major / 0 minor`：phase 集合未冻结可验证
transition graph 且 redirect 顺序与 legacy helper 不一致；provenance 未明确 observation 自身 byte digest
及未来 F3B2 对 `RUNTIME_LOCK`/observation digest 的显式验证；actual acquisition 后缺少独立 post-run
observation/closeout gate。该 candidate 保持 immutable unaccepted history；
本文件的上述 graph 与 digest-basis 是 distinct correction successor 的修正，不原位重发行首轮 candidate。
