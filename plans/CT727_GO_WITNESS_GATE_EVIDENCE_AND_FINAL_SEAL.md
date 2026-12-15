# CT727：零外部依赖 Go `1.26.10` Witness 第 9 子命令 `verify-gate-evidence`、CI/文档同步与 CT724–CT727 全仓总封板

## 1. Scope

- 扩展零外部依赖 Go `1.26.10` 第二语言独立 Kernel Witness（[tools/witness_go/main.go](../tools/witness_go/main.go)、[tools/witness_go/main_test.go](../tools/witness_go/main_test.go)，严格保持 `tools/witness_go/go.mod` 零 `require` 且无 `go.sum`）：
  - 新增第 9 子命令 `verify-gate-evidence [--expected-gate <SecurityGate|ReliabilityGate|CompatibilityEvolutionGate>] <file>`，与 Python `verify_gate_evidence_bundle()` 100% 规则对齐：
    - 精确 12 键顶层体校验、`format == "veronica-r36-gate-evidence-v1"`、封闭 3 Gate 集合与可选 `--expected-gate` 精确匹配、非自循环 `subject_branch == "KernelBaselineRevision"` 与 `sha256:` `kernel_baseline_digest` 格式校验；
    - 逐项 `checks` 非空、封闭 4 键、`check_id` 正则（`^[A-Z]{2,8}-[0-9]{2,3}$`）与防重复、严格 `bool`/`int` 区分、精确 `check_count`/`passed_count`/`failed_count`/`all_checks_passed` 核对；
    - 诚实边界强制校验：`prototype_only == true`、`formal_gate_passed == false`、精确 8 键 `maturity`；
    - 规范 UTF-8 JSON SHA-256 `evidence_digest` 离线复算与防符号链接/非常规文件校验。
  - 在 `readJSONObjectNoSymlink` 加固纯 stdlib 递归 `json.Decoder.Token()` 严格解析器，统一拒绝任意 JSON 对象中的重复键（`witness-duplicate-json-key`），消除跨语言重复键解析差异。
  - 在 `tools/witness_go/main_test.go` 新增第 9 个单元测试 `TestVerifyGateEvidenceBundlePositiveAndNegative`，覆盖正向 3 Gate、`--expected-gate` 阻断跨 Gate 替换、重复 JSON 键、篡改摘要、篡改 `formal_gate_passed`/`prototype_only`/8 键 `maturity`、重复 `check_id`、计数漂移与额外键注入。
- 扩展跨语言集成测试 [tests/integration/test_go_witness_cross_language.py](../tests/integration/test_go_witness_cross_language.py)：
  - 实时运行 Python `run_security_gate_evidence`、`run_reliability_gate_evidence`、`run_compatibility_gate_evidence` 生成 3 份真实候选证据包，逐一经 Go `1.26.10` Witness `verify-gate-evidence --expected-gate <Gate>` 离线验真（`verified: true`, `witness_language: "go"`, 摘要逐字节一致），并验证跨 Gate 替换、篡改摘要与重复 JSON 键均在 Go 侧 fail-closed 拦截。
- 更新 [.github/workflows/veronica-ci.yml](../.github/workflows/veronica-ci.yml)：
  - 在 `verify` job（Python `3.9` + `3.13`）增加执行 `veronica verify-security-gate`、`veronica verify-reliability-gate`、`veronica verify-compatibility-gate` 并离线 `--verify-file` 验真；
  - `go-witness` job 自动覆盖 Go 9/9 单元测试与全部 9 类制品跨语言验真。
- 同步 [docs/DEPLOYMENT_PROTOTYPE.md](../docs/DEPLOYMENT_PROTOTYPE.md)（更新 §7 CI 套件数 `25 -> 26` 与 Go 9/9、§9 Go Witness 第 9 子命令 `verify-gate-evidence`、新增 §15 CT724–CT727 自动化 r36 后置 Gate 候选证据验真套件用法与诚实边界说明）。
- 执行 **CT724–CT727 全仓总封板**：双版 Python（`3.9.6` & `3.13.16`，`-B -W default`）5 核心 + 全 26 集成 + Go 跨语言 + Go `1.26.10` Witness **9/9 PASS** + 隔离 A2 套件 + 3 项 Gate 证据 CLI 跨版本逐字节同摘要 + 无 `.git` 可复现构建 + 全仓零凭据泄漏扫描 + 文档链接核验。

## 2. Non-goals

