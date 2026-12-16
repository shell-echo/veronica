# CT740：r36 生产部署资格运维手册归档、CI/文档同步与 CT738–CT740 全仓总封板

## 1. Scope

- 新增无 `.git` 自包含生产部署资格运维手册 [plans/contract_foundation/R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md](contract_foundation/R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md)：
  - 锁定当前不可变上游锚点（`KernelBaselineRevision`、`k8s_a3_contracts_digest`、CT737 公开归档 `trusted_keyring.json` & `signed_gate_bundle.json` 及 `veronica-r36-deployment-qualification-v1` 实测摘要 `sha256:9a51dd9d...`）；
  - 给出面向生产候选 K8s / 云集群的标准运维流程：Kubernetes 方案 A3（[deploy/k8s/](../deploy/k8s/)）上线核查、TLS/反向代理入口安全头与请求体边界、3 阶段零停机 HMAC / Ed25519 密钥轮换、SQLite（A2 热备）/ PostgreSQL 16（A3 `pg_dump`/WAL）备份恢复与审计连续性校验、Prometheus `/metrics?format=prometheus` SLO 告警与零 PII / 诚实指标门控；
  - 提供一键双语言（Python CLI + Go `1.26.10` Witness 第 12 子命令）离线验真命令，并严守诚实成熟度边界（`prototype_only: true`、`formal_deployment_qualification_passed: false`、`public_activation_created: false`、`production_approved: false`，零 Git Commit SHA、零凭据泄漏）。
- 刷新 [plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md](contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md) §2 中受新增 `deployment_qualification_verifier.py`（`487` 文件）影响的 3 项后置候选摘要（`SecurityGate`、`CompatibilityEvolutionGate` 与 `veronica-r36-freeze-readiness-dossier-v1`）及 §4.3 示例中 `SecurityGate` 证据摘要，确保总包内全部 **11/11** 规范摘要与双版实跑输出逐字一致（`kernel_baseline_digest` 保持 `sha256:162e4fe2...` 零漂移；CT737 历史归档签名总包保持不可变）。
- 更新 [.github/workflows/veronica-ci.yml](../.github/workflows/veronica-ci.yml)：
  - 在 `verify` job（Python `3.9` + `3.13`，零 `pip install`）新增第 29 套集成测试 `tests.integration.test_deployment_qualification_verifier`，并在后置 Gate 证据步骤中串联 `veronica verify-deployment-qualification --output ...` 与 `--verify-file ...`；
  - 更新 `go-witness` 步骤标题为 `12/12` 与 `all 12 artifact classes`。
- 同步 [docs/DEPLOYMENT_PROTOTYPE.md](../docs/DEPLOYMENT_PROTOTYPE.md)（§7 CI 29 套集成 + `verify-deployment-qualification` + Go `12/12`、§9 Go Witness 第 12 子命令 `verify-deployment-qualification`、新增 §16 部署资格自动化验真套件与运维手册入口）。
- 执行 **CT738–CT740 全仓总封板**：静态/YAML/零依赖/链接/AST 零遮蔽 + Go `1.26.10` Witness（`gofmt` + `go vet` + **12/12 PASS** + 实时验真 `freeze_readiness_dossier.json` 与 `deployment_qualification.json`）+ 双版 Python（`3.9.6` & `3.13.16`，`-B -W default`）5 核心 **19/19** + 全 29 集成与 Go 跨语言全绿 + 隔离 Option A2 默认 `PATH` 全套 Ed25519/演练/部署资格/跨语言全绿 + 全部 **7** 项 CLI（含 `verify-deployment-qualification` 与无 `.git` `487` 文件）跨版本逐字节同摘要 + 审签总包 **11/11** 摘要逐字匹配。

## 2. Non-goals

- 不向 `pyproject.toml` 或 `tools/witness_go/go.mod` 引入任何第三方依赖，不在 `.github/workflows/veronica-ci.yml` 引入 `pip install`。
- 不修改 `spec/contract/source_inputs/`、`src/`、`plans/contract_foundation/r36_8gate_signoff/` 历史已签发归档制品或 8 项 subject 诚实成熟度标志。
- 不将运维手册或自动化部署资格候选证据包宣称为正式 `DeploymentQualificationGate` 通过、公开激活或 `ProductionApproval`。

## 3. 适用权威输入与所有权边界

