# TF00 受限技术可行性验证

## 状态

`in_progress`。BP04 已 `accepted`，current selected accepted BlueprintRevision 是
`veronica-blueprint-kernel-v1-revision-0024`。F1 reproducibility baseline已创建并通过current/no-Git验证与
最终独立`0/0/0`审查；它没有运行T1-T7、下载依赖/镜像、访问外部服务或形成feasibility disposition。
F2A corrected六路径已完成15项对抗测试、current/no-Git F1/F2A/r24验证和最终独立`0/0/0`审查，当前只
冻结F2B1 PostgreSQL acquisition/build dispatch。尚未初始化数据库、启动服务、运行T1/T4实验或发行report，
亦未授权BP05 writer。首次F0 exact
independent review=`0 blocker / 1 major / 0 minor`：多候选run outcome缺少到单一T项disposition的确定归约，
且upstream non-applicable例外与TF00 accepted条件不闭合；successor correction已闭合两层结果模型，corrected
exact review=`0 blocker / 0 major / 0 minor`。F1首次审查发现三个Major，第二次审查发现一个Major与一个
Minor；候选族/failure-code归约、端口endpoint、mature pass eligibility、T5双provider规则和严格host类型
均已fail closed，最终独立审查=`0 blocker / 0 major / 0 minor`。F1现已闭合。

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
- 每次运行形成immutable `RunOutcome=pass|fail|unknown`，每个候选在预声明runs完成后形成immutable
  `CandidateDisposition=pass|excluded|unknown`。candidate `pass`表示该候选在精确条件下未被对应假设否决；
  `excluded`只表示该候选命中列明失败条件；`unknown`表示该候选输入、环境、观测或可复现性不足。候选结果
  不直接成为T项结论，不以多数票归约，也不因另一候选通过而删除、覆盖或隐藏excluded/unknown记录。
- 每个T项另形成唯一`HypothesisDisposition=pass|fail|unknown`：`pass`要求至少一个满足该T项预声明资格的
  成熟候选完整通过全部mandatory positive/negative/fault fixtures，且required custom/reference comparison
  没有暴露私有对象反向成为Veronica authority；所有其他候选结果仍逐项可见。`fail`只在F1冻结矩阵中全部
  预声明的实质不同候选族和custom/reference boundary均直接重现同一accepted BP04否决条件、没有合格pass候选，且独立
  review确认问题属于该架构边界而非候选局限时成立。其余情况一律`unknown`。三种disposition都不是平台Gate。
- F1 只定义 harness-local protocol/fixture，不得把实验对象、私有 workflow history、数据库 row、trace/span、
  provider payload 或 sandbox handle提升为 Veronica identity或公共 Contract。
- F1-F7默认单元资源上限为6 logical CPU、12 GiB RAM、30 GiB可清理scratch、24个子进程、8个容器、2个VM、
  12个不同的loopback concrete-port endpoints，以及每个candidate run 90分钟。F1环境探针若证明宿主无法安全满足上限，
  必须向下收缩并记录；任何向上调整先停止并更新/审查计划。除经审查的官方source/package/image只读HTTPS
  下载外禁止公网访问；服务交互限loopback，不开放监听、不使用持久凭据或外部写入。

### Historical F1 dispatch envelope

- F1 dispatch前的ProjectControl writer恰为本计划、`plans/README.md`与`STATUS.md`；该历史envelope只记录
  F0 review链并冻结F1，且其三路径exact candidate在F1 writer开始前已通过独立`0/0/0`审查。
- F1 baseline writable paths曾精确冻结为：
  - `feasibility/tf00/README.md`
  - `feasibility/tf00/CANDIDATES.md`
  - `feasibility/tf00/environment_probe.py`
  - `feasibility/tf00/runner.py`
  - `feasibility/tf00/verify_baseline.py`
  - `feasibility/tf00/tests/test_baseline.py`
