# TF00 F5 r6 exact-container reconciliation

- 状态：`blocked`
- 阶段：`plan-review-failed-route-closed`
- 日期：2026-09-18
- 当前状态：
  `CurrentF5R6ContainerReconciliation={f5-r6-container-reconciliation, blocked, plan-review-failed-route-closed, four-path-ProjectControl}; token=f5-r6-container-reconciliation-plan-review-failed-route-closed-v1`
- 当前明细：
  `Input=f5-sandbox-technical-correction-r6-result-reviewed-unknown-v1; OwnerAuthorization=consumed-plan-only; ExactRunId=234e09951fabea4263695cc2434ecbe3; ExactNameCount=3; DockerCliSHA256=sha256:a6822407e207ff0b687419ccbe55700ffbf389d77de58ef625b3b1790d88747c; DockerDesktopLifecycleMutationAuthorization=not-granted; ExactContainerDeletionAuthorization=not-consumed; ExperimentRetryAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; PlanReviewState=failed; PlanReviewCounts=0/5/0; PlanReviewSubjectSHA256=sha256:47cc74d8710d8dafa50940e6f0249cf8050eea4720e420472d03472f8f9a6cf2; ReviewFindings=endpoint-lock,strict-absence,timeout-reap,authorization-clarity,post-execution-validation; ExecutionState=not-started; DockerInvocationState=not-run; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`

## Scope 与权威输入

owner在r6 exact reviewed result已收口为T6=`unknown`后明确授权处理其未证明的container absence。本切片只核对并在严格身份匹配时清理以下三个exact names：

- `veronica-tf00-f5-234e09951fabea4263695cc2434ecbe3-0`
- `veronica-tf00-f5-234e09951fabea4263695cc2434ecbe3-1`
- `veronica-tf00-f5-234e09951fabea4263695cc2434ecbe3-2`

唯一权威输入是[已审查r6结果](TF00_F5_SANDBOX_TECHNICAL_CORRECTION_R6.md)及其保持字节不变的
`F5_OBSERVATION.json`、`F5_RESULT.json`。execution baseline为detached HEAD
`7098a3ce14478f21868ca61da6a27aab78a12cee`。使用锁定CLI
`/Applications/Docker.app/Contents/Resources/bin/docker`，size=`41522608`，SHA-256=
`a6822407e207ff0b687419ccbe55700ffbf389d77de58ef625b3b1790d88747c`；期望client/server=`29.7.2`、
Docker Desktop=`4.87.0`。

ProjectControl writer只可修改本计划、`plans/README.md`、`STATUS.md`和
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`。r6技术六文件、两个runtime files及其他路径只读。

## Non-goals 与权限边界

不重跑实验，不修改r6结果，不启动、停止或重启Docker Desktop/daemon/VM/helper，不pull/build/create/start container，
不访问network，不安装升级，不处理其他name、label、volume、image或container，不修改Blueprint/Contract/Application/Module，
不提交、push、PR、部署或发布。

本任务只授权条件式删除：仅当daemon只读preflight成功且present container的完整identity与下述约束全部匹配时，才可按full
container ID执行一次`docker rm --force`。任何字段缺失、额外/错误label、daemon不可达、CLI/version漂移、timeout、非JSON、
ambiguous result或命令outcome unknown均禁止删除并终止路线。

## 执行与证明

所有CLI调用各有15秒hard timeout，固定`PATH=/usr/bin:/bin:/usr/sbin:/sbin`、`LC_ALL=C`，stdout/stderr仅在内存中用于本次判定，
ProjectControl只记录非敏感摘要与SHA-256。

1. 重新验证CLI size/hash；执行只读`docker version --format '{{json .}}'`，要求client/server version=`29.7.2`且server platform精确为
   `Docker Desktop 4.87.0 (236836)`。失败时不启动daemon、不执行删除。
2. 对三个exact names逐一执行`docker inspect --type container --format '{{json .}}' <exact-name>`。
   - 若daemon已证明可用、return code=1、stdout为空且stderr精确表示该name不存在，记为`already-absent`；其他非零结果均停止。
   - 若present，要求单个JSON object、64位hex `.Id`、`.Name`=`/<exact-name>`、`.Config.Image`为r6锁定digest image，且
     `.Config.Labels`精确等于`io.veronica.tf00.unit=f5`、run id、对应index和generation=`2`四项；另要求
     `.HostConfig.NetworkMode=none`、`.HostConfig.ReadonlyRootfs=true`、`.HostConfig.Privileged=false`。任何不匹配视为foreign/ambiguous并停止。
3. 所有present对象先全部验证，再按full ID执行`docker rm --force <full-id>`；任一删除失败或timeout即停止，已发生动作如实记录，不扩大范围。
4. 对每个exact name及已删除full ID重新inspect，要求同一可用daemon返回严格not-found；再以run label只读列举并要求结果为空，才可发布
   `ContainerAbsenceState=proved-after-reconciliation`。否则发布`unknown`并停止。

## 独立审查、终态与停止条件

实际Docker调用前，一名未参与本计划写入者对四文件exact snapshot做一次只读review，重点核对name闭包、identity/label gating、
foreign-resource保护、daemon/version gate、timeout、先全量验证后删除、post-delete absence证明与no-retry边界。review必须为
`0 blocker / 0 major / 0 minor`才可执行；否则本路线以review failure关闭，不自动correction。

执行成功终态只接受本地cleanup事实，不改变已审查T6=`unknown`、不授权inventory/qualification或实验retry。机械终态需记录
plan review计数、每个name的before/after状态、删除full ID（若有）、CLI ledger摘要、container absence、未解决风险以及
`RemainingUserVisibleSteps=0`。daemon不可达或任何停止条件命中时记录`blocked`，不自动启动daemon或重试。

Rollback：删除synthetic task container不可逆，因此靠删除前exact identity gate而非事后恢复；ProjectControl错误使用新提交修正，
不得改写共享历史。无Commit授权。

## Independent plan review

独立plan review=`0 blocker / 5 major / 0 minor`。四文件、380-byte review manifest保持
`sha256:47cc74d8710d8dafa50940e6f0249cf8050eea4720e420472d03472f8f9a6cf2`。findings为：daemon endpoint与
Docker环境未锁定；not-found及run-label absence判据不完整；timeout后CLI group终止/reap未定义；daemon lifecycle与exact-container
deletion授权字段冲突；缺少执行后allowlist、r6 eight hashes、四reader与diff验证。

本计划route关闭且未调用Docker、未删除container。owner先前对reconciliation目标的明确授权继续作为独立correction的输入；原计划不原位修复。
