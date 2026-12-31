<p align="right"><a href="README.md">English</a> · <a href="README.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica Go Witness（独立离线校验器）

`tools/witness_go/` 是使用纯 Go 标准库编写的**零外部依赖**离线防篡改校验器，用于独立复核 Veronica 导出的审计快照、门禁证据、Ed25519 外部签名包及部署/生产就绪包，与 Python 实现形成跨语言双重验证。

## 环境要求

- Go 1.26 或更高版本（`go.mod` 无任何外部 `require` 依赖）

## 构建与测试

```bash
cd tools/witness_go
go vet ./...
go test -count=1 ./...
go build -o veronica-witness .
```

## 支持的 13 个校验子命令

```bash
./veronica-witness <subcommand> <json-file>
# Ed25519 外部签名门禁包验签需额外通过 --keyring 指定公钥环文件：
./veronica-witness verify-signed-gate-bundle --keyring <trusted_keyring.json> <signed_gate_bundle.json>
```

| 子命令 | 校验对象 |
|---|---|
| `verify-workorder-audit` | 工作单审计快照防篡改校验 |
| `verify-module-audit` | 受治理模块审计快照防篡改校验 |
| `verify-agent-audit` | 受治理 Agent 三库审计快照校验（授权 Grant、用量账本 Usage 与对话轮次 Turn；不包含会话擦除墓碑校验） |
| `verify-gate-submission` | 门禁提交包结构与完整性校验 |
| `verify-handoff-packet` | 工程移交数据包校验 |
| `verify-a3-container-stack` | PostgreSQL + Ed25519 生产形态容器栈验证报告与内置契约摘要校验（Kubernetes 清单契约请单独运行 Python CLI `verify-k8s-contracts`） |
| `verify-c7-blockers` | 契约阻塞项核验报告校验 |
| `verify-kernel-freeze-chain` | 内核冻结依赖链校验 |
| `verify-gate-evidence` | 安全 / 可靠性 / 兼容性门禁证据包校验 |
| `verify-freeze-readiness-dossier` | 内核冻结就绪档案校验 |
| `verify-signed-gate-bundle` | Ed25519 多密钥外部签名门禁包验签（使用 `--keyring <trusted_keyring.json> <signed_gate_bundle.json>`） |
| `verify-deployment-qualification` | 部署资格 8 项综合验证包校验 |
| `verify-production-readiness` | 生产就绪 8 项综合验证包校验 |

## 校验原则

- **严格 fail-closed**：拒绝未知字段、类型不匹配、重复键、非有限数值、孤立 UTF-16 代理码位、超过 4300 位的整数、摘要不一致、签名无效以及篡改诚实标志的输入。
- **整数范围契约**：通用规范 JSON 序列化支持最多 4300 位整数，但结构化计数器、版本号与时间戳等解码至 Go `int64` 的字段在 Python 与 Go 跨语言契约中均须处于有符号 64 位整数范围（`[-2^63, 2^63 - 1]`）。
- **跨语言一致**：所有规范 JSON 序列化规则与摘要算法均与 Python 运行时逐字节对齐，由 `tests/integration/test_go_witness_cross_language.py` 持续回归验证。