- 执行基线：CT739 合入后的 `main` 基线（分支 `codex/ct740-deployment-qualification-runbook-ci-and-final-seal`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/deployment_qualification_verifier.py`、`tools/witness_go/main.go`、`plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md`、`docs/DEPLOYMENT_PROTOTYPE.md`、`.github/workflows/veronica-ci.yml`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT740_DEPLOYMENT_QUALIFICATION_RUNBOOK_CI_AND_FINAL_SEAL.md`
  - `plans/contract_foundation/R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md`
  - `plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md`
  - `STATUS.md`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
  - `.github/workflows/veronica-ci.yml`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / r36 受治理部署资格验证套件与运维就绪闭环（CT738–CT740 第 3 片收官总封板，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、CI YAML 解析（零 `pip install`）、全部文档本地链接 100% 有效、零 Git Commit SHA 与零凭据泄漏。
2. Go `1.26.10`：`gofmt -l` 零差异、`go vet ./...` 零警告、`go test -count=1 -v ./...` **12/12 PASS**。
3. 双版 Python（`3.9.6` & `3.13.16`，`-B -W default`）5 核心 **19/19** + 全 29 集成与 Go 跨语言全绿；隔离 A2 默认 `PATH` 全套全绿；全部 7 项 CLI 跨版本逐字节同摘要且审签总包 11/11 摘要与运维手册摘要逐字匹配。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：摘要漂移、任一链接失效、CI YAML 或契约测试失败、封板测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **无功能或契约偏差**；全仓零遗留 P3。
- **全仓总封板实测结果（CT738–CT740 收官，全部退出码 0）**：
  - 静态与契约：`git diff --check` 零问题；`.github/workflows/veronica-ci.yml` YAML 解析通过且零 `pip install`；`pyproject.toml`（`dependencies = []`）与 `tools/witness_go/go.mod` 零外部依赖（无 `go.sum`）；`gofmt -l` 零差异；`src/veronica/cli.py` `main()` AST 静态扫描零局部导入遮蔽；本地链接有效（`docs/DEPLOYMENT_PROTOTYPE.md` **24/24**、`R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md` **20/20**、`R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md` **10/10**、`CT740` 计划 **5/5**）；审签总包 **11/11** 与运维手册 **5/5** 规范摘要逐字匹配。
  - 零外部依赖 Go `1.26.10` Witness：`go vet ./...` 零警告、`go test -count=1 -v ./...` **12/12 PASS**（`0.367s`）；实时跨语言离线验真 `freeze_readiness_dossier.json` 与 `deployment_qualification.json` 均通过。
  - 双版 Python（Apple `3.9.6` & `3.13.16`，`-B -W default`）：5 核心 **19/19 OK** + 全 **29** 套集成与 Go 跨语言 **122/122 OK**（`skipped=10`）。
  - 隔离 Option A2（`tools/runtime/.venv/bin/python`，默认 `PATH`）：全套 **22/22 OK** 零警告。
  - 全部 **7** 项 CLI 跨版本（`3.9.6 == 3.13.16`）逐字节同摘要：
    - `verify-security-gate`：`sha256:40d237d3376b01d55ee0eae187cd7ba667baf72e148a0f6de91a5b27d012accd`
    - `verify-reliability-gate`：`sha256:4616fe63bffe921ac098f9e5d959e8ec0fffd023a479c3fcdb6aefed3b1d2ac6`
    - `verify-compatibility-gate`：`sha256:3ab98a20d54f3769e4d38e85563927b08dd663b944c3d90de2ede4eac5817e02`
    - `build-freeze-readiness-dossier`：`sha256:9c669683e427cc6a43c7259c3088ec7a422356b48380264bbecf9ea142f4e49f`
    - `verify-deployment-qualification`：`sha256:9a51dd9df280f3e344ad3d2ca4318b85a74e8d3de4690b98391cd4961615e6d4`
    - `verify-kernel-freeze-chain --as-of-utc 2026-12-15T12:00:00Z`：`sha256:0cdaa2157daa200f83e85077a9524100afaad2b7a453bdfc665f701a049ff4a4`
    - `verify-reproducible`：`487` 文件、`isolated_has_git: false`、`source_tree_digest = sha256:4731e3d08716fb6cce071522143b3a22203fa05cee46ca3331ce6dd50aa1eaf3`
- **独立只读审查结论**：首审发现 `R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md` 2 处文档措辞 `P2`（区分 Python CLI 与 Go Witness 三域审计子命令名、明确运行时 `--ed25519-pubkeys-file` 阶段 3 通过移除 `k1` 完成吊销）；修复后经独立复审闭环 **`APPROVED (P1=0, P2=0, P3=0)`**。
- **剩余边界（诚实成熟度）**：自动化部署资格验真套件与运维手册保持 `prototype_only: true`、`formal_deployment_qualification_passed: false`、`public_activation_created: false` 与 `production_approved: false`；正式 `DeploymentQualificationGate`、`ProductionReadiness` 与最终 `ProductionApproval` 仍须在真实目标生产集群完成上线观测后由授权负责人独立签发。
