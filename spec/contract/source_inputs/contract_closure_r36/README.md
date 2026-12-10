# `contract_closure_r36` — C5 无 Git 自包含内容闭包与 `ContractManifest` 生成/校验器

本目录承载 CT582 实现的 C5 自包含内容闭包引擎（第 20 个 `r36_canonical` 包），用于在不依赖 `.git` 或旧 `spec/contract/candidates/` 目录的前提下，独立验证 accepted r36 Blueprint（15 成员 / 60 有效 ADR / `ACCEPTANCE_RECORD`）并构建/核验全部 `r36_canonical` 包的逐文件 SHA256 `ContractManifest` 候选。

## 核心能力

- `build_closure_manifest(root)`：确定性生成包含 Blueprint 信任元组、`A01–A08` 表面、零 `public_extension_stable` 目标、C4 迁移统计与全部 `r36_canonical` 包逐文件 SHA256/长度的 `ContractManifest` 字典及其 `manifest_digest`。
- `verify_closure_manifest(root, manifest)`：fail-closed 核验自摘要、负向成熟度标志、Blueprint 一致性、精确包集合与逐文件完整性（拒绝篡改、缺件、多余文件与符号链接逃逸）。
- `run_conformance(root, ...)` / `verify_conformance_bundle(root, bundle)`（CT583）：在执行前后双重锁验同一 `manifest_digest`，逐包独立子进程执行全部 20 个（或指定子集）`r36_canonical` 包测试，将缺失第三方依赖显式标为 `blocked_host_dependency`（绝不伪报通过），并 fail-closed 核验结构化证据包。
- `evaluate_gate_preflight(root, manifest, conformance_bundle)` / `verify_preflight_report(...)`（CT584）：将 C5 闭包与 C6 证据桥接为 fail-closed 的 C7 `ContractArtifactGate` 预检报告，显式列举全部剩余阻断项并写死 `formal_gate_passed=False`、`contract_issued=False`。

## 成熟度边界

- 本模块固定 `contract_issued=False` 与 `gate_passed=False`，不替代 C6 同版本 Conformance 执行或 C7 正式 `ContractArtifactGate` 验收，并在 manifest 中如实记录 C4 剩余 `pending_c4_r36_migration` 计数。
