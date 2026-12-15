# CT731：r36 外部 8-Gate Ed25519 密码学签发信封、职责分离公钥环与离线验签 CLI

## 1. Scope

- 在 `src/veronica/adapters/ed25519_boundary.py` 扩展 3 个最小纯适配器原语（继续将锁定第三方库 `cryptography` 严格隔离在 `src/veronica/adapters/` 惰性导入内，`pyproject.toml: dependencies = []` 保持零默认依赖）：
  - `derive_ed25519_public_bytes(private_key_bytes: bytes) -> bytes`
  - `sign_ed25519_message(private_key_bytes: bytes, message: bytes) -> bytes`
  - `verify_ed25519_message(public_key_bytes: bytes, message: bytes, signature_bytes: bytes) -> None`
- 新增纯 stdlib 领域编排模块 `src/veronica/signed_gate_bundle.py`：
  - 定义跨语言一致的域分离 Ed25519 签名载荷：
    `veronica-r36-gate-result-sig-v1\n<issuer_key_id>\n<gate_name>\n<kernel_baseline_digest>\n<gate_result_digest>`
  - 定义并严格 fail-closed 验真 3 类不可变 JSON 契约：
    1. `veronica-r36-gate-keyring-v1`（按 `issuer_key_id` 绑定 32 字节 raw hex Ed25519 公钥、`issuer_authority`、排序唯一 `allowed_gates` 职责分离白名单与 `revoked` 吊销状态 + `keyring_digest`）。
    2. `veronica-r36-signed-gate-result-v1`（封装已验真的 `veronica-r36-gate-result-v1`、`issuer_key_id`、`signature_algorithm: "ed25519"` 与 64 字节 raw hex 签名）。
    3. `veronica-r36-signed-gate-bundle-v1`（聚合 `as_of_utc`、`KernelBaselineRevision`、`authority_keyring`、`signed_gate_results`、`chain_evaluation`（`evaluate_kernel_freeze_chain` 全量 8+1 链评估）、`signed_result_count`、`all_signatures_verified: true`、`public_activation_created: false`、`production_approved: false`、8 项诚实 `maturity` 与 `signed_gate_bundle_digest`）。
  - 支持 `verify_signed_gate_bundle(bundle, *, trusted_keyring=None)`：
    - 当传入外部 `trusted_keyring` 时，强制校验 `bundle['authority_keyring']['keyring_digest'] == trusted_keyring['keyring_digest']` 并完全以 `trusted_keyring` 验签，阻断攻击者自签公钥环替换；
    - 强制执行：按 Gate `allowed_gates` 职责分离、`issuer_authority` 绑定、密钥吊销（`revoked: true` 即刻拒绝）、`kernel_baseline_digest` 绑定、完整 `chain_evaluation` 一致性复算（禁止篡改或删改签名列表后保留旧评估结果）以及真 Ed25519 验签（缺少 `cryptography` 时 fail-closed 抛出 `ed25519-cryptography-dependency-missing`）。
- 在 `src/veronica/cli.py` 新增两个 CLI 子命令（复用严格 RFC 8259 防重复键/非有限数/防符号链接/防 FIFO/目录/`O_NOFOLLOW` 文件守卫）：
  - `veronica issue-gate-result`：读取 32 字节 hex 私钥文件（严格拒绝符号链接/非常规文件，绝不打印或写入私钥）签发单个 `veronica-r36-signed-gate-result-v1` JSON 文件。
  - `veronica verify-signed-gate-bundle [--file <bundle.json>] [--keyring-file <trusted_keyring.json>]`：离线 fail-closed 验真签名总包。
- 新增集成测试 `tests/integration/test_signed_gate_bundle.py`（零依赖双版 Python 覆盖结构/公钥环/职责分离/防篡改/防自签/缺少 `cryptography` fail-closed，并在隔离 Option A2 环境实跑全 8+1 独立 Ed25519 签发 → 吊销 → 越权 Gate 阻断 → 外部 `--keyring-file` 验签闭环），接入 `.github/workflows/veronica-ci.yml`（第 28 套集成测试）。

## 2. Non-goals

- 不向 `pyproject.toml` 添加任何默认运行时依赖（`dependencies = []` 不变）；不手写自定义密码学算法（复用锁定 Apache-2.0/BSD `cryptography` 适配器与 CT732 的 Go 标准库 `crypto/ed25519`）。
- 不修改 `spec/contract/source_inputs/`、`tools/witness_go/go.mod` 或 8 项 subject 诚实成熟度标志。
- 即使 8+1 全部有效签名，仍强制保持 `public_activation_created: false`、`production_approved: false`。

## 3. 适用权威输入与所有权边界

- 执行基线：CT730 合入后的 `main` 基线（分支 `codex/ct731-signed-gate-bundle-ed25519`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/kernel_freeze_chain.py`、`src/veronica/adapters/ed25519_boundary.py`、`src/veronica/gate_evidence_verifiers.py`、`src/veronica/cli.py`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT731_SIGNED_GATE_BUNDLE_ED25519.md`
  - `STATUS.md`
  - `src/veronica/adapters/ed25519_boundary.py`
  - `src/veronica/signed_gate_bundle.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_signed_gate_bundle.py`
  - `.github/workflows/veronica-ci.yml`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / r36 外部 8-Gate Ed25519 密码学签名链（CT731–CT733 第 1 片，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`src/veronica/` 零测试导入核对、私钥零泄漏核对。
2. 双版裸 stdlib Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `test_signed_gate_bundle` 全绿零警告。
3. 隔离 Option A2 环境（`tools/runtime/.venv/bin/python`，`-B -W default`）实跑真实 Ed25519 全 8+1 签发/验签/吊销/职责分离/外部 `--keyring-file` 全部用例全绿零警告。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任一签名/吊销/职责分离/防自签/链篡改漏拦截、私钥外泄、测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **偏差**：无（所有修改严格落入白名单 8 个文件；未修改 `spec/contract/source_inputs/`、`pyproject.toml`（`dependencies = []`）、`tools/witness_go/go.mod` 或 8 项诚实成熟度标志；`cryptography` 严格隔离在 `src/veronica/adapters/ed25519_boundary.py` 惰性导入内）。
- **验证与审查结论**：
  - 双版裸 stdlib Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `tests.integration.test_signed_gate_bundle` 均全绿零警告（验证零依赖结构与缺少 `cryptography` 时 fail-closed 拦截）。
  - 隔离 Option A2 环境（`tools/runtime/.venv/bin/python`，`-B -W default`）实跑真 Ed25519 全 8+1 独立签发、按 Gate 职责分离、密钥吊销、外部 `--keyring-file` 防自签与 CLI 往返 **2/2 OK** 零警告。
  - 独立只读审查首轮提出 `P2=2, P3=2`（私钥分块读取与非 UTF-8 零字节泄漏、非空总包强制真 Ed25519 验签禁止伪标 `all_signatures_verified`、`build_gate_keyring` 拒绝未知键与先验 key ID、CLI `--predecessor` 空值 fail-fast 与补充负测），全部关闭后复审确认 **`P1=0, P2=0, P3=0`**，全仓零遗留 P3。
- **剩余风险与诚实边界**：即使 8+1 全部通过外部 Ed25519 签名，`public_activation_created` 与 `production_approved` 仍强制为 `false` 且 8 项 subject 诚实标志不变；CT732 将在零外部依赖 Go `1.26.10` Witness 中基于原生标准库 `crypto/ed25519` 实现第 11 子命令 `verify-signed-gate-bundle` 跨语言独立验签。