- 不引入任何 Python 或 Go 第三方依赖（保持 `pyproject.toml: dependencies = []` 与 `tools/witness_go/go.mod` 零 `require`）。
- 不修改 `spec/contract/source_inputs/` 或 8 项 subject 诚实成熟度标志。
- 不将自动化候选证据包等同于正式 `SecurityGate` / `ReliabilityGate` / `CompatibilityEvolutionGate` 签发或生产批准。

## 3. 适用权威输入与所有权边界

- 执行基线：CT726 合入后的 `main` 基线（分支 `codex/ct727-go-witness-gate-evidence-and-final-seal`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/gate_evidence_verifiers.py`、`tools/witness_go/main.go`、`.github/workflows/veronica-ci.yml`、`docs/DEPLOYMENT_PROTOTYPE.md`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT727_GO_WITNESS_GATE_EVIDENCE_AND_FINAL_SEAL.md`
  - `STATUS.md`
  - `tools/witness_go/main.go`
  - `tools/witness_go/main_test.go`
  - `tests/integration/test_go_witness_cross_language.py`
  - `.github/workflows/veronica-ci.yml`
  - `docs/DEPLOYMENT_PROTOTYPE.md`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / r36 后置 Gate 自动化证据套件（CT724–CT727 第 4 片收官总封板，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`go.mod` 零外部 `require`、`src/veronica/` 零测试导入、全仓零凭据泄漏、文档链接 100% 有效。
2. Go `1.26.10`：`go test -v ./...` 全部 **9/9 PASS**，`go vet ./...` 零警告。
3. 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）全仓 5 核心 **19/19** + 全 26 集成 + Go 跨语言全绿零警告 + 隔离 A2 套件全绿 + 3 项 Gate CLI & 无 `.git` 跨版本逐字节同摘要。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：Go 与 Python 规范摘要存在任意 1 字节偏差、任一测试/封板检查失败、出现未授权修改或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **偏差**：无（所有修改严格落入白名单 8 个文件；未修改 `spec/contract/source_inputs/`、`pyproject.toml`、`tools/witness_go/go.mod`（零 `require` 且无 `go.sum`）或 8 项诚实成熟度标志）。
- **验证与全仓封板结论**：
  - Go `1.26.10` Witness：`go vet ./...` 零警告，`go test -count=1 -v ./...` **9/9 PASS**（含严格递归防重复键/嵌套重复键/深度上限/`SameFile`+`LimitReader`/`utf8.Valid`/空 `--expected-gate` fail-closed 负测）。
  - 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）：5 套核心 **19/19 OK** + 全 26 套集成与 Go 跨语言 **112/112 OK**。
  - 隔离 Option A2 虚拟环境（`tools/runtime/.venv/bin/python`）：**10/10 OK**。
  - 全部 5 项 CLI 跨版本（`3.9.6` == `3.13.16`）逐字节同摘要：
    - `verify-security-gate`：`sha256:0d71a5479e2ce1125cee231226865a33ee0001a3d0370d2c6e15486fcaf401a9`
    - `verify-reliability-gate`：`sha256:4616fe63bffe921ac098f9e5d959e8ec0fffd023a479c3fcdb6aefed3b1d2ac6`
    - `verify-compatibility-gate`：`sha256:4a249eb7f0594a9cdcfbd87a55e58e06f7dc65d2372e1bab7d9b7a5cb97181d3`
    - `verify-reproducible`：`484` 文件，`sha256:86d38e7b57a62cc3e196503d1f66696d1506396ae6ab60971346c55e62d204fe`（`isolated_has_git: false`）
    - `verify-kernel-freeze-chain --as-of-utc 2026-12-15T12:00:00Z`：`sha256:0cdaa2157daa200f83e85077a9524100afaad2b7a453bdfc665f701a049ff4a4`
  - 文档链接：`docs/DEPLOYMENT_PROTOTYPE.md` **19/19** 有效链接。
  - 独立只读审查首轮提出 `P2=1, P3=2`（空 `--expected-gate ""` 严格 fail-closed、`os.Open`+`SameFile`+`LimitReader`+`utf8.Valid` 消除 TOCTOU/OOM 与跨语言 UTF-8 差异、补齐额外键/嵌套重复键/深度上限/非法 UTF-8 负测），全部关闭后复审确认 **`P1=0, P2=0, P3=0`**，全仓零遗留 P3。
- **剩余风险与诚实边界**：CT724–CT727 全部 3 份后置 Gate 候选证据包与 Go Witness 跨语言验真均显式保留 `prototype_only: true`、`formal_gate_passed: false` 与全部 8 项诚实成熟度标志，不等同于正式 Gate 签批、公开激活或生产批准。
