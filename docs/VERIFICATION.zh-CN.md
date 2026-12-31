<p align="right"><a href="VERIFICATION.md">English</a> · <a href="VERIFICATION.zh-CN.md"><strong>简体中文</strong></a></p>

# 离线验证与审计指南

Veronica 为关键执行与治理记录提供防篡改规范摘要，独立审计方无需连接数据库或外网即可在断网环境下复核所有导出快照。

---

## 双语言独立校验架构

为避免单一实现引入盲点，Veronica 提供两套独立离线校验器：

1. **Python 校验器（`veronica.cli`）**：规范摘要、结构完整性与冻结链校验均为纯 Python 3.14+ 标准库实现；Ed25519 签名验证（`verify-signed-gate-bundle` 与 `--verify-archived-crypto`）使用隔离环境 `tools/runtime/.venv` 中的可选 `cryptography`。
2. **Go Witness 校验器（`tools/witness_go/`）**：纯 Go 1.26+ 标准库零外部依赖实现，内置原生 `crypto/ed25519` 验签与 `--enforce-separation-of-duties` 职责分离校验。

两套实现遵循完全一致的规范 JSON 规则——统一拒绝未知字段、重复键、非法 Unicode 代理码位、非有限数值（`NaN`/`Infinity`）、超长整数（>4300 位）及符号链接。

---

## 离线验证导出审计快照

导出工作单、模块或 Agent 审计快照 JSON 文件后，可分别用 Python 与 Go 交叉复核：

```bash
# Python 离线验证
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-audit-snapshot --file workorder_audit.json
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-module-audit-snapshot --file module_audit.json
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-agent-audit-snapshot --file agent_audit.json

# Go Witness 独立离线验证
(cd tools/witness_go && go run . verify-workorder-audit /path/to/workorder_audit.json)
(cd tools/witness_go && go run . verify-module-audit /path/to/module_audit.json)
(cd tools/witness_go && go run . verify-agent-audit /path/to/agent_audit.json)
```

校验通过返回含 `"verified": true` 的 JSON；任何字段篡改、摘要不符或非法状态标志均立即以非零退出码拒绝（fail-closed）。

---

## 工程门禁与发布前自检

| 检查项 | Python CLI 命令 | Go Witness 子命令 |
| :--- | :--- | :--- |
| 可复现无 `.git` 运行集 | `veronica verify-reproducible` | — |
| 部署包防篡改验证 | `veronica verify-deploy-bundle --bundle-dir <dir>` | — |
| 容器静态契约检查 | `veronica verify-a3-container-stack --contracts-only` | `verify-a3-container-stack` |
| Kubernetes 清单契约检查 | `veronica verify-k8s-contracts` | — |
| 安全 / 可靠性 / 兼容性证据 | `veronica verify-security-gate` 等 | `verify-gate-evidence` |
| 内核冻结就绪档案 | `veronica build-freeze-readiness-dossier` | `verify-freeze-readiness-dossier` |
| Ed25519 外部签名包验签 | `veronica verify-signed-gate-bundle --file <bundle.json> --keyring-file <keyring.json> --enforce-separation-of-duties` | `verify-signed-gate-bundle --keyring <keyring.json> <bundle.json>` |
| 部署资格综合校验（8 项） | `veronica verify-deployment-qualification` | `verify-deployment-qualification` |
| 生产就绪综合校验（8 项） | `veronica verify-production-readiness [--verify-archived-crypto]` | `verify-production-readiness` |

> **干净检出前置步骤**：在全新 `git clone` 环境下运行 `verify-production-readiness` 前，需先还原 `tools/contract/requirements.lock` 中锁定的 9 个契约制品：
> ```bash
> python3 -B tools/contract/setup.py --download-artifacts-only
> ```
> 同时禁止混用 `--verify-file` 与 `--verify-archived-crypto`，防止离线校验静默跳过密码学验签。

全部 13 个 Go Witness 子命令与编译方式见 [Go Witness 工具手册](../tools/witness_go/README.zh-CN.md)。

---

## 可观测性与 Langfuse 分层验证

1. **离线 CI 门禁（Python 3.14 & 3.15）**：`tests/unit/test_telemetry_otlp.py` 与 `tests/integration/test_telemetry_trace_e2e.py` 校验 OTLP 编码、Langfuse v3/v4 投影头、零 PII 与脱敏模式、出站 IP 分类及 fail-open 停机排水。
2. **可选实时 Langfuse v4 门禁**：`tests/integration/test_langfuse_live_smoke.py` 面向运行中的 Langfuse `4.107.0` 实例校验真实 OTLP v4 摄入（`x-langfuse-ingestion-version: 4`）与 `/api/public/v2/observations` 回读（见 [OTLP 遥测与 Langfuse 集成指南](OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md)）。

---

## 诚实边界说明

- **自检不替代正式审批**：验证器输出仅证明当前工作区或快照满足技术完整性与安全不变量，内置治理标志（`prototype_only`、`production_approved`）绝不因测试通过而自动翻转。
- **治理签批独立归档**：正式内核冻结、部署资格确认与生产批准独立留存归档于 [治理归档索引](../plans/README.zh-CN.md)。
