# CT607 无 `.git` 隔离副本可复现运行验证（`verify-reproducible`）与 CT606 P3 全量关闭

`accepted`（阶段 AP00→可复现构建与无 Git 自包含运行验证，非正式 Gate/部署资格声明）。承接 [CT606](CT606_AP00_CONCURRENCY_SIGKILL_AND_HARNESS_HARDENING.md)，系统关闭 CT606 独立审查遗留的全部 3 项 P3 建议，并交付无 `.git` 隔离副本可复现构建/运行验证器 `src/veronica/reproducible_check.py` 与 `veronica verify-reproducible` CLI 子命令：在完全剥离 `.git` 的干净临时副本中独立子进程运行 `veronica.cli verify-evidence`，机器证明源码树确定性哈希（`source_tree_digest`）与全 8 靶/49 项证据包摘要（`bundle_digest`）跨目录 byte-for-byte 一致，为后续正式可复现构建与部署资格提供确定性前置基线。

## 范围与权威

- **Scope**：
  1. 关闭 CT606 全部 3 项 P3：
     - `src/veronica/evidence_harness.py`：复用已解析 `data_root`（P3-3）；
     - `tests/integration/test_concurrency_and_fault_injection.py`：`_close_pipes` 增加 `not closed` 保护，`wait(timeout=10)` 增加 `TimeoutExpired` 下 `kill()` 兜底（P3-1）；
     - `tests/integration/test_evidence_harness.py`：补齐额外 ID（`extra`）、`pkg/test_ok.py` 与 `pkg/./test_ok.py` 规范化去重计数验证及 CLI 失败退出码 `1` 传播断言（P3-2）；
  2. 新增 `src/veronica/reproducible_check.py`（仅标准库 + `veronica` 内部模块，零 `test_*`/`unittest` 导入）：
     - `compute_runtime_source_tree_digest(repo_root)`：确定性计算 `pyproject.toml`、`src/veronica/`、`spec/contract/source_inputs/` 与 `R36_49_REQUIREMENTS_COVERAGE_MAP.md` 的规范 SHA-256 树摘要（跳过 `__pycache__` 与 `.pyc`）；
     - `verify_reproducible_without_git(repo_root, *, python_executable=None, timeout_seconds=60)`：在临时目录构建不含 `.git` 的隔离运行副本，验证 `source_tree_digest` 一致，分别在隔离副本和干净本地目录通过独立子进程执行 `veronica.cli verify-evidence`，断言两份 `bundle_digest` byte-for-byte 一致并输出诚实负向成熟度标志（`deployment_qualified=False`、`formal_contract_gate_passed=False`、`production_approved=False`）；
  3. 更新 `src/veronica/cli.py`：新增 `verify-reproducible` 子命令（`--repo-root`、`--python`、`--output`）；
  4. 新增 `tests/integration/test_reproducible_no_git.py`：双版本 Python 实测 `verify_reproducible_without_git()` 与 `veronica.cli verify-reproducible` 端到端输出与诚实成熟度标志。
- **Non-goals**：不修改任何 `spec/contract/` 规范包源码；不引入任何未锁第三方依赖；不执行任何外部部署或生产写入；不声明正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`DeploymentQualificationGate` 或生产批准已通过。

## 所有权、验证、停止与回滚

- **Execution baseline**：`79e8f1aa3b2cac28f13192b34d14da907ba76cff`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT607_AP00_REPRODUCIBLE_NO_GIT_AND_P3_CLOSURE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/evidence_harness.py`
  - `src/veronica/reproducible_check.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_concurrency_and_fault_injection.py`
  - `tests/integration/test_evidence_harness.py`
  - `tests/integration/test_reproducible_no_git.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests/integration/` 全部 4 个集成测试模块（含 `test_reproducible_no_git.py` 与 AST 零测试导入守卫）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、残留 `test_*`/`unittest` 运行时导入、隔离副本含 `.git`、越权成熟度声明、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版本 Python 全套 14 项集成测试**（`PYTHONPATH=src:spec/contract/source_inputs ... -m unittest discover -s tests/integration -v`）：
  - Apple CPython `3.9.6`：`Ran 14 tests — OK`；
  - CPython `3.13.16`：`Ran 14 tests — OK`；
  - 实证完全无 `.git` 的隔离副本与主仓 `source_tree_digest` 及独立子进程 `veronica.cli verify-evidence` 产出的 `bundle_digest` 跨目录 byte-for-byte 一致；实证 `src/veronica/` 全部 7 个 `.py` 文件零 `test_*`/`unittest` 导入；实证 CT606 全部 3 项 P3 闭环。
- **独立只读审查**（未参与修改的独立 reviewer，精确候选提交 `4bf4b16f`）：一次过审 **`P1 = 0, P2 = 0, P3 = 2`**（独立双版本 14/14 全绿，`git diff --check` 零告警）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险与后继（记入独立审查 P3）**：
  1. P3-1：`_iter_runtime_files` 后续可先算 `rel_path = path.relative_to(root)` 再过滤 `'__pycache__' in rel_path.parts`，避免父路径含 `__pycache__` 段时误跳过；
  2. P3-2：`test_reproducible_no_git.py` 后续可补缓存文件忽略不变性与缺失必需文件/目录 fail-closed 单测；
  3. 本验证仅证明本机无 `.git` 隔离副本可复现运行，不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`DeploymentQualificationGate` 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
