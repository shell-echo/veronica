# CT736：r36 8-Gate 纯 CLI 签发手册升级、文档同步与 CT734–CT736 全仓总封板

## 1. Scope

- 升级无 `.git` 自包含操作总包 [plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md](contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md)：
  - 将 §4.3 全面升级为零手工 Python 胶水的纯 CLI 签发与验签流：
    1. `veronica build-gate-keyring --spec-file ... --enforce-separation-of-duties --output ...` 与 `--verify-file ... --enforce-separation-of-duties`；
    2. 9 个独立 Gate 签发方按拓扑执行 `veronica issue-gate-result`；
    3. `veronica build-signed-gate-bundle --keyring-file ... --signed-result ... --as-of-utc ... --enforce-separation-of-duties --output ...`；
    4. `veronica verify-signed-gate-bundle --file ... --keyring-file ... --enforce-separation-of-duties` 与零外部依赖 Go Witness `go run . verify-signed-gate-bundle --keyring ...`；
  - 新增 **§4.4 一键全链路沙箱演练（`veronica rehearse-8gate-signoff`）**，提供正式签发前的 9 方临时 CSPRNG 密钥端到端演练（含 Go `crypto/ed25519` 双语言验签与 `--verify-file` 离线验真）及明确 `rehearsal_only: true` 诚实声明；
  - 核验总包全部 **11/11** 规范摘要与双版实跑输出逐字一致（零 Git Commit SHA、零凭据泄漏）。
- 同步 [docs/DEPLOYMENT_PROTOTYPE.md](../docs/DEPLOYMENT_PROTOTYPE.md) §15（标题同步至 `CT724–CT736`，将第 6 步更新为完整纯 CLI 命令链并补充 `rehearse-8gate-signoff --require-go-witness` 入口）。
- 修复全仓封板捕获的 [src/veronica/cli.py](../src/veronica/cli.py) 局部遮蔽回归：移除 `build-signed-gate-bundle` 分支中冗余的局部 `from veronica.kernel_freeze_chain import build_kernel_baseline_revision`（该符号已在模块顶层导入，局部导入会遮蔽 `verify-kernel-freeze-chain` 分支导致 `UnboundLocalError`）。
- 执行 **CT734–CT736 全仓总封板**：
  - `git diff --check`、白名单核对、CI YAML 解析（零 `pip install`）、本地 Markdown 链接 100% 有效、`go.mod` 零 `require` 且无 `go.sum`、`pyproject.toml` 零第三方依赖；
  - Go `1.26.10` Witness：`gofmt -l` 零差异、`go vet ./...` 零警告、`go test -count=1 -v ./...` **11/11 PASS**；
  - 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）：5 套核心 **19/19 OK** + 全 28 套集成与 Go 跨语言全绿；
  - 隔离 Option A2 虚拟环境（`tools/runtime/.venv/bin/python`，`-B -W default`，默认未改写 `PATH`）：实跑全套 Ed25519、候选证据、准备总包、纯 CLI 9-Gate 签发、全链路沙箱演练与 Go 跨语言套件全绿；
  - 全部 6 项 CLI 跨版本（`3.9.6 == 3.13.16`）逐字节同摘要，且 `R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md` 全部 11/11 规范摘要逐字匹配。

## 2. Non-goals

- 不向 `pyproject.toml` 或 `tools/witness_go/go.mod` 引入任何第三方依赖，不在 `.github/workflows/veronica-ci.yml` 引入 `pip install`。
- 不修改 `spec/contract/source_inputs/` 或 8 项 subject 诚实成熟度标志；除修复上述 `cli.py` 局部导入遮蔽外，不新增或改变任何业务逻辑。
- 不将纯 CLI 演练、候选证据或操作总包宣称为正式 8-Gate 签发、Kernel Freeze 完成、公开激活或生产批准。

## 3. 适用权威输入与所有权边界

- 执行基线：CT735 合入后的 `main` 基线（分支 `codex/ct736-pure-cli-signoff-docs-and-final-seal`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/signed_gate_bundle.py`、`src/veronica/cli.py`、`tools/witness_go/main.go`、`plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md`、`docs/DEPLOYMENT_PROTOTYPE.md`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT736_PURE_CLI_SIGNOFF_DOCS_AND_FINAL_SEAL.md`
  - `plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md`
  - `STATUS.md`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
  - `src/veronica/cli.py`

## 4. 状态 / 阶段

- 当前状态：`in_progress`
- 所属阶段：AP00 / r36 外部 8-Gate 纯 CLI 签发仪式与沙箱演练（CT734–CT736 第 3 片收官总封板，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、CI YAML 解析、文档本地 Markdown 链接 100% 有效、零 Git Commit SHA 与零凭据泄漏。
2. Go `1.26.10`：`gofmt -l` 零差异、`go vet ./...` 零警告、`go test -count=1 -v ./...` **11/11 PASS**。
3. 双版 Python（`3.9.6` & `3.13.16`，`-B -W default`）5 核心 **19/19** + 全 28 集成 + Go 跨语言全绿；隔离 Option A2 默认 `PATH` 全套 Ed25519 + 沙箱演练 + Go 跨语言全绿；6 项 CLI 跨版本同摘要且与 `R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md` 11/11 摘要逐字匹配。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：文档命令与 `cli.py` 不一致、摘要与实跑不一致、任一链接失效、测试或封板失败、或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- 待全仓总封板与独立审查完成后登记。
