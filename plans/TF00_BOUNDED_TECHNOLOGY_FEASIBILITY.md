# TF00 受限技术可行性验证

## 状态

`in_progress`。BP04 已 `accepted`，current selected accepted BlueprintRevision 是
`veronica-blueprint-kernel-v1-revision-0024`。本轮只建立 TF00 readiness envelope；尚未创建或运行
实验 Harness、下载依赖/镜像、访问外部服务、发行 feasibility report，亦未授权 BP05 writer。

## 目标

在受限、可清理且不承载生产流量的环境中，对 accepted BP04 指定的 T1-T7 高风险技术假设进行可复现的
feasibility 验证。TF00 只回答列明候选在精确环境和输入下是否未被排除、被否决或仍未知，并向 BP05 提供
自包含的 non-authoritative feasibility report；它不拥有架构事实，不形成技术选型、Application 依赖锁、
Contract、Gate/Evidence、正式支持、兼容承诺或成熟度。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md) 与本计划。
- accepted r24 package：revision=`veronica-blueprint-kernel-v1-revision-0024`，Blueprint Digest=
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`，package-external authority=
  `veronica-repository-owner`，AcceptanceRecord identity=`acc91327-c65a-45dd-a99b-c8e9f7ce74d0`，record
  Digest=`sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。
- r24 `08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md` 与 `ADR-BP04-001-R1` 至
  `ADR-BP04-009-R1` 的 accepted T1-T7 假设、比较标准、失败/否决条件和 non-authority boundary。
- BP05 计划只作为 report consumer/停止边界的只读输入，不能反向改变 TF00 或 BP04 事实。
- `docs/REFERENCES.md` 仅提供候选入口，不构成选型、版本、许可证、安全、兼容或成熟度事实。每个实际
  使用的 package、image、SDK、service 或源码必须在对应执行单元重新核对官方来源并锁定精确版本/Digest，
  记录许可证、安全、供应链、升级/退出与清理；锁定只属于 TF00 实验重现，不是 Application dependency lock。

## Scope

### F0 readiness 与输入冻结

- 本单元 writable paths 恰为本计划、`plans/README.md`、`STATUS.md`、根 `README.md`、
  `docs/ROADMAP.md`与`plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md`。只索引 TF00、同步current
  r24/阶段状态和BP05等待条件并冻结F1-F7；其他路径只读。
- readiness 必须确认 branch/HEAD、三棵树、r24 strict accepted-consumption、T1-T7 与 BP05 consumption
  boundary、未来 exact writer allowlist、资源/网络/凭据/清理限制和每项停止条件。
- F0 不创建 `feasibility/`、不探测或安装依赖、不运行实验、不生成结果，不把 `in_progress` 推导为任何
  feasibility 结论。F0 exact candidate 需未参与修改者独立 review=`0/0/0` 后才能转入 F1。

### F1 reproducibility baseline

- future root 为 `feasibility/tf00/`；仅在 F0 review 闭合后创建。该目录明确为 non-authoritative research
  asset，不是 Blueprint、Contract、Application、Gate/Evidence 或 Module。
- 建立最小 runner、环境探针、固定 seed/clock/fault schedule、候选锁与清理检查。所有输出必须可从无
  `.git` export 理解；Git commit、路径或 history 不能成为报告 identity、输入或通过条件。
- 报告结果只允许 `pass`、`fail`、`unknown`：`pass` 表示列明候选在精确条件下未被该假设否决；`fail`
  表示命中 accepted BP04 否决条件；`unknown` 表示输入、环境、观测或可复现性不足。三者都不是平台 Gate。
- F1 只定义 harness-local protocol/fixture，不得把实验对象、私有 workflow history、数据库 row、trace/span、
  provider payload 或 sandbox handle提升为 Veronica identity或公共 Contract。
- F1-F7默认单元资源上限为6 logical CPU、12 GiB RAM、30 GiB可清理scratch、24个子进程、8个容器、2个VM、
  12个仅绑定loopback的动态端口，以及每个candidate run 90分钟。F1环境探针若证明宿主无法安全满足上限，
  必须向下收缩并记录；任何向上调整先停止并更新/审查计划。除经审查的官方source/package/image只读HTTPS
  下载外禁止公网访问；服务交互限loopback，不开放监听、不使用持久凭据或外部写入。

### F2 T1 与 T4：事务、Outbox/Inbox 与未知副作用

- T1 验证权威状态+Outbox 原子边界、发布响应丢失、重复发布、Inbox attempt/final receipt、payload Digest
  conflict 及 commit 前后崩溃窗口；证明 commit-before-crash/response-loss 从 final receipt 收敛且不重复
  side effect，crash-before-consumer-commit 才允许无 final receipt 的后继 attempt。
