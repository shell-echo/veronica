# CT738：r36 受治理部署资格自动化验真套件与离线防篡改报告（`veronica verify-deployment-qualification`）

## 1. Scope

- 新增纯 stdlib、零第三方依赖、零测试导入的 [src/veronica/deployment_qualification_verifier.py](../src/veronica/deployment_qualification_verifier.py)：
  - 定义 `DEPLOYMENT_QUALIFICATION_FORMAT = 'veronica-r36-deployment-qualification-v1'` 与 `run_deployment_qualification_verifier(repo_root)`、`verify_deployment_qualification_bundle(bundle)`；
  - 全隔离环境实时确定性执行 8 项生产部署资格检查（`DQ-01`..`DQ-08`），并绑定 `KernelBaselineRevision`、`k8s_a3_contracts_digest` 与已归档 8+1 公钥环/签名总包摘要：
    - `DQ-01`：**K8s 生产加固与零停机契约**（实时运行 `validate_k8s_a3_deployment_contracts` 校验 2 副本、`maxUnavailable: 0`、`PDB`、`podAntiAffinity`、非 root UID `10001`、只读根文件系统、`CAP_DROP ALL`、`RuntimeDefault` Seccomp、`/ready` & `/health`、`NetworkPolicy` 与零内联密钥）；
    - `DQ-02`：**反向代理/TLS 入口安全头与请求体边界**（验证 `/ui` 严格 CSP / `X-Content-Type-Options: nosniff` / `Cache-Control: no-store`、零 PII `/health` 与 `/ready`、携带伪造 `X-Forwarded-For` / `X-Forwarded-Proto` 且无有效签名的受保护端点返回 `401`、超限请求体返回 `413`）；
    - `DQ-03`：**实时零停机密钥轮换与防重放**（单活服务上完整执行 `secret_a` → `secret_a + secret_b` 重叠期与防重放 `401` → `secret_b` 切流且 `secret_a` 吊销 `401`，零业务中断）；
    - `DQ-04`：**SQLite 在线备份、清空、恢复与审计连续性**（对租户全库执行 `sqlite3.Connection.backup` 热备份 → 清空原目录 → 恢复至新目录重启，校验工单 `observation_digest`、模块状态与 Agent 全量逻辑审计状态恢复前后完全一致且三类审计快照均离线验真通过，且恢复后 BP03 预算门控继续生效）；
    - `DQ-05`：**Prometheus `/metrics` SLO 遥测、零 PII 与诚实指标门控**（执行受控 `200`/`401`/`403` 流量后校验 Prometheus 文本格式指标、`veronica_formal_gate_passed{...} 0` 诚实指标与零租户/主体/密钥/路径 PII 泄漏）；
    - `DQ-06`：**容器镜像与 A2/A3 三平台依赖锁供应链契约**（实时校验 `Dockerfile.a2`/`Dockerfile.a3` 只读非 root 契约、A2/A3 三平台 SHA256 锁、零 GPL/LGPL 与 `pyproject.toml` 零默认依赖）；
    - `DQ-07`：**真实子进程 `SIGKILL` 灾备恢复与存储异常 `/ready` 503 降级**（真实子进程受治理写入后 `SIGKILL` 冷启恢复逐字节同摘要，且缺失/符号链接存储目录触发 fail-closed `/ready` `503` 零路径/凭据泄漏）；
    - `DQ-08`：**上游 r36 `KernelBaselineRevision` 与 CT737 归档 9 方 SoD 公钥环/签名总包锚定**（纯 stdlib 校验 `trusted_keyring.json` 9 密钥/9 机构职责分离及 `signed_gate_bundle.json` 规范摘要、冻结链一致与诚实标志）；
  - 强制诚实边界：`prototype_only: true`、`formal_deployment_qualification_passed: false`、`public_activation_created: false`、`production_approved: false` 及全部 8 项 `_honest_maturity()` 标志；
  - 严格离线验真器 `verify_deployment_qualification_bundle(bundle)`（复用防符号链接/防 FIFO/防重复 JSON 键/防 NaN 的 `load_gate_evidence_file`，校验精确 16 键、8 项有序 `DQ-01`..`DQ-08`、所有诚实标志与规范 SHA-256 摘要）。
