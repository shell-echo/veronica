# TF00 F3B1 successor provenance and failure-phase contract readiness

## 状态

`accepted`。这是 F3B1/F3B2 observability successor readiness 已接受后的独立、只读 ProjectControl readiness assessment。其 exact candidate 已通过 independent `0 blocker / 0 major / 0 minor` review。它冻结新 F3B1 helper 与 runtime observation 的 provenance/消费规则，为未来是否派发 F3B1 successor writer 提供输入；不修改或创建 helper、observation、verifier、tests、lock、网络执行或 retry。

## 已证明事实与问题

- current `RUNTIME_OBSERVATION.json` 记录 locked artifact、runtime/version、cleanup 与 r24/F1/F3A bindings，但没有 acquisition-helper SHA-256、helper identity 或 failure-phase contract identity。
- current F3B2 verifier 将四个 F3B1 static files 和 `RUNTIME_OBSERVATION.json` 分别以固定 digest 锁定；runner 另以固定 SHA-256 加载 `acquire_runtime.py`。这些并列完整性检查不能建立“该 observation 由某个新 helper 产生”的 provenance。
- 因此旧 observation 是 immutable historical F3B1 runtime/version fact，不能原位修改、重绑或作为新 helper 的 attestation。保持 old observation 作为新 helper 的成功证据会产生未证明的跨版本绑定。
- current `f3` exact-tree verifiers 也拒绝额外或替换 F3B1 technical paths。任何 F3B1 successor 必须与 legacy exact tree 隔离，并由新的 F3B2 successor 显式消费；不得就地修补 current F3B1/F3B2 chain。

## Readiness 结论

- legacy `RUNTIME_OBSERVATION.json` 继续是 immutable historical runtime/version fact。它既不能重写、复制或重绑，也不能作为 new helper、new failure-phase contract 或 successor F3B2 的 attestation。
- new F3B1 helper、failure-phase contract identity 和 successor runtime observation 必须由同一 successor verifier 以 digest-bound provenance 绑定。successor observation 只可在该 helper 完成一次独立授权的完整受限 acquisition/runtime/version-inspection、cleanup 与适用验证后独占发布。
- new F3B2 successor 只能在该 exact successor observation、helper contract、完整性验证和独立 review 都闭合后显式消费。F3B2 保持 `blocked`，F3B3 仍不得派发或运行。
- 该 readiness 不派发技术 writer：下一项必须是新的 F3B1 successor technical-design/dispatch 切片，先定义有限、脱敏 failure-phase model、successor namespace、F3B1/F3B2 verifier bindings、测试矩阵、实际 acquisition gate 与 rollback；这些输入目前尚未冻结。

## Scope

1. 冻结 successor provenance 规则：new F3B1 helper 的来源、byte digest、failure-phase contract identity 与生成它的 successor runtime observation 必须由同一 successor verifier 绑定；旧 observation 只能保留为历史输入，不能替代该 successor observation。
2. 冻结 observation 生成规则：successor observation 只能在新 helper 完成其完整受限 acquisition/runtime/version-inspection、所有 cleanup 与 applicable verification 后独占发布；因此其生成需要单独授权的一次真实 F3B1 successor acquisition，不能由测试、复制、手工编辑或 F3B2 retry 产生。
3. 冻结消费规则：新的 F3B2 successor 只能在新的 F3B1 successor observation、helper contract、完整性验证及独立 review 都闭合后，显式绑定并消费该 exact successor input；legacy F3B2 与 F3B3 不得消费它。
4. 冻结隔离规则：legacy F3B1/F3B2 assets 保持 immutable；后继资产必须置于独立 successor namespace，具体目录和 exact writer allowlist 由后续 dispatch 在锁定上述 provenance 规则后确定，不能由本计划预先写入技术路径。
5. 比较并记录：保留旧 observation、原位改写 legacy tree、以及独立 successor observation 三条路径。前两条分别缺失 new-helper provenance 或破坏 immutable/exact-tree boundary；只有独立 successor observation 可进入后继 writer planning，但不构成技术选型或执行授权。

## Non-goals