- T4 验证 `possibly_dispatched`/`unknown` 的 protected observation、等待、reconciliation 与唯一 CAS 后继；
  禁止用 blind retry、mutable receipt、telemetry 或外部系统私有状态假装平台收敛。
- 至少比较一个成熟关系事务候选与一个最小自定义 harness model；比较事务表达、故障注入、可观测性、
  运维/升级/退出和私有对象隔离，不产生采用 Decision。

### F3 T2 与 T3：durable execution 与 streaming lifecycle

- T2 覆盖长等待、timer、resume、cancel、crash、再次崩溃、migration、clock skew/jump、process pause、
  expiry/renew race；私有 workflow history 只能是实现细节，平台事实水位、LifecycleDecision、generation/
  CAS/Fencing 必须可独立验证。
- T3 覆盖 disconnect、user stop、provider/backend cancel、late usage、partial/final delivery、Backpressure 与
  resume；取消边界、晚到用量归属和重复副作用必须可判定。
- 至少比较一个成熟 durable-execution 候选与一个最小显式 state-machine harness；不将某候选的 API、ID、
  history 或 retry policy提升为 Blueprint事实。

### F4 T5：Provider replaceability

- 以两个 materially different provider implementations 消费同一最小 harness-local capability seam；二者
  必须在协议/状态模型或执行生命周期上实质不同，只换 endpoint、model name、配置或同 SDK wrapper 不成立。
- 比较私有对象隔离、错误/取消/streaming/usage 归一化、Credential/网络边界、替换工作量和退出成本。
- 默认使用本地或无凭据候选；若有效验证必须依赖外部凭据、付费配额或真实业务/生产流量，记录 `unknown`
  并停止该外部路径，不索取或写入凭据。

### F5 T6：Sandbox lifecycle

- 验证 Lease、generation/FencingToken、filesystem、network、Credential injection、destroy、reconnect、
  crash recovery、旧 Token 拒绝和清理可证明性。
- 至少比较两个隔离机制或一个成熟 sandbox 候选与一个最小本地 reference harness；若宿主缺少所需
  virtualization/container 能力或必须提权/修改全局安全配置，结果为 `unknown`，不得降低隔离要求。
- 实验只允许临时目录、loopback/显式拒绝的网络、synthetic credential 与可枚举子进程；结束时必须证明
  无残留进程、容器/VM、mount、socket、secret、网络规则或不可回收数据。

### F6 T7：vendor-neutral observability feasibility

- 只验证 execution/capability-wide propagation、correlation、long wait/resume/callback、sampling、BP03
  redaction/`no-export`、export failure isolation 与 Authoritative TechnicalUsage 的单向 usage projection。
- 至少覆盖一次模型形态调用和一种非模型 Capability 路径；可使用合成/local provider，不能让模型专有
  Prompt/token/role/offering 字段成为通用关联必填项。
- 比较开放标准路径与至少一个可替换 collector/backend 或 in-memory sink；任何 trace/span/telemetry ID、
  sampling/export 结果均不得成为授权、状态、用量、receipt或平台 identity。T7 不选择 OTel/Langfuse 或
  其他 backend，也不证明正式 async/observability support。

### F7 report 与 closeout

- 形成 `feasibility/tf00/REPORT.md` 及最小必要的锁、fixture、runner 和 machine-readable result attachments。
  报告必须自包含绑定 r24 tuple、T1-T7 原始假设、精确候选版本/Digest、环境、seed/fault schedule、预期与
  实际观测、结果、偏差、清理、剩余风险和重现入口；不得依赖 Git provenance 才能理解。
- 每项 T1-T7 必须有且仅有一个 current `pass|fail|unknown` 结论并保留原始逐次运行记录；不得以多数票、
  聚合分数或 `not_applicable` 掩盖 fail/unknown。重跑若改变结论，必须显式追加 superseding run 与原因。
- report identity/Digest 只保证 report 内容完整性，不形成 trust anchor、GateSubject、EvidenceBundle/
  EvidenceManifest 或 maturity。独立 reviewer 对 exact immutable report candidate 做可靠性、安全、供应链和
  边界审查；finding、fail、unknown 与 input drift 必须 fail closed。
- 全部 T1-T7 为 `pass` 且无未关闭 finding 时，TF00 可 `accepted` 并只允许 BP05 readiness；任何 `fail`
  路由到精确 BP00-BP04 owner 的新 revision，任何 `unknown` 保持 BP05 blocked，除非 accepted upstream 明确
  判定该假设对 Kernel v1 不适用。

## Non-goals

