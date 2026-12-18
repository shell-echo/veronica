<p align="right"><a href="README.md">English</a> · <a href="README.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica 受治理模块

本目录存放 Veronica 内置的受治理能力模块。每个模块均为独立目录，包含声明式清单（`manifest.json`）与入口实现，由平台宿主（`src/veronica/module_host.py`）统一执行完整性校验与生命周期管理。

## 模块生命周期与安全规则

- **显式准入（Admit）**：模块在租户内默认不可用，必须经由管理员显式准入并验证清单与入口文件 SHA-256 完整性后方可调用。
- **依赖闭包校验**：声明依赖其他模块的模块，在其上游依赖未准入或被吊销时将自动阻断调用。
- **弃用与即时吊销（Deprecate / Revoke）**：支持平滑标记弃用或一键吊销；吊销生效后，通过 HTTP、Agent 工具调用或 MCP 发起的请求均立即 fail-closed 拒绝（`403`）。
- **可信内置模块与默认子进程隔离**：所有内置模块均为经过仓库审计的纯标准库实现，默认零网络、零隐式写盘，由平台统一记录防篡改审计日志。宿主默认通过 `subprocess` 子进程启用干净环境、超时与 POSIX 进程组全路径回收（`killpg`）隔离执行经校验的内置模块，亦支持通过 `VERONICA_MODULE_EXECUTION_ISOLATION=in_process` 显式进程内加载；如需接入第三方不可信模块，应结合独立容器或微虚拟机提供完整 OS 级资源与网络沙箱。

## 内置模块清单

| 模块目录 | 能力标识 | 说明 |
|---|---|---|
| `echo_governed_module/` | `transform.echo` | 零外部依赖的确定性回显模块，用于验证准入、完整性绑定与调用链路 |
| `audit_summary_module/` | `audit.summary` | 审计摘要模块，声明依赖 `echo_governed_module`，用于验证多模块依赖闭包与级联吊销阻断 |
| `workspace_search_module/` | `workspace.readonly_search` | 受限只读工作区检索模块（支持 `list` / `read` / `search`），严格限定于运维显式配置的 `VERONICA_WORKSPACE_SEARCH_ROOT`，自动拦截路径穿越、符号链接及 `.git` / `.env*` / `*.pem` / `*.key` / `*secret*` 等敏感文件 |
| `json_policy_eval_module/` | `policy.json_check` | 纯内存 JSON 策略核验与规范摘要模块（支持 `digest` / `check_required_keys` / `diff_keys`），具备深度、节点数与整数位数上限保护，零磁盘零网络 |
