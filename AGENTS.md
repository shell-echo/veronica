# Veronica 仓库协作规范

本文件定义在本仓库中进行代码修改、文档维护与提交合入时必须遵守的工程协作规范。

## 架构权威顺序

所有变更必须严格遵守单向架构约束：

`Blueprint (spec/blueprint/) -> Contract (spec/contract/) -> Application (src/veronica/) -> Module (modules/)`

- 蓝图定义领域边界与不变量；契约将蓝图语义固化为机器可执行定义；应用层与模块只消费上游契约，不得反向修补或弱化架构边界。
- 仓库内脚本、单测或文档说明不能替代正式治理审批流程；诚实标记边界（如原型标志、门禁状态）不得被篡改。

## 代码与文档整洁规范

- **禁止版本号式堆叠文件**：发现问题直接在原地修复，不新建带有阶段编号或版本后缀的副本文件或废弃目录。
- **面向人类可读的文档**：`README.md`、`STATUS.md`、`docs/`、`modules/README.md`、`tools/witness_go/README.md` 与 `plans/README.md` 等长期文档面向人类读者维护，**不得写入原始 SHA 哈希摘要、提交哈希或流水账式任务记录**；机器所需的密码学锚点仅保留在 `plans/contract_foundation/` 归档证据中。
- **保持工具中立**：代码注释、文档与提交信息中不出现具体 AI 编程工具或助手名称，不提交本地绝对路径、私钥、API 密钥或 `__pycache__/` 缓存。
- **零强制依赖内核**：`pyproject.toml` 核心依赖与 `tools/witness_go/go.mod` 保持零外部依赖；ASGI、Ed25519 与 PostgreSQL 等可选运行时依赖严格隔离在适配器边界之后。

## 变更验证与审查

- 修改前确认当前分支、工作区干净状态及影响范围；严禁修改受签名归档保护的治理凭证文件，除非走正式重新签发流程。
- 提交前至少完成：
  1. `git diff --check` 空白与格式检查；
  2. 受影响模块及核心/集成回归测试（Python 3.14+ 均使用 `-B` 避免污染工作区，涉及离线验证时同步运行 `go test ./...`）；
  3. 跨模块、契约、安全、持久化或部署类变更需经独立审查确认无遗留问题后再合入。

## 平台底座与业务插件协同规范

- 任何垂直业务插件、技能、模块或定制页面在设计与实施前，必须先查阅 `docs/PLATFORM_EXTENSION_FOUNDATION.md`（或 `.zh-CN.md`）、`tools/platform_foundation_registry.py`（`CAP-01`–`CAP-14`）与 `docs/EXTENSION_SDK_GUIDE.md`（或 `.zh-CN.md`），严禁在业务插件内重复实现流式解析器、CoW 状态归约、安全预览框、权限判定、服务端动作审批、本地二维码/媒体交接或临时交付对账等平台底座能力。
- 发现现有底座无法覆盖的通用能力缺口时，须按 `docs/PLATFORM_REQUIREMENT_INTAKE.md` 模板收敛为领域无关契约并先沉淀至平台底座，不得把垂直业务术语或特定领域逻辑反向注入 `src/veronica/`、`apps/web/studio.config.ts` 的 `corePlugins` 或 `apps/web/lib/workspace/`。
- 官方可选插件包通过 `apps/web/plugins/packs/`（`VITE_VERONICA_PLUGIN_PACKS`，兼容旧变量 `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS`）按需启用，上游 `apps/web/extensions/index.ts` 与 `policy.ts` 保持空桩；**每个官方可选插件包或独立垂直能力目录必须附带面向人类可读的 `README.md`（建议双语配 `README.zh-CN.md`）**，说明能力边界、启用方式、复用的 `CAP-*` 底座、目录结构与验证命令；新增或变更平台底座能力与插件包时，必须同步更新能力台账、文档与 `tests/integration/test_platform_foundation_sync.py` 门禁测试。
- **可观测性与遥测词表防漂移**：在 `src/veronica/` 中新增或变更内置工具、LLM 线协议、子代理委托模式、产物验证状态、异常码或受追踪执行阶段时，必须同步更新 `src/veronica/telemetry/` 封闭词表与类型投影规则、`docs/OBSERVABILITY_OTLP_LANGFUSE.md`（及 `.zh-CN.md`）与 `examples/governed_otlp_langfuse_demo.py`，并通过 `tests/unit/test_telemetry_otlp.py` 的源码防漂移门禁。

## Git 与外部操作安全

- 保留用户未提交的无关工作，不强制覆盖或重写共享历史。
- 本地提交、推送远端、合入主干、创建 PR 以及任何云资源/生产环境操作，均须在仓库所有者授权范围内执行；合入后及时清理已合并的本地临时分支。
