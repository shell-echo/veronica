# CT741：r36 生产就绪自动化验真套件（模块准入、场景评估与上游证据聚合，`veronica verify-production-readiness`）

## 1. Scope

- 新增纯 Python 3.9+ stdlib 模块 [src/veronica/production_readiness_verifier.py](../src/veronica/production_readiness_verifier.py)（零第三方依赖、零测试导入），交付：
  - `run_production_readiness_verifier(repo_root: Path) -> dict`：在全隔离临时沙箱（`_hermetic_probe_env()` + `TemporaryDirectory`）实时执行 8 项生产就绪、模块准入与场景评估核验（`PR-01`..`PR-08`），产出防篡改候选卷宗 `veronica-r36-production-readiness-v1`（`subject_branch: "ProductionReadinessSubjectRevision"`）：
    - `PR-01`（`module_admission_lifecycle_and_revocation_cascade`）：校验全部 4 个规范 `modules/` 资产（零符号链接、清单与入口 SHA256 绑定）并计算 `module_catalog_digest`，验证依赖闭包阻断（先准入 `audit_summary_module` 被拒）、依次准入并调用全部 4 个模块（含 `workspace_search_module` 沙箱读取与 `.env`/路径穿越阻断、`json_policy_eval_module` 策略核验），吊销 `echo_governed_module` 验证级联阻断并离线验真模块审计快照；
    - `PR-02`（`scenario_eval_governed_agent_session_and_bp03r2_erasure`）：端到端受治理多轮 Agent 场景评估（BP03 Grant 签发、CT716 多轮会话与工具调用、硬预算熔断 `agent-budget-exceeded`、禁选模型拒绝、BP03R2 显式会话删除墓碑 + SQLite 文件字节级敏感标记物理擦除验真、离线验真 Agent 审计快照）；
    - `PR-03`（`scenario_eval_openai_gateway_and_mcp_governance`）：实时 `MultiTenantAsgiAdapter` 下的 OpenAI 兼容代理与 MCP 生态场景评估（OpenAI `/models` 与 `/chat/completions` 正常响应 + 硬预算 `403` + `stream:true` `400` + 吊销即刻 `403`；MCP `initialize`/`tools/list`/`tools/call` 执行受治理模块 + 模块吊销即刻返回 JSON-RPC `-32003`）；
    - `PR-04`（`scenario_eval_workbench_ui_and_rbac_separation`）：实时 `MultiTenantAsgiAdapter` 启用 HMAC 签名与 RBAC 职责分离策略（`tenant_admin`/`agent_operator`/`auditor`）：验证 `GET /ui` 零外部 CDN 脚本与严格 `WORKBENCH_CSP`/`X-Content-Type-Options: nosniff`；验证 `auditor` 只读租户级 module/agent 审计与 Prometheus `/metrics` (`200`)、被拒读取他人私有 workorder 审计 (`403`) 且写入/执行被拒 (`403`)，由 owner（`tenant_admin`）读取并验真自身 workorder 审计 (`200`)；验证 `agent_operator` 越权管理被拒 (`403`) 与跨租户隔离 (`403`)；
    - `PR-05`（`upstream_8gate_signed_bundle_and_sod_integrity`）：纯 stdlib 完整复验已归档 `plans/contract_foundation/r36_8gate_signoff/trusted_keyring.json` 与 `signed_gate_bundle.json`（9 方 SoD、9 条结果结构校验、8+1 链重算与 `kernel_baseline_digest` 绑定）；
    - `PR-06`（`upstream_deployment_qualification_dq01_to_dq08`）：调用 `run_deployment_qualification_verifier(resolved_root)` 并经 `verify_deployment_qualification_bundle()` 复验，断言 `DQ-01`..`DQ-08` 8/8 通过且上游基线/公钥环/签名总包摘要一致，并锚定 `deployment_qualification_digest`；
    - `PR-07`（`governance_runbooks_and_signoff_packets_self_contained`）：核验无 `.git` 自包含审签总包、正式签发记录与部署资格运维手册均存在且为常规非符号链接 UTF-8 文件，零私钥泄漏特征，且精确锚定 `kernel_baseline_digest`、`archived_keyring_digest`、`archived_signed_bundle_digest` 与 `deployment_qualification_digest`；
    - `PR-08`（`honesty_and_production_approval_boundary_enforcement`）：核验全部 8 项 subject 诚实成熟度标志、`pyproject.toml`（`dependencies = []`）、`tools/witness_go/go.mod` 零外部依赖（无 `go.sum`），并强制所有正式批准标志为 `false`。
  - `verify_production_readiness_bundle(bundle: Any) -> dict`：离线 fail-closed 验真器，严格核查格式、分支、5 项上游不可变锚点摘要、`PR-01`..`PR-08` 顺序与布尔计数（拒绝 `bool`-as-`int`）、全部诚实成熟度标志（`prototype_only: true`、`formal_module_admission_passed: false`、`formal_scenario_evaluation_passed: false`、`formal_production_readiness_passed: false`、`public_activation_created: false`、`production_approved: false` 及 8 项 `maturity`）与 `production_readiness_digest`。
