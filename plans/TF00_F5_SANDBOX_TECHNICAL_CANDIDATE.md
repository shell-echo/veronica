# TF00 F5 sandbox technical candidate

- 状态：`blocked`
- 阶段：`technical_candidate_review_failed_route_closed`
- 日期：2026-09-17
- 当前状态：
  `CurrentF5SandboxTechnicalCandidate={f5-sandbox-technical-candidate, blocked, technical_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-candidate-review-failed-route-closed-v1`
- 当前明细：
  `TechnicalInput=f5-t6-baseline-v1; TechnicalCandidateState=rejected-preserved; OfflineValidationState=passed; ValidationSummary=34-tests-plus-current-runtime-projection-baseline-r24-diff; CandidateReviewState=failed; CandidateReviewCounts=1/3/0; TechnicalLocksSHA256=sha256:5ea55529982a31a4c3a539ff72a8272434e77191af4b685ef2ce771413554727; LicenseEntitlementState=owner-confirmation-required-before-create; SandboxTechnicalWriteAuthorization=consumed; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=official-read-only-sources-consumed; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=not-created; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`

## Scope 与目标

本切片是 owner 授权的固定三步路线之第 1 步（此前 baseline 后的剩余步骤口径）：一次性建立可执行前冻结的
F5/T6 sandbox technical candidate，运行纯离线验证，并由未参与修改者审查 exact candidate。它只在独立审查
`0 blocker / 0 major / 0 minor` 后把后继唯一 bounded invocation 变为可派发；本切片不得执行 Docker CLI、创建
container、写入 runtime observation/result、创建 external scratch、安装/升级或改变宿主配置。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、
  [TF00 主计划](TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md) 与 accepted
  [T6 baseline](TF00_F5_T6_BASELINE_DELIVERY.md)。
- `f5-t6-baseline-v1` trust anchor=
  `sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe`；exact families、14 fixtures、
  5 个 pre-CLI negative fixtures、每 candidate 3 runs 及两层 reducer 均只从该 baseline 消费。
- accepted BP04 r24 tuple：revision=`veronica-blueprint-kernel-v1-revision-0024`；Blueprint Digest=
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`；AcceptanceRecord=
  `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`；record Digest=
  `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。

## Ownership 与 Non-goals

ProjectControl writable paths 恰为本计划、TF00 主计划、`plans/README.md`、`STATUS.md`。technical writable paths
恰为：

- `feasibility/tf00/f5/README.md`
- `feasibility/tf00/f5/LOCKS.json`
- `feasibility/tf00/f5/reference_harness.py`
- `feasibility/tf00/f5/run_f5.py`
- `feasibility/tf00/f5/verify_candidate.py`
- `feasibility/tf00/f5/tests/test_f5.py`

`F5_OBSERVATION.json` 与 `F5_RESULT.json` 必须保持不存在。其余路径只读；不运行 Docker/Apple container/BoxLite、
不启动或停止 daemon/VM/helper、不读取真实 credential、不访问 workload 网络、不安装下载、不提交、不发布。
本切片不形成真实 run、T6 disposition、Application dependency lock、Blueprint/Contract/Gate/Evidence 或成熟度结论。

## Frozen candidate 与 dependency boundary

- families/candidates exact：`apple-container/apple-container-unavailable-local-v1`、
  `boxlite/boxlite-unavailable-local-v1`、`docker-desktop/docker-desktop-4.87.0-local-v1`、
  `t6-reference-harness/t6-reference-harness-v1`；每个 candidate 恰三次 run。
- Apple container 与 BoxLite 只形成 `candidate-unavailable` 的静态 unknown rows；六个约定 executable/application
  路径被锁定 absent 并在后继执行前复核，任一路径出现即视为 matrix drift；禁止安装或执行。reference harness
  是纯 standard-library lifecycle/CAS/fencing model，mandatory pass 但不能单独使 T6 pass。唯一 mature runtime
  candidate 是现有 Docker Desktop。
- Docker Desktop 锁定 4.87.0 build 236836、CLI exact path/size/SHA、Docker Inc TeamIdentifier 与 CDHash；该版本
  高于官方 4.86.0 对 `docker container cp` destination escape 的修复线，但低于当前 4.91.0。实验不调用
  `docker cp`，不假设 ECI，不外推到 hostile multi-tenant isolation。
