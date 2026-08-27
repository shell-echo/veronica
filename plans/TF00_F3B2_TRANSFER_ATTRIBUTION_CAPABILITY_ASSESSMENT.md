# TF00 F3B2 transfer attribution capability assessment

## 状态

`accepted`。这是在 timeout observability recovery 已 `blocked` 后的独立、只读 ProjectControl assessment。其 exact candidate 已通过 independent `0 blocker / 0 major / 0 minor` review。判定结论是：在不改变 immutable helper 或锁定运行边界的条件下，当前 runner 不具备可靠、脱敏且可归一化消费的传输子阶段归因能力；不派发技术 writer、artifact acquisition、service 或 retry。

## 已证明事实与问题

- F3B2 的唯一 diagnostic retry 已在 `temporalio-1.31.0-cp310-abi3-darwin-arm64`、initial host `files.pythonhosted.org` 的 `download-transfer` 边界失败。没有 `DEV_SERVER_OBSERVATION.json`；task-local lifecycle root 与任务临时父目录已删除，7233 未监听，工作树无漂移。
- 当前 F3B2 runner 只能在 immutable F3B1 `download_artifact()` 调用的外层捕获异常，因而只能稳定报告 artifact ID、locked initial host 与 `phase=download-transfer`。它没有 helper 内部操作的完成或失败信号。
- immutable helper 内部包含 `open_response()` 的连接/请求/响应路径和 `stream_verified_body()` 的 header/body-read 路径，但这些边界都不经当前 helper public result 或异常类型归一化后暴露给 runner。
- F3B1 helper、locked URL/Digest、版本、deadline、host、retry policy 与 network boundary 都是只读输入；既有 lock 明确禁止 helper 修改、monkeypatch、额外网络探测和持久失败产物。

## 判定结论

- 现有证据只能稳定支持 artifact ID、locked initial host 与 `download-transfer`；它不能可靠区分连接、请求/响应或正文读取，更不能把本次 timeout 归为 DNS、TLS 或任一 helper 内部操作。
- 因为任何细分标签都需要修改 immutable helper、改变对 raw exception 的安全归一化契约，或引入额外网络证据，本计划不派发技术修正、不授权第三次运行，也不修改锁定输入。
- F3B2 保持 `blocked`，F3B3 不得派发或运行。后继如果要评估 helper 边界的变更，必须先以新的、已索引并独立 review 的切片明确安全、兼容、供应链、测试与重新执行成本。

## Scope

1. 用现有源码、execution lock 与测试的只读证据判定：在不改变 immutable helper 或锁定运行边界的条件下，外层 runner 是否能可靠地把 `download-transfer` 再细分为连接、请求/响应或正文读取。
2. 将判定、依据、F3B2/F3B3 阻断状态和后继恢复的必要授权记录为 self-contained ProjectControl；不依赖 Git history、命令流水或临时目录保存唯一事实。
3. 若判定为不可行，明确不派发技术 writer、不授权真实执行，并规定任何后继调查必须另建并独立 review 的切片，先解决 immutable helper 边界与安全/兼容影响。

## Non-goals

- 不修改 F3B1 immutable helper、F3A artifact lock、F3B2 runner、verifier、tests、URL、Digest、版本、deadline、资源上限、TLS policy、host、retry policy、cache、package manager、global install、credential 或 service flags。
- 不下载 artifact、访问网络、创建 scratch、启动 service/worker/workflow、绑定 socket、运行 T2/T3，或创建 observation、日志、report、SQLite、Contract、Application 或 Module 资产。
- 不把该 timeout 归因于公网、远端、Temporal、DNS、TLS、本地网络或 Veronica 架构；也不把 helper 内部存在的控制流误报为本次失败发生的子阶段。
- 不把本计划的 review、源码阅读或阻断判定提升为 feasibility disposition、selection、Gate/Evidence、BP05 输入或 F3B3 dispatch authority。

## 适用输入

- 根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、本计划、`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md` 与 `plans/TF00_F3B2_TIMEOUT_OBSERVABILITY_RECOVERY.md`。
- current selected accepted r24 tuple 与 F1/F2/F3A/F3B1 已接受输入；它们保持只读。
- `feasibility/tf00/f3/acquire_runtime.py` 的 immutable downloader、`DEV_SERVER_EXECUTION_LOCK.md`、`execute_dev_server.py`、`verify_dev_server_unit.py` 与其既有 tests；它们只作为只读分析对象，不构成改动授权。

## 所有权边界与阶段

### ProjectControl capability-assessment candidate

当前 writer allowlist 恰为：

- 本计划
- `plans/README.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- `STATUS.md`

同一边界只有一个 writer。该 candidate 已通过未参与修改者的 independent `0 blocker / 0 major / 0 minor` review；本计划至此闭合。该 assessment 不授权技术文件、外部副作用或 F3B3；任何非零后继 finding 仍不得作为接触网络或修改锁定输入的理由。

## 验证

- exact four-path scope、`git diff --check`、regular UTF-8/LF、无 secret、链接/路径核对与 `STATUS.md`/计划索引/current TF00 状态一致。
- 只读核对：外层 wrapper 对 immutable `download_artifact()` 仅有单次调用边界；helper 的 `open_response()` 与 `stream_verified_body()` 内部阶段不向该 wrapper 暴露受归一化的阶段结果；execution lock 禁止改变 helper 或以额外网络探测补足证据。
- 复验 F3B2 verifier 只作为 protected-path 未漂移检查；它不得执行 artifact acquisition、service 或 feasibility result。

## 停止条件

- 任一受保护技术路径、locked input 或本计划 allowlist 外路径被修改；出现 secret、持久失败产物、网络/service 副作用，或 ProjectControl review 非 `0/0/0` 时立即停止。
- 如果仅凭现有边界不能可靠区分 helper 内部子阶段，结论必须为“不具备细分归因能力”；不得用错误字符串、耗时、单次观察、重试次数或假设的网络行为补充。
- 本计划不因 review 通过而授权 F3B2 retry、F3B3 dispatch 或任何 implementation 写入。

## Rollback

未提交 diff 只撤销本计划 allowlist；已提交的错误 ProjectControl 记录使用新的显式 successor 修正，不重写历史。不得删除或修改既有 blocked recovery 记录、immutable technical candidate 或 accepted upstream input。

## 偏差与剩余风险

如果判定不可行，根因和 helper 内传输子阶段仍是 unknown；这不是关于网络、远端或 Temporal 健康状况的负面结论。改变 immutable helper 即使能增加可观测性，也会引入 lock、供应链、兼容、测试与重新执行成本，必须由后继独立切片显式评估和授权。
