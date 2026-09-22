# TF00 F6 T7 vendor-neutral observability readiness

- 状态：`accepted`
- 阶段：`t7-readiness-accepted-three-action-flow`
- 日期：2026-09-18
- 当前状态：
  `CurrentF6T7ObservabilityReadiness={f6-t7-observability-readiness, accepted, t7-readiness-accepted-three-action-flow, four-path-ProjectControl}; token=f6-t7-observability-readiness-accepted-v1`
- 当前明细：
  `ReadinessInput=f5-route-disposition-and-f6-selection-accepted-v1; InitialPlanReviewState=failed; InitialPlanReviewCounts=0/2/0; InitialPlanManifestSHA256=sha256:e3840576c64c6e1166ae60339626a0ffa734226664ef91a1a682cc65434d14b3; InitialFindings=admission-failure-closeout-plus-listener-terminal-handoff; CorrectedPlanReviewState=passed; CorrectedPlanReviewCounts=0/0/0; CorrectedPlanManifestSHA256=sha256:248eb07b8ccdaeb861fb8857161bf17674c2cd8f1d2307c33ba5625202dc4923; TF00CurrentState=blocked; T7Disposition=not-formed; RequiredFamilies=otel-collector-plus-in-memory-telemetry-reference; CollectorVersionState=unresolved-requires-official-lock; CollectorArtifactForm=official-native-darwin-arm64-only-if-admitted; AdmissionFailureCloseout=immutable-preexecution-outcome-plus-no-candidate-record-plus-T7-unknown; ListenerHandoffGate=inherited-fd-or-kernel-port-zero-with-machine-readable-endpoint-else-preexecution-unknown; PlanWriteAuthorization=consumed; NextAction=artifact-admission-plus-combined-offline-candidate-plan; SuccessorDispatchAuthorization=not-granted; ArtifactResearchAuthorization=not-granted; ArtifactAcquisitionAuthorization=not-granted; BaselineTechnicalWriteAuthorization=not-granted; CandidateExecutionAuthorization=not-granted; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; ContainerAuthorization=not-granted; InstallAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; ValidationState=passed; ValidationSummary=four-current-readers-plus-r24-f1-route-hashes-plus-links-diff-cache-scratch; RemainingF6ActionsAfterReadiness=3; RemainingProjectMacroSteps=3; NoAutomaticStepExpansion=true`

## Scope 与判断

本切片只冻结 F6/T7 的候选族、比较方法、mandatory fixtures、结果归约、资源/网络/清理边界和后续三段式流程。
它不创建 `feasibility/tf00/f6*`，不查询网络，不下载或执行 OpenTelemetry Collector，不启动 listener/process，
也不形成 RunOutcome、CandidateDisposition、T7 HypothesisDisposition、技术选型或成熟度结论。

当前 TF00 因 T6=`unknown` 为 `blocked`，BP05 不能开始。T7 仍是 accepted r24 的适用输入，F7 report 又要求
T1-T7 各有且仅有一个 current disposition，因此完成 F6 仍有独立 closeout 价值。该价值只允许推进不受 T6 blocker
影响的 TF00 research/ProjectControl；不能恢复 TF00 progression，也不能把 T7 结果用于绕过 T6。

## 权威输入与候选边界

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、
  [TF00 主计划](TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md) 与 accepted
  [F5 route disposition](TF00_F5_ROUTE_DISPOSITION_AND_F6_SELECTION.md)。
- accepted BP04 r24：revision=`veronica-blueprint-kernel-v1-revision-0024`；Blueprint Digest=
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`；AcceptanceRecord=
  `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`；record Digest=
  `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。
- immutable F1 candidate baseline 要求 T7 exact families 为 `otel-collector` 与
  `in-memory-telemetry-reference`；只有 `otel-collector` candidate pass 且 reference boundary pass，T7 才可为
  `pass`。reference 单独通过只能保留 comparison，不能满足 mature-candidate eligibility。
- F1 于 2026-08-25 记录的 Collector `v0.159.0` 与“本地 absent”只是历史 observation，不是当前版本锁或 live host
  inventory。本 readiness 无网络授权，不能把它升级为当前事实，也不能运行潜在本地 binary 做版本探测。

