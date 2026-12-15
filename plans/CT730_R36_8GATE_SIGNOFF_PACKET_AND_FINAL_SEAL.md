# CT730：r36 8-Gate 正式审签操作总包归档、CI/文档同步与 CT728–CT730 全仓总封板

## 1. Scope

- 新增面向仓库所有者与独立 Gate 审签方的规范操作总包文档 [plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md](contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md)：
  - 汇总并锁定当前不可变非自循环 `KernelBaselineRevision` 全部内容摘要、全部 3 份后置 Gate 候选证据包摘要（`SecurityGate` 10/10、`ReliabilityGate` 8/8、`CompatibilityEvolutionGate` 8/8）与总包摘要（`veronica-r36-freeze-readiness-dossier-v1`）；
  - 给出完整的 8+1 有序 Gate 外部签发矩阵（`subject_branch`、依赖前驱、绑定摘要、既有 G1-A/G2-A 历史归档入口、当前未签发状态与外部独立签发退出条件）；
  - 提供独立审签方一键复算、Python + Go `1.26.10` Witness 双语言离线验真、外部 `veronica-r36-gate-result-v1` 签发输入格式与 `veronica verify-kernel-freeze-chain --gate-results-file ...` 验收命令，严守无 `.git` 自包含原则（零 Git Commit SHA 依赖）与诚实边界。
- 更新 [.github/workflows/veronica-ci.yml](../.github/workflows/veronica-ci.yml)：
  - 在 `verify` job（Python `3.9` + `3.13`）紧接 3 份候选证据之后执行 `veronica build-freeze-readiness-dossier --security-evidence ... --reliability-evidence ... --compatibility-evidence ... --output ...` 并离线 `--verify-file` 复验；
  - `go-witness` job 覆盖 Go `10/10` 单元测试与全部 10 类制品跨语言验真。
- 同步 [docs/DEPLOYMENT_PROTOTYPE.md](../docs/DEPLOYMENT_PROTOTYPE.md)（§7 CI 27 套集成 + `build-freeze-readiness-dossier` + Go 10/10、§9 Go Witness 第 10 子命令 `verify-freeze-readiness-dossier`、§15 聚合命令与 `R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md` 入口）。
- 执行 **CT728–CT730 全仓总封板**：双版 Python（`3.9.6` & `3.13.16`，`-B -W default`）5 核心 **19/19** + 全 27 集成与 Go 跨语言全绿 + Go `1.26.10` Witness **10/10 PASS** + 隔离 A2 套件全绿 + 全部 6 项 CLI（含 `build-freeze-readiness-dossier` 与无 `.git` 可复现构建）跨版本逐字节同摘要 + 全部文档本地链接 100% 有效。

## 2. Non-goals

- 不引入任何 Python 或 Go 第三方依赖（保持 `pyproject.toml: dependencies = []` 与 `tools/witness_go/go.mod` 零 `require` 且无 `go.sum`）。
- 不修改 `spec/contract/source_inputs/` 或 8 项 subject 诚实成熟度标志。
- 不将操作总包文档或候选证据包宣称为正式 8-Gate 通过、Kernel Freeze 完成、公开激活或生产批准。

## 3. 适用权威输入与所有权边界

- 执行基线：CT729 合入后的 `main` 基线（分支 `codex/ct730-r36-8gate-signoff-packet-and-final-seal`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/freeze_readiness_dossier.py`、`src/veronica/kernel_freeze_chain.py`、`tools/witness_go/main.go`、`docs/DEPLOYMENT_PROTOTYPE.md`、`.github/workflows/veronica-ci.yml`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT730_R36_8GATE_SIGNOFF_PACKET_AND_FINAL_SEAL.md`
  - `plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md`
  - `STATUS.md`
  - `.github/workflows/veronica-ci.yml`
  - `docs/DEPLOYMENT_PROTOTYPE.md`

## 4. 状态 / 阶段

- 当前状态：`in_progress`
- 所属阶段：AP00 / r36 8-Gate 正式审签准备总包（CT728–CT730 第 3 片收官总封板，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`go.mod` 零外部 `require`、`src/veronica/` 零测试导入、新增与修改文档本地链接 100% 有效、零 Git Commit SHA 与零凭据泄漏。
2. Go `1.26.10`：`go vet ./...` 零警告，`go test -count=1 -v ./...` **10/10 PASS**。
3. 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）5 核心 **19/19** + 全 27 集成 + Go 跨语言全绿 + 隔离 A2 套件全绿 + 全部 6 项 CLI 跨版本逐字节同摘要。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：文档摘要与实跑输出不一致、任一链接失效、CI YAML 语法错误、测试/封板失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- 待全仓封板与独立审查完成后登记。
