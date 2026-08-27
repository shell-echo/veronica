# TF00 F3B1/F3B2 observability successor readiness

## 状态

`accepted`。这是 F3B2 transfer attribution capability assessment 已接受后的独立、只读 ProjectControl readiness assessment。其 exact candidate 已通过 independent `0 blocker / 0 major / 0 minor` review。结论是：顺序 F3B1 successor -> F3B2 successor 是唯一未被现有边界排除的后继方向，但 runtime observation provenance 未闭合，因此尚不能派发任一技术 writer、修改 helper 或授权重新执行。

## 已证明事实与问题

- F3B2 的唯一 retry 只可靠归因为 `temporalio-1.31.0-cp310-abi3-darwin-arm64`、initial host `files.pythonhosted.org` 的 `download-transfer`。根因和 helper 内部子阶段仍是 unknown；F3B2 保持 `blocked`，F3B3 不得派发或运行。
- 已接受的 capability assessment 证明当前 F3B2 runner 只在 immutable F3B1 `download_artifact()` 的外层捕获单次异常，不能把 helper 内部控制流安全地归为连接、请求/响应、正文读取、DNS 或 TLS。
- F3B2 verifier 的 current/no-Git projection 固定消费 F3B1 的 `RUNTIME_LOCK.md`、`acquire_runtime.py`、`verify_runtime_unit.py`、`tests/test_acquire_runtime.py` 与 `RUNTIME_OBSERVATION.json`；runner 也以固定 SHA-256 加载 `acquire_runtime.py`。因此局部修改 helper 会立即使当前 F3B2 链 fail closed，不能作为 F3B2 内的 patch。
- 不读取 raw exception 文本的外层分类仍不能提供可靠阶段，且可能突破 URL/path/query、response body、credential 与临时路径不进入诊断文字的边界。额外网络诊断或 sidecar 改变受限 transport boundary，也不能作为替代方案。

## Readiness 结论

- 保持 current F3B2 或从外层 wrapper 推断阶段均不能提供可靠的新证据；out-of-band network diagnostics 同时越过既有 transport 与脱敏边界。它们都不是可派发的后继方案。
- 只有新的 F3B1 successor 先定义并验证受限、脱敏的 helper-level failure-phase contract，随后新的 F3B2 successor 显式重新绑定并消费该 successor input，才可能形成可审查的后继链。这个顺序不构成技术选型、兼容承诺或真实执行授权。
- successor 目前 `blocked`：必须先由新的独立 ProjectControl 切片冻结 runtime observation 对新 helper 的 provenance/消费规则，并据此明确 F3B1 static contract、verifier/test 更新、是否需要新 acquisition observation、F3B2 rebind 与每阶段独立 review 的最小 allowlist。未闭合前不得派发 F3B1 writer 或实际 acquisition。
- F3B2 保持 `blocked`，F3B3 不得派发或运行。后续需要的是 F3B1 successor provenance/contract 的 readiness 切片，而不是第三次 F3B2 retry。

## Scope

1. 比较并记录三个候选路径：保持当前 blocked 状态；在外层 wrapper 推断阶段；以及以新的 F3B1 successor 定义受限、脱敏的 helper-level failure-phase contract，随后由新的 F3B2 successor 显式消费。只判断适用性，不选择或实现技术方案。
2. 冻结顺序约束：任何 helper-level contract 只能先由 F3B1 successor 作为其自身输入和验证对象建立；F3B2 successor 只能在适用 F3B1 successor 的独立 review、完整性验证和 observation 语义闭合后消费它。F3B3 仍在两者之后。
3. 明确尚未闭合的问题：新的 F3B1 helper contract 是否要求重新获得 runtime observation，或能否以保持 immutable 的旧 observation 作为 historical input；在没有精确 observation-provenance 规则前，不得派发技术 writer 或真实执行。
4. 将 readiness 结论、阻断状态、后继 owner decision 与必要成本记录为 self-contained ProjectControl，不以 Git history 或临时执行记录作为唯一事实来源。

## Non-goals