- 不定义具体 failure phase 枚举、异常类型、函数签名、observation JSON 字段、目录名或 technical writer allowlist；这些属于后继 F3B1 successor dispatch 之前的独立技术设计。
- 不修改 F3A、legacy F3B1、legacy F3B2、任何 accepted Blueprint input、URL/Digest、版本、deadline、资源上限、TLS policy、host、retry policy、cache、package manager、global install、credential 或 service flags。
- 不下载 artifact、访问网络、创建 scratch、启动 service/worker/workflow、绑定 socket、运行 T2/T3、创建 observation/report/SQLite，或形成 feasibility disposition、selection、Gate/Evidence、BP05 input。
- 不把 runtime observation provenance 的设计规则外推为 timeout 根因、网络/远端/Temporal 结论、兼容承诺或 F3B3 dispatch authority。

## 适用输入

- 根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、本计划、`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`、`plans/TF00_F3B2_TIMEOUT_OBSERVABILITY_RECOVERY.md`、`plans/TF00_F3B2_TRANSFER_ATTRIBUTION_CAPABILITY_ASSESSMENT.md` 与 `plans/TF00_F3B1_F3B2_OBSERVABILITY_SUCCESSOR_READINESS.md`。
- current selected accepted r24 tuple、F1/F2/F3A/F3B1 已接受输入，以及 existing F3B2 technical candidate；均保持只读。
- `feasibility/tf00/f3/RUNTIME_LOCK.md`、`RUNTIME_OBSERVATION.json`、`acquire_runtime.py`、`verify_runtime_unit.py`、`tests/test_acquire_runtime.py`、`DEV_SERVER_EXECUTION_LOCK.md`、`execute_dev_server.py`、`verify_dev_server_unit.py` 与其 tests；均仅作为只读分析对象。

## 所有权边界与阶段

### ProjectControl provenance/contract readiness candidate

当前 writer allowlist 恰为：

- 本计划
- `plans/README.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- `STATUS.md`

同一边界只有一个 writer。候选已通过未参与修改者的 independent `0 blocker / 0 major / 0 minor` review；本计划至此闭合。readiness assessment 只接受 provenance/contract 规则，不解除 F3B2 blocking，不授权 F3B1/F3B2 technical writer、actual acquisition、retry 或 F3B3。

## 验证

- exact four-path scope、`git diff --check`、regular UTF-8/LF、无 secret、链接/路径核对、current status 与计划索引一致。
- 只读核对 current observation schema 不含 helper identity/digest，F3B1 static files、observation 与 F3B2 loader/verifier digest 的独立绑定，以及 legacy exact-tree 对新增或替换路径的 fail-closed 行为。
- 证明三条路径的适用性判断：旧 observation 不足以 attestate new helper；原位变更违反 immutable/exact-tree boundary；独立 successor observation 可保留旧历史并建立 exact new binding，但仍需要后继技术设计、独立 review 和一次授权的真实 acquisition。
- 复验 F3B2 verifier 仅作为 protected-path 未漂移检查；不得执行 acquisition、service 或 feasibility result。

## 停止条件

- allowlist 外路径或任何 protected technical input 改动；出现 secret、network/service 副作用、持久失败产物，或 review 非 `0/0/0` 时立即停止。
- 如果 successor helper、failure-phase contract 与 successor observation 不能形成单一 digest-bound provenance，结论必须为 F3B1/F3B2 successor `blocked`；不得复用、复制、重写或重新解释旧 observation。
- 本计划不因 review 通过而授权具体 phase model、writer、actual acquisition、F3B2 retry、F3B3、T2/T3 或其他 implementation。

## Rollback

未提交 diff 只撤销本计划 allowlist；已提交错误 ProjectControl 使用新的显式 successor 修正，不重写历史。legacy F3B1 observation、helper、F3B2 blocked records 和 accepted inputs 都不得就地修改或删除。

## 偏差与剩余风险

新的 successor observation 将增加一次实际 locked acquisition 的网络、时间、cleanup、供应链和失败风险；在后继切片明确 exact controls、phase model、writer boundary、review 与 rollback 前，这些成本不可接受。即使成功，新的 phase label 只表示新 helper 的本地受限边界，不证明本次或未来 timeout 的远端、网络或架构原因。
