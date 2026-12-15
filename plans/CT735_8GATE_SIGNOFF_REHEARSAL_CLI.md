# CT735：r36 8-Gate 外部纯 CLI 签发全链路隔离沙箱演练命令（`veronica rehearse-8gate-signoff`）

## 1. Scope

- 扩展 [src/veronica/signed_gate_bundle.py](../src/veronica/signed_gate_bundle.py)：
  - 新增 `SIGNOFF_REHEARSAL_FORMAT = 'veronica-r36-8gate-signoff-rehearsal-v1'`、`rehearse_8gate_signoff(...)` 与纯 stdlib 离线验真器 `verify_8gate_signoff_rehearsal_report(...)`：
    - 在独立临时沙箱目录中以 CSPRNG（`os.urandom(32)`）生成 9 组完全独立的临时 Ed25519 密钥（`O_WRONLY|O_CREAT|O_EXCL`, `0o600`），分别对应 9 个独立 `rehearsal-*` 职责分离机构（每机构仅授权 1 个 Gate，0 重叠），退出自动销毁且严禁向 stdout/stderr/报告泄漏任何私钥；
    - 端到端通过真实 CLI 子进程（零手工 Python 胶水）完整演练：
      1. `veronica build-gate-keyring --spec-file ... --enforce-separation-of-duties --output ...` 与 `--verify-file ... --enforce-separation-of-duties`；
      2. 按拓扑顺序执行全部 9 次 `veronica issue-gate-result`（绑定真实 `contract_manifest_digest`、`lock_baseline_digest`、`kernel_baseline_digest` 与有序 `--predecessor` 摘要链）；
      3. `veronica build-signed-gate-bundle --keyring-file ... --signed-result ... (x9) --as-of-utc ... --enforce-separation-of-duties --output ...`；
      4. `veronica verify-signed-gate-bundle --file ... --keyring-file ... --enforce-separation-of-duties`；
      5. 沙箱内负测探针：1-bit 篡改签名包与外部伪造公钥环替换（`--keyring-file`）必须双双 fail-closed 拦截；
      6. 可选（默认自动探测可用 `go`，或通过 `--require-go-witness` 强制 / `--skip-go-witness` 跳过）在临时目录一次性 `go build -o ... .` 编译零外部依赖 Go `1.26.10` Witness，调用 `verify-signed-gate-bundle --keyring ...` 同步验真正向总包并确认 Go Witness 同样拒绝 1-bit 篡改包与伪造公钥环；
    - 输出严格诚实的防篡改演练报告（强制 `rehearsal_only: true`、`prototype_only: true`、`formal_kernel_freeze_passed: false`、`public_activation_created: false`、`production_approved: false` 及全部 8 项诚实 `maturity` 标志与规范 `rehearsal_report_digest`）；
    - 在无 `cryptography` 的裸 stdlib 环境下，`rehearse_8gate_signoff` fail-fast 抛出 `RuntimeError('ed25519-cryptography-dependency-missing')`（不创建子进程），而 `verify_8gate_signoff_rehearsal_report` 纯 stdlib 离线可用。
- 扩展 [src/veronica/cli.py](../src/veronica/cli.py)：
  - 新增 `veronica rehearse-8gate-signoff` 子命令（支持 `--repo-root`、`--as-of-utc`、`--python-executable`、`--go-bin`、`--skip-go-witness`、`--require-go-witness`、`--output`、`--verify-file`，严格校验参数互斥与输出路径安全）。
- 扩展 [tests/integration/test_signed_gate_bundle.py](../tests/integration/test_signed_gate_bundle.py)：
  - 裸双版 Python（`3.9.6` & `3.13.16`）：覆盖 `verify_8gate_signoff_rehearsal_report` 正向与全量篡改负测（诚实标志篡改、`rehearsal_only: false`、`formal_kernel_freeze_passed: true`、`go_witness_verified` 与 `go_witness_executed` 矛盾、未知键、摘要篡改、CLI `--verify-file` 互斥与 `--skip-go-witness`/`--require-go-witness` 互斥）以及裸环境 `rehearse-8gate-signoff` fail-closed；
  - 隔离 Option A2 环境（`tools/runtime/.venv/bin/python`）：实机端到端运行 `veronica rehearse-8gate-signoff --require-go-witness --output ...` → `veronica rehearse-8gate-signoff --verify-file ...`，验证 Python CLI + Go `1.26.10` Witness `crypto/ed25519` 双语言正向与双负测全绿。

## 2. Non-goals

- 不向 `pyproject.toml` 或 `tools/witness_go/go.mod` 引入任何第三方依赖，不修改 `spec/contract/source_inputs/`、`tools/witness_go/` 或 8 项 subject 诚实成熟度标志。
- 演练使用临时 `rehearsal-*` 密钥且强制 `rehearsal_only: true`，绝不构成正式 8-Gate 签发、Kernel Freeze 完成、公开激活或生产批准。

## 3. 适用权威输入与所有权边界

- 执行基线：CT734 合入后的 `main` 基线（分支 `codex/ct735-8gate-signoff-rehearsal-cli`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/signed_gate_bundle.py`、`src/veronica/cli.py`、`tools/witness_go/main.go`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT735_8GATE_SIGNOFF_REHEARSAL_CLI.md`
  - `STATUS.md`
  - `src/veronica/signed_gate_bundle.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_signed_gate_bundle.py`

## 4. 状态 / 阶段

- 当前状态：`in_progress`
- 所属阶段：AP00 / r36 外部 8-Gate 纯 CLI 签发仪式与沙箱演练（CT734–CT736 第 2 片，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`pyproject.toml` 零第三方依赖。
2. 裸双版 Python（`3.9.6` & `3.13.16`，`-B -W default`）运行 `tests.integration.test_signed_gate_bundle` 全绿零警告。
3. 隔离 Option A2 环境（`tools/runtime/.venv/bin/python`，`-B -W default`）实跑 `tests.integration.test_signed_gate_bundle`（含 `veronica rehearse-8gate-signoff --require-go-witness` 全链路 Python CLI + Go `1.26.10` Witness 实测）与 `tests.integration.test_go_witness_cross_language` 全绿零警告。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：私钥泄漏、诚实边界被绕过、Go Witness 或 Python 负测漏拦截、测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- 待验证与独立审查完成后登记。