- 不修改 F3A、F3B1 或 F3B2 technical files、任何 accepted Blueprint input、URL/Digest、版本、deadline、资源上限、TLS policy、host、retry policy、cache、package manager、global install、credential 或 service flags。
- 不为本次 timeout 指派 DNS、TLS、连接、请求、响应、正文读取、远端、Temporal 或本地网络根因；不把 helper 内部实现细节提升为 Veronica 领域事实或兼容承诺。
- 不下载 artifact、访问网络、创建 scratch、启动 service/worker/workflow、绑定 socket、运行 T2/T3、创建 observation/report/SQLite，或形成 feasibility disposition、selection、Gate/Evidence、BP05 input。
- 不预先授权 F3B1 或 F3B2 successor writer、真实 acquisition、F3B2 retry 或 F3B3 dispatch。

## 适用输入

- 根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、本计划、`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`、`plans/TF00_F3B2_TIMEOUT_OBSERVABILITY_RECOVERY.md` 与 `plans/TF00_F3B2_TRANSFER_ATTRIBUTION_CAPABILITY_ASSESSMENT.md`。
- current selected accepted r24 tuple、F1/F2/F3A/F3B1 已接受输入，以及既有 F3B2 technical candidate；均保持只读。
- `feasibility/tf00/f3/RUNTIME_LOCK.md`、`RUNTIME_OBSERVATION.json`、`acquire_runtime.py`、`verify_runtime_unit.py`、`tests/test_acquire_runtime.py`、`DEV_SERVER_EXECUTION_LOCK.md`、`execute_dev_server.py`、`verify_dev_server_unit.py` 与其 tests；均仅作为只读分析对象。

## 所有权边界与阶段

### ProjectControl readiness candidate

当前 writer allowlist 恰为：

- 本计划
- `plans/README.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- `STATUS.md`

同一边界只有一个 writer。候选已通过未参与修改者的 independent `0 blocker / 0 major / 0 minor` review；本计划至此闭合。readiness assessment 只接受上述阻断与顺序结论，不解除 F3B2 blocking，不授权任何技术或外部副作用。

## 验证

- exact four-path scope、`git diff --check`、regular UTF-8/LF、无 secret、链接/路径核对、current status 与计划索引一致。
- 只读核对 current F3B2 verifier/runner 对 F3B1 静态文件、runtime observation 与 helper SHA-256 的绑定；核对现有 outer wrapper 的单一调用边界及既有 capability assessment 的结论。
- 说明候选路径各自的失败原因或后继前提：外层推断不可可靠；out-of-band network diagnostics 越过当前受限边界；F3B1 successor 需要单独冻结 source contract、F3B1/F3B2 verifier binding、observation provenance、测试与重新执行授权。
- 复验 F3B2 verifier 仅作为 protected-path 未漂移检查；不得执行 acquisition、service 或 feasibility result。

## 停止条件

- allowlist 外路径或任何 protected technical input 改动；出现 secret、network/service 副作用、持久失败产物，或 review 非 `0/0/0` 时立即停止。
- 若无法明确新 F3B1 contract 与 runtime observation 的 provenance/消费规则，结论必须为 successor `blocked`；不得用旧 observation、固定 digest、错误文本或单次运行推断替代。
- 本计划不因 review 通过而授权 F3B1/F3B2 writer、reacquisition、retry、F3B3、T2/T3 或其他 implementation。

## Rollback

未提交 diff 只撤销本计划 allowlist；已提交错误 ProjectControl 使用新的显式 successor 修正，不重写历史。既有 F3B1 observation、immutable helper、F3B2 blocked records 和 accepted inputs 都不得就地修改或删除。

## 偏差与剩余风险

F3B1 successor 可能要求重新验证四个静态文件、runtime observation、其 no-Git projection、F3B2 consumption chain 和实际受限 acquisition；其确切最小集合尚未被本计划授权或确定。即使后继能安全提供阶段标签，标签也只描述受限下载器的本地 failure boundary，不证明远端、网络或平台架构原因。
