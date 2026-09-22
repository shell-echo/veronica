# TF00 F5 Sandbox lifecycle readiness and dispatch

- 状态：`blocked`
- 阶段：`readiness_review_failed_route_closed`
- 日期：2026-09-16
- 当前状态：
  `CurrentF5SandboxLifecycleReadiness={f5-sandbox-lifecycle-readiness, blocked, readiness_review_failed_route_closed, four-path-ProjectControl}; token=f5-sandbox-lifecycle-readiness-review-failed-route-closed-v1`
- 本计划只完成既定三步中的第1步。独立审查=`2 blocker / 4 major / 0 minor`，因此本 attempt 已终止；
  第2步 bounded experiment 与第3步 result review/publication 均取消，不自动追加 correction 或 successor。

## 目标

在不安装软件、不启动或停止宿主 container/VM service、不修改 Docker Desktop 或宿主安全配置的前提下，
锁定一个当前可用的成熟 sandbox 候选、一个最小 repository-owned reference harness、实验输入、资源上限、
停止条件和清理判定。该 readiness 不形成 Application 选型、依赖锁、正式安全结论、生产支持或 T6 disposition。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md) 与
  [TF00 主计划](TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md)。
- accepted BP04 r24：revision=`veronica-blueprint-kernel-v1-revision-0024`，Blueprint Digest=
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`，
  AcceptanceRecord identity=`acc91327-c65a-45dd-a99b-c8e9f7ce74d0`，record Digest=
  `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。
- r24 `08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md` 的 T6 required observation/veto，以及
  `DECISIONS.md` 中 canonical `ADR-BP04-004-R1`：Lease 只授权精确 bounded use；每个 protected action
  必须提交 current generation/FencingToken；stale token 必须拒绝；cleanup/destroy 只能是
  `succeeded|failed|unknown`，后两者不得证明 absent 或允许 identity reuse。

## 2026-09-16 readiness observation

以下是受限读取与只读 runtime query 的事实，不是长期版本承诺：

- 宿主为 macOS `26.6.2` build `25G83`、`arm64`。
- `/Applications/Docker.app` 存在且已由用户启动；本步骤没有启动、停止或重启 Docker。Info.plist 锁定
  Docker Desktop `4.87.0` build `236836`、Git commit
  `31556ab3af49f71a5dfef5c0fad4573c4759bebf`。App signature authority 为
  `Developer ID Application: Docker Inc (9BNSXJN65R)`，TeamIdentifier=`9BNSXJN65R`，full CDHash=
  `d4a753ddc1a9cd1b8d78c0192c33a05d4cde822fcda7a054321ede8f01ea6a40`。
- Docker CLI 锁定为 `/Applications/Docker.app/Contents/Resources/bin/docker`，size=`41522608`，SHA-256=
  `a6822407e207ff0b687419ccbe55700ffbf389d77de58ef625b3b1790d88747c`。只读 `docker version` 返回
  client/engine `29.7.2`，server=`Docker Desktop 4.87.0 (236836)`，engine commit=`6a43e3d`，
  containerd=`v2.2.5`，runc=`1.3.6`，linuxkit kernel=`7.0.12-linuxkit`，`linux/arm64`。
- engine security options 只报告 built-in seccomp 与 cgroup namespace；未证明 Docker Business 的 ECI 已启用。
  因此实验不得把 ECI 当作输入，也不得把结果外推到 hostile multi-tenant production isolation。
- 唯一 workload image 锁定为本机已缓存且 Docker Hub 官方页面仍列为 supported tag 的
  `docker.io/library/alpine@sha256:fd791d74b68913cbb027c6546007b3f0d3bc45125f797758156952bc2d6daf40`
  (`linux/arm64/v8`)。`docker image inspect` 的 `RepoDigests` 与 `Identity.Pull` 均绑定该官方 namespace；
  第2步必须使用 digest 与 `--pull=never`，不得下载、更新、重新 tag 或调用 image 内的 package manager、
  OpenSSL 或任何非 BusyBox 基本命令。
- harness runtime 锁定为
  `/Applications/Xcode.app/Contents/Developer/Library/Frameworks/Python3.framework/Versions/3.9/bin/python3.9`，
  Python `3.9.6`，regular file size=`102352`，SHA-256=
  `dff595035109e19c43c4b3e73ee08b5f4651e719f25f8b4713f819d28964dc19`，签名 identifier=
  `com.apple.python3`、TeamIdentifier=`59GAB85EFG`、full CDHash=
  `01f9566bbbf6c1e4210ad0b6802acfcb7dd76165def0df689a6317d21716b286`。不得经 `/usr/bin/python3`
  shim 解析运行时。