- 在 [src/veronica/cli.py](../src/veronica/cli.py) 新增子命令 `veronica verify-production-readiness [--repo-root <dir>] [--output <file>] [--verify-file <file>]`（复用严格 RFC 8259 文件读写与防符号链接/防 FIFO 校验，确保 `main()` 零局部导入遮蔽）。
- 新增集成测试 [tests/integration/test_production_readiness_verifier.py](../tests/integration/test_production_readiness_verifier.py)，覆盖正测、CLI 落盘/离线复验、全类防篡改负测（诚实标志/摘要/检查顺序/`bool`-as-`int`/缺项/额外键/目录符号链接/伪造归档总包/`--verify-file` 互斥）。

## 2. Non-goals

- 不向 `pyproject.toml` 引入第三方依赖，不修改 `spec/contract/source_inputs/`、`tools/witness_go/`（留待 CT742）、`.github/workflows/veronica-ci.yml`（留待 CT743）、已归档 `plans/contract_foundation/r36_8gate_signoff/` 制品或 8 项 subject 诚实成熟度标志。
- 不将自动化生产就绪候选卷宗宣称为正式 `ModuleAdmissionGate`、`ScenarioEvaluation`、`ProductionReadiness` 通过或 `ProductionApproval`。

## 3. 适用权威输入与所有权边界

- 执行基线：CT740 合入后的 `main` 基线（分支 `codex/ct741-production-readiness-verifier`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/deployment_qualification_verifier.py`、`src/veronica/module_host.py`、`src/veronica/tenant_runtime.py`、`src/veronica/adapters/http_boundary.py`、`src/veronica/adapters/rbac_boundary.py`、`modules/`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT741_PRODUCTION_READINESS_VERIFIER.md`
  - `src/veronica/production_readiness_verifier.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_production_readiness_verifier.py`
  - `STATUS.md`（仅在验收时更新）

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / r36 生产就绪总控闭环（CT741–CT743 第 1 片，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`src/veronica/cli.py` `main()` AST 零遮蔽静态检查、`pyproject.toml` 零第三方依赖核对。
2. Apple Python `3.9.6` 与 `3.13.16`（`-B -W default`）分别运行 `tests.integration.test_production_readiness_verifier` 与既有部署资格/门控回归，全部全绿零警告。
3. 验证 `veronica verify-production-readiness` 在 `3.9.6` 与 `3.13.16` 产出逐字节一致的 `production_readiness_digest` 且 `--verify-file` 离线复验通过。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任一 `PR-01`..`PR-08` 失败、跨版本摘要漂移、诚实成熟度标志偏移或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **无功能或契约偏差**；全仓零遗留 P3。
- **双版验证与跨版本一致性实测**：
  - Apple Python `3.9.6` 与 `3.13.16`（`-B -W default`）运行 `tests.integration.test_production_readiness_verifier` 均 **2/2 OK** 零警告。
  - `veronica verify-production-readiness` 在 `3.9.6` 与 `3.13.16` 输出**逐字节一致**（`PR-01`..`PR-08` **8/8**）：
    - `production_readiness_digest`：`sha256:fe8bb2d6096f28e6468b8c94f412ece78cf7c8fe925bc54717ebad0c79fc07bf`
    - `module_catalog_digest`：`sha256:1ca8994ba578f89624130c5b6565fda4b995e0b0f06791d10284f110a769dd86`
    - `deployment_qualification_digest`：`sha256:9a51dd9df280f3e344ad3d2ca4318b85a74e8d3de4690b98391cd4961615e6d4`
    - `kernel_baseline_digest`：`sha256:162e4fe2f4d15626843fe86bd45ff02bae0d31fc81396da35b6bf20613acf85c`
  - `src/veronica/cli.py` `main()` AST 零局部导入遮蔽，`git diff --check` 干净。
- **独立只读审查结论**：首审发现 3 项 `P2`（`PR-08` 补齐 `contract_issued` 与 `_parse_pyproject_runtime_dependencies`、`PR-02` 真实触发 B08 工具调用与两轮会话、`PR-03` OpenAI `403 agent-budget-exceeded`/`agent-grant-revoked` 精确错误码断言）与 2 项 `P3`（SoD 断言、`O_NOFOLLOW` 入口读取、计划措辞与目录符号链接/`--output` 负测）；全部修复后复审闭环 **`APPROVED (P1=0, P2=0, P3=0)`**。
- **剩余边界（诚实成熟度）**：所有自动化报告严格保持 `prototype_only: true`、`formal_module_admission_passed: false`、`formal_scenario_evaluation_passed: false`、`formal_production_readiness_passed: false`、`public_activation_created: false` 与 `production_approved: false`；正式 `ModuleAdmissionGate`、`ScenarioEvaluation`、`ProductionReadiness` 与 `ProductionApproval` 仍须由授权负责人独立签批。
