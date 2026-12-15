# CT734：r36 外部 8-Gate 公钥环与签名总包纯 CLI 编排（`build-gate-keyring` / `build-signed-gate-bundle`）及职责分离策略强制

## 1. Scope

- 扩展纯 stdlib [src/veronica/signed_gate_bundle.py](../src/veronica/signed_gate_bundle.py)：
  - 新增 `validate_keyring_separation_of_duties(keyring)`：对已通过 `verify_gate_keyring` 的 `veronica-r36-gate-keyring-v1` 强制校验 r36 职责分离（Separation of Duties）：
    - 至少存在 2 个活跃（`revoked == False`）`key_id` 与至少 2 个活跃 `issuer_authority`；
    - 禁止任一活跃 `key_id` 同时授权签发 `KernelFreezeGate` 与任一前驱 Gate；
    - 禁止任一活跃 `issuer_authority` 跨其名下活跃密钥同时授权签发 `KernelFreezeGate` 与任一前驱 Gate；
    - 禁止不同活跃 `key_id` 复用同一 `public_key_hex`（防止通过多别名注册同一 Ed25519 公钥绕过职责分离）。
  - 新增 `load_gate_keyring_spec_file(path)`：复用防符号链接/防 FIFO/防重复 JSON 键的严格 RFC 8259 读取器，仅接受纯公钥规范 `{"keys": {...}}`（严格拒绝未知顶层键与空对象，绝不读取私钥）。
- 扩展 [src/veronica/cli.py](../src/veronica/cli.py)，消除外部 8-Gate 签发流程的全部手工 Python 胶水：
  - 新增 `veronica build-gate-keyring`：支持 `--spec-file <path>`（构建规范 `veronica-r36-gate-keyring-v1` 并可选 `--output`）、`--verify-file <path>`（离线防篡改验真，与构建参数严格互斥）以及 `--enforce-separation-of-duties`；
  - 新增 `veronica build-signed-gate-bundle`：接收 `--keyring-file <path>`、可重复 `--signed-result <path>`、`--as-of-utc <UTC>`、可选 `--repo-root`、`--enforce-separation-of-duties` 与 `--output <path>`，对非空结果强制真 Ed25519 验签（`verify_crypto=True`），构建并输出规范 `veronica-r36-signed-gate-bundle-v1`；
  - 为 `veronica verify-signed-gate-bundle` 新增可选 `--enforce-separation-of-duties`（默认关闭，100% 向后兼容）。
- 扩展 [tests/integration/test_signed_gate_bundle.py](../tests/integration/test_signed_gate_bundle.py)：
  - 在裸双版 Python（`3.9.6` & `3.13.16`）下覆盖 `validate_keyring_separation_of_duties` 全量正负测（单钥/单机构合并签发、同公钥双别名绕过、吊销密钥排除）、`build-gate-keyring` CLI（构建、`--verify-file`、`--enforce-separation-of-duties`、互斥参数、非法 JSON/未知键/符号链接拦截）以及 `build-signed-gate-bundle` 0-Gate 裸环境与非空 fail-closed 拦截；
  - 在隔离 Option A2 环境（`tools/runtime/.venv/bin/python`，含锁定 `cryptography`）下端到端执行纯 CLI 全链：`build-gate-keyring --enforce-separation-of-duties` → 9× `issue-gate-result` → `build-signed-gate-bundle --enforce-separation-of-duties` → `verify-signed-gate-bundle --keyring-file ... --enforce-separation-of-duties`，零手工 Python 胶水并产出 `eligible_for_freeze_decision: true` 且 `public_activation_created: false`、`production_approved: false`。

## 2. Non-goals

- 不向 `pyproject.toml` 添加任何第三方依赖，不修改 `spec/contract/source_inputs/`、`tools/witness_go/` 或 8 项 subject 诚实成熟度标志。
- 不在本切片内签发或声称任何正式 8-Gate 决定、Kernel Freeze 通过、公开激活或生产批准。

## 3. 适用权威输入与所有权边界

- 执行基线：CT733 合入后的 `main` 基线（分支 `codex/ct734-gate-keyring-and-bundle-cli`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/signed_gate_bundle.py`、`src/veronica/cli.py`、`src/veronica/gate_evidence_verifiers.py`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT734_GATE_KEYRING_AND_BUNDLE_CLI.md`
  - `STATUS.md`
  - `src/veronica/signed_gate_bundle.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_signed_gate_bundle.py`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / r36 外部 8-Gate 纯 CLI 签发仪式与沙箱演练（CT734–CT736 第 1 片，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`pyproject.toml` 零第三方依赖。
2. 裸双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）运行 `tests.integration.test_signed_gate_bundle` 与 `tests.integration.test_go_witness_cross_language` 全绿零警告。
3. 隔离 Option A2 环境（`tools/runtime/.venv/bin/python`，`-B -W default`）运行 `tests.integration.test_signed_gate_bundle` 与 `tests.integration.test_go_witness_cross_language` 全绿零警告，实证纯 CLI 9-Gate Ed25519 全链路签发、聚合、SoD 强制与 Python/Go 双语言验真。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任一 SoD 负测绕过、CLI 互斥或安全校验失效、测试或跨语言验真失败、或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **验证实证**：
  - `git diff --check`、白名单核对、`pyproject.toml` 保持零第三方依赖 `dependencies = []`。
  - 裸双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）运行 `test_signed_gate_bundle` 与 `test_go_witness_cross_language` 全绿零警告（6 项通过，仅跳过 2 项需 `cryptography` 的真签名用例，且在裸环境实证非空 `--signed-result` fail-closed 拦截 `ed25519-cryptography-dependency-missing`）。
  - 隔离 Option A2 环境（`tools/runtime/.venv/bin/python`，`-B -W default`）：**6/6 OK** 零警告，实证零手工 Python 胶水的纯 CLI 9-Gate Ed25519 全链（`build-gate-keyring --enforce-separation-of-duties` → 9× `issue-gate-result` → `build-signed-gate-bundle --enforce-separation-of-duties` → `verify-signed-gate-bundle --keyring-file ... --enforce-separation-of-duties`）与 Go Witness 跨语言验真全绿。
- **独立审查**：独立只读审查首轮提出 `P2-1`（`_normalize_sod_authority` 拦截 Unicode 控制/格式字符并做 NFKC+空白折叠防 SoD 绕过）、`P2-2`（补齐完整负测矩阵）、`P3-1`（`load_gate_keyring_spec_file` 纵深校验条目白名单）；全部关闭后独立复审确认 **`P1=0, P2=0, P3=0` APPROVED**，全仓零遗留 P3。
- **剩余风险与边界**：本切片交付纯 CLI 密钥环/总包编排与 SoD 策略强制，严守 `public_activation_created: false` 与 `production_approved: false`；后继由 CT735 交付全链路临时密钥沙箱演练命令与 CT736 完成文档/CI/总封板。