## 候选比较与选择

| 候选 | 当前事实 | 本 attempt 处置 |
|---|---|---|
| Docker Desktop 4.87.0 | 已安装、签名有效、daemon 当前可达；版本高于 Docker 官方最近列出的 Desktop 4.86.0 安全修复线，但低于 2026-09-14 的 4.91.0 | 唯一 mature experiment candidate；精确锁定且不更改 daemon/global settings |
| Apple `container` 1.4.1 | Apple 官方 2026-09-09 release 修复两项 Containerization security issues；当前约定路径均不存在，旧记录中的 1.3.0 已漂移 | `unavailable`；安装需要 signed package/helper/global service mutation，本 attempt 不安装、不运行 |
| BoxLite 0.10.1 | Apache-2.0、Apple silicon supported，但本机未安装且仍为 pre-1.0；0.9.5 及更早存在公开的 hostname/IP egress bypass | `unavailable`；不下载、不安装，不把快速版本线引入本 attempt |
| `/usr/bin/sandbox-exec` | 本机存在，但 profile interface 不是这里可锁定的成熟公共 sandbox Contract，且既往仓库尝试曾出现 `Operation not permitted` | 仅记作 host containment primitive，不能作为 mature T6 candidate，实验不调用 |
| repository-owned harness | 可精确实现 r24 lifecycle/CAS/fencing model，但不提供 VM/container isolation | 只作为 reference harness 与 Docker adapter，不单独获得 candidate pass |

官方来源在 2026-09-16 读取：

- Docker release/security/license/permission：
  `https://docs.docker.com/desktop/release-notes/`、
  `https://docs.docker.com/security/security-announcements/`、
  `https://docs.docker.com/subscription-billing/desktop-license/`、
  `https://docs.docker.com/desktop/setup/install/mac-permission-requirements/`。
- Docker Engine security 与 Alpine official image：
  `https://docs.docker.com/engine/security/`、`https://hub.docker.com/_/alpine`、
  `https://hub.docker.com/layers/library/alpine/3.23`。
- Apple container：`https://github.com/apple/container`、
  `https://github.com/apple/container/releases/tag/1.4.1`、
  `https://github.com/apple/container/security`。
- BoxLite：`https://github.com/boxlite-ai/boxlite`、
  `https://github.com/boxlite-ai/boxlite/releases/tag/v0.10.1`、
  `https://github.com/boxlite-ai/boxlite/security`。

Docker Desktop 受 Docker Subscription Service Agreement 约束；官方文档只对 personal、education、
non-commercial open source 及同时少于250名员工且年收入低于1000万美元的小企业免费。现有安装不证明未来
商业/政府部署 entitlement。本 attempt 只允许本地、合成、非发布的技术实验；任何 Application 采用、采购或
部署必须重新由 owner 确认适用 license。若当前本地实验本身不具备有效 entitlement，第2步在创建资源前归约
为 `unknown` 并停止。

## 第2步唯一 bounded experiment

### Writable paths 与运行边界

第2步的 repository writer 只可创建或修改以下七个路径：

- `feasibility/tf00/f5/README.md`
- `feasibility/tf00/f5/LOCKS.json`
- `feasibility/tf00/f5/reference_harness.py`
- `feasibility/tf00/f5/run_f5.py`
- `feasibility/tf00/f5/tests/test_f5.py`
- `feasibility/tf00/f5/F5_OBSERVATION.json`
- `feasibility/tf00/f5/F5_RESULT.json`

结果同步只可修改本计划、TF00 主计划、`plans/README.md` 与 `STATUS.md`。accepted r24、F1-F4、BP05、
`spec/**`、`modules/**` 与所有其他路径只读。运行 scratch 必须位于系统临时目录下新建的
`veronica-tf00-f5-<128-bit random run id>`；不得使用 repository、Desktop、Documents、用户 home 或现有 Docker
volume 作为 scratch。

唯一一次 invocation 从首个 `docker create` 请求开始计数。此前的输入/版本/Digest/r24 verifier/daemon read-only
preflight 若失败，直接形成未运行的 `unknown` result 并关闭第2步；不得修复后重试。invocation 内各 fixture 是同一
实验的固定 phase，不是多个 retry。

### Reference lifecycle model

`reference_harness.py` 只使用 Python standard library，并以 canonical JSON 持久化：resource identity、subject、
scope、expected-current、generation、FencingToken digest、authorization decision、Docker container ID、phase、
cleanup state 与 predecessor Digest。每次 protected adapter action 在调用 Docker CLI 前完成 exact expected-current
CAS、authorization/scope match、generation 与 token constant-time match；任一失败不得调用 Docker。

固定 fixtures：

