# CT732：零外部依赖 Go `1.26.10` Witness 原生 `crypto/ed25519` 第 11 子命令 `verify-signed-gate-bundle` 与跨语言真签名验真

## 1. Scope

- 扩展零外部依赖 Go `1.26.10` 第二语言独立 Kernel Witness（[tools/witness_go/main.go](../tools/witness_go/main.go)、[tools/witness_go/main_test.go](../tools/witness_go/main_test.go)，严格保持 `tools/witness_go/go.mod` 零 `require` 且无 `go.sum`，仅引入 Go 原生标准库 `crypto/ed25519`）：
  - 新增第 11 子命令 `verify-signed-gate-bundle [--keyring <trusted_keyring.json>] <file>`，与 Python `verify_signed_gate_bundle()`（CT731）100% 规则对齐：
    - 严格验证 `veronica-r36-gate-keyring-v1`（精确 3 键、有效 `key_id`、64 位 hex raw Ed25519 公钥、非空无控制字符 `issuer_authority`、排序唯一 `allowed_gates` 职责分离白名单、严格 `bool` `revoked` 与 `keyring_digest`）；
    - 当传入 `--keyring <file>`（拒绝空值）时，以防符号链接/防重复键/严格 UTF-8 读取外部可信公钥环，强制要求 `embedded.keyring_digest == trusted.keyring_digest` 并完全使用外部可信公钥环验签，阻断攻击者自签公钥环替换；
    - 逐条验真 `veronica-r36-signed-gate-result-v1`：完整复验 `veronica-r36-gate-result-v1`、绑定 `kernel_baseline_digest`、校验公钥存在/未吊销/`allowed_gates` 职责分离/`issuer_authority` 绑定、使用 Go 原生标准库 `crypto/ed25519.Verify` 校验域分离载荷 `veronica-r36-gate-result-sig-v1\n<issuer_key_id>\n<gate_name>\n<kernel_baseline_digest>\n<gate_result_digest>` 的 64 字节 raw Ed25519 签名；
    - 脱离 Python 在 Go 侧独立完整重算 `evaluateKernelFreezeChainFromResults(kb, unwrapped, as_of_utc)` 并断言与嵌入 `chain_evaluation.chain_evaluation_digest` 逐字节一致，杜绝签名列表与评估结论脱节；
    - 强制诚实边界：`all_signatures_verified == true`、`public_activation_created == false`、`production_approved == false`、精确 8 键 `maturity`、规范 SHA-256 `signed_gate_bundle_digest`。
  - 在 `tools/witness_go/main_test.go` 新增第 11 个单元测试 `TestVerifySignedGateBundleEd25519PositiveAndNegative`，使用 Go 原生 `ed25519.NewKeyFromSeed` 端到端签发完整 8+1 职责分离总包并覆盖正向验真、`--keyring` 匹配与不匹配/空值、1-bit 签名篡改、越权 Gate 职责分离、吊销密钥、`issuer_authority` 伪造、`chain_evaluation` 脱节、诚实标志篡改与重复 JSON 键拒绝。
- 扩展跨语言集成测试 [tests/integration/test_go_witness_cross_language.py](../tests/integration/test_go_witness_cross_language.py)：
  - 覆盖裸 stdlib 0-Gate 签名总包 Python→Go 跨语言验真；
  - 在安装 `cryptography` 的环境（如隔离 Option A2 `tools/runtime/.venv/bin/python`）中，由 Python `cryptography` 签发完整 8+1 独立职责分离 Ed25519 总包 → 由零外部依赖 Go `1.26.10` `crypto/ed25519` 离线验真（`verified: true`, `witness_language: "go"`, `eligible_for_freeze_decision: true`, `public_activation_created: false`, `production_approved: false`），并覆盖 `--keyring` 防自签、1-bit 签名篡改与重复键拒绝。

## 2. Non-goals

- 不向 `tools/witness_go/go.mod` 或 `pyproject.toml` 添加任何第三方依赖。
- 不修改 `spec/contract/source_inputs/` 或 8 项 subject 诚实成熟度标志。
- 即使全 8+1 跨语言 Ed25519 验签通过，仍严守 `public_activation_created: false` 与 `production_approved: false`。

## 3. 适用权威输入与所有权边界

- 执行基线：CT731 合入后的 `main` 基线（分支 `codex/ct732-go-witness-ed25519-signed-gate-bundle`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/signed_gate_bundle.py`、`src/veronica/kernel_freeze_chain.py`、`tools/witness_go/main.go`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT732_GO_WITNESS_ED25519_SIGNED_GATE_BUNDLE.md`
  - `STATUS.md`
  - `tools/witness_go/main.go`
  - `tools/witness_go/main_test.go`
  - `tests/integration/test_go_witness_cross_language.py`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / r36 外部 8-Gate Ed25519 密码学签名链（CT731–CT733 第 2 片，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`go.mod` 零外部 `require` 且无 `go.sum`、`gofmt -l tools/witness_go/` 零差异。
2. Go `1.26.10`：`go vet ./...` 零警告、`go test -count=1 -v ./...` 全部 **11/11 PASS**。
3. 裸双版 Python（`3.9.6` & `3.13.16`）+ 隔离 Option A2 环境（`tools/runtime/.venv/bin/python`）执行 `tests.integration.test_go_witness_cross_language` 全绿零警告（在 A2 环境实证 Python `cryptography` 签发 → Go `crypto/ed25519` 验签双向互通）。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：Python `cryptography` 与 Go `crypto/ed25519` 跨语言签名互通失败、任一安全负测漏拦截、测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **验证实证**：
  - `git diff --check`、白名单核对、`gofmt -l tools/witness_go/` 零差异，`tools/witness_go/go.mod` 零外部 `require` 且无 `go.sum`。
  - Go `1.26.10`：`go vet ./...` 零警告，`go test -count=1 -v ./...` 全部 **11/11 PASS**（含 `TestVerifySignedGateBundleEd25519PositiveAndNegative` 全 8+1 职责分离正测及 `--keyring`/1-bit 篡改/越权/吊销/跨分支 `subject_digest`/前驱自循环/重复键等全量负测）。
  - 裸双版 Python（Apple CPython `3.9.6` & mise `3.13.16`，`-B -W default`）+ 隔离 Option A2 环境（`tools/runtime/.venv/bin/python`）执行 `tests.integration.test_go_witness_cross_language` 全部 **2/2 OK** 零警告，实证 Python `cryptography` 签发完整 8+1 独立职责分离 Ed25519 总包 → 零外部依赖 Go `1.26.10` `crypto/ed25519` 离线验真通过，且拦截 `--keyring` 不匹配/空值、1-bit 篡改、跨分支 `subject_digest` 与重复 JSON 键。
- **独立审查**：独立只读 reviewer 审阅首版提出 `P1-1`（`verifyGateResult` 补齐跨分支 `subject_digest` 与前驱自循环校验对齐 Python）、`P2-1`（扩充 Go 单测负向用例）、`P2-2`（扩充 A2 跨语言负测）；修复后独立复审结论 **`P1=0, P2=0, P3=0` APPROVED**，全仓零遗留 P3。
- **剩余风险与边界**：本切片交付第二语言 Go `crypto/ed25519` 独立离线验签能力，不构成正式 Gate 签发或生产批准声明；`public_activation_created: false` 与 `production_approved: false` 保持不变。后继由 CT733 完成文档、审签总包摘要刷新、CI 对齐与全仓封板。
