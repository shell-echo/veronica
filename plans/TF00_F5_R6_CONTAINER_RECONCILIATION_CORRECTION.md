# TF00 F5 r6 exact-container reconciliation correction

- 状态：`accepted`
- 阶段：`reconciliation-complete-absence-proved`
- 日期：2026-09-18
- 当前状态：
  `CurrentF5R6ContainerReconciliationCorrection={f5-r6-container-reconciliation-correction, accepted, reconciliation-complete-absence-proved, four-path-ProjectControl}; token=f5-r6-container-reconciliation-correction-accepted-v1`
- 当前明细：
  `CorrectionInput=f5-r6-container-reconciliation-plan-review-failed-0-5-0; OwnerAuthorization=consumed; ExactRunId=234e09951fabea4263695cc2434ecbe3; ExactNameCount=3; DockerCliSHA256=sha256:a6822407e207ff0b687419ccbe55700ffbf389d77de58ef625b3b1790d88747c; LocalEndpoint=unix:///Users/echo/.docker/run/docker.sock; FrozenProcessRunnerSHA256=sha256:d93897b85015a46f784ce610d4d995a16c716237874943b274f71c3da5607a15; DockerDesktopLifecycleMutationAuthorization=not-granted-not-used; ExactContainerDeletionAuthorization=not-consumed-no-present-containers; ExperimentRetryAuthorization=not-granted; NetworkAuthorization=local-unix-socket-only-consumed; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CorrectionPlanReviewState=passed; CorrectionPlanReviewCounts=0/0/0; CorrectionPlanReviewManifestSHA256=sha256:a306961c2d02e54d6371e6b36fb331d4e221dca3a9893fee152e12676787fd81; ExecutionState=succeeded; PreDockerLauncherDeviation=initial-module-search-path-missing-zero-docker-ledger-resumed-same-authorized-execution; DockerCallCount=4; DockerCallSummary=version-plus-two-full-inventories-plus-run-label-all-rc0-no-timeout-no-overflow-empty-stderr; EndpointIdentity=dev-16777234-inode-63926718-uid-501-gid-20-stable; BeforeStates=0:already-absent,1:already-absent,2:already-absent; DeletionCount=0; AfterStates=all-absent; ContainerAbsenceState=proved-after-reconciliation; DockerConfigScratchState=absent; ValidationState=passed; ValidationSummary=r6-eight-plus-current-allowlist-diff-cache-scratch; T6Disposition=unknown-unchanged; InventoryQualificationAuthorization=not-granted; RouteDisposition=accepted-container-absence-proved-t6-unchanged; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`

## Scope、输入与 ownership

本独立correction只闭合已关闭首版plan review=`0/5/0`的五项finding，并在review=`0/0/0`后完成owner已明确授权的三个exact
container reconciliation。输入保持为r6 exact reviewed T6=`unknown`结果；不得修改或重跑实验。execution baseline为detached HEAD
`7098a3ce14478f21868ca61da6a27aab78a12cee`。

唯一subject names为：

- `veronica-tf00-f5-234e09951fabea4263695cc2434ecbe3-0`
- `veronica-tf00-f5-234e09951fabea4263695cc2434ecbe3-1`
- `veronica-tf00-f5-234e09951fabea4263695cc2434ecbe3-2`

ProjectControl writer只可修改本计划、`plans/README.md`、`STATUS.md`和
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`。已关闭首版plan、r6技术六文件、两个runtime files及其他路径只读。

## 修正后的固定执行边界

### 本地endpoint与最小环境

使用锁定CLI `/Applications/Docker.app/Contents/Resources/bin/docker`，size=`41522608`，SHA-256=
`a6822407e207ff0b687419ccbe55700ffbf389d77de58ef625b3b1790d88747c`。每个CLI argv显式以
`--host unix:///Users/echo/.docker/run/docker.sock`开头。执行前及每次调用前后，`lstat`必须证明该absolute path是非symlink Unix
socket、uid=`501`、gid=`20`，且`st_dev`/`st_ino`与首次记录一致；漂移立即停止。

每个子进程仅接收`PATH=/usr/bin:/bin:/usr/sbin:/sbin`、`LC_ALL=C`和指向本任务新建空目录的`DOCKER_CONFIG`。不继承
`DOCKER_HOST`、`DOCKER_CONTEXT`、`DOCKER_TLS_VERIFY`、`DOCKER_CERT_PATH`、proxy或其他环境。空config scratch必须位于系统temp，
名字绑定run id，并在任何终态前用Python标准库删除并证明absent。禁止TCP/SSH endpoint、context切换和network。

首个CLI调用固定为`docker --host <local-unix> version --format {{json .}}`，要求rc=0、无timeout/output overflow、stderr为空、单个
JSON object，Client.Version与Server.Version均=`29.7.2`，Server.Platform.Name=`Docker Desktop 4.87.0 (236836)`；否则不执行任何删除，
且不启动、停止或重启Docker Desktop/daemon/VM/helper。

### 有界process ownership

每次CLI调用复用冻结r6 `run_f5.py`中SHA-256=
`d93897b85015a46f784ce610d4d995a16c716237874943b274f71c3da5607a15`的`ProcessRunner(start_new_session=True)`，argv不用shell，
stdin关闭，stdout/stderr各有65,536-byte运行时cap，deadline=15秒。该runner在timeout、stream overflow或任何post-`Popen`异常时按原始
deadline执行TERM、100ms grace、KILL、leader wait与process-group absence proof；不能证明reap/absence时抛出typed failure。

任何`timed_out`、`output_exceeded`、typed/untyped exception或非预期return code都使命令outcome=`unknown`并立即停止；只有CLI group已由
runner证明absent后才能写终态。删除命令outcome unknown不得推断成功或继续其他删除/absence声明。