1. 两个 worker 对 expected-absent identity 竞争，最多一个 generation 1 activation 成功。
2. generation 1 续租为 generation 2；旧 token 尝试 protected write/destroy 时必须在 adapter 内被拒绝，CLI
   invocation ledger 不得增加。
3. wall clock jump 只形成 observation；没有 successor CAS 时不得改变 eligibility。
4. renew/expire race 用 exact expected-current CAS，最多一个 successor 成功。
5. controller child 在 active container 后使用 `os._exit(73)` 模拟 crash；supervisor 启动新的 recovery process，
   只能凭 durable state、exact Docker ID 与 task label reconnect，并重新执行 authorization/fencing validation。
6. destroy timeout synthetic branch 必须保留 `unknown` 且禁止 identity reuse；它不作用于真实 task container。
   真实 container 必须在 bounded cleanup 中 destroy 并证明 absent，才能得到 cleanup=`succeeded`。

### Docker isolation fixture

唯一真实 container 使用精确 image digest、唯一 run-id label 与 generation label，并固定：

- `--pull=never --network=none --read-only --cap-drop=ALL --security-opt=no-new-privileges`
- `--cpus=1 --memory=256m --pids-limit=64`
- task-owned writable bind mount、task-owned read-only fixture mount、task-owned synthetic credential read-only mount
- `/tmp` 为 `rw,nosuid,nodev,noexec,size=16m` tmpfs
- 不使用 `--privileged`、host network/PID/IPC、Docker socket mount、device、existing volume、published port、
  additional network、registry credential、真实 secret 或 host home bind mount。

workload 只用 BusyBox `sh`/filesystem/network inspection：证明 writable mount 可写、rootfs 与 read-only mount 不可写、
network namespace 只有 loopback 且外部连接失败、synthetic credential 只在授权 mount 内可读并仅输出 digest、
未声明 host path 不可见。输出上限每个 stream 64 KiB，container 最长60秒，完整 invocation 最长10分钟；任一
上限、unexpected output、digest/identity drift 或不可解析结果立即进入cleanup。

### Reconnect、crash 与 cleanup

recovery 只能按 exact container ID 加唯一 labels 交叉匹配；label-only 或 name-only discovery 不足以恢复 authority。
实验前后只枚举匹配 `io.veronica.tf00.unit=f5` 与 exact run id 的对象。不得停止、删除或检查其他 container 的内容，
不得停止 Docker Desktop、helper 或其 VM。既有 daemon、VM、images、containers 和 settings 是 baseline，不是
task-owned residue。

cleanup 最多进行一次 normal remove 与一次 bounded emergency remove，均只针对 exact task-owned container ID。
成功必须同时证明：exact ID inspect 为 absent、exact run-id label 枚举为空、无 task-created volume/network、scratch
目录删除、synthetic credential plaintext 未进入 observation/result、harness child 全部 wait/reap、没有 task socket、
mount、network rule 或临时文件。任何检查为 failed/unknown，cleanup=`failed|unknown`，resource identity 不得复用；
result 保留最小 residue ledger 并终止。

## Result reducer

- `HypothesisDisposition=pass`：所有 r24 fixtures、Docker isolation fixture、crash/reconnect、stale-token no-CLI
  proof 与 cleanup=`succeeded` 全部通过，且 exact locks 未漂移。
- `HypothesisDisposition=fail`：reference lifecycle/adapter 在精确输入下实际允许 stale token operation、reconnect
  bypass authorization，或在 cleanup=`succeeded` 断言下仍观察到 task-owned residue。这是 T6 veto observation。
- `HypothesisDisposition=unknown`：candidate/host/license/input 不可用，调用或证据不完整，Docker candidate 自身被
  排除但未证明整个 T6 hypothesis false，或 cleanup 为 failed/unknown。`unknown` 不提供正面适用性。

`F5_OBSERVATION.json` 保存不可变 raw observation；`F5_RESULT.json` 绑定 observation Digest、exact locks、fixture
归约、deviation、cleanup 与唯一 disposition。第2步只形成 result candidate，不机械发布为 current T6 disposition。

## 第1步 independent readiness review

未参与本计划写入的 reviewer 对本计划、TF00 主计划、`plans/README.md`、`STATUS.md` 的 exact bytes 做一次
独立审查，重点检查：r24 语义、候选/版本/安全/许可证/来源、实验可执行性、authority bypass、资源上限、清理、
result reducer 与 no-automatic-correction。审查只读，不运行 Docker/sandbox/VM 或 technical files。

