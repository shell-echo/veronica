# CT606 证据采集器 P3 闭环硬化与跨进程并发/`SIGKILL` 崩溃恢复压测套件

`accepted`（阶段 AP00→可靠性/故障注入实证与工具链硬化，非正式 Gate 声明）。承接 [CT605](CT605_AP00_EVIDENCE_HARNESS_AND_49_REQ_RUNNER.md)，一方面彻底关闭 CT605 独立审查遗留的全部 3 项 P3 建议（规范化路径去重与 `.py` 提前校验、非空 `data_dir` 防污染 fail-closed、CLI `--python` 参数透传）；另一方面新建 `tests/integration/test_concurrency_and_fault_injection.py`，对 `src/veronica/` 17 个独立 SQLite 权威库与真实 HTTP 子进程执行**多线程并发争抢**、**真实 `SIGKILL` 硬杀崩溃恢复**与**落盘历史篡改 fail-closed 检测**，强化目标环境前序可靠性证据。

## 范围与权威

- **Scope**：
  1. `src/veronica/evidence_harness.py`：
     - `parse_r36_49_requirements_map()` 使用 `candidate.relative_to(source_root.resolve()).as_posix()` 规范化去重并在解析阶段提前校验 `.endswith('.py')`（关闭 CT605 P3-1）；
     - `collect_local_evidence_bundle()` 启动前校验 `data_dir` 不含既有权威 SQLite 文件，否则 fail-closed 抛出 `ValueError('evidence-data-dir-not-empty')`（关闭 CT605 P3-3）；
  2. `src/veronica/cli.py`：
     - `verify-evidence` 子命令新增可选 `--python` 参数透传给 `python_executable`，并在 help 文案注明全量 48 模块需核准工具链 `tools/contract/.venv/bin/python`（关闭 CT605 P3-2）；
  3. `tests/integration/test_evidence_harness.py`：
     - 补齐重复 ID、额外 ID、绝对路径、符号链接逃逸、非 `.py` 路径、非空 `data_dir` fail-closed、`top_level` 布局模块实跑、`--python` CLI 透传与失败用例退出码 `1` 传播断言；
  4. 新增 `tests/integration/test_concurrency_and_fault_injection.py`：
     - 多线程并发 HTTP 请求争抢（8 并发线程同时打 `/v1/first-loop/step1`/`step2`/`step4`/`step8`，验证零 500、零 `SQLITE_BUSY` 泄露、幂等收敛且 B18 观察一致）；
     - 真实子进程 `SIGKILL` 强制硬杀崩溃恢复（写入 `step1`–`step4` 后 `SIGKILL` 杀进程，重启全新子进程验证 17 库 WAL 完整重放、B18 摘要 byte-for-byte 一致与全步骤幂等续跑）；
     - 落盘 SQLite 历史记录篡改检测（修改 `bp01_execution.sqlite` 中 `events.content` 后冷启重开必须 fail-closed 抛 `ValueError`）。
- **Non-goals**：不修改任何 `spec/contract/` 规范包源码；不引入任何未锁第三方依赖；不声明正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate` 或生产批准已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`dd630d5b34ecb4a9d31950b1ff4e601fa179324a`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT606_AP00_CONCURRENCY_SIGKILL_AND_HARNESS_HARDENING.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/evidence_harness.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_evidence_harness.py`
  - `tests/integration/test_concurrency_and_fault_injection.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests/integration/` 全部 3 个集成测试模块；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、残留 `test_*`/`unittest` 运行时导入、并发测试不稳定或越权成熟度声明、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版本 Python 全套 12 项集成与故障注入测试**（`PYTHONPATH=src:spec/contract/source_inputs ... -m unittest discover -s tests/integration -v`）：
  - Apple CPython `3.9.6`：`Ran 12 tests — OK`；
  - CPython `3.13.16`：`Ran 12 tests — OK`；
  - 实证 8 线程并发 HTTP 写爆发（`step1`/`step2`/`step4`/`step8`）精确收敛 `(1 fresh, 7 replays)`、零 500、零 `SQLITE_BUSY` 泄露；实证真实子进程 `SIGKILL` 硬杀（`returncode == -9`）后重启 17 库 WAL 完整重放、B18 摘要一致与全步骤幂等续跑；实证落盘 `bp01_execution.sqlite` 历史篡改冷启 fail-closed 抛 `execution-record-content`；实证 CT605 全部 3 项 P3 闭环。
- **独立只读审查**（未参与修改的独立 reviewer，精确候选提交 `818aa1e8`）：一次过审 **`P1 = 0, P2 = 0, P3 = 3`**（独立双版本 12/12 全绿，`git diff --check` 零告警）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险与后继（记入独立审查 P3）**：
  1. P3-1：`_close_pipes` 与 `wait(timeout=10)` 后续可补 `not closed` 保护与超时 `kill()` 兜底；
  2. P3-2：`test_evidence_harness.py` 后续可补 CLI 层失败退出码 `1` 传播、额外 ID 与 `./` 去重计数断言；
  3. P3-3：`evidence_harness.py` 可复用已解析 `data_root`；
  4. 本套件仍属本机多进程/多线程可靠性实证，不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、目标环境验收或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