Collector 后继只能在单独授权的 artifact-admission 阶段，从官方 OpenTelemetry Collector release/source/license/security
入口锁定届时 current stable release、exact distribution、Darwin arm64 artifact URL/size/SHA-256、官方 checksum、签名/SBOM
可用性、Apache-2.0 license、已知安全公告、最低 macOS/architecture、升级与退出边界。优先选择满足所需 OTLP receiver/exporter
组件的最小官方原生 Darwin arm64 distribution，并在 task-local scratch 解包；不得全局安装。若官方没有合格原生 artifact、所需组件不在同一受支持 distribution、校验链无法闭合、需要 Docker/container/提权/
宿主配置变更，或无法证明下述无 TOCTOU listener handoff，则 admission 失败并停止，不自动切换容器路线。失败必须先原子写入
immutable `PREEXECUTION_OUTCOME.json`：绑定 r24/F1/readiness、候选 family、admission stage、exact reason code、已核实 source facts、
无 artifact execution、无 listener/run 的 ledger 与 cleanup。此记录不是 RunRecord 或 CandidateDisposition；第2项取消，但第3项仍执行
admission-failure closeout，以 F1 `derive_hypothesis(T7, candidates=[])` 的 incomplete-family规则形成唯一 T7=`unknown`。不得伪造
三次 unavailable runs。

后继还必须锁定 Collector 所消费和转发的 OTLP/HTTP 与 JSON/protobuf mapping 对应官方规范 revision；框架/collector 私有
resource、scope、trace/span ID、queue、retry、storage 或 config 对象始终是 harness/adapter 私有数据，不能成为 Veronica 事实。

## 后继三段式流程与 ownership

readiness accepted 后，F6 宏观阶段固定为以下三项内部动作；任何审查修正替代当前动作，不增加项目宏观步骤：

1. **Artifact admission＋combined offline baseline/technical candidate**：在另行授权的官方只读网络窗口内取得 exact native
   artifact 与 provenance，先完成 admission 和 listener-handoff capability gate；失败则发布 `PREEXECUTION_OUTCOME.json` 并跳至
   第3项。通过后才创建唯一的新 `feasibility/tf00/f6_t7_v1/**` 文件集，冻结 producer、reference sink、loopback capture
   sink、Collector config、fixture/reducer、process supervisor、tests 与 verifier。完成全部离线/静态验证和 exact
   pre-execution independent review；review 非 `0/0/0` 同样发布 pre-execution outcome、取消第2项并进入第3项。
2. **Single bounded experiment**：仅在 owner 单独授权后，使用已审查 artifact/candidate 各运行三次
   `otel-collector` path 与三次 in-memory reference path；禁止 retry。runtime outputs 在执行前预留并由两阶段 publication
   产生，任何 timeout、overflow、process ownership、port 或 cleanup 不确定均归约为 `unknown`。
3. **Exact result/admission review 与 F6 closeout**：执行路径由独立 reviewer 核对 immutable runs、候选归约、唯一 T7
   disposition、cleanup 与 current readers。pre-execution terminal 路径核对 immutable outcome、零 candidate execution/listener、
   无 RunRecord/CandidateDisposition 与 F1 incomplete-family reduction。两条路径都只发布实得 T7=`pass|fail|unknown`，然后转入
   既定的 T2/T3+T5 terminal-disposition audit。

