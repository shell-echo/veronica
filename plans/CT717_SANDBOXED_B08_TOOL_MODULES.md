# CT717：实用沙箱受治理 B08 工具模块集（`workspace_search_module` 与 `json_policy_eval_module`）

## 1. Scope

- 在顶层 `modules/` 新增两个零外部依赖、带完整 `manifest_digest` 与 `entrypoint_sha256` 绑定的实用 B08 受治理原型模块（均标记 `prototype_only: true`）：
  1. `modules/workspace_search_module/`（`workspace-search-module`，能力 `workspace.readonly_search`）：
     - 支持 `action = "list" | "read" | "search"`，严格限制于运维显式注入环境变量 `VERONICA_WORKSPACE_SEARCH_ROOT` 指向的非符号链接根目录（未配置时 fail-closed 拒绝对宿主机任何目录读取）。
     - 严格阻断绝对路径、`..` 路径穿越、符号链接逃逸、敏感文件模式（`.git`、`.env*`、`*.pem`、`*.key`、`*id_ed25519*`、`*id_rsa*`、`*secret*`）与超限扫描/读取，零正则 ReDoS、零写盘、零网络、零子进程。
  2. `modules/json_policy_eval_module/`（`json-policy-eval-module`，能力 `policy.json_check`）：
     - 支持 `action = "digest" | "check_required_keys" | "diff_keys"`，提供与 Veronica 规范 JSON 一致的 SHA-256 摘要计算、必填/禁用键核验与结构化键差集分析（有界大小 32 KiB 与深度 16 限制），零磁盘与零网络。
- 同步更新 `modules/README.md` 与集成测试 `tests/integration/test_module_host.py`（含两模块 B08 准入/调用/吊销、全量沙箱逃逸与敏感文件负测、以及在 CT716 多轮 Agent 会话中通过 `execute_agent_session_turn` 真实调用两模块的端到端测试）。

## 2. Non-goals

- 不引入任何第三方依赖（保持 `pyproject.toml: dependencies = []`）。
- 不修改既有 `echo_governed_module/`、`audit_summary_module/` 或 `spec/contract/source_inputs/`。
- 不声明正式 `ModuleAdmissionGate` 或生产批准通过。

## 3. 适用权威输入与所有权边界

- 执行基线：CT716 合入后的 `main` 基线（分支 `codex/ct717-sandboxed-b08-tool-modules`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`modules/README.md`、`src/veronica/module_host.py`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT717_SANDBOXED_B08_TOOL_MODULES.md`
  - `STATUS.md`
  - `modules/README.md`
  - `modules/workspace_search_module/module.py`
  - `modules/workspace_search_module/manifest.json`
  - `modules/json_policy_eval_module/module.py`
  - `modules/json_policy_eval_module/manifest.json`
  - `tests/integration/test_module_host.py`
  - `tests/integration/test_multitenant_runtime.py`

## 4. 状态 / 阶段

- 当前状态：`in_progress`
- 所属阶段：AP00 / 受治理 Agent 产品闭环（CT716–CT719 第 2 片，非正式 Gate 声明）

## 5. 验证计划

1. `git diff --check` 与白名单核对。
2. 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`）执行 `test_module_host`、`test_multitenant_runtime`、`test_deployment_bundle`、`test_governed_agent_runner`、`test_reproducible_no_git` 全绿。
3. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任何沙箱逃逸/符号链接/敏感文件读取绕过、manifest 摘要不匹配、双版测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- 待验证与独立审查完成后登记。
