# Veronica r36 生产部署资格验证运维手册（`DeploymentQualificationGate` 准入操作清单）

> [!IMPORTANT]
> **诚实成熟度边界（r36 `12_EXTENSION_AND_KERNEL_FREEZE.md`）**
> 本运维手册及自动化 `veronica verify-deployment-qualification`（[deployment_qualification_verifier.py](../../src/veronica/deployment_qualification_verifier.py)）为目标生产集群的 `DeploymentQualificationGate` 提供可复现、可离线双语言验真的技术证据与操作规程。所有自动化报告强制保持 `prototype_only: true`、`formal_deployment_qualification_passed: false`、`public_activation_created: false`、`production_approved: false` 及全部 8 项 subject 诚实成熟度标志；**正式 `DeploymentQualificationGate` 签发与最终 `ProductionApproval` 必须由授权负责人在真实目标生产环境中独立签批**。

---

## 1. 上游不可变锚点与自动化部署资格报告摘要

以下摘要均经 Apple CPython `3.9.6`、Python `3.13.16` 与零外部依赖 Go `1.26.10` Witness（[tools/witness_go/](../../tools/witness_go/)）跨版本/跨语言复算一致（零 `.git` 依赖）：

| 锚定项 | 规范不可变摘要 | 来源 |
|---|---|---|
| `KernelBaselineRevision` (`kernel_baseline_digest`) | `sha256:162e4fe2f4d15626843fe86bd45ff02bae0d31fc81396da35b6bf20613acf85c` | [R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md](R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md) |
| Kubernetes Option A3 契约 (`k8s_a3_contracts_digest`) | `sha256:8b3edd6904c39a1b8c937a3f9450dbe255a9f85c1199bcc0fe8820a030c76baf` | [deploy/k8s/](../../deploy/k8s/)（6 份清单） |
| 已归档 9 方 SoD 公钥环 (`archived_keyring_digest`) | `sha256:88bc7f6c53e7b043938841233d052492c5fffd6125c7c123af21ee8daf860fd7` | [trusted_keyring.json](r36_8gate_signoff/trusted_keyring.json) |
| 已归档 8+1 签名总包 (`archived_signed_bundle_digest`) | `sha256:3216beaafe678a385399f4adf8df7d9abcf6b36cdab44fd18a41ec5d0fb4b935` | [signed_gate_bundle.json](r36_8gate_signoff/signed_gate_bundle.json) |
| **`veronica-r36-deployment-qualification-v1`** (`DQ-01`..`DQ-08` `8/8`) | **`sha256:9a51dd9df280f3e344ad3d2ca4318b85a74e8d3de4690b98391cd4961615e6d4`** | `veronica verify-deployment-qualification` |

---

## 2. 一键双语言自动化部署资格验真（上线前必跑）

```bash
OUT_DIR="${OUT_DIR:-/tmp/veronica-r36-dq}"
mkdir -p "$OUT_DIR"

# 1. 运行全隔离 DQ-01..DQ-08（K8s 契约/安全头与 413/3 阶段轮换/SQLite 热备恢复/Prometheus SLO/A2-A3 供应链/SIGKILL+/ready 503/上游 9 方 SoD 锚定）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-deployment-qualification \
  --output "$OUT_DIR/deployment_qualification.json" >/dev/null

# 2. Python 严格 RFC 8259 离线复验
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-deployment-qualification \
  --verify-file "$OUT_DIR/deployment_qualification.json"

# 3. 零外部依赖 Go Witness 第 12 子命令离线跨语言复验
(
  cd tools/witness_go
  go test -count=1 ./...
  go run . verify-deployment-qualification "$OUT_DIR/deployment_qualification.json"
)
```

---

## 3. 生产候选集群上线核查（Kubernetes Option A3 `deploy/k8s/`）

1. **镜像与供应链验证**：
   - 使用锁定 SHA256 依赖锁 [requirements.a3.lock.json](../../tools/runtime/requirements.a3.lock.json) 构建只读非 root 镜像 [Dockerfile.a3](../../Dockerfile.a3)，按镜像摘要（`@sha256:...`）固定至目标集群，禁止使用 `:latest` 标签与运行期 `pip install`。
   - 上线前执行 `PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-k8s-contracts` 确认 6 份清单摘要为 `sha256:8b3edd69...` 且零内联密钥。
2. **TLS 与反向代理入口边界（对应 `DQ-02`）**：
   - 在 Ingress / 负载均衡层终止 TLS 1.3，向 Veronica 仅放行私网 HTTP `8080`；
   - 保留 Veronica 内置安全头（`Content-Security-Policy`、`X-Content-Type-Options: nosniff`、`Cache-Control: no-store`），严禁信任外部注入的 `X-Forwarded-For` / `X-Forwarded-Proto` 绕过签名鉴权；
   - 保持 `max_body_bytes` 上限（超限返回 `413`），并通过 `NetworkPolicy` 限制出站仅允许 DNS `53`、PostgreSQL `5432` 与受控 HTTPS `443`。
