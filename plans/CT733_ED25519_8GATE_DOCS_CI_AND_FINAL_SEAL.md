# CT733：r36 外部 8-Gate Ed25519 签发操作总包刷新、文档与 CI 同步及 CT731–CT733 全仓总封板

## 1. Scope

- 更新无 `.git` 自包含规范操作总包 [plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md](contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md)：
  - 刷新 CT731 引入 [signed_gate_bundle.py](../src/veronica/signed_gate_bundle.py) 后受影响的后置 Gate 候选证据与总包摘要（`SecurityGate`、`CompatibilityEvolutionGate` 与 `veronica-r36-freeze-readiness-dossier-v1`），确保总包内全部 11/11 规范摘要与双版实跑输出逐字吻合（零 Git Commit SHA）；
  - 新增 **§4.3 外部 Ed25519 签名签发与 Python / Go `crypto/ed25519` 双语言离线验签操作流**，完整给出职责分离 `veronica-r36-gate-keyring-v1` 约束、`veronica issue-gate-result` 逐 Gate 签发命令、`veronica verify-signed-gate-bundle --keyring-file ...` 与 Go Witness `go run . verify-signed-gate-bundle --keyring ...` 离线双语言验真步骤及诚实边界说明。
- 同步 [docs/DEPLOYMENT_PROTOTYPE.md](../docs/DEPLOYMENT_PROTOTYPE.md)：
  - §7：更新 CI `verify` 为全部 28 套集成（含 `test_signed_gate_bundle`），更新 `go-witness` 为 `go vet` + 11/11 单测与全 11 类制品跨语言验真（含 `crypto/ed25519` 签名总包）；
  - §9：同步 Go Witness 切片范围（追加 `/ CT732`）、11 类制品描述与第 11 子命令 `go run . verify-signed-gate-bundle --keyring /path/to/keyring.json /path/to/signed_gate_bundle.json`；
  - §15：同步标题（`CT724–CT733`），补充 `signed_gate_bundle.py`、`veronica issue-gate-result`、`veronica verify-signed-gate-bundle --keyring-file ...` 与 Go `crypto/ed25519` 跨语言验真说明。
- 更新 [.github/workflows/veronica-ci.yml](../.github/workflows/veronica-ci.yml)：
  - 保持 `verify` 零 `pip install` 与全 28 套集成不变；
  - 在 `go-witness` job 补齐 `go vet ./...` + `go test -count=1 -v ./...`（11/11 含 `crypto/ed25519`）并清晰标注全 11 类制品跨语言验真步骤。
- 执行 **CT731–CT733 全仓总封板**：
  - `git diff --check`、白名单核对、CI YAML 解析、全部相关文档本地 Markdown 链接 100% 有效、`go.mod` 零外部 `require` 且无 `go.sum`、`pyproject.toml` 零第三方依赖；
  - 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）：5 套核心 **19/19 OK** + 全 28 套集成与 Go 跨语言全绿；
  - 隔离 Option A2 虚拟环境（`tools/runtime/.venv/bin/python`，`-B -W default`）：实跑 `test_a2_live_uvicorn_ed25519`、`test_gate_evidence_verifiers`、`test_freeze_readiness_dossier`、`test_signed_gate_bundle` 与 `test_go_witness_cross_language`（实证 Python `cryptography` 9 签名 Ed25519 ↔ Go `crypto/ed25519` 跨语言互通）；
  - Go `1.26.10`：`gofmt -l tools/witness_go/` 零差异、`go vet ./...` 零警告、`go test -count=1 -v ./...` **11/11 PASS**，且实机离线验真实时 `freeze_readiness_dossier.json`；
  - 全部 6 项 CLI（`verify-security-gate`、`verify-reliability-gate`、`verify-compatibility-gate`、`build-freeze-readiness-dossier`、`verify-reproducible`、`verify-kernel-freeze-chain`）跨版本（`3.9.6 == 3.13.16`）逐字节同摘要，且 `R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md` 全部 11/11 规范摘要与实跑输出逐字一致。

## 2. Non-goals

- 不向 `pyproject.toml` 或 `tools/witness_go/go.mod` 引入任何第三方依赖，不在 `.github/workflows/veronica-ci.yml` 引入 `pip install`。
- 不修改 `spec/contract/source_inputs/`、`src/` 或 8 项 subject 诚实成熟度标志。
- 不将自动化候选证据、操作总包或双语言 Ed25519 验签工具宣称为正式 8-Gate 签发、Kernel Freeze 完成、公开激活或生产批准。

## 3. 适用权威输入与所有权边界

- 执行基线：CT732 合入后的 `main` 基线（分支 `codex/ct733-ed25519-8gate-docs-ci-and-final-seal`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/signed_gate_bundle.py`、`src/veronica/cli.py`、`tools/witness_go/main.go`、`plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md`、`docs/DEPLOYMENT_PROTOTYPE.md`、`.github/workflows/veronica-ci.yml`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT733_ED25519_8GATE_DOCS_CI_AND_FINAL_SEAL.md`
  - `plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md`
  - `STATUS.md`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
  - `.github/workflows/veronica-ci.yml`

## 4. 状态 / 阶段

- 当前状态：`in_progress`
- 所属阶段：AP00 / r36 外部 8-Gate Ed25519 密码学签名链（CT731–CT733 第 3 片收官总封板，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、CI YAML 解析、文档本地 Markdown 链接 100% 有效、零 Git Commit SHA 与零凭据泄漏。
2. Go `1.26.10`：`gofmt -l` 零差异、`go vet ./...` 零警告、`go test -count=1 -v ./...` **11/11 PASS**。
3. 双版 Python（`3.9.6` & `3.13.16`，`-B -W default`）5 核心 **19/19** + 全 28 集成 + Go 跨语言全绿；隔离 Option A2 环境实跑全套 Ed25519 与 Python↔Go 跨语言真签名互通全绿；6 项 CLI 跨版本同摘要且与 `R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md` 11/11 摘要逐字匹配。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：文档摘要与实跑输出不一致、任一链接失效、CI YAML 语法或契约测试失败、双版/A2/Go 任一验证失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- 待全仓总封板与独立审查完成后登记。