- 扩展 [src/veronica/cli.py](../src/veronica/cli.py) 新增 `veronica verify-deployment-qualification` 子命令（`--repo-root`、`--output`、`--verify-file`，严格互斥与输出路径安全校验）。
- 新增集成测试 [tests/integration/test_deployment_qualification_verifier.py](../tests/integration/test_deployment_qualification_verifier.py)（双版 Python `3.9.6` & `3.13.16` 覆盖全量正测、跨版本同摘要、CLI 互斥、符号链接/重复键/篡改诚实标志与摘要负测）。

## 2. Non-goals

- 不向 `pyproject.toml` 或 `tools/witness_go/go.mod` 引入任何第三方依赖，不修改 `spec/contract/source_inputs/`、`tools/witness_go/` 或 8 项 subject 诚实成熟度标志。
- 本套件产出可复现候选部署资格证据包，绝不构成正式 `DeploymentQualificationGate` 通过、公开激活或 `ProductionApproval`。

## 3. 适用权威输入与所有权边界

- 执行基线：CT737 合入后的 `main` 基线（分支 `codex/ct738-deployment-qualification-verifier`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/gate_evidence_verifiers.py`、`src/veronica/container_verifier.py`、`src/veronica/signed_gate_bundle.py`、`src/veronica/cli.py`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT738_DEPLOYMENT_QUALIFICATION_VERIFIER.md`
  - `STATUS.md`
  - `src/veronica/deployment_qualification_verifier.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_deployment_qualification_verifier.py`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / r36 受治理部署资格验证套件与运维就绪闭环（CT738–CT740 第 1 片，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`pyproject.toml` 零第三方依赖、`cli.py` AST 扫描 `main()` 零局部导入遮蔽。
2. 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）运行 `tests.integration.test_deployment_qualification_verifier` 全绿零警告，且 `veronica verify-deployment-qualification` 跨版本（`3.9.6 == 3.13.16`）逐字节同摘要。
3. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任一 `DQ-01`..`DQ-08` 实测失败、双版摘要漂移、负测漏拦截、环境污染或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **验证实证**：
  - `git diff --check`、白名单核对、`pyproject.toml` 保持零第三方依赖 `dependencies = []`、`src/veronica/deployment_qualification_verifier.py` 零测试导入、`src/veronica/cli.py` AST 扫描确认 `main()` 零局部导入遮蔽。
  - 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）运行 `tests.integration.test_deployment_qualification_verifier` 全部 **2/2 OK** 零警告，且 `veronica verify-deployment-qualification` 跨版本（`3.9.6 == 3.13.16`）输出逐字节一致（`deployment_qualification_digest = sha256:9a51dd9df280f3e344ad3d2ca4318b85a74e8d3de4690b98391cd4961615e6d4`，全部 `DQ-01`..`DQ-08` **8/8** 通过）。
- **独立审查**：独立只读审查首轮提出 `P2-1`（`DQ-08` 补齐归档签名总包全量结构、9-Gate 覆盖、独立冻结链重算与 8 键 `maturity` 校验）、`P2-2`（`_backup_sqlite_tree` 改用 `os.walk(..., followlinks=False)` 严格拒绝符号链接）、`P3-1`（`DQ-02` 补齐 `/health` 200 与零 PII 断言）、`P3-2`（补齐 `type(check_id) is str`、注释对齐与 `bool`-as-`int`/符号链接/伪造总包退出码 `1` 负测）；全部关闭后独立复审确认 **`P1=0, P2=0, P3=0` APPROVED**，全仓零遗留 P3。
- **剩余风险与边界**：本切片交付部署资格候选验真器与离线防篡改校验，严守 `prototype_only: true`、`formal_deployment_qualification_passed: false`、`public_activation_created: false`、`production_approved: false` 及全部 8 项诚实标志不变；后继由 CT739 交付 Go Witness 第 12 子命令并由 CT740 完成运维手册、CI/文档同步与全仓封板。