3. **健康与就绪探针（对应 `DQ-01` & `DQ-07`）**：
   - 存活探针：`GET /health`（返回 `200`, `status: "ok"`, 零 PII）；
   - 就绪探针：`GET /ready`（校验非符号链接存储目录并实时执行 PostgreSQL `SELECT 1`，异常时 fail-closed 返回 `503` 且零 DSN/密码/路径泄漏）；
   - 滚动升级保持 `replicas >= 2`、`maxUnavailable: 0`、`PodDisruptionBudget` 与 `podAntiAffinity`。

---

## 4. 零停机密钥与公钥环轮换规程（对应 `DQ-03`）

- **Ed25519 公钥环轮换（方案 A2 / A3 推荐）**：
  1. 阶段 1（重叠期）：在只读 Secret/ConfigMap 公钥环中同时启用旧公钥 `k1` 与新公钥 `k2`，滚动重启全部副本并确认 `GET /ready == 200`；
  2. 阶段 2（客户端切流）：全部调用方切换至 `k2` 签名并确认 `veronica_auth_rejections_401_total` 零异常突增；
  3. 阶段 3（吊销旧钥）：从运行时公钥环 JSON 文件（`--ed25519-pubkeys-file`，schema 为 `{"keys": {"<key_id>": "<64-hex>"}}`，不包含 `revoked` 字段）中移除 `k1`，滚动重启并验证旧 `k1` 请求立即被拒绝 `401`（上线前可用 `veronica verify-ed25519-rotation` 实机演练）。
- **HMAC 共享密钥轮换**：通过 `VERONICA_INTERSERVICE_SECRET`（新主密钥）+ `VERONICA_INTERSERVICE_PREVIOUS_SECRET`（旧密钥重叠）执行相同的 3 阶段切流，重叠期内持续开启 Nonce 防重放（重放即刻 `401`）。

---

## 5. 备份、恢复与审计连续性演练（对应 `DQ-04`）

- **方案 A3（PostgreSQL 16 多副本）**：
  - 启用连续 WAL 归档（PITR）与定时逻辑备份（`pg_dump --format=custom`），备份文件加密异地存储；
  - 恢复演练后，通过只读 `auditor` 角色调用 `GET /v1/tenants/<t>/agent/audit` 并经 Python CLI `veronica verify-agent-audit-snapshot` 与 Go Witness `verify-agent-audit` 双语言离线验真，确认 `completed_turn_count`、`total_tokens_used` 与 BP03 剩余预算完全延续。
- **方案 A2（单机 SQLite WAL）**：
  - 严禁在进程运行期直接 `cp` WAL 活跃库；必须使用 SQLite 在线备份 API（`sqlite3.Connection.backup`）导出干净快照（同时校验零符号链接），恢复后分别经 Python CLI（`verify-audit-snapshot` / `verify-module-audit-snapshot` / `verify-agent-audit-snapshot`）与 Go Witness（`verify-workorder-audit` / `verify-module-audit` / `verify-agent-audit`）执行三域双语言离线验真，并验证 BP03 预算门控继续生效。

---

## 6. Prometheus `/metrics` SLO 告警与诚实指标门控（对应 `DQ-05`）

使用具备独立签名凭据的监控抓取器访问 `GET /metrics?format=prometheus`（未认证请求必须被拒绝 `401`）：

| 指标 / 维度 | 建议告警门控 | 核查要点 |
|---|---|---|
| `GET /ready` | 连续 2 次探活非 `200` 即刻摘流并告警 | 排查 PostgreSQL 连通性或只读存储卷状态 |
| `veronica_integrity_errors_500_total` | 任意增幅（`> 0`）触发 P1 告警 | 立即检查单租户防篡改爆炸半径隔离与审计快照 |
| `veronica_auth_rejections_401_total` | 短窗突增触发安全告警 | 排查密钥轮换漂移、时钟偏移或重放攻击 |
| `veronica_isolation_rejections_403_total` | 持续突增触发治理告警 | 检查跨租户越权、RBAC 策略或 BP03 预算熔断 / Grant 吊销 |
| `veronica_formal_gate_passed{gate="..."}` | 上线前审计核对 | 确认指标与外部正式 Gate 签发记录保持一致，且导出文本零租户/主体/密钥/路径 PII |

---

## 7. 退出条件与正式签发入口

完成目标生产环境全部 6 节核查并取得双语言验真的 `deployment_qualification.json`、真实集群 `GET /ready` / 故障切换 / 备份恢复观测记录后，由授权负责人另行独立签发 `DeploymentQualificationGate`、`ProductionReadiness` 与最终 `ProductionApproval`（相关历史归档见 [R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md](R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md) 与 [DEPLOYMENT_PROTOTYPE.md](../../docs/DEPLOYMENT_PROTOTYPE.md)）。