- F1只使用Python标准库。`environment_probe.py`只读取OS/architecture、Python、CPU/RAM/disk上限及可选
  container/VM/database/workflow/telemetry工具是否存在和版本输出，不启动service、不访问网络、不读取
  credential value。`CANDIDATES.md`可通过浏览器只读访问官方source/release/license/security入口并记录届时
  精确版本/Digest待锁项，但F1不下载package/image/source、不选择候选。
- `runner.py`只实现RunOutcome/CandidateDisposition/HypothesisDisposition的harness-local immutable data model、
  deterministic seed/fault schedule与归约前置校验；F1不得预造T1-T7结果。`verify_baseline.py`与tests必须覆盖
  missing/duplicate/extra/invalid result、隐藏excluded/unknown、多数票归约、candidate fail误触发T fail、
  non-applicable豁免、超资源/非loopback/credential value等fail-closed负向场景。
- F1完成条件是六路径exact candidate、环境探针与candidate research自包含、标准库tests/current+no-Git
  verification通过、无secret/残留进程/端口/资源，且独立review=`0/0/0`；这些条件现已闭合。F1没有形成
  任何T项disposition。

### F1 closeout 与 F2A dispatch envelope

- F1 exact六路径、23项标准库对抗测试、current/no-Git baseline verifier、r24 current/no-Git strict
  accepted-consumption、secret/文件类型/UTF-8/LF与无残留检查均通过；最终未参与修改者审查=`0/0/0`。
  F1只闭合可复现协议、环境观察、候选研究与归约前置校验，不形成任何T项结果或技术准入。
- 初次F2A dispatch的ProjectControl writer恰为本计划、`plans/README.md`与`STATUS.md`；该历史三路径
  candidate审查通过前，`feasibility/tf00/f2/**`确实不存在且只读。首次F2A随后写入五路径并命中下述停止
  条件；当前保留的五路径diff在corrected ProjectControl独立审查=`0/0/0`前保持冻结、只读且不得提交。
- F2A首次五路径写入证明F1 verifier会把合法`f2/`子目录当作extra file而失败；这使计划要求的F1 current-tree
  复验与任何后继单元不相容。该停止条件不改变F1已发行六文件或其历史验证，只要求收缩verifier的未来目录
  占有。F2A corrected writable paths恰为：
  - `feasibility/tf00/f2/README.md`
  - `feasibility/tf00/f2/LOCKS.md`
  - `feasibility/tf00/f2/reference_model.py`
  - `feasibility/tf00/f2/verify_preflight.py`
  - `feasibility/tf00/f2/tests/test_reference_model.py`
  - `feasibility/tf00/verify_baseline.py`
- `verify_baseline.py`唯一允许的修正是继续精确验证F1自身六个regular UTF-8/LF文件及其语义/测试，同时不
  枚举或解释已由独立indexed unit拥有的后继目录；不得放宽任一F1文件、secret、input binding、runner或
  对抗测试检查，不得让F2内容成为F1 pass输入。F2A verifier继续独立验证exact五个`f2/`文件。
- F2A只做无副作用preflight：绑定r24五字段tuple与F1 frozen T1/T4 family/pass rules；以官方primary source
  锁定PostgreSQL `18.6`候选的精确artifact identity、Digest、许可证、安全状态、构建/运行前置、升级/退出
  和逐项清理计划；建立标准库reference model及positive/negative/fault fixtures。只读官方HTTPS研究允许，
  但不得用shell下载artifact/source/image，不得安装、构建、启动PostgreSQL、创建数据库、绑定端口或生成run/
  candidate/hypothesis disposition。
- PostgreSQL artifact Digest或官方来源、安全、许可证、宿主兼容、构建/运行资源、清理/退出任一无法闭合，
  F2A立即停止并保持T1/T4未运行；不得改用未审查package、容器image或全局安装，不得为了pass扩大资源。
