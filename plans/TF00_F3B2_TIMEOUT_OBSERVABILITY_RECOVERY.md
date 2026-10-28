# TF00 F3B2 timeout observability recovery

## 状态

`blocked`。ProjectControl candidate 与四路径 technical diagnostic candidate 均已通过 independent `0 blocker / 0 major / 0 minor` review；唯一允许的 diagnostic retry 已结束并在 locked artifact download transfer 阶段失败。该失败触发停止条件：F3B2 保持 blocked，F3B3 不得派发或运行，且本切片不再授权 retry。它只提供最小错误归因和 cleanup 事实，不把 timeout 解释为 Temporal、网络、锁定 artifact 或 Veronica 架构的结论。

## 已证明事实与问题

- 随后的干净环境调用通过 pre-smoke verifier 后以 `[Errno 60] Operation timed out` 失败。`DEV_SERVER_OBSERVATION.json` 保持缺失；task-local lifecycle root、loopback listener 和相关进程均已清零。
- runner 对 locked acquisition helper 的 `download_artifact()` 只向上传播原始 I/O error。service readiness 对 socket `OSError` 归约为明确的 readiness deadline error，因此当前证据把失败收窄为 acquisition network I/O，但不能识别具体 artifact 或 transfer 子操作。
- 唯一的 diagnostic retry 在全部既有 review gate 与新的 technical review 通过后执行。它以 `artifact_id=temporalio-1.31.0-cp310-abi3-darwin-arm64`、`initial_host=files.pythonhosted.org` 和 `phase=download-transfer` 失败；`DEV_SERVER_OBSERVATION.json` 未生成，task-local lifecycle root 与任务临时父目录均已删除，7233 未监听，工作树无漂移。受限环境拒绝直接枚举全局进程；控制流显示服务 `Popen` 位于该下载点之后，异常路径拥有 acquisition-child 与 lifecycle cleanup，因此没有把无法直接枚举的进程状态误报为额外观测。

## Scope

1. 将上述当前事实、cleanup 结果与 F3B2/F3B3 阻断状态记录为 self-contained ProjectControl，不把 Git history、命令流水或临时目录作为唯一事实来源。
2. 在独立 ProjectControl review=`0/0/0` 后，只允许四路径 technical writer 为每个 locked artifact download transfer 增加稳定、无 secret 的失败归因：artifact ID、已锁定 initial host 和 transfer phase；原始 error 只能作为 exception cause，不能写入 failure observation、持久日志或新文件。
3. technical candidate 经独立 review=`0/0/0` 后，允许恰好一次 diagnostic retry。该 retry 必须以 `python3 -B` 运行、使用新的 task-local scratch parent、复用完全相同的 locked artifacts/versions/deadlines/limits/gates，并继续只允许 loopback/SQLite/headless service seam。
4. retry 只用于区分 acquisition artifact/download-transfer 或确认现有 cleanup boundary；它不形成 feasibility disposition、selection、Gate/Evidence、BP05 输入或 F3B3 dispatch authority。

## Non-goals

- 不修改 F3B1 immutable helper、F3A artifact lock、r24、URL、Digest、版本、超时、资源上限、TLS policy、network host、retry policy、package manager、cache、global install、credential 或 service flags。
- 不保留或发布失败 observation，不创建额外日志、report、worker、workflow、T2/T3、SQLite persistence、listener、endpoint、Contract、Application 或 Module 资产。
- 不把单次 timeout 归因于公网、远端、Temporal CLI、Temporal server 或本地网络；未被新的受控观测证明的原因保持 unknown。

## 适用输入

- 根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、本计划与 `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`。
- current selected accepted r24 tuple 与 F1/F2/F3A/F3B1 已接受输入；它们保持只读且不因本切片重新解释。
- F3B2 pre-smoke candidate 的 existing technical lock、verifier、tests 和既有 independent `0/0/0` reviews；它们只作为后继修正的输入，不构成 retry pass 或 F3B2 closeout。

## 所有权边界与阶段

### ProjectControl candidate

当前 writer allowlist 恰为：

- 本计划
- `plans/README.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- `STATUS.md`

本阶段已完成并通过 independent `0/0/0` review。ProjectControl 当前事实和技术派发已闭合；它不授权新的文档以外 scope，也不把 review 外推为 retry pass 或 F3B2 closeout。

### 后继 technical diagnostic candidate

ProjectControl exact candidate 已通过 independent review=`0/0/0`；technical writer 的 exact allowlist 为：

- `feasibility/tf00/f3/DEV_SERVER_EXECUTION_LOCK.md`
- `feasibility/tf00/f3/execute_dev_server.py`
- `feasibility/tf00/f3/verify_dev_server_unit.py`
- `feasibility/tf00/f3/tests/test_execute_dev_server.py`

technical candidate 已通过 independent review=`0/0/0`，并已消耗单次 diagnostic retry。retry failure 使 `DEV_SERVER_OBSERVATION.json` 保持缺失；F1/F2/F3A/F3B1/r24 与所有其他路径保持只读。任何后继行动都必须是新的、已索引且独立 review 的切片，不能在此计划下重试或改变锁定输入。

technical writer 开始实际写入前必须重新核对 branch/HEAD、三棵树、上述输入与 allowlist；技术实现期间不得获取 artifact、创建 scratch、启动 service 或执行 retry。

## 验证

- ProjectControl：exact four-path scope、`git diff --check`、regular UTF-8/LF、无 secret、链接/路径核对、current status 一致性和独立 `0/0/0` review。
- Technical：新增 synthetic I/O failure tests 必须证明 artifact ID/locked initial host/download-transfer phase 被保留、原始 exception chaining 保留、无 observation/生命周期残留且不启动网络或 service；复验 F3B2 unit/verifier、current/no-Git F1/F2/F3A/F3B1/F3B2/r24。
- Diagnostic retry：先复核四个 existing review gates 和新的 technical review；运行一次后无论结果都检查 observation 的允许状态、task-local root、SQLite/socket/listener、相关进程、global-state drift 与工作树。retry pass 后仍须独立 F3B2 closeout review；retry failure 不得再次执行。

## 停止条件

- ProjectControl 或 technical review 不为 `0/0/0`、范围/输入漂移、任何 protected path 改动、secret、持久 failure artifact、未授权网络/service、副作用残留或 cleanup 不能证明时立即停止。
- diagnostic retry 只允许一次。任何 retry timeout/failure/interrupt、非 loopback listener、artifact/version/Digest/security drift、deadline/resource breach 或 cleanup 缺失都使 F3B2 保持 blocked；不得通过修改 timeout、host、cache 或重试次数继续。
- F3B2 closeout 未通过独立 review 前，F3B3 仍不得派发或运行。

## Rollback

未提交的 ProjectControl 或 technical diff 只撤销各自 allowlist；已提交的错误修正使用新的显式 successor，不重写历史。diagnostic retry 的临时根必须由 runner 清理；只删除已核对属于该次运行且为空或由 runner 独占的 task-local root。

## 偏差与剩余风险

目前只能证明 cleanup 成功与 acquisition network I/O 的 artifact/download-transfer 归因边界，不能确定实际 timeout 原因或 download transfer 内的子操作。新的标签降低了本次 failure 的 artifact 级定位不确定性，但不会替代独立 review、锁定输入、安全边界或成功 smoke 的 cleanup evidence。
