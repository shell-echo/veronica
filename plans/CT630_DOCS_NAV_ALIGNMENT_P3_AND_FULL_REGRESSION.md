# CT630 顶层文档导航修正（`README.md` r36 链接对齐）、CT629 P3-2 清零与全 10 套集成测试双版回归

`accepted`（阶段 AP00→文档导航卫生、低风险 P3 清零与全量集成套件双版回归，非正式 Gate/部署资格/生产批准声明）。承接已合入 `main`（`19f06b89`）的 [CT629](CT629_MULTIPROCESS_DISK_TAMPER_AND_BURST_CLI.md)，修正根 `README.md` 第 63 行仍指向旧 `r34` Blueprint 的过期链接为当前 `r36`，在 `README.md` 与 `docs/README.md` 补齐 `DEPLOYMENT_PROTOTYPE.md` 及 C6/C7 预检基线导航入口（不复制易漂移摘要或状态），关闭 CT629 P3-2（`cur.rowcount == 1` 显式断言与非空 `tamper_dir` 负向单测），并对全部 10 个 `tests/integration/test_*.py` 执行双版 Python 全量回归。

## 范围与权威

- **Scope**：
  1. 关闭 CT629 P3-2：
     - `src/veronica/multi_process_topology.py`：`verify_multiprocess_disk_tamper_fail_closed` 执行 `UPDATE` 后显式校验 `cur.rowcount == 1`；
     - `tests/integration/test_multiprocess_topology.py`：为 `verify_multiprocess_disk_tamper_fail_closed` 补齐非空 `tamper_dir` 抛 `multiprocess-data-dir-not-empty` 负向断言。
  2. 修正根 `README.md` 与 `docs/README.md` 导航：
     - `README.md` 第 63 行过期 `veronica-blueprint-kernel-v1-revision-0034` 链接修正为 `veronica-blueprint-kernel-v1-revision-0036`；新增 `docs/DEPLOYMENT_PROTOTYPE.md` 与 `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md` 导航链接（严守 `AGENTS.md` 不在根 README 复制易漂移摘要/阶段状态或越权成熟度声明）；
     - `docs/README.md` 补齐 `DEPLOYMENT_PROTOTYPE.md` 索引行（标明非权威原型操作手册边界）。
  3. 双版 Python 全量回归全部 10 个 `tests/integration/test_*.py` 套件。
- **Non-goals**：不修改 `spec/contract/source_inputs/`；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`19f06b897c772e1f7908a09eddfd2482ebfc34e9`（从 `main` 切出的分支 `codex/ct630-docs-nav-alignment-p3-and-full-regression`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT630_DOCS_NAV_ALIGNMENT_P3_AND_FULL_REGRESSION.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `README.md`
  - `docs/README.md`
  - `src/veronica/multi_process_topology.py`
  - `tests/integration/test_multiprocess_topology.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本全量实跑全部 10 个 `tests/integration/test_*.py` 套件；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **CPython `3.9.6`**（`python3 -B -m unittest discover -s tests/integration -p 'test_*.py'`）：全部 10 套集成测试 **32/32 OK**（`36.35s`），`git diff --check` 退出码 `0`。
- **CPython `3.13.16`**（`mise exec python@3.13.16 -- python3 -B -m unittest discover -s tests/integration -p 'test_*.py'`）：全部 10 套集成测试 **32/32 OK**（`32.73s`）；跨版本 `manifest_digest`（`sha256:dc02fc12...`）、`source_tree_digest`（`sha256:02751791...`）与 `observation_digest`（`sha256:8839bd60...`）逐字节一致。
- **独立只读审查**（精确候选提交 `f2dcf5050a775835e5561e3c7b6f2b78a37e6394`）：**通过（`P1=0, P2=0, P3=0`）**；`README.md`（17 链接 0 缺失）与 `docs/README.md`（16 链接 0 缺失）全绿、`spec/contract/source_inputs/` 零改动、AST 零测试导入与零未锁第三方依赖全绿。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片完成文档导航修正、CT629 P3-2 清零与全部 10 套集成测试双版回归（独立首审 `0/0/0`），不构成正式 `ContractArtifactGate` 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
