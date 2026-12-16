# CT743：r36 `ProductionApproval` 最终审签总包手册归档、CI/文档同步与 CT741–CT743 全仓总封板

## 1. Scope

- 新增无 `.git` 自包含最终审签总包手册 [plans/contract_foundation/R36_PRODUCTION_APPROVAL_SIGNOFF_PACKET.md](contract_foundation/R36_PRODUCTION_APPROVAL_SIGNOFF_PACKET.md)：
  - 锁定全部 6 项不可变规范锚点（`kernel_baseline_digest`、`archived_keyring_digest`、`archived_signed_bundle_digest`、`deployment_qualification_digest`、`module_catalog_digest` 与 `production_readiness_digest` `sha256:fe8bb2d6...`）；
  - 汇总从 r36 Blueprint 接受 → C4–C7 同版契约 → CT737 8+1 Ed25519 归档签名总包 → `DeploymentQualification`（`DQ-01`..`DQ-08`）→ 模块准入/场景评估/`ProductionReadiness`（`PR-01`..`PR-08`）直至外部授权负责人独立签批 `ProductionApproval` 的完整成熟度阶梯、一键双语言（Python CLI + Go `1.26.10` Witness 第 13 子命令）验真命令与审签核查清单；
  - 严守诚实成熟度边界（`prototype_only: true`、`formal_module_admission_passed: false`、`formal_scenario_evaluation_passed: false`、`formal_production_readiness_passed: false`、`public_activation_created: false`、`production_approved: false`，零 Git Commit SHA、零凭据/私钥泄漏）。
- 刷新 [plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md](contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md) §2 中受新增 `production_readiness_verifier.py`（`488` 文件）影响的 3 项后置候选摘要（`SecurityGate`、`CompatibilityEvolutionGate`、`veronica-r36-freeze-readiness-dossier-v1`）与 §4.3 示例中 `SecurityGate` 证据摘要，确保全部 **11/11** 规范摘要与双版实跑逐字一致（`kernel_baseline_digest` 保持 `sha256:162e4fe2...` 零漂移；CT737 历史归档签名总包保持不可变）。
- 更新 [.github/workflows/veronica-ci.yml](../.github/workflows/veronica-ci.yml)：
  - 在 `verify` job（Python `3.9` + `3.13`，零 `pip install`）新增第 30 套集成测试 `tests.integration.test_production_readiness_verifier`，并串联 `veronica verify-production-readiness --output ...` 与 `--verify-file ...`；
  - 更新 `go-witness` 步骤标题为 `13/13` 与 `all 13 artifact classes`。
- 同步 [docs/DEPLOYMENT_PROTOTYPE.md](../docs/DEPLOYMENT_PROTOTYPE.md)（§7 CI 30 套集成 + `verify-production-readiness` + Go `13/13`、§9 Go Witness 第 13 子命令 `verify-production-readiness`、新增 §17 生产就绪总控闭环与 `ProductionApproval` 审签总包入口）。
- 执行 **CT741–CT743 全仓总封板**：静态/YAML/零依赖/链接/AST 零遮蔽 + Go `1.26.10` Witness（`gofmt` + `go vet` + **13/13 PASS** + 实时验真 `freeze_readiness_dossier.json`、`deployment_qualification.json` 与 `production_readiness.json`）+ 双版 Python（`3.9.6` & `3.13.16`，`-B -W default`）5 核心 **19/19** + 全 30 集成与 Go 跨语言全绿 + 隔离 Option A2 默认 `PATH` 全套全绿 + 全部 **8** 项 CLI（含 `verify-production-readiness` 与无 `.git` `488` 文件）跨版本逐字节同摘要 + 审签总包 **11/11**、运维手册 **5/5** 与最终审签总包 **6/6** 摘要逐字匹配。

## 2. Non-goals

- 不向 `pyproject.toml` 或 `tools/witness_go/go.mod` 引入任何第三方依赖，不在 `.github/workflows/veronica-ci.yml` 引入 `pip install`。
- 不修改 `spec/contract/source_inputs/`、`src/`、`tools/witness_go/`、`plans/contract_foundation/r36_8gate_signoff/` 历史已签发归档制品或 8 项 subject 诚实成熟度标志。
- 不将最终审签总包手册或自动化 `ProductionReadiness` 卷宗宣称为已获正式 `ProductionApproval` 或公开激活。

## 3. 适用权威输入与所有权边界

- 执行基线：CT742 合入后的 `main` 基线（分支 `codex/ct743-production-approval-packet-ci-and-final-seal`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/production_readiness_verifier.py`、`tools/witness_go/main.go`、`plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md`、`plans/contract_foundation/R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md`、`docs/DEPLOYMENT_PROTOTYPE.md`、`.github/workflows/veronica-ci.yml`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT743_PRODUCTION_APPROVAL_PACKET_CI_AND_FINAL_SEAL.md`
  - `plans/contract_foundation/R36_PRODUCTION_APPROVAL_SIGNOFF_PACKET.md`
  - `plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md`
  - `STATUS.md`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
  - `.github/workflows/veronica-ci.yml`

## 4. 状态 / 阶段

- 当前状态：`in_progress`
- 所属阶段：AP00 / r36 生产就绪总控闭环（CT741–CT743 第 3 片收官总封板，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、CI YAML 解析（零 `pip install`）、全部文档本地链接 100% 有效、零 Git Commit SHA 与零凭据/私钥泄漏。
2. Go `1.26.10`：`gofmt -l` 零差异、`go vet ./...` 零警告、`go test -count=1 -v ./...` **13/13 PASS**。
3. 双版 Python（`3.9.6` & `3.13.16`，`-B -W default`）5 核心 **19/19** + 全 30 集成与 Go 跨语言全绿；隔离 A2 默认 `PATH` 全套全绿；全部 8 项 CLI 跨版本逐字节同摘要且审签总包 11/11、运维手册 5/5 与最终审签总包 6/6 规范摘要逐字匹配。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：摘要漂移、任一链接失效、CI YAML 或契约测试失败、封板测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- 待全仓总封板与独立审查完成后登记。