- F2A验证至少包含corrected exact六路径、F1与r24 current/no-Git复验、标准库tests、deterministic crash-window负向矩阵、
  锁与文档交叉检查、secret/regular-file/UTF-8/LF、无下载/进程/端口/数据库/临时资源，以及未参与修改者
  exact review=`0/0/0`。F2A闭合后必须先用新的三路径ProjectControl candidate冻结F2B下载/构建/执行路径；
  F2A本身不授权F2B网络或实验。
- F2A提交前只撤销上述六路径；提交后使用显式后继Commit回滚，不重写共享历史。输入或allowlist漂移先停止
  并更新本计划。剩余风险是本机没有PostgreSQL executable或已审查容器runtime，源码构建可能因toolchain、
  依赖、安全或资源边界不可行并使F2停在preflight，而不是降低验证标准。

### F2A closeout 与 F2B1 acquisition/build dispatch

- F2A最终exact corrected candidate为五个F2A文件加F1 verifier；15项标准库对抗测试、额外测试非输入、
  export-root/path-component symlink拒绝、current/no-Git F1/F2A/r24验证、official lock交叉检查与无副作用清理
  均通过，最终独立审查=`0/0/0`。F2A只证明preflight可复现，没有下载artifact或形成T1/T4 disposition。
- 当前ProjectControl writer恰为本计划、`plans/README.md`与`STATUS.md`，只记录F2A closeout并冻结F2B1；
  五个F2B1新路径在本三路径candidate独立审查=`0/0/0`前不存在且只读，既有F2A verifier保持只读。
- F2B1 writable paths恰为：
  - `feasibility/tf00/f2/EXECUTION_LOCK.md`
  - `feasibility/tf00/f2/acquire_build.py`
  - `feasibility/tf00/f2/BUILD_OBSERVATION.json`
  - `feasibility/tf00/f2/verify_build_unit.py`
  - `feasibility/tf00/f2/tests/test_acquire_build.py`
  - `feasibility/tf00/f2/verify_preflight.py`
- F2B1唯一网络副作用是从`https://ftp.postgresql.org/pub/source/v18.6/postgresql-18.6.tar.gz`读取官方artifact；
  下载前后必须绑定报告size=`29598283`和SHA-256=`983ee554ec53dbeb9b70797bef9fcf4e67e117e7e48ca1463cc80b3ff8e8ff3f`，
  禁止任何3xx/redirect，请求URL与最终response URL都必须逐字等于上述冻结URL；禁止proxy/credential/cookie、
  禁止未校验解包。archive member
  必须是regular file或directory，拒绝absolute/`..`/NUL/symlink/hardlink/device/FIFO及重复normalized path。
- 下载、source、build、install和logs全部位于脚本拥有的单一task-local temporary directory；构建以当前
  unprivileged user、最多6 jobs、30 GiB scratch和90分钟执行，prefix只在临时目录。只运行configure/make/
  task-local install及逐项`postgres --version`、`initdb --version`、`psql --version`观察；禁止以任何其他参数
  或无参数执行这三个binary，不得初始化cluster、启动server、创建database、绑定socket/port、访问公网
  registry、读取credential value或修改global package/security/network配置。
- F2B1必须在成功、下载失败、Digest/size mismatch、unsafe archive、configure/build/install失败和timeout
  全路径清理临时目录与child process；`BUILD_OBSERVATION.json`只记录精确input、工具/flags、版本输出、
  bounded resource与cleanup observation，不是RunOutcome/CandidateDisposition/HypothesisDisposition或准入。
- `verify_preflight.py`唯一允许修正是继续验证F2A自身五文件而不递归消费F2B1文件；不得放宽F2A文件、input、
  secret或15项测试。F2B1 verifier独立验证其五个新文件、observation schema/bytes和negative fixtures。
- F2B1完成需current/no-Git F1/F2A/F2B1/r24、exact六路径、official Digest复算、至少三次deterministic safe-
  archive/cleanup负向fixture、无secret/残留process/socket/temp artifact及独立review=`0/0/0`。任何官方版本/
  security drift、redirect、artifact mismatch、toolchain/资源/清理失败立即停止；不得换用Homebrew、容器image、
  global install或放宽flag。F2B1闭合后仍须新的三路径ProjectControl冻结F2B2数据库/端口/实验与结果路径。
