<p align="right"><a href="VERIFICATION.md">English</a> · <a href="VERIFICATION.zh-CN.md"><strong>简体中文</strong></a></p>

# 离线验证与审计指南

Veronica 为所有关键执行与治理记录提供防篡改规范摘要与跨语言离线验证能力。验证过程不依赖数据库在线连接或网络访问，可由独立审计方在隔离环境中复核。

## 双语言独立校验架构

为了避免单一实现引入盲点，Veronica 维护了两套完全独立的离线校验实现：

1. **Python 校验器**（`veronica.cli`）：所有规范摘要、结构完整性与冻结链校验均为纯 Python 3.14+ 标准库实现；执行 `verify-signed-gate-bundle` 或 `verify-production-readiness --verify-archived-crypto` 的 Ed25519 密码学验签时使用可选依赖 `cryptography`（可通过 `install_a2_container_wheels.py` 安装到隔离环境 `tools/runtime/.venv`）。
2. **Go Witness 校验器**（`tools/witness_go/`）：纯 Go 1.26+ 标准库零外部依赖实现，包含原生 `crypto/ed25519` 密码学验签及可选 `--enforce-separation-of-duties` 职责分离校验。

两套实现遵循一致的规范 JSON 序列化规则、字段白名单、防非有限数值（`NaN`/`Infinity`）拒绝、重复键拒绝、孤立 UTF-16 代理码位拒绝、4300 位整数上界以及防符号链接检查，并由跨语言一致性测试向量联合回归验证。

## 常用审计快照离线验证

导出任意租户的工作单、模块或 Agent 审计快照 JSON 文件后，可分别通过 Python 与 Go 进行离线防篡改校验：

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

校验通过时返回包含 `"verified": true` 的结构化结果（其中 `verify-agent-audit-snapshot` 离线校验 `bp01` / `bp03` / `bp03r1` 数据库文件摘要、规范快照摘要与聚合授权/轮次/令牌计数）；任何字段篡改、顺序篡改、伪造摘要或非法状态声明都会立即以非零退出码拒绝（fail-closed）。

## 工程门禁与发布前自检

| 检查项 | Python CLI 命令 | Go Witness 子命令 |
|---|---|---|
| 可复现无 `.git` 运行集 | `veronica verify-reproducible` | — |
| 部署包防篡改验证 | `veronica verify-deploy-bundle --bundle-dir <dir>` | — |
| 容器静态契约检查 | `veronica verify-a3-container-stack --contracts-only` | `verify-a3-container-stack` |
| Kubernetes 清单契约检查 | `veronica verify-k8s-contracts` | — |
| 安全 / 可靠性 / 兼容性证据 | `veronica verify-security-gate` 等 | `verify-gate-evidence` |
| 内核冻结就绪档案 | `veronica build-freeze-readiness-dossier` | `verify-freeze-readiness-dossier` |
| Ed25519 外部签名包验签 | `veronica verify-signed-gate-bundle --file <bundle.json> --keyring-file <keyring.json> --enforce-separation-of-duties` | `verify-signed-gate-bundle --keyring <keyring.json> <bundle.json>` |
| 部署资格综合校验（8 项） | `veronica verify-deployment-qualification` | `verify-deployment-qualification` |
| 生产就绪综合校验（8 项） | `veronica verify-production-readiness [--verify-archived-crypto]` | `verify-production-readiness` |

> **干净检出基线复现与参数互斥说明**：已签署归档的 r36 8-Gate 基线绑定了 `tools/contract/requirements.lock` 所声明的 9 个受 SHA-256 锁定契约制品（存放在被 Git 忽略的 `tools/contract/artifacts/` 目录中）。在全新 `git clone` / `git archive` 环境中执行 `verify-production-readiness` 前，请先运行 `python3 -B tools/contract/setup.py --download-artifacts-only` 恢复并校验这 9 个锁定文件，以复现一致的基线摘要；同时禁止将 `--verify-file` 与 `--verify-archived-crypto` 混用，防止离线报告校验静默跳过密码学验签。

完整的 Go Witness 13 个子命令说明与编译方式请参阅 [Go Witness 工具手册](../tools/witness_go/README.zh-CN.md)。

## 可观测性与 Langfuse 分层验证（`CAP-13`）

链路遥测验证严格划分为两层，避免将离线模拟测试误判为真实后端兼容性证明：

1. **离线 CI 门禁（Python 3.14 & 3.15）**：`tests/unit/test_telemetry_otlp.py` 与 `tests/integration/test_telemetry_trace_e2e.py` 在 `main` 分支 push 与 PR 的 CI 中执行，覆盖 OTLP 线协议编码、`langfuse_v3`/`langfuse_v4` 投影头、`prod_zero_pii` 闭集投影、`dev_whitebox` URL 与凭据脱敏、TLS 后写入前授权复核、出站 IP 分类与 fail-open 排水生命周期。
2. **可选实时 Langfuse v4 资格门禁**：`tests/integration/test_langfuse_live_smoke.py` 面向运行中的本地或私网 VPC Langfuse `4.107.0` 实例验证真实 OTLP v4 摄入（`x-langfuse-ingestion-version: 4`）与 `/api/public/v2/observations` 回读（详见 [OTLP 遥测与 Langfuse 集成指南](OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md)）。

## 诚实边界说明

- **自检不替代审批**：代码内建验证器生成的 JSON 证据仅证明当前工作区或导出快照在技术上满足既定结构、安全与一致性约束，其内置诚实标志（例如 `prototype_only`、`production_approved`）不会因测试通过而自动翻转。
- **治理签批独立归档**：正式的内核冻结、部署资格确认与生产批准须由授权负责人在外部治理流程独立签发并留存归档（见 [治理归档索引](../plans/README.zh-CN.md)）。
