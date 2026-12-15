# Veronica Modules（受治理模块生命周期资产）

本目录为根 `AGENTS.md` 定义的顶层可选 Module 生命周期资产根路径。

## 权威与诚实边界

- 所有模块严格遵循 `Blueprint -> Contract -> Application -> Module` 权威顺序，不得反向定义、修补或绕过 Blueprint/Contract 规则。
- 模块在本地原型宿主（`src/veronica/module_host.py`）中必须经由独立 BP02 `FormalAdmissionStore`（`module_lifecycle_r36`）完成准入、激活与零 writer 消费守卫校验后方可调用，吊销后立即 fail-closed 阻断。
- 本地/原型模块验证不构成正式 `Module Admission Gate`、`Kernel Freeze`、`DeploymentQualificationGate` 或 `ProductionApproval`。

## 当前原型模块

- `echo_governed_module/`：首个零外部依赖、确定性纯函数原型模块（`transform.echo` 能力，带 `manifest_digest` 与 `entrypoint_sha256` 完整性绑定）。
- `audit_summary_module/`：第二个受治理原型模块（`audit.summary` 能力，声明依赖 `echo-governed-module`，用于实证 B08 多模块激活集依赖闭包与下游吊销联动阻断）。
- `workspace_search_module/`（CT717）：受限只读工作区检索模块（`workspace.readonly_search` 能力，支持 `list`/`read`/`search`，严格囚禁于运维显式设置的 `VERONICA_WORKSPACE_SEARCH_ROOT`，阻断路径穿越、符号链接、`O_NOFOLLOW` 竞争与 `.git`/`.env*`/`*.pem`/`*.key`/`*secret*` 等敏感文件读取，零写盘零网络）。
- `json_policy_eval_module/`（CT717）：纯内存结构化 JSON 策略核验与规范摘要模块（`policy.json_check` 能力，支持 `digest`/`check_required_keys`/`diff_keys`，有界深度与大小限制，零磁盘零网络）。