- 若为 `0 blocker / 0 major / 0 minor`，publisher 只机械执行：本计划状态改为 `ready`、阶段改为
  `bounded_experiment_authorized`，四个 reader 的 current tuple 字段同步为
  `status=ready`、`reason=bounded_experiment_authorized`、
  `token=f5-sandbox-lifecycle-readiness-bounded-experiment-authorized-v1`，
  记录 review counts，并把 F5 remaining steps 从3改为2。由此授予且只授予一次第2步 invocation。
- 任一 finding 都使本 attempt 进入 `blocked/readiness_review_failed_route_closed`；记录 counts，保留可审查 diff，
  不进入第2步且不创建 correction/successor。

本次 exact review subject：本计划
`sha256:43c6a7721f9641c03b452f20536974b821648fa20da4f68cf4649914efe3c7cb`、TF00 主计划
`sha256:29bb7564094614c8a543d01434844593f80fea8aa6fe152da853688564a48119`、`plans/README.md`
`sha256:d24800140efd8a73f9b6ad21adc1f20938adf3b5feb58eefb38d5f19d1fc0cb6`、`STATUS.md`
`sha256:5d5e42a4bc176878b4599493f4fbdee6143ffc1313954aaf8054d8c3ab6a4bf5`；reviewer 已复核起止 bytes、
HEAD=`7098a3ce14478f21868ca61da6a27aab78a12cee` 与 `git diff --check` 均无漂移。

Blocker 为：Docker 不在 F1 冻结的 T6 `apple-container|boxlite` candidate family，且计划缺少主计划要求的
`RunOutcome -> CandidateDisposition -> HypothesisDisposition` 两层归约；成功 publication 的机械替换又没有
把 `TechnicalWriteAuthorization` 与 `BoundedInvocationAuthorization` 从 `not-granted` 改为 granted。Major 为：
安全/可靠性 technical candidate 会在首次独立审查前执行；Docker CLI/cleanup 缺独立 deadline、外部 supervisor
与 cleanup reserve；Alpine image 和 Xcode Python 未完成完整 license/security/supply-chain/upgrade/exit review；
reconnect 缺错误 subject/scope、旧 token 与未授权路径的 no-CLI negative fixture。

当前：`ReadinessCandidateState=rejected; ReadinessReviewState=failed; ReadinessReviewCounts=2/4/0; CandidateSelection=docker-desktop-4.87.0-plus-reference-harness; TechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=official-read-only-sources-consumed; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`。

## 验证

第1步必须通过：

- branch/HEAD、working/staged/untracked 与 writable-path核对；
- 四个 current reader tuple/detail 唯一且一致；
- accepted r24 current verifier 与 T6/ADR exact文本核对；
- local candidate version/signature/Digest/image identity 复核；
- 官方 source URL、版本、安全与许可证交叉核对；
- `git diff --check`、新计划为 regular UTF-8/LF file、链接目标存在；
- 一份 independent exact readiness review。

第2步必须运行 standard-library tests、r24 verifier、exact-lock pre/post check、bounded experiment、canonical JSON
schema/checks、negative fixtures、cleanup verifier 与 `git diff --check`。第3步另做一次 exact result independent review；
那次 review 是最终 publication 的唯一审查，不从 finding 派生额外步骤。

## 停止条件

出现任何以下情况立即停止当前阶段：accepted r24/input drift；计划或候选 identity drift；Docker daemon 不再是
锁定 server；需要安装/升级、管理员权限、Docker Desktop 设置变化、ECI/license购买、global helper/security/network
mutation；需要真实 credential、非官方/未锁定 image、外部业务流量；资源超限；无法限定 task ownership；证据或
cleanup 不完整；readiness/result review 非 `0/0/0`。

## Rollback、偏差与剩余风险

- 第1步 rollback 是删除本新计划并还原三个 reader 的本次增量；不触碰既有用户修改、F3/F4历史或 accepted
  Blueprint。未获 local Commit 授权，因此不提交。
- 第2步只删除 exact task-owned container 与 scratch；不能为“恢复环境”删除既有 image/container、停止 Docker
  或改设置。若 exact cleanup 不能证明，保留最小 residue ledger 并报告 owner，不声称 rollback 完成。
- 已知偏差：旧 TF00 文本曾观察 Apple `container 1.3.0`，当前约定路径已不存在；Docker Desktop 4.87.0
  当前存在且运行。旧观察不再作为当前候选事实。
- 剩余风险：Docker 4.87.0 不是最新4.91.0；ECI未证明启用；shared long-lived daemon/VM 不是 task-owned；现有
  license entitlement不能由技术检查证明；单机合成实验不证明 hostile workload、multi-tenant、capacity、upgrade、
  deployment 或 production security。即使 T6 pass，这些风险仍必须由后继 Contract/Application/Gate 阶段治理。