### 无stderr推断的inventory、身份校验与删除

不使用`inspect` rc=1/stderr作为absence证据。daemon preflight成功后，固定运行：

`docker --host <local-unix> container ls --all --no-trunc --format {{json .}}`

要求rc=0、stderr为空，每个非空stdout line是closed JSON object且至少含64位lowercase hex `ID`与非空`Names`；重复ID/name、缺字段或
parse错误均停止。只以完整成功inventory中exact `Names`匹配三个subject name；每名最多一个，未出现者记`already-absent`。

对每个present row按full ID分别执行`docker --host <local-unix> inspect --type container --format {{json .}} <full-id>`，要求rc=0、
stderr为空且单个JSON object，并验证：`.Id`等于full ID、`.Name`=`/<exact-name>`、`.Config.Image`等于
`docker.io/library/alpine@sha256:fd791d74b68913cbb027c6546007b3f0d3bc45125f797758156952bc2d6daf40`、`.Config.Labels`精确只有
`io.veronica.tf00.unit=f5`、`io.veronica.tf00.run=234e09951fabea4263695cc2434ecbe3`、对应
`io.veronica.tf00.index=0|1|2`与`io.veronica.tf00.generation=2`；`.HostConfig.NetworkMode=none`、
`.HostConfig.ReadonlyRootfs=true`、`.HostConfig.Privileged=false`。所有present对象必须先全部通过，才允许任何删除。

`DockerDesktopLifecycleMutationAuthorization=not-granted`只禁止Desktop/daemon/VM/helper生命周期操作；
`ExactContainerDeletionAuthorization=owner-granted-conditional`只允许上述完整身份通过的对象按full ID逐一执行
`docker --host <local-unix> rm --force <full-id>`。不得删除name、short ID、label query结果或任何其他对象。

### post-delete absence与执行后仓库验证

所有删除均rc=0且stdout逐行精确等于被删full ID后，重新运行完整`container ls --all --no-trunc --format {{json .}}`并采用同一严格解析；
三个exact names和所有已删full IDs必须均不存在。随后固定运行
`docker --host <local-unix> container ls --all --no-trunc --filter label=io.veronica.tf00.run=234e09951fabea4263695cc2434ecbe3 --format {{json .}}`，
要求rc=0、stderr与stdout均为空。两项同时成立才发布`ContainerAbsenceState=proved-after-reconciliation`；否则为`unknown`。

终态前必须：复算r6 technical six与两个runtime exact hashes；核对Git实际变更路径只在本correction四个ProjectControl allowlist（以及执行前已知
用户其他修改保持不变）；核对四处current tuple/detail唯一一致；运行`git diff --check`；证明Python cache、task-owned Docker config scratch与
`/tmp/veronica-tf00-f5-*`均无新增残留。不得把reconciliation改写进两个immutable runtime files。

## Independent correction plan review

独立exact plan review=`0 blocker / 0 major / 0 minor`，无finding。四文件、391-byte canonical manifest保持
`sha256:a306961c2d02e54d6371e6b36fb331d4e221dca3a9893fee152e12676787fd81`；reviewer确认本地endpoint、最小环境、
ProcessRunner timeout/reap、成功inventory absence、full-ID identity gate、条件删除、post-delete proof、执行后验证与no-retry边界闭合。
当前只授权本文定义的一次reconciliation execution。

## Non-goals、审查、终态与 rollback

不重跑实验，不pull/build/create/start container，不处理其他container/image/volume/network，不访问network，不安装升级，不修改
Blueprint/Contract/Application/Module，不commit/push/PR/deploy/publish，不改变T6=`unknown`，不授权inventory/qualification。

实际Docker调用前，一名未参与修改者对本correction四文件exact snapshot做一次只读review；只有`0/0/0`才执行，否则route关闭且Docker
保持未调用。执行后ProjectControl如实记录每个name before/after、full ID（若删除）、每个CLI的argv类别/rc/timeout/output摘要、endpoint
identity摘要、scratch状态和验证结果。成功仅接受本地container absence，不提升T6。任何停止条件使状态`blocked`且不自动重试。

删除synthetic task container不可逆，以delete前exact identity gate控制；ProjectControl错误只能用新提交修正，不改写共享历史。无Commit授权。

## Reconciliation execution and terminal result

唯一authorized reconciliation已完成。首次冻结runner加载因同目录`reference_harness`不在module search path而在Docker调用前停止，
ledger严格为空；补入冻结runner目录后继续同一authorized execution。该deviation未接触daemon或resource。

随后四次锁定CLI调用均通过同一local Unix socket完成：version preflight、完整before inventory、完整after inventory、run-label
inventory。四次均rc=0、无timeout、无output overflow、stderr为空；endpoint始终为dev=`16777234`、inode=`63926718`、uid=`501`、
gid=`20`。client/server均=`29.7.2`，platform=`Docker Desktop 4.87.0 (236836)`。

三个exact names在before inventory中均为`already-absent`，因此没有执行inspect或`docker rm`，`DeletionCount=0`。after完整inventory
再次证明三个exact names均absent；run-label全量查询stdout为空，故`ContainerAbsenceState=proved-after-reconciliation`。任务专用空
Docker config scratch已删除并证明absent。

终态验证复算r6 technical six与两个runtime files均保持reviewed hashes；四处current ProjectControl唯一一致，实际任务修改路径符合
allowlist，`git diff --check`通过，Python cache与task scratch为空。T6仍为reviewed `unknown`，本地absence证明不构成T6 pass，也不授权
inventory/qualification、retry、commit或外部发布。`RemainingUserVisibleSteps=0`。
