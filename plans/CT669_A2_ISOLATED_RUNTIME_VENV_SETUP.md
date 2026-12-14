# CT669 隔离 A2 离线运行时环境构建器（`tools/runtime/setup_a2.py`）与三平台 SHA256 验签安装实证

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方案 A2 离线环境验证（基于 `tools/runtime/requirements.a2.lock.json` 构建隔离 `tools/runtime/.venv`，零 pip 解析器、零构建钩子、严格 SHA256/体积验签；非正式 Gate 声明）
- **基线**：`ec449070`（`main`，CT668 已合入，全仓零遗留 P3）
- **分支**：`codex/ct669-a2-isolated-runtime-venv-setup`
- **适用权威输入**：
  - 根 `AGENTS.md`（外部依赖与协议：版本锁定、供应链、离线可复现安装）
  - `tools/runtime/requirements.a2.lock.json`（CT666 13 包三平台候选锁）
  - `tools/contract/setup.py`（既有安全下载与 `installer` 离线安装范式）

## Scope（修改白名单）

1. `plans/CT669_A2_ISOLATED_RUNTIME_VENV_SETUP.md`（本切片计划）
2. `plans/README.md`（索引 CT669）
3. `tools/runtime/.gitignore`（忽略本地 `.venv/`、`artifacts/`、`__pycache__/`）
4. `tools/runtime/setup_a2.py`（纯 stdlib 离线安全构建器：先调用 `verify_runtime_candidate_lock` 验锁，按当前平台 `darwin/arm64` / `linux/amd64` / `linux/arm64` 仅从 `https://files.pythonhosted.org/` 下载并严格校验全部 13 个 wheel 的精确字节数与 SHA256，使用 `--without-pip` + 核准 `installer` wheel 离线安装至 `tools/runtime/.venv` 并执行导入冒烟自检；支持 `--verify-only` 离线复核模式）
5. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT669）
6. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不修改 `pyproject.toml`（保持 `dependencies = []`）、`src/`、`tests/` 或 `spec/`。
- 不提交任何下载的 `.whl` 或 `.venv/` 至 Git。
- 不签发正式 `ApplicationDependencyLockGate` 或 `ContractArtifactGate`。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误。
- 在本机 `darwin/arm64` + CPython `3.13.16` 实跑 `tools/runtime/setup_a2.py`，确认全部 **13/13** 个锁定 wheel 通过 SHA256 与体积校验并成功离线安装至 `tools/runtime/.venv`。
- 实跑 `tools/runtime/setup_a2.py --verify-only` 离线复核通过，且 `tools/runtime/.venv/bin/python -B` 成功导入 `uvicorn`（`0.56.0`）、`starlette`（`1.10.0`）、`httpx`（`0.29.0`）、`cryptography`（`51.0.1`）并验证 Ed25519 密钥对生成/签名/验签闭环。
- 确认 `git status` 未追踪 `.venv/` 或 `artifacts/`。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若任何 wheel 的下载体积/SHA256 与 `requirements.a2.lock.json` 不匹配、出现非 `files.pythonhosted.org` 重定向、或独立审查发现未关闭 P1/P2，立即停止排查。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，并删除本地未追踪的 `tools/runtime/.venv` 与 `tools/runtime/artifacts`。

## 偏差与剩余风险

- 无偏差；全部改动严格落在白名单内，`pyproject.toml` 保持 `dependencies = []`，`.venv/` 与 `artifacts/` 均已 `.gitignore` 且未追踪。
- **验证与审查结论**：
  - 在本机 `darwin/arm64` + CPython `3.13.16` 实跑 `tools/runtime/setup_a2.py` 及 `--verify-only` 离线复核均退出码 `0`：全部 **13/13** 个锁定 wheel 通过精确字节数与 SHA256 验签并成功离线安装至 `tools/runtime/.venv`，导入冒烟验证 `uvicorn 0.56.0`、`starlette 1.10.0`、`httpx 0.29.0`、`cryptography 51.0.1` 及 Ed25519 签名/验签全绿；`git diff --check` 零错误。
  - 独立只读审查首审 **PASS（`P1: 0, P2: 0, P3: 3`）**；3 项低风险 P3（`--verify-only` 路径增补 `VENV_DIR.is_symlink()` 检查、下载清理改捕获 `BaseException`、子进程透传 `clean_env` 与 `resp.url` 复核）记入 CT670 一并闭环。
- **剩余风险与诚实边界**：
  - 本机隔离 `tools/runtime/.venv` 为方案 A2 本地验证环境，不替代正式 `ApplicationDependencyLockGate`、`ContractArtifactGate` 或 `ProductionApproval`。
