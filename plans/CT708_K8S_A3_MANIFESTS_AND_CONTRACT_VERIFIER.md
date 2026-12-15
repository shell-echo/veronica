# CT708 生产加固 Kubernetes 方案 A3 清单（`deploy/k8s/`）与静态契约验真 CLI（`veronica verify-k8s-contracts`）

- **状态**：`in_progress`
- **阶段**：阶段 AP00 / `PlatformIntegrationGate` 多主机 Kubernetes 部署前置（交付开箱可用的方案 A3 多副本生产加固 Kubernetes 清单 `deploy/k8s/` 与纯 stdlib fail-closed 静态契约验真器 `validate_k8s_a3_deployment_contracts` / `veronica verify-k8s-contracts` CLI，拒绝明文密码、强制非 root/只读根文件系统/`CAP_DROP ALL`/Seccomp/`/ready` 探针/`PDB`/`NetworkPolicy`；非正式 Gate 声明）
- **基线**：`240a43fd`（`main`，CT707 已合入，全仓零遗留 P3）
- **分支**：`codex/ct708-k8s-a3-manifests-and-contract-verifier`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `Dockerfile.a3`、`compose.a3.yaml`
  - `src/veronica/container_verifier.py`、`src/veronica/cli.py`

## Scope（修改白名单）

1. `plans/CT708_K8S_A3_MANIFESTS_AND_CONTRACT_VERIFIER.md`（本切片计划）
2. `plans/README.md`（索引 CT708）
3. `deploy/k8s/deployment.yaml`、`deploy/k8s/service.yaml`、`deploy/k8s/pdb.yaml`、`deploy/k8s/networkpolicy.yaml`、`deploy/k8s/configmap.example.yaml`、`deploy/k8s/README.md`（生产加固方案 A3 多副本 Kubernetes 清单与运维手册，零明文密钥）
4. `src/veronica/container_verifier.py`（新增 `K8S_A3_CONTRACTS_FORMAT = 'veronica-ap00-k8s-a3-contracts-v1'` 与 `validate_k8s_a3_deployment_contracts(repo_root)`）
5. `src/veronica/cli.py`（新增 `veronica verify-k8s-contracts [--output <path>]` 子命令）
6. `tests/integration/test_container_verifier.py`（新增正向与负向契约测试：明文 DSN 拒绝、缺失 `readOnlyRootFilesystem`、缺失 `/ready` 探针、符号链接拒绝、跨版本同摘要）
7. `docs/DEPLOYMENT_PROTOTYPE.md`（更新第 11 节补充 `deploy/k8s/` 与 `veronica verify-k8s-contracts` 说明）
8. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT708）
9. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不向 `pyproject.toml` 写入任何第三方运行时依赖（保持 `dependencies = []`）。
- 不修改 `spec/contract/source_inputs/`、`tools/witness_go/go.mod` 或 `.dockerignore`。
- 不改变任何正式 Gate 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `test_container_verifier` 全绿，且双版运行 `veronica verify-k8s-contracts` 产出逐字节一致的 `k8s_a3_contracts_digest`。
- `deploy/k8s/*.yaml` 若本机存在 `yaml`/`python3` 解析器或结构校验均无语法错误。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若清单包含任何真实或明文凭证、遗漏安全上下文/探针约束、或独立审查存在未关闭 P1/P2/P3，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 待执行与独立审查后如实记录。