- workload 锁定本机缓存的 official
  `docker.io/library/alpine@sha256:fd791d74b68913cbb027c6546007b3f0d3bc45125f797758156952bc2d6daf40`
  (`linux/arm64/v8`)；只用 BusyBox 基本命令，`--pull=never --network=none`，不运行 `apk`/OpenSSL，不下载、不
  重新 tag、不分发。Alpine distribution/package 是多许可证集合，本地非分发实验不形成再分发许可结论；任何
  Application 打包/分发前必须重做 component/license review。官方当前仍支持 3.23.5/3.23，但 3.24 已存在；后继
  不得把本地 digest 当成长期版本承诺。
- harness runtime 锁定 Xcode Python 3.9.6 exact path/size/SHA、Apple TeamIdentifier 与 CDHash。Python 3.9.6 已 EOL，
  因此只允许可信 repository-owned standard-library code 与合成输入；不得处理外部不可信反序列化或成为
  Application runtime。Application 前必须迁移到受支持 Python 或替换 harness。
- Docker Desktop license entitlement 不能由静态技术检查证明。后继 invocation 在首个 `docker create` 前必须由
  owner 对当前本地使用确认适用 entitlement；缺失确认时只允许产生 preflight `unknown`，不得创建资源。

2026-09-17 使用并冻结以下官方 provenance URL：Docker Desktop release notes、安全公告、Desktop license 与
Engine security 分别为 `https://docs.docker.com/desktop/release-notes/`、
`https://docs.docker.com/security/security-announcements/`、
`https://docs.docker.com/subscription-billing/desktop-license/`、
`https://docs.docker.com/engine/security/`；Alpine official image 与支持周期为
`https://hub.docker.com/_/alpine`、`https://www.alpinelinux.org/releases/`；Python 3.9.6 release/EOL 为
`https://www.python.org/downloads/release/python-396/`、`https://devguide.python.org/versions/`。这些链接只证明本次
决策来源，不把可变网页提升为长期 Contract。

## Runtime design frozen for later invocation

`run_f5.py` 是外部 supervisor；worker 预算 240 秒，另保留不可挪用的 120 秒 cleanup reserve。每个普通 Docker
CLI 最长 15 秒，container workload 最长 60 秒，stdout/stderr 各 64 KiB；每个 subprocess 的 hard deadline
保留 2 秒用于 TERM/KILL/reap，最终 wait 也不得无界。outer worker 使用独立 process group，nested processes 保持
在该 group。supervisor 预先生成 128-bit run id 和三个不可复用 name，只清理同时匹配
exact name、container ID、`io.veronica.tf00.unit=f5` 与 exact run-id label 的 task-owned resource；身份不完整时
不得删除。normal/emergency cleanup 各自受 deadline 约束，最终同时检查 ID absent、run-id label enumeration empty、
scratch 删除和子进程 reaped。

每次真实 run 由短命 create child 建立 container、原子写 durable identity 后以 code 73 退出；recovery worker 只在
durable subject/scope/generation/token 与 Docker ID/labels/name 全部匹配后 reconnect/start。五个 negative fixtures
（stale token after renew、unauthorized、wrong subject、wrong scope、stale-token reconnect）必须在 adapter 内拒绝，
且 typed CLI ledger `before == after`。真实 container 固定 read-only rootfs、all capabilities dropped、
no-new-privileges、network none、0.5 CPU、128 MiB、32 PIDs、16 MiB noexec tmpfs，只挂载 task-owned writable、
read-only fixture 与 read-only synthetic credential；不挂载 Docker socket、home、device、existing volume 或真实 secret。

worker 只写 supervisor-owned system-temp provisional record；supervisor 在 cleanup reserve 内完成独立 reconciliation 后，
才可用 exclusive temporary files 发布 canonical `F5_OBSERVATION.json`，再把绑定 observation digest 的
`F5_RESULT.json` 作为最后原子 replace。任何 timeout、漂移、异常输出、证据不完整或 cleanup 非 succeeded 均只可
归约为 `unknown`；veto 只按 accepted baseline reducer 产生。runtime outputs 仍需后继独立 exact result review，不能
由 runner 自行发布为 current T6。

## 验证与独立审查

