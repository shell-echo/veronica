<p align="right"><a href="README.md">English</a> · <a href="README.zh-CN.md"><strong>简体中文</strong></a></p>

# 治理归档索引

本目录保存 Veronica 的正式架构验收、内核冻结签批、部署资格演练、云端实测观测及生产批准等治理归档记录。日常研发与运维文档请阅读 [项目总览](../README.zh-CN.md) 与 [文档索引](../docs/README.zh-CN.md)。

## 活跃治理归档（`plans/contract_foundation/`）

| 归档文件 | 用途 |
|---|---|
| [R36_BLUEPRINT_ACCEPTANCE.md](contract_foundation/R36_BLUEPRINT_ACCEPTANCE.md) | 架构蓝图正式验收记录 |
| [R36_49_REQUIREMENTS_COVERAGE_MAP.md](contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md) | 核心需求与契约覆盖映射表 |
| [R36_C6_C7_PREFLIGHT_BASELINE.md](contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md) | 契约预检与阻塞基线记录 |
| [CANDIDATE_DISPOSITION.md](contract_foundation/CANDIDATE_DISPOSITION.md) | 契约候选处置决策说明 |
| [R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md](contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md) | 内核冻结签发数据包与离线验签说明 |
| [R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md](contract_foundation/R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md) | 仓库所有者内核冻结正式签批记录 |
| [R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md](contract_foundation/R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md) | 生产环境部署资格核查与演练手册 |
| [K8S_CLOUD_DEPLOYMENT_OBSERVATION_EVIDENCE.md](contract_foundation/K8S_CLOUD_DEPLOYMENT_OBSERVATION_EVIDENCE.md) | 真实云端 Kubernetes 集群 6 阶段部署观测记录 |
| [R36_PRODUCTION_APPROVAL_SIGNOFF_PACKET.md](contract_foundation/R36_PRODUCTION_APPROVAL_SIGNOFF_PACKET.md) | 生产批准签发数据包 |
| [R36_OWNER_PRODUCTION_APPROVAL_RECORD.md](contract_foundation/R36_OWNER_PRODUCTION_APPROVAL_RECORD.md) | 仓库所有者正式生产批准记录 |

## 机器签名与追溯资产

- `plans/contract_foundation/r36_8gate_signoff/`：已归档的 Ed25519 公钥环（`trusted_keyring.json`）与签名门禁包（`signed_gate_bundle.json`），受离线校验器密码学锁定，切勿手工篡改。
- `plans/contract_foundation/traceability/`：契约候选选择、源输入与父项处置追溯表（供契约完整性测试自动核验）。