本 readiness 的 ProjectControl writer 只可修改本计划、`plans/README.md`、`STATUS.md` 与
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`。后继 exact technical allowlist 必须由第1项计划在写入前列出，当前不预先授权任何
`feasibility/tf00/f6_t7_v1/**` 路径。execution baseline 为 detached HEAD
`7098a3ce14478f21868ca61da6a27aab78a12cee`；其他既有修改和未跟踪资产保持不变。

## Frozen comparison architecture

两个候选消费同一套 harness-local synthetic authority oracle 与规范化 observation envelope：

- `otel-collector` path：标准库 producer 依锁定 OTLP revision，经 loopback OTLP/HTTP 输入 Collector；Collector 再经 loopback
  OTLP/HTTP 输出到 task-local standard-library capture sink。Collector 是 mature family subject，producer/capture sink 是测试
  边界，不计为额外 candidate。
- `in-memory-telemetry-reference` path：相同 normalized observation 在进程内送入标准库 sink，不使用 Collector 或 socket；它只
  证明 comparison、policy-before-export、failure isolation 与 telemetry non-authority，不能单独使 T7 pass。

模型形态与非模型 Capability 都使用 synthetic/local provider，不访问真实模型、Provider、Credential、业务数据或外部服务。
两条路径的 authority oracle 与 exporter 分离：authority result/usage 在 export 前确定为 immutable input，exporter 返回值、
telemetry ID、采样、丢失、重复、延迟或伪造 observation 均不能回写 oracle。

## Mandatory fixture matrix

只有 artifact admission、technical candidate validation 与 pre-execution review 全部通过后，两个 candidate 才各恰运行三次；
pre-execution terminal 不运行任一 candidate，也不构造 RunRecord/CandidateDisposition。每个实际 run 必须覆盖以下 exact fixture
groups，actual technical delivery 再把每组展开为稳定 fixture IDs：

1. WorkOrder/AgentRun execution root 与 model-shaped Capability 的 parent/link propagation、correlation。
2. 不含 prompt/token/role/offering 的 non-model Capability propagation；这些模型字段必须保持 optional projection。
3. transformation、Sandbox/resource lifecycle 与 Artifact delivery 的跨边界 correlation。
4. long wait/resume、callback/poll 的 parent/link 关系；不能从 wall-clock 构造全局顺序或让 observation gap 改变 lifecycle。
5. queued、admitted、dispatched、Provider、wait/resume、delivery、reconciliation interval projection，保留明确边界而不伪造单一全局时钟。
6. deterministic full/partial/zero sampling；被采样掉的 observation 不改变 authorization、state、receipt、usage 或 execution result。
7. BP03R2-style redaction 在 export 前移除 synthetic secret/classified attributes；capture 中不得出现原值或可逆替代物。
8. `no-export` 在调用 exporter/Collector 前生效；process/socket/request ledger 必须证明该 subject 的 export invocation count 为零。
9. downstream 503/reject、timeout、Backpressure 与 connection loss；export failure/queue saturation 不改变 authoritative execution。
10. Authoritative TechnicalUsage 的单向 projection；telemetry 丢失、重复、延迟或 aggregation 不创建、纠正、settle 或替换 usage。
11. forged/conflicting trace/span/telemetry identity、wrong lineage/Digest/current-head；必须被 observation adapter 拒绝且不能参与授权、
    state watermark、receipt、recording、event、audit 或 usage authority。
12. collector unavailable、malformed output、unexpected extra export、duplicate callback 与 reordered observation；结果必须 fail closed，
    cleanup 不确定时为 `unknown`。

每个 positive case 必须有 stale/conflicting/wrong-lineage/wrong-Digest counterpart。fixture 不得使用真实 secret；只使用可搜索的 synthetic
sentinel，并在 cleanup 前后扫描 task-owned stdout/stderr/capture/scratch。

## Outcome、veto 与 reduction

- 每个 run 只有 `pass|fail|unknown`。全部 mandatory fixtures pass、输出 schema/ledger/cleanup 完整才可 `pass`。
- 只有确定重现 candidate 行为违反 r24 才可 `fail`；冻结的 T7 veto codes 为
  `model-fields-mandatory`、`export-policy-bypass`、`export-failure-changes-execution`、
  `telemetry-becomes-usage-authority`。dependency unavailable、版本/规范/校验未闭合、timeout、overflow、缺失观测、process/port/cleanup
  不可证明一律 `unknown`，不能伪造 veto。
- execution path 中，同一 candidate 三次全 pass 才为 CandidateDisposition=`pass`；三次全 fail 且同一 exact veto 才为
  `excluded`；其余为 `unknown`。pre-execution terminal 不发行 CandidateDisposition，而以空 candidates 输入 F1 reducer，因 required
  family matrix 不完整得到唯一 T7=`unknown`。
- `otel-collector` pass 且 reference boundary pass 才能使 T7=`pass`。两族均 excluded、同一 accepted veto、reference 重现且有独立
  architecture confirmation 才可能使 T7=`fail`；其他组合一律 `unknown`。不得多数票、隐藏 excluded/unknown 或使用
  `not_applicable`。

## Runtime、network 与 cleanup 边界

未来执行上限收缩为：2 logical CPU、2 GiB RAM、512 MiB task-local scratch、8个子进程、0 container、0 VM、最多3个
显式 loopback concrete ports、每次 candidate run 120秒。执行期网络只允许 `127.0.0.1`/`::1` 已锁定端口；Collector config 禁用
remote exporter、discovery、extension、persistent queue/storage、host metrics、file tailing 与未列出的 receiver/processor/exporter。

所有进程使用 absolute executable、argv list/no shell、最小环境、独立 process group、关闭 stdin、stdout/stderr各65,536-byte cap、
单一 outer monotonic deadline。Collector input endpoint 只允许两种无释放窗口模式：由 admitted binary 官方支持并经candidate verifier
锁定的 inherited listening FD/socket activation；或 kernel-assigned port `0` 且 binary 通过锁定、machine-readable、非日志猜测的通道
报告实际 endpoint。capture sink 由 supervisor 自己 bind port `0`并始终持有，不发生进程间移交。若 admitted distribution 不支持其中
一种 Collector 模式，运行前发布 pre-execution unknown，不得采用“reserve-close-bind”、固定空闲端口或重试抢占。

正常fixtures完成、确定性fail、unknown、Collector提前退出、SIGINT/SIGTERM/SIGHUP、协调器cancel、timeout、overflow及任何异常都进入
同一 terminal controller：先不可逆设置publication-suppressed并停止新fixture；关闭producer client；向Collector process group发TERM，
最多5秒后KILL，并wait leader与全group absent；停止in-process capture sink并关闭所有accepted/client/listening sockets；对Collector exact
endpoint重新bind并持有proof socket直到terminal record原子发布完成；核对无task-owned connection/listener/process；删除scratch后再恢复
原signal handlers。cleanup/reap/absence任一步不确定时只保留incomplete ledger、禁止发布 F6 result，并路由人工reconciliation；signal
终态在cleanup完成后重放原signal/exit。二次signal只触发幂等KILL/reap，不可绕过absence gate。正常完成也必须主动执行本序列，不能等待
Collector自行退出或耗尽deadline。

禁止读取用户 home config、proxy、cloud
metadata、credential store、keychain 或环境 credential；task scratch、config、capture 与 synthetic sentinels 在终态前必须清除并证明
absent。artifact cache 若由后继授权保留，必须位于显式 task-owned path、内容寻址且记录为研究输入，不能成为全局安装。

## 初次独立审查与同切片修正

初次 exact plan review=`0 blocker / 2 major / 0 minor`，519-byte candidate manifest SHA-256=
`e3840576c64c6e1166ae60339626a0ffa734226664ef91a1a682cc65434d14b3`。两项 finding 是：(1) native artifact admission
failure 会在三次 run 前停止，却没有 F1-compatible T7 unknown closeout；(2) 长期运行 Collector 的正常/失败/信号/取消终态、
publication suppression 与 listener handoff/absence proof 不机械。初次 candidate 被拒绝，其 snapshot hash与findings保留在current detail。

corrected candidate 增加 immutable pre-execution outcome → no RunRecord/CandidateDisposition → F1 empty-candidate T7=`unknown` →
exact closeout 路径；并要求无释放窗口 inherited FD 或 kernel port-zero machine-readable endpoint gate，覆盖所有终态的统一
TERM/KILL/reap/socket absence/publication序列。同一 scope、families、artifact form和授权未扩大，剩余项目宏观步骤仍为3。

## Validation、independent review 与停止条件

本 readiness candidate 只做文档检查：四处 tuple/detail 唯一一致，链接存在，r24/F1/current route hashes未漂移，实际路径限于四个
ProjectControl 文件，UTF-8/LF/final-LF、regular-file/no-symlink、secret scan 与 `git diff --check` 通过；不得运行 F1 verifier、
Collector、listener 或技术测试。

一名未参与本修改者对 exact 四文件 snapshot 做 reliability/security/supply-chain/boundary review。只有 `0/0/0` 才将 readiness
置为 `accepted` 并授权后继单独规划第1项；review finding 只拒绝该 exact candidate。同 scope 的 plan-only factual correction 可在
本切片记录旧 snapshot hash/finding后形成新 exact candidate并重新审查，不增加宏观步骤；任何候选族、网络、artifact form、资源、
ownership、runtime 或授权边界变化必须停止并另行索引，不能借“修正”扩大 scope。

输入漂移、F1 family/pass rule变化、需要容器/提权/全局安装、真实 credential/production data、非loopback network、无法先于 export
执行 redaction/no-export、telemetry 参与权威写入、process/port/scratch cleanup 不可证明或审查非 `0/0/0` 时停止受影响后继工作。
未提交错误通过后续显式变更修正；已产生 immutable run 不改写，只能由新 identity supersede。无 Commit/push/PR/deploy/publish授权。

## Rollback 与剩余风险

本切片只有四个 ProjectControl 文本；未提交回滚只撤销本切片精确 diff，不能删除或覆盖用户其他工作。readiness acceptance 只证明
后继计划边界可派发，不证明 Collector artifact 可取得、安全、可运行或能通过 T7，也不改变 TF00=`blocked`。最大剩余风险是当前
Collector version/distribution/spec revision 尚未锁定；该缺口被推迟到第1项 artifact admission，闭合前禁止技术写入与执行。
## Corrected review 与 readiness 终态

corrected v2 exact plan review=`0 blocker / 0 major / 0 minor`；519-byte compact manifest SHA-256=
`248eb07b8ccdaeb861fb8857161bf17674c2cd8f1d2307c33ba5625202dc4923`。审查确认 v1 两项 Major 已闭合，r24/F1
映射、supply-chain fail-closed、fixture/reduction、authority separation、全终态 process/listener cleanup 与三段式授权均无 finding。

机械发布后 readiness=`accepted`，T7 仍为 `not-formed`，TF00 仍为 `blocked`。下一动作仅是另行索引 artifact admission＋
combined offline candidate 计划；当前不授权 artifact research/acquisition、network、technical write、Collector/listener/runtime、
container、install、BP05 或 commit。剩余 F6 内部动作3项，项目宏观步骤仍为3项。