本步骤必须通过：technical verifier current 与 in-memory projection positive/negative；standard-library tests；
accepted baseline verifier；accepted r24 verifier；六个 technical files 的 exact inventory/hash/UTF-8/LF/regular-file、
runtime output absence、锁定本地 CLI/Python/Info.plist 静态 identity、编译检查与 `git diff --check`。所有 Python 调用
使用锁定 Xcode Python 与 `PYTHONDONTWRITEBYTECODE=1`；不得运行 technical runner 或 Docker CLI。

冻结四个 current readers + 六个 technical files 后，独立 reviewer 只读审查 exact manifest，重点检查 baseline
消费、pre-CLI authority、crash/reconnect、deadline/cleanup reserve、foreign-resource safety、secret/output处理、
dependency/license/security/upgrade/exit 与 result publication。只允许一次 candidate review，不从 finding 自动派生
correction/successor。

审查通过机械终态为：

`CurrentF5SandboxTechnicalCandidate={f5-sandbox-technical-candidate, accepted, technical-candidate-preexecution-accepted, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-candidate-preexecution-accepted-v1`

`TechnicalInput=f5-t6-baseline-v1; TechnicalCandidateState=accepted-preexecution-only; OfflineValidationState=passed; ValidationSummary=34-tests-plus-current-runtime-projection-baseline-r24-diff; CandidateReviewState=passed; CandidateReviewCounts=0/0/0; TechnicalLocksSHA256=sha256:5ea55529982a31a4c3a539ff72a8272434e77191af4b685ef2ce771413554727; LicenseEntitlementState=owner-confirmation-required-before-create; SandboxTechnicalWriteAuthorization=consumed; BoundedInvocationAuthorization=granted-once-next-step; NetworkAuthorization=workload-network-none; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=not-created; RouteDisposition=accepted-preexecution-only; RemainingUserVisibleSteps=2; NoAutomaticCorrection=true`

本次 frozen exact review 的终态为：

`CurrentF5SandboxTechnicalCandidate={f5-sandbox-technical-candidate, blocked, technical_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-candidate-review-failed-route-closed-v1`

`TechnicalInput=f5-t6-baseline-v1; TechnicalCandidateState=rejected-preserved; OfflineValidationState=passed; ValidationSummary=34-tests-plus-current-runtime-projection-baseline-r24-diff; CandidateReviewState=failed; CandidateReviewCounts=1/3/0; TechnicalLocksSHA256=sha256:5ea55529982a31a4c3a539ff72a8272434e77191af4b685ef2ce771413554727; LicenseEntitlementState=owner-confirmation-required-before-create; SandboxTechnicalWriteAuthorization=consumed; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=official-read-only-sources-consumed; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=not-created; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`

独立 review=`1 blocker / 3 major / 0 minor`。Blocker：reference 与 mature rows 把 synthetic destroy-timeout 直接写成 pass，未执行或建模 timeout，可能错误形成 T6 pass。Major：outer worker 异常可越过 emergency container cleanup，scratch removal 不受 cleanup reserve；64 KiB 只在完整 `communicate()` 后检查，不是执行时内存硬上限；原 failure publication 文字缺 exact tuple/token/detail/counts。审查同时确认十文件 exact manifest、34 tests、technical/baseline/r24 verifier、diff、五项 pre-CLI ledger、fresh recovery child、runtime reducer replay 与 outputs/cache absence均无漂移。

本段发布即补齐第三项 ProjectControl finding 所指出的 failure closeout 表达，但不修改、重新冻结或重新审查 technical six files，不把 rejected candidate 转为可运行。保留 frozen diff，`BoundedInvocationAuthorization=not-granted`、`RemainingUserVisibleSteps=0`，不得运行后继或自动派生 correction/successor。

## 停止、Rollback、偏差与风险

输入/allowlist/identity drift、需要安装/升级/提权/daemon 设置变化、真实 credential、外部 workload 网络、未锁定
image、license entitlement 不明、deadline 或 cleanup capability 不足时停止。未提交 rollback 只删除本切片六个
technical files并还原四个 reader 的本次增量；不得触碰既有用户修改。无 commit/push/PR/deploy 授权。

即使 technical review 通过，也只证明候选可以进入一次 bounded invocation；Docker shared daemon/VM、未证明 ECI、
旧 Python、单机合成 workload、image/desktop 版本滞后和商业 license 适用性仍是开放风险。后续固定两步为：唯一
bounded experiment，以及 exact result review/publication。