- 不选择 PostgreSQL、Temporal、Redis、Object Storage、OpenTelemetry、Langfuse、Sandbox engine、Provider、
  Agent framework 或其他 Application 技术，不形成 AL00/依赖锁/采购或部署承诺。
- 不创建或修改 Blueprint、ADR、Contract、Application、Module、GateDefinition、GateResult、Evidence、
  Witness、Kernel Freeze、Evaluation、Deployment 或 Production 资产。
- 不使用生产数据、生产流量、真实用户内容、持久凭据、公开 endpoint 或不可回收外部副作用。
- 不以 benchmark 分数证明架构正确性，不把实验成功外推到未测试环境、容量、版本、Provider或故障模型。

## 所有权边界

- F0 exact writer：本计划、`plans/README.md`、`STATUS.md`、根 `README.md`、`docs/ROADMAP.md`、
  `plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md`。
- F1-F7 future writer：仅本计划届时冻结的 `feasibility/tf00/**` exact子集，以及每个单元完成后必要的
  本计划、计划索引和状态同步；同一时刻只有一个 writer，单元开始前临时锁定未漂移 HEAD。
- `spec/**`、`modules/**`、BP05 Blueprint paths、accepted r24 package/record/helper、historical packages与
  其他计划全部只读。执行中若需要扩大路径，立即停止并先更新/审查本计划。
- local commit 只承担 Repository provenance，不代表允许 push。未经 owner 明确授权，不执行 push、PR、
  部署、外部发布、外部服务写入或付费操作。

## 验证

- 每单元至少执行 branch/HEAD/三棵树、exact allowlist、`git diff --check`、`git show --check`、本地链接、
  UTF-8/LF/final-LF、regular-file/symlink、secret scan、进程/端口/临时资源清理和变更相关测试。
- F0 复验 r24 current/no-Git strict accepted-consumption，确认五字段 tuple、46 ADR binding、record/canonical
  bytes和BP04/T1-T7输入无漂移；错误 tuple/bytes继续fail closed。
- 每个实验必须有 deterministic positive/negative/fault fixtures；至少重复三次，若结论或关键观测不稳定则
  标记 `unknown`，不得选择有利运行。时间/并发类用显式 seed/fault schedule，不以 wall-clock 偶然性通过。
- 候选实际使用前完成官方来源、精确版本/Digest、许可证、安全、供应链、升级/退出与本地缓存/镜像清理
  审查；无法闭合则停止该候选，不以下载成功替代审查。
- F7 对 exact immutable candidate 运行无 Git export重现、输入漂移、缺失/重复/额外/篡改结果、错误候选
  Digest、失败清理与 report Digest 负向检查，并由未参与修改者给出 `0/0/0`。

## 停止条件

- r24 tuple、canonical/ADR/record bytes或T1-T7 accepted语义漂移，或实验需要TF00反向定义/修补架构事实。
- 需要生产数据/流量、持久凭据、付费操作、公开写入、提权、修改宿主全局安全/网络配置或无法证明清理。
- 候选来源、版本/Digest、许可证、安全、供应链、升级/退出无法锁定，或必须把框架私有对象提升为平台事实。
- 任一假设命中accepted否决条件、结果不可复现、关键观测缺失、三次运行不一致或负向fixture未fail closed。
- 资源超过单元预先声明的 CPU、内存、磁盘、时间、端口、进程/容器/VM上限；不得为得到pass静默放宽。
- exact review非`0/0/0`、工作区漂移、超出allowlist、secret/残留资源未清零，或BP05/Contract/Application/
  Gate/Evidence/selection/maturity被提前启动。

## Rollback

F0提交前只撤销六条ProjectControl/稳定文档路径；提交后使用新的显式Commit。F1-F7所有实验资源必须有
单元级清理入口，tracked变更通过后继Commit回滚，不重写共享历史。若report已被BP05消费，修订使用新的
report identity与显式supersession，不修改已发行report或accepted r24。

## 偏差

- TF00位于BP04 accepted与BP05之间，是独立non-authoritative feasibility slice；它不是Blueprint阶段、
  Application spike、Gate/Evidence或选型阶段。
- `feasibility/tf00/`是待F0 review后才可创建的research asset root；目录位置不赋予authority。

## 剩余风险

- 本地受限环境不能证明生产规模、跨区域、真实Provider配额、长期运行或运维成熟度；pass只降低列明不确定性。
- T2/T5/T6可能因本机缺少durable service、第二实质Provider或隔离能力而得到`unknown`；不得用mock或同实现
  wrapper伪造pass。
- 实验依赖可能暴露许可证、安全、架构或资源缺口并要求更换候选；更换必须保留原结论并重新审查输入。
- 任何fail可能要求BP00-BP04精确owner形成distinct Blueprint/ADR successor，延后BP05。
