# CT724：r36 `SecurityGate` 自动化安全负测与防篡改候选证据验真器（`veronica verify-security-gate`）

## 1. Scope

- 新增纯 stdlib 模块 `src/veronica/gate_evidence_verifiers.py`：
  - 定义统一的非自循环 r36 后置 Gate 候选证据信封格式 `veronica-r36-gate-evidence-v1`（绑定 `KernelBaselineRevision.kernel_baseline_digest`、逐项机器校验结果列表、严格计数、`prototype_only: true`、`formal_gate_passed: false`、诚实 8 项 `maturity` 与规范 SHA-256 `evidence_digest`）。
  - 提供严格 fail-closed 离线验真函数 `verify_gate_evidence_bundle(bundle)`（封闭键集校验、防布尔混整型、防重复/空 `check_id`、精确计数核对、8 项诚实标志校验、规范 UTF-8 SHA-256 `evidence_digest` 重算）。
  - 实现 `run_security_gate_evidence(repo_root)` 实时执行 10 项全链路安全负测检查（全量在隔离临时目录执行、零宿主机污染、零外部依赖）：
    1. `SEC-01`：多租户跨租户/跨主体隔离（HTTP `403`）与无鉴权头拒绝（`401`）。
    2. `SEC-02`：HMAC-SHA256 签名防篡改、时间戳/Nonce 防重放（`401`）与双密钥轮换吊销。
    3. `SEC-03`：RBAC 默认拒绝职责分离（`auditor` 写/执行 `403`、`agent_operator` 越权签发/吊销 `403`）。
    4. `SEC-04`：B08 沙箱模块 `workspace_search_module` 路径穿越（`..`）、符号链接逃逸、FIFO 非阻塞与 `.env*`/密钥文件拦截。
    5. `SEC-05`：B08 沙箱模块 `json_policy_eval_module` 严格 JSON（`NaN`/`Inf`/`tuple`）、深度/字节上限拦截。
    6. `SEC-06`：OpenAI 兼容网关防越权、重复 `Authorization` 头冲突拦截（`400`）、`stream:true` 拒收与 BP03 硬预算熔断（`403`）。
    7. `SEC-07`：MCP JSON-RPC 2.0 宿主先置鉴权防探测（越权空体/通知仍返回 `403`）、未准入/已吊销模块 `-32003` 阻断。
    8. `SEC-08`：内置工作台 `/ui` 零外部 CDN、严格 CSP（`default-src 'none'` / `frame-ancestors 'none'`）、零本地存储、零 `innerHTML` 与零明文密钥渲染。
    9. `SEC-09`：BP03R2 显式会话删除不可变墓碑 + SQLite `PRAGMA secure_delete = ON` 磁盘字节级物理擦除零敏感残留。
    10. `SEC-10`：全仓代码/模块零真实 API Key / 私钥凭据泄漏扫描与 `src/veronica/`/`modules/` 零测试导入合规检查。
- 在 `src/veronica/cli.py` 新增 `veronica verify-security-gate [--repo-root ...] [--output ...] [--verify-file ...]` 子命令（防符号链接读取/写入）。
- 新增集成测试 `tests/integration/test_gate_evidence_verifiers.py` 并接入 `.github/workflows/veronica-ci.yml`（第 26 套集成测试）。

## 2. Non-goals

- 不引入任何第三方依赖（保持 `pyproject.toml: dependencies = []`）。
- 不将本地安全候选证据包等同于正式 `SecurityGate` 通过或生产批准（显式输出 `prototype_only: true`、`formal_gate_passed: false` 与 8 项诚实标志）。
- 不修改 `spec/contract/source_inputs/` 或既有审计快照格式。

## 3. 适用权威输入与所有权边界

- 执行基线：CT723 合入后的 `main` 基线（分支 `codex/ct724-security-gate-evidence-verifier`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/kernel_freeze_chain.py`、`src/veronica/cli.py`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT724_SECURITY_GATE_EVIDENCE_VERIFIER.md`
  - `STATUS.md`
  - `src/veronica/gate_evidence_verifiers.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_gate_evidence_verifiers.py`
  - `.github/workflows/veronica-ci.yml`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / r36 后置 Gate 自动化证据套件（CT724–CT727 第 1 片，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`src/veronica/` 零测试导入核对。
2. 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `test_gate_evidence_verifiers` 及 CLI `veronica verify-security-gate` 跨版本摘要逐字节一致（同一提交下 10/10 全绿）。
3. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任一安全负测检查假阳/假阴、防篡改验真漏拦截、双版输出漂移、测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **偏差**：无（所有修改严格落入白名单 7 个文件；未修改 `spec/contract/source_inputs/`、`pyproject.toml`、`tools/witness_go/go.mod` 或 8 项诚实成熟度标志）。
- **验证与审查结论**：
  - 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `tests.integration.test_gate_evidence_verifiers` 均 **2/2 OK** 零警告。
  - 双版 Python 实跑 `veronica verify-security-gate` 全部 `SEC-01`..`SEC-10`（10/10）全绿且跨版本产出逐字节一致 `evidence_digest`：`sha256:0d71a5479e2ce1125cee231226865a33ee0001a3d0370d2c6e15486fcaf401a9`。
  - 独立只读审查首轮提出 `P2=3, P3=2`（跨 Gate 替换阻断、RFC 8259 严格防重复键/非有限数与 `allow_nan=False`、环境变量隔离与显式 Stub LLM、`SEC-02` 独立篡改/过期/双密钥重叠探针、CLI 常规文件/FIFO/目录 fail-fast 保护），全部关闭后复审确认 **`P1=0, P2=0, P3=0`**，全仓零遗留 P3。
- **剩余风险与诚实边界**：本切片产出为非正式候选证据包（`prototype_only: true`, `formal_gate_passed: false`），不等同于正式 `SecurityGate` 签批或生产批准；`ReliabilityGate`（CT725）、`CompatibilityEvolutionGate`（CT726）与 Go Witness 跨语言验真（CT727）按既定路线顺次交付。