- F2B1提交前只撤销上述六路径；提交后显式后继Commit回滚。其偏差是官方文档通常建议binary package，
  但当前无已审查macOS binary/runtime，因此只在临时目录构建官方source以验证候选可执行入口；这不形成
  Application dependency lock。剩余风险包括可选库缺失、macOS toolchain差异、构建时间和后续database
  fault injection仍可能使T1/T4保持unknown。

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
- 每项T1-T7必须有且仅有一个current `HypothesisDisposition`并保留immutable逐次run、candidate disposition与
  归约理由；不得以多数票、聚合分数或`not_applicable`掩盖excluded/unknown/fail。重跑不修改旧结果，只能
  显式追加run并在同一report identity发行前重算candidate/T disposition；report发行后使用新identity supersede。
- report identity/Digest 只保证 report 内容完整性，不形成 trust anchor、GateSubject、EvidenceBundle/
  EvidenceManifest 或 maturity。独立 reviewer 对 exact immutable report candidate 做可靠性、安全、供应链和
  边界审查；finding、T项fail/unknown与input drift必须fail closed，candidate `excluded`则完整保留并按归约规则处理。
- r24已把T1-T7全部列为当前适用输入；全部七项HypothesisDisposition=`pass`且无未关闭finding时，TF00才可
  `accepted`并只允许BP05 readiness。T项`fail`才路由到精确BP00-BP04 owner的新revision；单一candidate
  `excluded`只淘汰该候选。任一T项`unknown`保持TF00 `blocked`且BP05不得开始。若future accepted upstream
  改变适用性，属于r24 input drift，当前TF00立即停止并在新accepted input下重新索引，不能原报告内豁免。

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
- 任一T项满足上述`fail`归约、结果不可复现、关键观测缺失、三次运行不一致或负向fixture未fail closed。
  单一candidate `excluded`本身不触发Blueprint修订；在安全/清理边界仍闭合时继续预声明候选集比较并保留结果。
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
- 首次F0 review的Major由两层结果模型闭合：candidate淘汰不等于架构fail，T项pass不能隐藏其他candidate
  结果，T项fail需要预声明候选族/reference共同重现并独立确认；r24适用性漂移只能重启TF00，不能原报告豁免。
- F2A首次五路径dispatch暴露F1 verifier递归占有future root的ownership偏差；corrected dispatch只新增
  `feasibility/tf00/verify_baseline.py`，把F1验证收缩到F1自身六文件，同时保持F2A五文件由F2A verifier
  独立治理。该修正不改变其余五个F1文件、F1已闭合语义/结论或历史review事实，不把F2变成F1输入，
  也不授权F2B下载或执行。
- F2A首次exact review的四个Major由exact-test consumption、root-to-package symlink检查、严格CAS revision
  类型和实际immutable generated Outbox闭合；successor最终独立审查=`0/0/0`。这些修正仍只属于reference
  preflight，不构成T1/T4结果。

## 剩余风险

- 本地受限环境不能证明生产规模、跨区域、真实Provider配额、长期运行或运维成熟度；pass只降低列明不确定性。
- T2/T5/T6可能因本机缺少durable service、第二实质Provider或隔离能力而得到`unknown`；不得用mock或同实现
  wrapper伪造pass。
- 2026-08-25只读环境复查观察到Apple `container`已升级为`1.3.0` arm64；这移除了F1时本机`1.1.0`低于旧
  security floor的单点阻塞，但官方当前advisory、精确安装artifact/provenance、API兼容和清理仍须在F5/T6
  dispatch重新锁定，版本存在不等于T6准入或pass。
- 实验依赖可能暴露许可证、安全、架构或资源缺口并要求更换候选；更换必须保留原结论并重新审查输入。
- 任何T项fail可能要求BP00-BP04精确owner形成distinct Blueprint/ADR successor，延后BP05。
