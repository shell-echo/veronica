# TF00 受限技术可行性验证

## 状态

`blocked-reviewed-closeout`。T1/T4=`pass`，T2/T3/T5/T6/T7=`unknown`；F7报告与独立审查已闭合，TF00不再有剩余宏观步骤。五项 `unknown` 继续阻断 BP05，且没有 BP05 授权。BP04 已 `accepted`，current selected accepted BlueprintRevision 是
`veronica-blueprint-kernel-v1-revision-0024`。F1 reproducibility baseline已创建并通过current/no-Git验证与
最终独立`0/0/0`审查；它没有运行T1-T7、下载依赖/镜像、访问外部服务或形成feasibility disposition。
F2A corrected六路径已完成15项对抗测试、current/no-Git F1/F2A/r24验证和最终独立`0/0/0`审查。F2B1
acquisition/build 已完成21项对抗测试、真实官方source构建、current/no-Git验证和最终独立`0/0/0`审查。F2B2
已完成34项对抗测试、PostgreSQL 18.6临时cluster、T1/T4各三次真实run、current/no-Git验证与最终累计独立
`0/0/0`审查。F2B3已完成11项对抗测试、reference runs、F1 exact reduction、current/no-Git验证与独立
`0/0/0`审查；F2的T1/T4 HypothesisDisposition均为`pass`。F2已闭合；F3A六路径、28项对抗测试、current/
no-Git F1/F2/F3A/r24验证与最终独立`0/0/0`审查已闭合。F3B1五路径、34项对抗测试、7个精确artifact共
`80194803` bytes的受限acquisition/runtime/version inspection、current/no-Git F1/F2/F3A/F3B1/r24全链与
最终累计独立`0/0/0`审查也已闭合；观察到CLI `1.8.2`、embedded Server `1.31.2`、Python `3.14.7`与
Temporal SDK `1.31.0`，未启动service/worker、workflow或T2/T3，也未形成disposition/report。三路径 F3B2
ProjectControl dispatch 的初始 candidate `cff7b7e` 与后续 correction candidates 已完成修正；最终 successor
`dfe6869` 通过独立 `0 blocker / 0 major / 0 minor` review，ProjectControl 派发已接受。technical candidate
dispatch、provenance correction 与最终 technical candidate 均已通过独立 `0 blocker / 0 major / 0 minor`
review；四个 pre-smoke technical 文件与12项专项测试已闭合，`DEV_SERVER_OBSERVATION.json`保持缺失，service
smoke 已实际运行一次并以 acquisition network I/O 的 `[Errno 60] Operation timed out` 停止；没有 observation，
task-local lifecycle root、listener 与相关进程均已清零。唯一允许的 timeout observability recovery diagnostic retry
已把失败归因到 `temporalio-1.31.0-cp310-abi3-darwin-arm64` 的 locked download-transfer（initial host 为
`files.pythonhosted.org`）；随后 r4 successor 于 2026-08-30 在 owner 授权的单次 bounded smoke 中通过
pre-smoke verifier，但首个锁定 artifact `temporal-cli-1.8.2-darwin-arm64` 在 `github.com` 的
`download-transfer` 阶段失败；service/worker/workflow/T2/T3 未启动，observation 仍缺失，lifecycle root 与
caller scratch parent 已删除，`lsof` 未观察到 TCP listener，工作树无漂移。该失败仍只证明 acquisition transfer
边界，不能确定网络、远端、artifact 或架构原因；F3B2 现保持 blocked，不再授权 retry 或 F3B3，BP05 writer仍未授权。首次F0 exact
independent review=`0 blocker / 1 major / 0 minor`：多候选run outcome缺少到单一T项disposition的确定归约，
且upstream non-applicable例外与TF00 accepted条件不闭合；successor correction已闭合两层结果模型，corrected
exact review=`0 blocker / 0 major / 0 minor`。F1首次审查发现三个Major，第二次审查发现一个Major与一个
Minor；候选族/failure-code归约、端口endpoint、mature pass eligibility、T5双provider规则和严格host类型
均已fail closed，最终独立审查=`0 blocker / 0 major / 0 minor`。F1现已闭合。F4 controller bounded static
assessment的当前有效结果为`bounded-universe-inconclusive`；deeper evidence proposal审查失败且路线已关闭，不再重试
F3/F4。F5/T6 Sandbox lifecycle readiness candidate的独立exact review=`2 blocker / 4 major / 0 minor`；该
attempt已关闭，不授权technical write或bounded invocation，也不自动新增correction/successor。owner随后明确授权
新的四步T6路线；第1步 [T6 baseline successor](TF00_F5_T6_BASELINE_SUCCESSOR.md) 的独立计划审查为
`2 blocker / 0 major / 0 minor`，该route已关闭，未创建baseline files，仍不授权sandbox technical candidate或
bounded invocation。后续plan-review corrections保持blocked历史；owner授权的combined delivery已以独立
`0 blocker / 0 major / 0 minor` review接受`f5-t6-baseline-v1`，当前仍未创建或运行sandbox technical candidate。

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

### Historical F2A closeout 与 F2B1 acquisition/build dispatch

- F2A最终exact corrected candidate为五个F2A文件加F1 verifier；15项标准库对抗测试、额外测试非输入、
  export-root/path-component symlink拒绝、current/no-Git F1/F2A/r24验证、official lock交叉检查与无副作用清理
  均通过，最终独立审查=`0/0/0`。F2A只证明preflight可复现，没有下载artifact或形成T1/T4 disposition。
- 当时ProjectControl writer恰为本计划、`plans/README.md`与`STATUS.md`，只记录F2A closeout并冻结F2B1；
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
  global install或放宽flag。该envelope要求F2B1闭合后以新的三路径ProjectControl冻结F2B2数据库/端口/实验与
  结果路径；当前下节履行此要求。
- F2B1提交前只撤销上述六路径；提交后显式后继Commit回滚。其偏差是官方文档通常建议binary package，
  但当前无已审查macOS binary/runtime，因此只在临时目录构建官方source以验证候选可执行入口；这不形成
  Application dependency lock。剩余风险包括可选库缺失、macOS toolchain差异、构建时间和后续database
  fault injection仍可能使T1/T4保持unknown。

### F2B1 closeout 与 F2B2 database-run dispatch

- F2B1累计exact六路径已完成官方PostgreSQL 18.6 source size/SHA-256复算、非特权临时构建与三个逐命令
  exact version观察；最终运行耗时89秒、aggregate scratch peak=`264103770` bytes，cluster/database/server/
  listener均未创建。21项对抗测试、current/no-Git F1/F2A/F2B1/r24、secret/regular-file/UTF-8/LF与无残留
  process/socket/temp验证全部通过。首次独立审查=`0/4/0`；process-group全路径清理、前置root拒绝与统一
  5400秒/30GiB运行时强制、exact version输出和唯一allowlisted output修正后，最终审查=`0/0/0`。这些事实
  只证明精确source可安全获取/构建，不是T1/T4 RunOutcome、候选准入或Application dependency lock。
- 当时ProjectControl writer恰为本计划、`plans/README.md`与`STATUS.md`，只记录F2B1 closeout并冻结F2B2；
  下述六个F2B2新路径在本三路径candidate独立审查=`0/0/0`前不存在且只读，F1/F2A/F2B1全部保持只读。
- F2B2 writable paths恰为：
  - `feasibility/tf00/f2/DB_EXECUTION_LOCK.md`
  - `feasibility/tf00/f2/schema.sql`
  - `feasibility/tf00/f2/postgres_experiment.py`
  - `feasibility/tf00/f2/POSTGRES_OBSERVATION.json`
  - `feasibility/tf00/f2/verify_database_unit.py`
  - `feasibility/tf00/f2/tests/test_postgres_experiment.py`
- F2B2只读消费最终reviewed F2B1 downloader/safe extractor/process-group/scratch/deadline helpers与同一官方
  PostgreSQL 18.6 artifact lock；既有helper不在writer集合内且不得修改。每次execution在一个新
  task-local temporary directory重新下载、校验、构建并初始化一次临时cluster；禁止缓存、Homebrew、全局安装、
  container image、registry或其他artifact。全单元继续以当前非特权user、最多6 build jobs、12GiB内存配置
  上界、30GiB aggregate scratch、24个child processes和单一5400秒deadline执行。
- acquisition/build/cluster-init/server-readiness是F2B2 unit-level setup phase，不属于任一T1/T4 `RunRecord`
  resource measurement。`POSTGRES_OBSERVATION.json`必须在独立`setup`对象记录exact official URL、一次只读
  public HTTPS acquisition、size/SHA-256、build/initdb/server配置、setup资源观察与最终cleanup；不得把下载
  隐藏进`RunRecord`。official response关闭且artifact验证完成后，下载opener必须退出作用域；server readiness
  闭合后才允许开始六个run，run phase禁止任何public/loopback TCP/UDP访问，只允许既有task-local Unix socket。
- `initdb`只允许task-local data directory、synthetic owner、UTF-8、no-locale、local trust与host reject；
  `postgres`只允许该data directory、task-local Unix socket directory、`listen_addresses=''`、socket namespace
  port `65432`、`max_connections=8`、`shared_buffers=64MB`和`work_mem=4MB`。禁止TCP/public/loopback listener、
  host socket、真实credential、持久data、extension、replication、external side effect或业务数据。Python
  标准库PostgreSQL wire client只连该task-local Unix socket；除reviewed configure/make/install外，仅允许精确
  `initdb`与直接`postgres`server命令，以及只读process-group检查。server必须由writer持有独立process group，
  所有success/failure/timeout/interruption路径TERM后必要时KILL并证明PID、socket、data与temporary root清零。
- `schema.sql`只定义harness-local relation、key、unique/check/foreign-key与transaction fixture，不成为Veronica
  Contract或平台identity。每个T1与T4均以固定seed/index执行三次且每次运行全部mandatory positive/negative/
  fault fixtures，不按有利结果重试。T1覆盖source+Outbox atomic commit、crash-before-consumer-commit、
  commit-before-crash/response-loss、duplicate delivery、payload Digest conflict、receipt/successor/watermark/
  generated-Outbox同事务与exactly-once synthetic side-effect。T4覆盖`possibly_dispatched/unknown`禁止blind
  retry、exact external-idempotency条件、immutable protected observation、single-current exact CAS reconcile、
  stale/conflicting/multiply-current rejection与唯一successor。
- crash-before-commit与commit-before-response-loss由两个独立Unix-socket client session确定性实现：前者在
  transaction未COMMIT时断开并证明rollback，后者先同步事务前置状态、发送COMMIT后立即丢弃response，再从新
  session轮询唯一receipt/current successor；不得用sleep概率、修改server或伪造成功。每次运行输出F1 schema
  compatible immutable `RunRecord`与fixture observation Digest。固定seed=`20260825`、run_index=`0,1,2`、
  fault-schedule width=`6`、family=`postgresql`、candidate=`postgresql-18.6-source`，run identity分别为
  `t1-postgresql-000..002`与`t4-postgresql-000..002`；schedule必须由F1 `make_fault_schedule`重算且每个run仍
  执行全部mandatory fixtures。pass只能在全部fixture匹配exact row/count/value时形成；fail code仅允许
  `fixture-invariant-violation`，unknown code仅允许`database-execution-incomplete`或
  `server-protocol-uncertain`。每个RunRecord resources精确冻结`logical_cpu=6`、`memory_gib=12`、
  `scratch_gib=30`、`child_processes=24`、`containers=0`、`vms=0`、`run_minutes=90`、
  `credential_values_read=false`、`public_network_access=false`与`listener_endpoints=[]`；这些是run硬上限/实际
  网络事实，不覆盖setup download。Unix socket absolute task-local path、namespace port `65432`与no-TCP事实
  只进入独立fixture observation，不得塞入IP-only `listener_endpoints`或伪造`127.0.0.1:65432`。cleanup无法证明
  则停止且不得写伪造RunRecord。`POSTGRES_OBSERVATION.json`可以保留T1/T4逐次
  `RunOutcome=pass|fail|unknown`及failure code，但不得发行CandidateDisposition/HypothesisDisposition、选型、
  Gate/Evidence或maturity；F2B3才允许在独立ProjectControl后比较PostgreSQL与Python reference并归约。
- F2B2 verifier必须精确验证六个新文件、r24/F1 bindings、artifact/schema/command/resource/result schema、三次
  run identity/seed/fault schedule与observation Digest，并以不连接数据库的标准库负向fixture拒绝duplicate/extra/
  missing JSON、伪造pass、错误Digest、非task-local socket、TCP listener、宽auth、任意SQL/command/output、
  cleanup false和隐藏disposition；还必须拒绝RunRecord `public_network_access=true`、把setup download隐藏后
  伪写false、把Unix path写作host、非空IP endpoint或伪造loopback endpoint。完成条件是current/no-Git
  F1/F2A/F2B1/F2B2/r24、三次T1与三次T4实际运行
  全部自包含记录、`git diff --check`/`git show --check`、无secret/process/socket/temp与独立review=`0/0/0`。
- artifact/官方安全状态漂移、无法精确构建、server readiness/协议不确定、任一SQL fixture未确定性收敛、三次
  关键观测不一致、resource/cleanup越界或review finding立即停止；保留已证明且清理完成的fail/unknown run，
  不得为得到pass改schema、重跑有利seed、放宽auth/network/resource或隐藏结果。F2B2闭合后必须再以三路径
  ProjectControl冻结F2B3 comparison/reduction；F2B2提交前只撤销上述六路径，提交后显式后继Commit回滚。

### F2B2 closeout 与 F2B3 reference/comparison/reduction dispatch

- F2B2累计六路径已完成最终代码对应的真实PostgreSQL 18.6执行：T1与T4各三个RunRecord全部`pass`，每次
  frozen fault schedule均实际驱动全部六阶段且与retained `execution_order`一致；最终运行耗时89秒，aggregate
  scratch peak=`305096255` bytes。T1证明immutable processing attempt、final receipt exact
  attempt/message/payload binding、crash attempt without final、retry/response-loss convergence、并发两个
  attempts只形成一个valid-bound final fact set、payload/Digest conflict与source/Outbox复合绑定；T4证明
  unknown保留、exact idempotency contract、immutable observation与single-current CAS reconciliation。
  socket创建/timeout/reset/broken-pipe及DataRow/ErrorResponse/CommandComplete/ReadyForQuery framing全部
  fail closed。34项对抗测试、current/no-Git F1/F2A/F2B1/F2B2/r24、secret/regular-file/UTF-8/LF与三项
  cleanup均通过；最终累计独立审查=`0 blocker / 0 major / 0 minor`。这些仍只是六个PostgreSQL RunOutcome，
  不是CandidateDisposition、HypothesisDisposition、technology selection或Application dependency lock。
- 当时ProjectControl writer恰为本计划、`plans/README.md`与`STATUS.md`，只记录F2B2 closeout并冻结F2B3。
  下述七个F2B3新路径在本三路径candidate独立审查=`0/0/0`前不存在且只读；F1、F2A、F2B1、F2B2与r24
  全部保持只读。
- F2B3 writable paths恰为：
  - `feasibility/tf00/f2/REDUCTION_LOCK.md`
  - `feasibility/tf00/f2/reference_experiment.py`
  - `feasibility/tf00/f2/REFERENCE_OBSERVATION.json`
  - `feasibility/tf00/f2/reduce_results.py`
  - `feasibility/tf00/f2/F2_RESULT.json`
  - `feasibility/tf00/f2/verify_reduction.py`
  - `feasibility/tf00/f2/tests/test_reduction.py`
- F2B3只读消费accepted r24 tuple、F1 `runner.py`/`CANDIDATES.md`、F2A `reference_model.py`与其tests、
  F2B2 `POSTGRES_OBSERVATION.json`及全部适用verifier。不得修改或包装旧RunRecord以改变outcome，不得重跑
  PostgreSQL、下载artifact、启动process/socket/database、访问网络或引入依赖。PostgreSQL CandidateRecord
  只能从通过F2B2 verifier的exact retained三次T1/T4 records构造。
- `reference_experiment.py`以family=`python-state-machine-reference`和candidate=
  `python-state-machine-reference-v1`对T1/T4各执行index `0..2`；seed=`20260825`、fault-schedule width=`6`，
  schedule必须实际驱动全部mandatory model fixtures。每个run只允许标准库、进程内synthetic facts、1 logical
  CPU、1 GiB memory/scratch、0 child/container/VM/listener、5分钟、无credential与network。它必须明确观察
  source+Outbox atomicity、attempt/final receipt、crash windows、duplicate/conflict/generated-Outbox、unknown
  dispatch、idempotency condition、protected observation与exact CAS；模型缺少可证明的mandatory boundary时
  必须形成closed `fail`或`unknown`，不得由reducer补造pass。
- `reduce_results.py`必须用F1 `CandidateRecord.disposition()`和`derive_hypothesis()`原样归约exact frozen matrix：
  T1/T4各恰有`postgresql`与`python-state-machine-reference`两个family；reference-only family不可满足mature
  pass eligibility。`reference_boundary_ok`只能在reference输出保持harness-normalized、未把Python object或
  PostgreSQL row/function提升为Veronica authority且输入/观测完整时为true；无法证明为null，直接重现accepted
  failure才可为false。F2B3允许发行T1/T4逐候选`CandidateDisposition`与唯一`HypothesisDisposition`，但不得
  发行其他T项、report、Gate/Evidence、selection、compatibility、maturity或BP05 authorization。
- `F2_RESULT.json`必须自包含绑定r24 tuple、F1 matrix、两个input observation Digests、每个candidate的exact
  三个run identity/outcome/failure code与derived disposition、reference-boundary判定、T1/T4唯一归约和理由。
  verifier必须closed-schema重算全部RunRecord/fixture/input/result Digests，拒绝missing/duplicate/extra、伪造
  pass、隐藏excluded/unknown、family/candidate substitution、错误run/schedule、手写disposition、private-object
  authority、其他T项/结果类型与Git依赖。tests至少覆盖tamper、partial matrix、reference unknown/fail、eligible
  mature pass、failure-code mismatch和unauthorized result。
- F2B3完成条件是reference三次T1/T4 run、deterministic repeat、current/no-Git F1/F2A/F2B1/F2B2/F2B3/r24、
  exact七路径、`git diff --check`/`git show --check`、无secret/process/socket/temp及独立review=`0/0/0`。
  任一输入漂移、reference fixture不完整、reducer与F1不一致、非closed disposition或review finding立即停止；
  不得为得到T-level pass修改F1/F2A/F2B2、隐藏candidate或硬编码结论。F2B3闭合后才可用新的三路径
  ProjectControl决定F2 closeout与下一实验单元。

### F2B3 closeout、F2 completion 与 F3 next-unit boundary

- F2B3七路径已完成deterministic reference execution与F1原样归约。Python reference在T1三次均以
  `receipt-attempt-binding-unobservable`形成`fail`，在T4三次均以
  `dispatch-protected-observation-unobservable`形成`fail`，两个CandidateDisposition均为`excluded`且保持
  可见；这两个candidate limitation不是accepted Blueprint failure。PostgreSQL retained T1/T4各三次均为
  `pass`，两个CandidateDisposition均为`pass`。exact frozen matrix、mature pass eligibility与normalized
  reference boundary经F1 `derive_hypothesis()`归约后，T1与T4唯一HypothesisDisposition均为`pass`。
- F2B3 11项对抗测试通过；F2目录累计81项测试通过。current/no-Git F1/F2A/F2B1/F2B2/F2B3/r24、raw
  observation/result Digests、deterministic regeneration、secret/regular-file/UTF-8/LF、无network/process/
  listener/credential/temp residue与独立review=`0 blocker / 0 major / 0 minor`全部闭合。F2_RESULT仍是
  non-authoritative feasibility result，不选择PostgreSQL、不提升Python/PostgreSQL私有对象、不形成Gate/
  Evidence、Application dependency lock、compatibility、maturity或BP05 authorization。
- 该F2B3 closeout的ProjectControl writer恰为本计划、`plans/README.md`与`STATUS.md`，只记录F2B3 closeout和F2完成。
  F1/F2全部tracked assets、r24、`spec/**`与`modules/**`保持只读。F2不再有writer；后续发现使用显式后继
  ProjectControl/Commit，不改写retained runs或result。
- TF00继续为`in_progress`；该closeout当时选择的下一实验单元是F3 T2/T3 durable execution与streaming lifecycle。
  本closeout只选择下一单元，不dispatch任何F3路径、candidate、download、server、workflow run、socket/port
  或外部操作。F3开始前必须以新的三路径ProjectControl比较适用成熟durable-execution候选与custom/reference
  方案，锁定exact family/candidate/version/Digest/license/security/supply-chain、路径、资源、网络、process/
  service cleanup、RunRecord/result schema、验证与停止条件，并取得独立`0/0/0`审查。此前F2 pass不得外推为
  T2/T3、TF00 report或任何更高成熟度结论。

### F3A T2/T3 preflight dispatch envelope

- 2026-08-25只读复查确认宿主为macOS 26.6.2 arm64；仅有Python 3.9.6，`temporal`、Docker/Podman/
  Colima、Go与可用JRE均不存在。当前Temporal Python SDK 1.31.0要求Python `>=3.10`，因此不得在宿主
  Python内隐式降级SDK、全局安装runtime或借由package manager补依赖。旧SDK 1.18.0虽可消费Python 3.9，
  但已落后当前security/cancellation fixes，不作为F3候选或fallback。
- 适用成熟方案为官方Temporal CLI `v1.8.2`的Darwin arm64 release artifact；其exact source dependency为
  Temporal Server `v1.31.2`，官方dev server以SQLite提供测试/开发用完整Temporal Service。CLI artifact、
  embedded server、Python SDK `1.31.0`、task-local CPython `3.14.7+20260814`与SDK全部直接依赖必须以
  `artifacts.lock.json`冻结官方URL、size、SHA-256、license/source与用途；任何版本、Digest、dependency、
  advisory或Python ABI漂移立即停止。Python standalone只是隔离实验runtime供应链，不成为Application选择。
- F3A已完成，下述六个路径现保持只读；F1/F2全部tracked assets、accepted r24、`spec/**`、`modules/**`
  与BP05也保持只读：
  - `feasibility/tf00/f3/README.md`
  - `feasibility/tf00/f3/LOCKS.md`
  - `feasibility/tf00/f3/artifacts.lock.json`
  - `feasibility/tf00/f3/reference_model.py`
  - `feasibility/tf00/f3/verify_preflight.py`
  - `feasibility/tf00/f3/tests/test_reference_model.py`
- F3A标准库filesystem verifier与进程内deterministic reference model分别覆盖T2的
  immutable lifecycle decision、generation/fencing、wait/timer/resume/cancel/crash/re-crash、migration、
  clock skew/jump、process pause与expiry/renew race，以及T3的disconnect、user stop、provider/backend cancel、
  late usage ownership、partial/final delivery、Backpressure、resume cursor与duplicate-effect rejection；所有
  private workflow history/API/ID/retry policy只能作为候选私有对象，不能成为Veronica事实。F3A没有生成
  RunOutcome/CandidateDisposition/HypothesisDisposition或伪造Temporal observation。
- F3A没有下载、解包、安装、启动process/service/worker、创建SQLite、socket/listener/port/temp runtime、
  访问credential或写入六路径外。`verify_preflight.py`精确验证六个regular UTF-8/LF文件、r24五字段、
  F1 T2/T3 exact family/pass规则、artifact集合/URL/size/SHA/license、无secret/symlink/extra file、模型无
  disposition输出，并在收缩环境中运行全部对抗测试。28项测试、current/no-Git F1/F2/F3A/r24、
  `git diff --check`、secret与残留检查及最终累计独立review=`0 blocker / 0 major / 0 minor`均已闭合。
  审查中发现并闭合了F1/r24 helper未验证执行、timestamp-valid `.pyc`绕过和macOS全局pycache残留；最终
  verifier只编译执行已读取且Digest匹配的source bytes，恶意bytecode fixture限定在可证明清理的临时目录。

### F3B1 acquisition/runtime/version-inspection historical dispatch envelope and closeout

- F3B1 dispatch当时的ProjectControl writer恰为本计划、`plans/README.md`与`STATUS.md`。下述五个新路径在
  当时三路径exact candidate独立review=`0/0/0`前必须不存在且只读；F3A六路径、F1/F2全部tracked assets、
  accepted r24、`spec/**`、`modules/**`与BP05在该阶段保持只读：
  - `feasibility/tf00/f3/RUNTIME_LOCK.md`
  - `feasibility/tf00/f3/RUNTIME_OBSERVATION.json`
  - `feasibility/tf00/f3/acquire_runtime.py`
  - `feasibility/tf00/f3/verify_runtime_unit.py`
  - `feasibility/tf00/f3/tests/test_acquire_runtime.py`
- 当时首次F3B1三路径candidate的independent review=`0 blocker / 1 major / 0 minor`：它把redirect hosts、hop、
  acquisition deadline和archive数值上限留给同一F3B1 writer-owned lock，不能在首次真实副作用前形成精确
  authorization。该transport-corrected successor不修改五路径allowlist与阶段目标，只在ProjectControl中
  前置冻结下述transport、environment、deadline、archive与process caps；其review前不得dispatch。
- transport-corrected successor的independent review=`0 blocker / 0 major / 0 minor`。当时writer开始前的路径核对
  进一步发现：只读F3A verifier刻意要求F3目录恰为六文件，加入F3B1五路径后直接以完整current root调用必然
  fail closed；修改已闭合F3A或把后继文件伪装成F3A成员都不允许。该composability stop触发validation实质变化，
  所以该阶段尚未创建五路径、下载或执行artifact。composition successor当时只新增下述组合验证规则，不放宽
  F3A、transport/resource caps、五路径或阶段边界；该successor independent review非`0/0/0`时不得dispatch。
- `verify_runtime_unit.py`必须把F3A六路径作为immutable inputs并在执行任何F3B1 test、创建acquisition scratch或
  联网前逐项验证regular/no-symlink与以下SHA-256：`README.md=96c2bf722b2a815fdc01d953eb78e53317bc508704bd0c1e6c06dbdc52321c40`、
  `LOCKS.md=f31a9313b17d1f2a05e276107ea380e5d4124a24e35034e9d840eee7882384c7`、
  `artifacts.lock.json=8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c`、
  `reference_model.py=cf7ef58609936793bdb7d33d338725cbc1ba278ae15fea80442ace71025bf98b`、
  `verify_preflight.py=3e7a704fd5115aace69574da2562bb5d2118f58b5a8f28da3a23c96df79deb83`、
  `tests/test_reference_model.py=491f3346167a3c50693c33d71e6fb3ef4572f012282fc3ad79844ac010fb8e89`。
- F3B1 verifier随后只在verification-only `TemporaryDirectory`中构造无`.git`最小投影：原样复制F1六文件、
  accepted r24完整package和上述F3A六文件，不复制F2、F3B1、其他revision或任何额外路径；禁止symlink、hardlink、
  path loader与bytecode复用。它必须从已验证F3A verifier source bytes使用`compile(data)`/`exec`加载，并令其在
  该投影运行28项测试与F1/r24 strict consumption；失败时清理投影并在联网前停止。projection缺失/额外文件、
  任一Digest漂移、恶意`.pyc`、投影外路径引用或cleanup残留均由本地tests证明fail closed。
- 投影通过后，F3B1 verifier才检查完整current/no-Git tree恰为F3A六路径+F3B1五路径及`tests`目录、四个静态
  F3B1文件与observation的阶段状态、所有input bindings和下述transport/resource语义。完成条件中的
  “current/no-Git F3A”精确定义为从各自完整树构造并验证上述Digest-bound F3A-only投影；直接对包含F3B1的
  完整F3目录调用历史F3A verifier仍应拒绝extra files，该预期拒绝不是回归、也不得通过修改F3A消除。
- F3B1只消费F3A已验证的`artifacts.lock.json`、F1 exact T2/T3 family/pass规则与accepted r24 tuple。它只允许
  Python标准库downloader/extractor，加上从已验证task-local CPython调用其bundled `pip`。前置preflight必须在
  创建acquisition scratch或联网前证明effective UID非0、四个静态F3B1文件均为regular UTF-8/LF且observation尚不存在、
  F3目录没有allowlist外文件、F1/F3A/r24通过，且使用显式最小环境。敏感env只检查名称存在性、不读取值；
  任何root/sudo、credential/cookie配置、`HTTP_PROXY`/`HTTPS_PROXY`/`ALL_PROXY`/`NO_PROXY`、netrc/keychain访问、
  user/system site、pip config或继承的Python path均fail closed，不得以清空后继续掩盖调用环境漂移。
- 七个initial request必须逐字等于`artifacts.lock.json`的HTTPS URL，method=`GET`，port=443，无userinfo/fragment，
  headers只允许固定User-Agent与`Accept: application/octet-stream`。五个`files.pythonhosted.org` wheel URL必须
  直接返回200且禁止redirect。两个`github.com` URL只允许一次302：Temporal CLI只能转到HTTPS host
  `release-assets.githubusercontent.com`和path
  `/github-production-release-asset/559700601/6e8fa200-6b71-4e27-a1f3-970099d0bebb`；CPython只能转到同一host
  和path`/github-production-release-asset/162334160/c2675dbc-3ec0-418f-83f2-cb32f38f5a2a`。redirect target
  必须port=443、无userinfo/fragment，opaque signed query不得记录或再次解析为authority；final response必须
  200且不得再redirect。DNS/IP与query可变不形成兼容承诺，host/path/status/hop任一漂移立即停止并返回
  ProjectControl，不得由`RUNTIME_LOCK.md`扩大。每个响应header最多64 KiB、body bytes必须exact size，总下载
  bytes必须exact `80194803`，使用前逐项复算SHA-256；HTML替换、partial/extra bytes全部fail closed。
- 整个F3B1 wall deadline为1200秒；每次connect/read idle timeout为30秒、单artifact wall deadline为300秒、
  每个archive inspection/extraction为180秒、offline pip install为300秒、每个version probe为60秒。scratch
  root hard cap为2 GiB，最多1个并发child、12个累计child invocation、child process group最多8个process；
  超限、timeout或signal必须终止整个group、等待reap并清理后fail closed。child继承的open-file cap最多256、
  CPU time最多300秒、file-size cap 1 GiB；RSS达到4 GiB即终止。F3B1不得使用通用TF00较宽上限扩张这些值。
- archive检查必须在写入前拒绝absolute/parent traversal、NUL、重复normalized path、case-fold collision、
  device/FIFO/socket及逃逸root的symlink/hardlink target。每个archive最多20000 members、单个regular file
  最多512 MiB、单archive expanded bytes最多768 MiB、两个archive combined expanded bytes最多1 GiB；
  symlink chain最多8跳、不得成环且ultimate target必须是同archive中已声明的in-root regular/directory member，
  hardlink必须直接指向已声明的in-root regular member；link本身不计regular bytes。CLI和
  CPython分别解包到新建task-local目录；wheel保留verified bytes并以临时hash requirements、`--no-index`、
  `--no-deps`、`--require-hashes`、`--only-binary=:all:`离线安装到该runtime，不读取user/system site或pip config，
  不写Home、全局cache、keychain或仓库外持久路径。
- 唯一实际执行是已验证CLI的无服务版本命令，以及task-local Python的版本、`temporalio`/direct-dependency
  import/version与`pip check`。expected CLI=`1.8.2`、embedded Server=`1.31.2`、Python=`3.14.7`、SDK=`1.31.0`；
  private SDK/API对象不进入Veronica事实。F3B1不得启动Temporal dev server/worker、创建SQLite、socket、
  listener/port、运行workflow或T2/T3，也不得生成RunOutcome/CandidateDisposition/HypothesisDisposition。
- `RUNTIME_OBSERVATION.json`只记录一次受限acquisition的r24/F1/F3A bindings、宿主、artifact computed
  size/Digest、transport/extraction/install/version命令边界、退出码、归一化版本观察、清理与偏差；不记录
  artifact bytes、绝对临时路径、环境变量值、secret、选型或maturity。`RUNTIME_LOCK.md`只能逐字镜像本
  ProjectControl已冻结的transport、archive、process、deadline、resource、signal与cleanup边界，不得补充
  host或放宽数值；下载/runtime/site-packages全部在单一可枚举临时root中，
  每个child使用新process group与hard deadline，异常/信号后同样清理，完成后证明无child、listener、temp、
  global package/cache或credential残留。observation只能在全部version probes与cleanup证明通过后以exclusive
  atomic create写入；失败、timeout或partial run不得留下observation，重跑不得覆盖既有observation。
- tests必须用本地合成archives/responses覆盖Digest/size/redirect/host/HTML替换、partial download、path traversal、
  symlink/hardlink escape、duplicate/case collision、archive bomb/resource cap、wheel set/requirements/version输出、
  timeout/child termination与cleanup负向矩阵；测试不得访问网络或执行下载制品。完成条件是一次真实official
  acquisition/version inspection、exact五路径、current/no-Git F1/F2/F3A/F3B1/r24、全部测试、
  `git diff --check`、regular-file/UTF-8/LF、secret、process/listener/global-install/cache/temp残留检查和累计
  independent `0/0/0`审查均通过。
- 停止条件包括：官方CLI source不再exact绑定Server 1.31.2，release/PyPI/artifact metadata或advisory漂移，
  Python standalone许可证/来源/ABI不能闭合，SDK dependency closure不能offline hash-required安装，archive
  不能安全解包，任何version probe需启动service/读取credential/写global state，清理无法证明，F1/F3A/r24
  验证漂移，五路径外需要修改，或独立review非`0/0/0`。提交前回滚只撤销三份ProjectControl；提交后使用
  显式后继Commit。F3B1命中停止条件时只撤销五个F3B1路径或保留可审查diff，不改F1/F2/F3A。
- F3B1现已闭合：五路径与34项测试通过；一次成功的受限inspection验证7个精确artifact、总下载
  `80194803` bytes、CLI `1.8.2`、embedded Server `1.31.2`、Python `3.14.7`、Temporal SDK `1.31.0`
  及完整离线distribution closure。observation证明7次受控child、process-group清零、listener snapshot不变、
  scratch删除与global state不变。current/no-Git F1/F2/F3A/F3B1/r24、文件/secret/残留检查及最终累计
  independent review=`0 blocker / 0 major / 0 minor`。这些事实只关闭runtime/version inspection，不形成
  RunOutcome、CandidateDisposition、HypothesisDisposition、technology selection、Gate/Evidence或maturity。
- F3B1闭合后仍需新的三路径ProjectControl决定F3B2 loopback dev-server execution与experiment seam；F3B2才可
  冻结headless/UI/news/HTTP/metrics关闭、SQLite绝对临时路径、process-group/deadline/signal/cleanup，但仍不得
  运行T2/T3。F3B3 只有在 F3B2 smoke/readiness/teardown 全部 `pass`、cleanup evidence 已记录、F3B2 closeout
  已经未参与修改者独立 `0/0/0` review，且 F3B3 自身 dispatch 也通过独立 `0/0/0` review 后，才可运行三次
  Temporal与reference experiments；F3B4才可比较/归约。任何阶段都不允许Homebrew、全局安装、public listener、
  外部service/credential、production配置或latest resolution。

### F3B2 loopback dev-server execution 与 experiment seam dispatch (2026-08-26)

- 本派发从已接受 RC00 closeout 后的干净 execution baseline `459da6e` 开始：branch=`main`，HEAD 与
  `origin/main` 的关系仅作 Git provenance，working/index/untracked 三棵树均须保持无漂移。当前 exact writer
  allowlist 只有 `STATUS.md`、`plans/README.md` 与本计划，用于同步派发、验证、停止条件和后续 closeout；本候选
  不创建或修改 `feasibility/tf00/f3/**`、accepted r24、F1-F3B1 或任何 Blueprint/Contract/Application/BP05
  路径。该候选独立审查返回 `0 blocker / 0 major / 0 minor` 前，不得启动 service、worker、workflow、T2/T3、
  socket/listener、网络请求或其他外部副作用。
- 只读输入精确绑定 accepted r24 五字段 tuple：revision=`veronica-blueprint-kernel-v1-revision-0024`、
  Blueprint Digest=`sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`、authority=
  `veronica-repository-owner`、AcceptanceRecord identity=`acc91327-c65a-45dd-a99b-c8e9f7ce74d0`、record
  Digest=`sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`；以及已审查的 F1 T2/T3
  family/pass 规则、F3A 六路径、F3B1 五路径、F3A artifact lock Digest=
  `sha256:8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c` 与 F3B1 observation。任何
  bytes、Digest、版本、依赖或适用性漂移立即停止并返回 ProjectControl，不得在本候选内重绑或修复上游输入。
- 该 dispatch 只冻结后继技术候选必须满足的实验 seam，不发行技术文件路径。后继 writer 必须另行提交精确的
  `feasibility/tf00/f3/**` allowlist、lock、runner、fixtures、observation/result schema 与 verifier，并在该
  allowlist 经独立审查前保持这些路径不存在且只读；不得以本三路径审查代替技术候选审查。F3B2 技术候选只能
  消费上述 immutable inputs，不能修改或包装 F3A/F3B1 文件。
- Temporal 候选固定为已核验的 CLI `1.8.2`（embedded Server `1.31.2`）和 task-local Python `3.14.7` /
  Temporal SDK `1.31.0`。server execution 必须使用已锁定 CLI 的 development-server 入口并显式给出全部
  运行参数：绑定地址只允许 runner 明确分配的 `127.0.0.1`/`::1` task-local loopback（拒绝 wildcard 或 host
  bind），SQLite database filename 必须是 task-local temporary
  root 内的绝对路径；禁止相对路径、持久目录、home/global cache、真实 credential 或 production config。
  headless、UI、news、HTTP、metrics 及任何未列入 seam 的管理/观测 endpoint 必须关闭；若 CLI 不支持可验证的
  关闭语义，立即停止，不得依赖默认值或把端口藏入 observation。
- 服务、可选的 readiness client/worker 与 runner 必须由 writer 显式拥有 process-group。watchdog 使用覆盖
  启动、readiness、smoke、停止和 cleanup 的单一 monotonic absolute deadline，不得通过重置子阶段延长；超时、
  异常或中断时按 `SIGTERM` -> 有界等待 -> `SIGKILL`（必要时）终止并 reap 整个 group，随后证明 PID、SQLite
  文件、socket、listener 与 temporary root 均清零。所有资源继续受 F1/F3B1 已锁定上限约束，只允许进一步收缩，
  不得在技术 lock 中向上扩张。
- F3B2 的唯一可执行验证（须先满足两个明确的 pre-smoke gate：本 ProjectControl correction successor 独立
  `0/0/0` review，以及后继技术 candidate 的 exact allowlist/lock/runner/verifier 独立 `0/0/0` review）是启动/
  loopback readiness/受控 teardown smoke，用于证明
  上述 server、绝对 SQLite 路径、process-group、deadline、signal 与 cleanup seam；不得启动 workflow、worker
  task、activity、stream、timer、T2/T3 fixture 或形成任何 `RunOutcome`、`CandidateDisposition`、
  `HypothesisDisposition`、TF00 report 或 selection/maturity 结论。smoke/readiness/teardown/cleanup 未全部
  `pass` 时不得发行 F3B2 closeout，F3B3 不得派发或运行；smoke 全部 `pass` 且 cleanup evidence 已记录、F3B2
  closeout 独立 review 通过后，仍须 F3B3 自身 dispatch review 通过，才可按 F1 的 fixed seed/fault schedule
  对 `temporal-server` 与 `python-state-machine-reference` 各运行三次 T2/T3；F3B4 才能比较并用 F1 原样归约。
- 实验 seam 必须以 harness-local、可序列化且 vendor-neutral 的 lifecycle/streaming facts 交换；Temporal
  workflow history、workflow/run ID、retry policy、SDK private object、SQLite row 或 CLI output 只能作为
  candidate-private observation，不能进入 Veronica identity、平台状态、receipt、usage、Contract 或兼容承诺。
  reference harness 必须独立表达 T2 的 LifecycleDecision/generation/CAS/Fencing 与 T3 的取消、晚到用量、
  partial/final delivery、Backpressure、resume cursor 和 duplicate-effect 边界。
- F3B2 停止条件为：输入或 artifact/version/security drift；非 loopback bind 或残留 endpoint；UI/news/HTTP/
  metrics 无法关闭；SQLite 路径非绝对 task-local；deadline、process-group、signal 或 cleanup 无法证明；
  任一 pre-smoke gate 未通过时不得启动 smoke；smoke/readiness/teardown 任一不为 `pass` 或 cleanup evidence
  缺失时不得发行 F3B2 closeout；F3B2 closeout 未发行或未通过独立 review 时只阻断 F3B3 dispatch/run；
  需要新增未审查依赖、提权、Homebrew、全局安装、公网/外部 service/credential；技术路径超出后继 allowlist；
  任何 workflow/T2/T3 或结果/disposition 提前运行；current/no-Git/verifier/test 漂移；或独立 review 非
  `0 blocker / 0 major / 0 minor`。命中后保留可审查 diff，禁止以放宽边界或删除失败观测继续。
- 本派发候选的验证至少包括 branch/HEAD/三棵树、三路径 exact allowlist、`git diff --check`、regular UTF-8/LF
  与本地链接检查、secret/进程/端口/临时资源清零、以及 current/no-Git F1/F2/F3A/F3B1/r24 复验；这些检查
  只证明 ProjectControl 自包含，不证明 F3B2 技术可行或授权 BP05。未提交时只撤销三份 ProjectControl；提交后
  使用显式 successor Commit 回滚，不修改或重写已接受的 F1-F3B1、r24 或 RC00 内容。

### F3B2 ProjectControl correction successor (2026-08-26)

- 初始 candidate `cff7b7e` 相对 baseline `459da6e` 的独立 review 发现 `0 blocker / 1 major / 0 minor`：原
  条款允许技术候选 review 后直接进入 F3B2 smoke，并紧接 F3B3 T2/T3，但没有把 smoke/readiness/teardown
  成功、cleanup 证明和 F3B2 closeout review 明确冻结为 F3B3 的硬前置。该 finding 只属于 ProjectControl
  顺序，不改变任何 accepted Blueprint、F1-F3B1 artifact、r24 tuple 或技术候选内容；初始 candidate 保持
  immutable，不原位修复或重新发行。
- correction successor 从 immutable candidate `cff7b7e` 的三路径结果继续，allowlist 仍严格只有
  `STATUS.md`、`plans/README.md` 与本计划；不得创建、修改或删除 `feasibility/tf00/f3/**`、r24、F1-F3B1、
  Blueprint/Contract/Application/BP05 路径。successor 必须先通过独立 `0 blocker / 0 major / 0 minor` review；
  在该 review 前不得启动 service、worker、workflow、T2/T3、socket/listener、网络请求或其他外部副作用。
- correction 明确四级顺序 gate：第一，后继技术 candidate 的 exact allowlist、lock、runner、fixtures、
  observation/result schema 和 verifier 必须另行冻结并通过独立 `0/0/0` review；第二，只有该 review 通过后
  才能运行 F3B2 smoke，且 smoke 必须同时证明 server start、loopback readiness、显式关闭项、绝对 task-local
  SQLite、process-group ownership、single absolute deadline、受控 teardown 与全路径 cleanup，所有项均为
  `pass` 才能形成 F3B2 closeout 输入；第三，F3B2 closeout 只能在 smoke/readiness/teardown 全部成功、PID/
  SQLite/socket/listener/temporary-root 清零、无输入或工作树漂移并记录可复核 cleanup evidence 后发行，并须
  经未参与修改者独立 `0/0/0` review；第四，只有该 F3B2 closeout review 通过后，才能派发 F3B3 的三路径
  ProjectControl，且 F3B3 自身仍须独立 `0/0/0` review 后才可运行三次 Temporal/reference T2/T3 experiments。
- 任一 smoke/readiness/teardown/cleanup 项失败、超时、被中断、证据缺失或 review 非 `0/0/0`，均 fail closed：
  保留可审查的失败/未知 observation（若技术候选已授权并且其 schema允许），不得发行 F3B2 closeout，不得
  派发或启动 F3B3，也不得通过重置 deadline、放宽 loopback/SQLite/process 边界或删除失败记录继续。
- correction successor 的验证仍至少包括 branch/HEAD/三棵树、三路径 exact allowlist、`git diff --check`、
  regular UTF-8/LF、本地链接、secret/进程/端口/临时资源清零和 current/no-Git F1/F2/F3A/F3B1/r24 复验；
  这些检查只证明顺序与 ProjectControl 自包含，不授权技术 smoke。未提交时只撤销三份 ProjectControl；已提交
  candidate 使用显式 successor Commit 回滚，不修改或重写初始 candidate、F1-F3B1、r24 或 RC00。

### F3B2 ProjectControl second correction successor (2026-08-26)

- correction candidate `a03a670` 的第二轮独立 review 仍为 `0 blocker / 1 major / 0 minor`：新增 correction
  段落虽冻结了 smoke/readiness/teardown/cleanup 与 closeout gate，但前一段活动条款仍可被解释为 technical
  candidate review 后直接进入 F3B3，因此旧语句没有被 successor 直接 supersede。该 finding 只属于 ProjectControl
  活动语义；`a03a670` 保持 immutable，不原位修复、rebind 或重发行。
- second correction successor 从 `a03a670` 继续，仍只修改 `STATUS.md`、`plans/README.md` 与本计划；它直接把
  F3B1 closeout、F3B2 smoke 条款与 F3B2 stop conditions 改为引用 correction gate，并明确 smoke 全项 `pass`、
  cleanup evidence、F3B2 closeout 独立 `0/0/0` review 与 F3B3 自身 dispatch review 是不可跳过的活动前置。所有
  `feasibility/tf00/f3/**`、r24、F1-F3B1、Blueprint/Contract/Application/BP05 路径保持只读。
- second correction successor 独立 review 返回 `0/0/0` 前，仍不得启动 service、worker、workflow、T2/T3、
  socket/listener、网络请求或任何外部副作用；成功 review 也只修正 ProjectControl 顺序，不授权技术文件写入。
- second correction 的验证至少包括 exact 三路径 allowlist、`git diff --check`、regular UTF-8/LF、本地链接、
  secret/进程/端口/临时资源清零与 current/no-Git F1/F2/F3A/F3B1/r24 复验。任一 gate 或 review 未闭合即停止，
  保留 candidate 与 finding，使用显式 successor 回滚，不修改 `a03a670` 或任何已接受上游资产。

### F3B2 ProjectControl third correction successor (2026-08-26)

- successor candidate `712a5a5` 的第三轮独立 review 仍为 `0 blocker / 1 major / 0 minor`：虽然已增加四级
  顺序 gate，活动条款仍未把 correction gate 限定为 smoke 前置，且把尚未发行的 F3B2 closeout 写成 F3B2 stop
  condition，按字面会在 smoke 前永久 fail closed。该 finding 只属于 ProjectControl 语义；`712a5a5` 保持
  immutable，不原位修复、rebind 或重发行。
- third correction successor 从 `712a5a5` 继续，仍只修改 `STATUS.md`、`plans/README.md` 与本计划。它直接在
  活动条款中列出两个 pre-smoke gate（ProjectControl correction review 与 technical candidate review），并把
  closeout 缺失/未审查限定为 F3B3 dispatch/run 的前置，而非 smoke 的前置；所有 `feasibility/tf00/f3/**`、r24、
  F1-F3B1、Blueprint/Contract/Application/BP05 路径保持只读。
- third correction successor 独立 review 返回 `0/0/0` 前，仍不得启动 service、worker、workflow、T2/T3、
  socket/listener、网络请求或任何外部副作用；成功 review 只解除 ProjectControl 顺序 finding，不授权技术文件写入。
- third correction 的验证至少包括 exact 三路径 allowlist、`git diff --check`、regular UTF-8/LF、本地链接、
  secret/进程/端口/临时资源清零与 current/no-Git F1/F2/F3A/F3B1/r24 复验；任何 gate/review 未闭合即停止，
  保留 candidate 与 finding，使用显式 successor 回滚，不修改 `712a5a5` 或任何已接受上游资产。

### F3B2 ProjectControl closeout 与 technical candidate dispatch (2026-08-26)

- successor `dfe6869` 相对 `712a5a5` 的独立 review 为 `0 blocker / 0 major / 0 minor`；它修正了 smoke 前置与
  closeout 阶段语义。F3B2 ProjectControl dispatch 至此 accepted，但只授权以下 technical candidate 的
  ProjectControl 派发，不授权技术文件写入、artifact acquisition、service/worker/workflow、socket/listener、
  网络请求、smoke、T2/T3 或任何 disposition。
- 下一 technical candidate 的 exact writer allowlist 固定为以下五个新路径；在这组路径的独立 `0 blocker / 0 major /
  0 minor` review 前，路径必须不存在且保持只读：
  - `feasibility/tf00/f3/DEV_SERVER_EXECUTION_LOCK.md`
  - `feasibility/tf00/f3/execute_dev_server.py`
  - `feasibility/tf00/f3/DEV_SERVER_OBSERVATION.json`
  - `feasibility/tf00/f3/verify_dev_server_unit.py`
  - `feasibility/tf00/f3/tests/test_execute_dev_server.py`
- Technical candidate 只读消费 F3A 六路径、F3B1 五路径及其已验证 observation、F3A artifact lock 和 accepted r24
  五字段 tuple；不得修改、重写、重新解释或把 F3A/F3B1/r24 内容包装成新的 authority。由于 F3A/F3B1 verifier
  对各自 exact-directory 有意拒绝后继文件，`verify_dev_server_unit.py` 必须在验证任何技术文件前构造无 Git 的
  F3A-only/F3B1-static projection，证明上游 verifier 仍通过，再单独验证扩展后的五路径；不得放宽既有 verifier。
- `DEV_SERVER_EXECUTION_LOCK.md` 必须逐字冻结本计划的两个 pre-smoke gate、CLI `1.8.2`/embedded Server `1.31.2`、
  task-local Python `3.14.7`/SDK `1.31.0`、`127.0.0.1`/`::1` loopback-only bind、绝对 task-local SQLite filename、
  headless/UI/news/HTTP/metrics 关闭、process-group、single monotonic deadline、SIGTERM/SIGKILL/reap、资源上限、
  listener snapshot 与全路径 cleanup；不得增加 endpoint、依赖、权限、持久目录或放宽数值。
- `execute_dev_server.py` 只能在两个 pre-smoke gate 通过后获取/使用已锁定 runtime，并执行一次 deterministic
  start/readiness/teardown smoke；不得启动 workflow、worker task、activity、stream、timer、T2/T3 fixture，不得
  访问公网（除已审查 artifact acquisition 的明确 lock 范围）、读取 credential、写 global state，或创建持久
  SQLite/socket/listener。所有成功、失败、超时和信号路径必须终止并 reap process-group，证明 PID、SQLite、socket、
  listener 与 scratch root 清零。
- `DEV_SERVER_OBSERVATION.json` 只能在 smoke/readiness/teardown 全部 `pass`、cleanup evidence 完整且技术候选
  verifier 通过后以 exclusive atomic create 写入；它只能记录归一化版本、loopback/readiness、关闭项、deadline、
  process-group 与 cleanup facts，不得记录绝对临时路径、secret、私有 workflow history/ID、SQLite row、CLI 私有
  output、RunOutcome/CandidateDisposition/HypothesisDisposition、selection、report 或 maturity。失败/未知执行不得
  伪造 observation；不得覆盖既有 observation。
- `verify_dev_server_unit.py` 必须是标准库、无副作用、closed-schema verifier；tests 只能使用本地 synthetic fixtures
  覆盖路径/参数/关闭项、非 loopback、相对 SQLite、超时/信号/reap、残留资源、observation tamper、extra/missing
  fields、上游 projection 漂移和提前结果/disposition。它必须拒绝未通过 pre-smoke gate 的执行授权，并拒绝任何
  technical path 以外的写入。
- Technical candidate 的独立 review 返回 `0/0/0` 前不允许执行其 runner 或 tests 中的真实 artifact/service 副作用；
  review 通过后也只能形成 F3B2 smoke/closeout，仍须遵守已接受的 smoke pass、cleanup evidence、F3B2 closeout
  review 与 F3B3 dispatch review 四级顺序。该 dispatch 不预先定义 F3B3 文件或允许 T2/T3。
- Technical candidate dispatch 的验证至少包括 exact 五路径 allowlist、branch/HEAD/三棵树、`git diff --check`、
  regular UTF-8/LF、local-link/secret/残留检查、current/no-Git F1/F2/F3A/F3B1/r24 复验和上游 projection；命中
  scope/input/verifier drift 或 review 非 `0/0/0` 即停止，保留 immutable candidate 与 finding。未提交只撤销三份
  ProjectControl；已提交使用 successor Commit 回滚，不修改 `dfe6869` 或任何已接受上游资产。

### F3B2 technical candidate dispatch closeout (2026-08-26)

- technical candidate dispatch 相对已接受的 ProjectControl dispatch 的最终独立 review 为 `0 blocker / 0 major / 0 minor`。
  五个技术路径在 review 时均不存在，三路径 ProjectControl 差异、r24/F3A/F3B1 immutable bytes/Digests、no-Git
  reader chain、编码/链接/secret 与 protected-path 检查均通过；既有 F3A/F3B1 verifier 的 exact-directory 或
  受限 sandbox 行为未被修改。
- F3B2 technical candidate allowlist 现已冻结并可由后继 writer 创建；该 closeout 不等于技术文件已通过 review，
  也不授权 artifact acquisition、service/worker/workflow、socket/listener、网络请求、smoke、T2/T3 或任何
  disposition。writer 创建五路径后，必须以新的 immutable technical candidate 获得独立 `0/0/0` review，随后才可
  运行一次 F3B2 smoke，并继续满足 smoke pass、cleanup evidence、F3B2 closeout review 与 F3B3 dispatch review 的顺序。
- 五个路径当前仍不存在且保持只读；后继 writer 只可在该 exact allowlist 内写入。任何新增路径、上游 drift、
  review finding 或未授权副作用均停止并保留可审查 diff；回滚使用显式 successor，不修改已接受的 ProjectControl
  或上游资产。

### F3B2 technical candidate dispatch provenance correction (2026-08-26, pre-review)

- Independent review of the prior closeout found `0 blocker / 0 major / 1 minor`: the closeout copied exact Git
  Commit identifiers into tracked `STATUS.md`, `plans/README.md` and this active plan, although repository rules reserve
  that provenance for transient writer/reviewer context. The finding does not change the technical allowlist, accepted
  r24/F3A/F3B1 inputs, or the smoke sequence.
- This correction successor changes only those three ProjectControl records. It removes the newly introduced exact
  Commit identifiers while retaining self-contained semantic status, review outcomes, allowlist, and fail-closed
  ordering. No `feasibility/tf00/f3/**` technical path, upstream input, artifact, service, socket, network, or
  observation is created or modified.
- Until this correction receives an independent `0 blocker / 0 major / 0 minor` review, the technical candidate remains
  unauthorized and all five technical paths remain absent. Validation requires exact three-path scope, regular
  UTF-8/LF files, `git diff --check`, local-link and secret checks, and current/no-Git F1/F2/F3A/F3B1/r24 verification.

### F3B2 technical candidate dispatch provenance correction closeout (2026-08-26)

- The provenance correction received an independent `0 blocker / 0 major / 0 minor` review. The three ProjectControl
  records are now self-contained and contain no newly copied exact Commit provenance.
- The technical candidate dispatch is accepted for its exact five-path writer allowlist. The five technical paths remain
  absent until the technical candidate is created; its own independent `0 blocker / 0 major / 0 minor` review remains a
  precondition to any F3B2 smoke or other external side effect.

### F3B2 technical candidate closeout 与 runtime-handoff correction successor (2026-08-27)

- 后继 writer 已创建四个 pre-smoke technical 文件；第五个 allowlisted path
  `DEV_SERVER_OBSERVATION.json` 按 contract 在成功 smoke 前保持缺失。12项专项测试、current/no-Git technical
  verifier、F3A/F3B1 projection 与最终未参与修改者独立 `0 blocker / 0 major / 0 minor` review 已闭合；这些
  事实只证明 pre-smoke candidate，不证明 service、runtime cleanup、T2/T3 或任何 disposition。
- closeout 核对发现一个新的 ProjectControl 停止条件：immutable F3B1 acquisition 在 version inspection 后删除
  全部下载、CLI、Python 与独立 `site-packages` temporary root；F3B2 runner只接收caller提供的CLI、Python、
  runtime root和scratch parent，既不接收已验证SDK root，也不拥有获取到最终runtime删除的完整生命周期。
  现有runner还会在caller-owned runtime删除前发布observation，因此外部临时脚本即使能启动service，也不能证明
  runtime cleanup或形成可复现的F3B2 evidence。此前未成功启动service，也未创建observation。
- 当前 correction 的 exact writer allowlist 只有本计划、`plans/README.md` 与 `STATUS.md`。它只纠正当前事实并
  冻结后继技术修正；本三路径candidate独立 `0/0/0` review前，不得修改技术路径、获取artifact、启动service、
  创建socket/listener/SQLite或运行T2/T3。
- 后继 technical correction 的 exact writer allowlist 固定为：
  - `feasibility/tf00/f3/DEV_SERVER_EXECUTION_LOCK.md`
  - `feasibility/tf00/f3/execute_dev_server.py`
  - `feasibility/tf00/f3/verify_dev_server_unit.py`
  - `feasibility/tf00/f3/tests/test_execute_dev_server.py`
  `DEV_SERVER_OBSERVATION.json`继续只允许成功smoke的runner exclusive atomic create；F3A六路径、F3B1五路径、
  accepted r24与其verifier全部保持immutable、只读，不得为实现handoff修改或放宽。
- technical correction必须在任何network/service副作用前验证两个既有pre-smoke review gates和本三路径
  correction review；只读复用F3B1已审查的exact URL/Digest、downloader、safe extractor、offline hash install、
  version、process/resource与global-state helpers，不允许monkeypatch、外部临时脚本、cache、retry、package
  manager、global install或新增dependency。runtime acquisition使用F3B1既有1200秒absolute deadline；service
  smoke继续使用单一300秒monotonic absolute deadline，覆盖version/capability probes、start、readiness、stop与
  smoke scratch cleanup，不得按子阶段重置。
- 新入口必须在一个caller-owned、task-local且位于scratch parent下的runtime root内获取精确七artifact，保留
  F3B1验证后的task-local SDK root并显式传给Python probe；CLI、解析后的regular Python executable、SDK root与
  runtime root都须fail-closed验证位于同一root。service smoke只允许现有loopback/SQLite/headless边界。
- observation publication必须延迟到service process-group、SQLite/socket/listener、smoke scratch以及caller-owned
  acquisition/runtime root全部清零，并再次证明global state与listener snapshot未漂移之后；任一下载、安装、
  probe、signal、timeout、service、teardown、runtime删除、publication或最终verifier失败，均不得留下observation。
  observation cleanup schema必须显式记录runtime root已删除，不得用既有temporary-root字段暗示未证明事实。
- technical correction至少新增synthetic tests覆盖：gate-before-network、SDK root逃逸/符号链接、解析后的Python
  regular-file要求、acquisition failure、service failure、signal/timeout、runtime cleanup failure、publish-before-
  cleanup拒绝、observation schema tamper及全路径无observation；并复验12项既有测试、current/no-Git verifier、
  F1/F2/F3A/F3B1/r24、regular UTF-8/LF、secret/残留与`git diff --check`。exact candidate必须取得未参与修改者
  独立`0/0/0` review后才可运行一次真实smoke；任何finding均停止并使用显式successor修正。

### F3B2 runtime-handoff ProjectControl correction successor (2026-08-27)

- 首个runtime-handoff三路径candidate的独立review为`0 blocker / 1 major / 0 minor`。唯一Major是外层资源与
  时限边界未闭合：独立1200秒acquisition和300秒service deadline均未覆盖caller-owned runtime删除、post-cleanup
  global/listener复核、final verifier与publication rollback；同时retained runtime/downloads与smoke scratch并存
  时若各自检查2 GiB，会实质放宽冻结的2 GiB total scratch上限。首个candidate保持immutable，不原位修复。
- distinct successor仍只修改本计划、`plans/README.md`与`STATUS.md`。后继技术修正必须从任何scratch/network
  side effect之前建立单一1560秒monotonic outer lifecycle deadline，覆盖acquisition、service smoke、runtime与
  smoke-root删除、post-cleanup global/listener复核、final no-side-effect verifier、exclusive publication及其rollback。
  acquisition继续至多使用从同一outer origin起算的前1200秒；service smoke继续至多300秒，但其deadline必须
  同时受`outer deadline - 60 seconds`约束，为正常runtime删除、复核、verifier和publication保留至少60秒，
  不得重置或串联成无界阶段。
- 正常路径的全部删除、复核、verifier、publication和rollback必须在1560秒outer deadline内完成。异常、信号或
  outer deadline命中后只允许一个共享30秒emergency cleanup window，用于终止/reap仍存process group并删除
  acquisition/runtime与smoke roots；该window不得启动新probe、verifier、publication、retry或service。30秒后
  仍有PID、listener、SQLite/socket、runtime/scratch或publication residue即fail closed并不得创建/保留observation。
- 后继入口必须在caller提供的task-local scratch parent下创建单一专用lifecycle root；downloads、解包的CLI/
  Python、SDK root、acquisition temporaries、service SQLite/socket与smoke scratch全部只能位于该root。runner必须
  从acquisition开始到lifecycle root最终删除前持续按同一root计算regular-file aggregate bytes，峰值合计硬上限
  为2 GiB；不得分别给runtime与smoke scratch各2 GiB，也不得漏计retained downloads、sidecars或安装输出。
  caller scratch parent的其他内容不得计入或成为该unit输入，lifecycle root name必须exclusive且全路径删除。
- 该successor其余allowlist、SDK root、resolved regular Python、gate-before-network、immutable F3A/F3B1/r24、
  loopback/SQLite/headless、signal、no-observation-on-failure与delayed publication要求保持不变。successor必须重新
  完成exact三路径scope、`git diff --check`、regular UTF-8/LF、current/no-Git F1/F2/F3A/F3B1/F3B2/r24及未参与
  修改者独立`0/0/0` review；通过前不得写technical correction、获取artifact或启动service。

### F3B2 runtime-handoff ProjectControl closeout 与 technical correction dispatch (2026-08-27)

- distinct ProjectControl successor已完整闭合首轮外层deadline/cleanup与2 GiB aggregate scratch Major，其独立
  review=`0 blocker / 0 major / 0 minor`。该review只接受runtime-handoff的ProjectControl输入，不证明技术实现、
  artifact、service或cleanup evidence。
- 本closeout仍只写本计划、`plans/README.md`与`STATUS.md`，并派发前节冻结的四路径technical correction；
  `DEV_SERVER_OBSERVATION.json`继续保持缺失，F3A/F3B1/r24、F1/F2及所有其他路径保持immutable、只读。
- closeout candidate自身必须通过未参与修改者独立`0/0/0` review，才授权四路径writer实施前节完整要求。writer
  从review后未漂移的HEAD锁定transient execution baseline；技术实现期间不得修改三份ProjectControl、获取
  artifact、启动service或写observation。四路径candidate完成current/no-Git verifier与synthetic tests并取得
  独立`0/0/0` review后，才可按既有gate运行一次真实smoke。
- closeout验证至少包括exact三路径scope、`git diff --check`、regular UTF-8/LF、current/no-Git
  F1/F2/F3A/F3B1/F3B2/r24、observation缺失、无secret与残留。review非`0/0/0`即停止并使用distinct successor；
  不得把ProjectControl review外推为技术、feasibility、Gate/Evidence、selection或maturity结论。

### F3B2 timeout observability recovery outcome (2026-08-27)

- F3B2 在既有 review gates 通过后进行了一次实际 smoke，并在通过 pre-smoke verifier 后以
  `[Errno 60] Operation timed out` 失败。`DEV_SERVER_OBSERVATION.json` 保持缺失，task-local lifecycle root、
  loopback listener 与相关进程均经 cleanup 核对清零。
- 该裸 I/O error 只能由 current runner 的 locked acquisition transfer 边界向上传播；它不能确定具体 artifact 或
  transfer 子操作，也不证明公网、远端、Temporal 或架构问题。F3B2 closeout 未发行，F3B3 继续阻断。
- [timeout observability recovery](TF00_F3B2_TIMEOUT_OBSERVABILITY_RECOVERY.md) ProjectControl candidate 与四路径
  technical diagnostic candidate 均已通过 independent `0/0/0` review。唯一允许的 diagnostic retry 随后在
  `temporalio-1.31.0-cp310-abi3-darwin-arm64`、initial host `files.pythonhosted.org` 的
  `download-transfer` 阶段失败；原始 I/O error 仅保留为 exception cause。没有 observation，任务 lifecycle root
  与临时父目录已删除，7233 未监听，工作树无漂移。
- 该受控失败不能证明公网、远端、Temporal、本地网络或 Veronica 架构问题，也不构成 feasibility disposition、
  selection、Gate/Evidence 或 BP05 输入。retry 已用尽；F3B2 保持 blocked，F3B3 不得派发或运行。后继调查只能由新的
  已索引、独立 review 的切片授权，不能修改 F3B1 helper、locked inputs、deadlines、limits、network boundary 或 retry policy。

### F3B2 transfer attribution capability assessment (2026-08-27, accepted)

- [transfer attribution capability assessment](TF00_F3B2_TRANSFER_ATTRIBUTION_CAPABILITY_ASSESSMENT.md) 已通过
  independent `0/0/0` review。它只读检查 current runner、immutable helper、execution lock 与既有 tests，结论是：
  现有边界无法可靠细分既有 `download-transfer` failure，不能把 helper 内部控制流或 timeout 归为连接、请求/响应、
  正文读取、DNS 或 TLS。
- assessment 不派发技术 writer，不授权 artifact acquisition、service、socket、scratch、retry、F3B3、worker/workflow、
  T2/T3、observation 或新 disposition/report。F3B2 保持 blocked；任何评估 helper 边界变更的后继技术调查都必须另建并
  独立 review 的切片，先明确安全、兼容、供应链、测试与重新执行成本。

### F3B1/F3B2 observability successor readiness (2026-08-27, accepted)

- [F3B1/F3B2 observability successor readiness](TF00_F3B1_F3B2_OBSERVABILITY_SUCCESSOR_READINESS.md) 已通过
  independent `0/0/0` review。它只读比较保持 blocked、outer-wrapper inference 与顺序 F3B1 successor -> F3B2
  successor 三条路径；前两条被当前可靠性或受限 transport 边界排除，后者是唯一未被排除的后继方向，但不是技术选型或
  实现授权。
- successor 目前仍 blocked：新的独立 ProjectControl 切片必须先冻结 runtime observation 对新 helper 的
  provenance/消费规则，以及 F3B1 static contract、verifier/test、是否重新 acquisition observation、F3B2 rebind 和
  阶段顺序。此前不得派发 helper/runner/verifier/test writer，也不授权 artifact acquisition、service、retry、F3B3、
  T2/T3 或新 disposition。

### F3B1 successor provenance and failure-phase contract readiness (2026-08-27, accepted)

- [F3B1 successor provenance/contract readiness](TF00_F3B1_SUCCESSOR_PROVENANCE_CONTRACT_READINESS.md) 已通过
  independent `0/0/0` review。它冻结 new helper、failure-phase contract 与 successor runtime observation 的同一
  digest-bound provenance：legacy observation 保持历史事实，新 observation 只能在独立授权的 complete F3B1 successor
  acquisition/inspection/cleanup/verification 后独占生成，新的 F3B2 successor 才能后续显式消费。
- F3B2 继续 blocked。后继必须从新的 F3B1 successor technical-design/dispatch 切片开始，先冻结有限脱敏 phase model、
  successor namespace、F3B1/F3B2 verifier bindings、测试矩阵、actual acquisition gate 与 rollback。此前 legacy F3B1/F3B2
  保持 immutable，不授权 writer、acquisition、retry、F3B3、T2/T3、service 或新 disposition。

### F3B1 successor technical design and dispatch (2026-08-28, accepted)

- 首轮 candidate 的 independent review 为 `0 blocker / 3 major / 0 minor`；当前 distinct correction
  修正 phase transition graph、observation 自身 digest anchor 与 post-run closeout gate。
- [F3B1 successor technical design and dispatch](TF00_F3B1_SUCCESSOR_TECHNICAL_DESIGN_DISPATCH.md) 只在
  ProjectControl 中冻结独立 `feasibility/tf00/f3b1_successor/` namespace、有限脱敏 phase/code contract、
  helper/contract/observation/verifier 的 digest-bound provenance、synthetic test matrix、一次性 actual
  acquisition gate 与 rollback。它不创建 successor technical files，不修改 legacy F3B1/F3B2、r24 或任何
  accepted input。
- 本候选的四路径 ProjectControl writer allowlist 恰为本计划、`plans/README.md`、本主计划与 `STATUS.md`。
  已通过未参与修改者独立 `0/0/0` review 并完成 ProjectControl closeout。现在才可按计划中列出的八路径派发后继
  technical candidate；该 dispatch 仍不等同于 actual acquisition 授权。F3B2 保持 blocked，legacy observation
  保持 immutable。

### F3B2 successor observation consumption (2026-08-28, in progress)

- [F3B2 successor observation consumption](TF00_F3B2_SUCCESSOR_CONSUMPTION.md) 已建立并索引为
  `TF00-F3B2S`，用于定义新的 F3B2 successor 如何显式消费 F3B1 r4 observation。r4 observation digest 为
  `sha256:ccc0f305ad16b883c1e8c7cd2ed9467d49ab231d1731fdd98889222df0156531`；它绑定同一 successor namespace
  的 helper、failure-phase contract、runtime lock、verifier、tests、artifact lock、版本事实与 cleanup proof。
- 计划冻结未来 `feasibility/tf00/f3b2_successor_r1/` 的隔离边界、r4 provenance/digest 重算、accepted r24
  tuple 与继承的 F3B2 loopback/headless/SQLite/process/cleanup envelope；legacy `feasibility/tf00/f3/`、
  r4 namespace 与所有 accepted upstream inputs 保持只读。
- 当前只进行 ProjectControl 计划写入与审查；尚未创建 technical candidate、获取 artifact、访问网络、启动
  service/worker/workflow、运行 smoke/T2/T3、生成 F3B2 observation/closeout 或派发 F3B3。计划独立 review、
  technical candidate review、一次 owner-authorized smoke 与 post-run closeout 仍是后续独立 gates；F3B2 继续
  `blocked`。

### F3B2 successor consumption ordering correction (2026-08-28, accepted)

- 首轮 `TF00-F3B2S` consumption plan 的独立 review 为 `0 blocker / 1 major / 0 minor`：
  `DEV_SERVER_OBSERVATION.json` 的 publication 被错误地放在 post-run closeout 之后，而 closeout 又要求审查
  该 observation，形成不可满足的循环。首轮 candidate 保持 immutable rejected history，不原位修改。
- [F3B2 successor consumption correction](TF00_F3B2_SUCCESSOR_CONSUMPTION_CORRECTION.md) 已建立并索引为
  `TF00-F3B2S-CORR`，只修正唯一顺序为 `smoke/cleanup/final verifier -> observation publication ->
  post-run closeout -> consumption`；r4 digest-bound binding、未来 technical namespace、F3B2 inherited
  envelope 与所有禁止项保持不变。
- correction candidate 已通过未参与修改者独立 `0 blocker / 0 major / 0 minor` review；首轮 `TF00-F3B2S`
  保持 immutable rejected history，当前不得原位修复、创建 technical candidate、获取 artifact、访问网络、
  启动 service/worker/workflow、运行 smoke/T2/T3、生成 observation/closeout 或派发 F3B3。
- 尽管 correction review 已通过，仍不得创建 `f3b2_successor_r1` technical candidate、获取 artifact、访问网络、
  启动 service/worker/workflow、运行 smoke/T2/T3、生成新的 observation/closeout 或派发 F3B3；这些动作仍需
  后继独立 dispatch、technical review 与 owner authorization，F3B2 继续 `blocked`。

### F3B2 successor technical candidate correction (2026-08-28, blocked)

- rejected r1 是 `f3b2_successor_r1` 的 immutable technical candidate；独立 review 为
  `0 blocker / 2 major / 0 minor`。两个 Major 分别是 publication commit 越过 1560 秒 outer deadline，
  以及 r24 AcceptanceRecord 只做五字段字符串计数、未调用权威 `verify_revision` 的 accepted-consumption。
- [F3B2 successor technical candidate correction](TF00_F3B2_SUCCESSOR_TECHNICAL_CANDIDATE_CORRECTION.md) 已建立并索引，
  将以 distinct `feasibility/tf00/f3b2_successor_r2/` 修复这两个 finding；r1、legacy F3B2、r4、F3A、r24 与
  其他 accepted inputs 保持 immutable read-only；r2 technical candidate 已在 plan review 通过后创建并冻结，
  其 rejected bytes 不再写入。
- correction plan 已通过独立 `0 blocker / 0 major / 0 minor` review，r2 technical candidate 的独立 review 为
  `0 blocker / 1 major / 0 minor`：failure/cleanup signal restoration 仍可越过 outer/emergency deadline；r2
  保持 immutable rejected history，不能原位修复或 retry。

### F3B2 successor signal-restoration deadline correction (2026-08-28, blocked)

- [F3B2 successor signal-restoration deadline correction](TF00_F3B2_SUCCESSOR_SIGNAL_DEADLINE_CORRECTION.md)
  将以 distinct `feasibility/tf00/f3b2_successor_r3/` 修复 signal restoration 的 outer/emergency deadline
  覆盖与 context ordering；r2、r1、legacy F3B2、r4、F3A、r24 与其他 accepted inputs 保持 immutable read-only。
- 新 plan 已通过独立 `0 blocker / 0 major / 0 minor` review，但 r3 technical candidate 的独立 review 为
  `0 blocker / 1 major / 0 minor`：outer alarm 后 emergency cleanup 可重开 30 秒 timer，越过 outer deadline；
  r3 保持 immutable rejected history，不能原位修复或 retry。

### F3B2 successor emergency deadline inheritance correction (2026-08-29, accepted)

- [F3B2 successor emergency deadline inheritance correction](TF00_F3B2_SUCCESSOR_EMERGENCY_DEADLINE_CORRECTION.md)
  将以 distinct `feasibility/tf00/f3b2_successor_r4/` 修复 emergency cleanup 对 parent outer deadline 的继承与
  nested-timer 夹紧；r3、r2、r1、legacy F3B2、r4 observation、F3A、r24 与其他 accepted inputs 保持 immutable read-only。
- 新 plan 与 r4 technical candidate 均已通过独立 `0 blocker / 0 major / 0 minor` review。83 项 offline tests、
  pre-smoke/no-Git verifier、内存编译、路径/secret/残留检查均通过；r4 observation 缺失。该 acceptance 只关闭
  parent/emergency deadline inheritance finding，不授权 artifact acquisition、network/service、smoke、retry、
  disposition 或 F3B3，F3B2 继续 blocked。
- technical-candidate closeout 时仍无新的 observation、artifact acquisition、network/service/worker/workflow、T2/T3、
  retry、disposition 或 F3B3；后续唯一 bounded smoke 的结果见下节，F3B2 继续 `blocked`。

### F3B2 successor r4 bounded smoke outcome (2026-08-30)

- 在四个 `0/0/0` pre-smoke gate 通过后，按 owner 授权执行了唯一一次 bounded smoke。r4 pre-smoke verifier
  通过；随后首个锁定 artifact `temporal-cli-1.8.2-darwin-arm64` 的 `download-transfer` 在 initial host
  `github.com` 失败。失败发生在 service 启动前，因此没有启动 service、worker、workflow、T2 或 T3，也没有生成
  `DEV_SERVER_OBSERVATION.json`。
- runner 的 fail-closed cleanup 已移除 task-local lifecycle root；caller 创建的空 scratch parent 也已删除。
  `lsof` 未观察到 TCP listener，工作树保持干净。macOS `pgrep` 因本机 `sysmond` 不可用，未作为独立进程枚举证据；
  service 路径未被调用且 runner 的 acquisition-child cleanup 已完成。
- 该结果不构成 F3B2 closeout、observation、disposition 或 F3B3 输入，也不能将 transfer 阶段归因到具体网络、
  远端、artifact 或系统原因。F3B2 继续 `blocked`；不得 retry、消费 observation、运行 T2/T3、形成 disposition/report
  或派发 F3B3。后续若要调查必须建立新的已索引 successor 并重新审查授权。

### F3B2 transfer-phase diagnostic successor (2026-08-30, accepted)

- [F3B2 transfer-phase diagnostic successor](TF00_F3B2_TRANSFER_DIAGNOSTIC_SUCCESSOR.md) 已建立并索引为
  `TF00-F3B2-TRANSFER-S`。它针对 r4 bounded smoke 在首个锁定 artifact、initial host `github.com` 的
  `download-transfer` 失败，只冻结后继 capability assessment 与 technical-dispatch 前置条件。
- 计划将只读比较新版本 immutable helper instrumentation、外部 transport proxy/interceptor 与离线
  fault-injection harness，评估 phase event 的脱敏、provenance、供应链、兼容、运维、退出和重新 acquisition
  成本；不预设任何候选可行，也不把比较提升为技术选型。
- 计划与 assessment 独立 review 均=`0 blocker / 0 major / 0 minor`；只读评估确认 accepted F3B1 r4 helper 已有可选脱敏
  `PhaseTrace`，但 r4 runner 未传入；当前比较 runner trace reuse、新 helper instrumentation、proxy/interceptor
  与离线 fault-injection harness。尚未修改现有 helper、lock、runner、verifier、observation 或 namespace，尚未访问
  网络、retry、创建 technical candidate、生成 observation、形成 disposition 或派发 F3B3。下一步须另建
  technical-dispatch 计划，并重新完成其独立 review。

### F3B2 transfer diagnostic technical dispatch (2026-08-30, accepted)

- [F3B2 transfer diagnostic technical dispatch](TF00_F3B2_TRANSFER_TECHNICAL_DISPATCH.md) 已建立并索引为
  `TF00-F3B2-TRANSFER-D`，只冻结独立 `feasibility/tf00/f3b2_transfer_diagnostic_r1/` namespace、现有
  F3B1 r4 helper `PhaseTrace` 复用、有限脱敏 failure-record schema、offline synthetic matrix、digest-bound
  provenance、一次性 diagnostic acquisition gate 与 post-run closeout 顺序。
- 本计划已通过 independent `0 blocker / 0 major / 0 minor` review并接受；dispatch closeout 当时要求在后继 technical
  candidate review 前不得创建或运行 candidate。随后 7 个静态 technical candidate 文件已创建并通过 8 项离线测试、
  内存编译与 pre-review verifier，当时等待独立 candidate review；后续 r1 review 与 r2-r4 corrections 见下一节。
  该阶段尚未修改既有 helper、r4 runner 或任何 locked input，尚未访问网络、retry、创建
  scratch、启动 service/worker/workflow、生成 failure record/observation、形成 disposition 或派发 F3B3。即使 candidate
  review 通过，也必须另行取得 owner authorization，且一次诊断运行只允许锁定 artifact acquisition，不启动
  service/worker/workflow/T2/T3。

### F3B2 transfer diagnostic technical candidate r1 review (2026-08-30, rejected)

- `feasibility/tf00/f3b2_transfer_diagnostic_r1/` 的 7 个静态文件已完成 10 项离线测试、内存编译、candidate verifier
  与路径/编码/残留检查；其独立 exact review 为 `0 blocker / 6 major / 0 minor`。
- 六项 Major 涉及全生命周期 deadline/signal、删除后的 listener/global 复核、task-local scratch 限制、accepted r24
  权威 verifier/`parse_record`、transfer-only phase scope，以及 verifier CLI 与完整负向测试矩阵。r1 保持 immutable
  rejected history，不原位修复、不运行 acquisition、不发布 failure record。
- 已建立 distinct [F3B2 transfer diagnostic technical correction](TF00_F3B2_TRANSFER_TECHNICAL_CORRECTION.md)，其
  ProjectControl independent review=`0 blocker / 0 major / 0 minor` 已闭合。`f3b2_transfer_diagnostic_r2/` 七个静态
  文件已冻结，23 项离线测试、内存编译、verifier CLI、exact-tree/no-Git 与 `git diff --check` 通过，但独立 candidate
  review=`0 blocker / 4 major / 0 minor`，涉及 handler restoration deadline、publication temporary ownership/rollback、
  emergency root ownership 与 locked ordinal upper bound；r2 保持 immutable rejected history。已建立新的
  [F3B2 transfer diagnostic technical correction successor r3](TF00_F3B2_TRANSFER_TECHNICAL_CORRECTION_R3.md)。r3 namespace 已创建并冻结 7 个静态文件；30 项离线测试、verifier CLI、内存编译、exact-tree/no-Git、文本边界、record absent 与 `git diff --check` 已通过，但独立 exact review=`0 blocker / 1 major / 0 minor`：normal cleanup 期间信号到达时使用过期 `interrupted_or_expired` 快照，未切换到 emergency cleanup，可能留下 lifecycle root。r3 保持 immutable rejected history，不得原位修复或运行。新的
  [F3B2 transfer diagnostic technical correction successor r4](TF00_F3B2_TRANSFER_TECHNICAL_CORRECTION_R4.md) 已建立并索引；其计划与 candidate 随后均通过 independent `0 blocker / 0 major / 0 minor` review。r4 namespace 已创建并冻结 7 个静态文件，34 项离线测试及静态验证已通过，r4 accepted 为静态 technical correction。该 acceptance 当时不授权 acquisition 或 F3B2 consumption；后续唯一 bounded invocation 的结果见下节。

### F3B2 transfer diagnostic r4 bounded acquisition outcome (2026-08-31)

- 在四个 exact `0/0/0` review gates、34 项离线测试、record-absence verifier、冻结 Digest 与 clean worktree
  pre-run checks 通过后，按单独 owner 授权执行了唯一一次 bounded transfer invocation。runner 以 exit code `2`
  fail closed；没有发布 `TRANSFER_FAILURE_RECORD.json`、observation 或 disposition。
- lifecycle child 已移除；caller scratch parent 为空且随后删除。scratch 路径无 open handle，受限进程检查未观察到
  关联 runner process，工作树保持干净。没有启动 service、worker、workflow、T2、T3 或 F3B3。
- record 缺失意味着没有 contract-valid phase/code 或可审查 attribution；不能从时长或 exit code 推断网络、远端、
  artifact、TLS、cleanup 或系统原因。record-specific post-run review 没有审查对象，不能声明通过。该一次性授权已
  耗尽，不得 retry；F3B2 继续 `blocked`，F3B3 仍未授权。

### F3B2 transfer diagnostic no-record exit successor (2026-08-31, accepted)

- [F3B2 transfer diagnostic no-record exit successor](TF00_F3B2_TRANSFER_NO_RECORD_EXIT_SUCCESSOR.md)
  已建立并索引为 `TF00-F3B2-TRANSFER-NORECORD-S`。当前只读 ProjectControl assessment 针对唯一 r4 invocation
  的 `exit code 2 + no record`：r4 process boundary 的 argument parsing，以及 `run()` 内的 preflight/
  acquisition-before-record/cleanup/signal restoration/post-cleanup proof/publication-rollback 等不同终止区域，
  都可能形成同一 exit code；现有 cleanup 与 residue checks 不能回溯确定内部类别。
- assessment 首选离线 deterministic branch/outcome matrix，并只把有限、脱敏、non-authoritative terminal-reason
  envelope 保留为候选方向；raw exception、OS tracing/debugger、proxy/interceptor、额外 network probe 与再次
  acquisition 均因泄露、稳定性、边界或授权问题被排除。不能安全分类的路径必须保留
  `unobservable_fail_closed`，不得以时长、exit code 或 cleanup 成功补造 attribution。
- 首轮 review 为 `0 blocker / 0 major / 1 minor`，corrected-plan re-review 已达到 exact `0 blocker / 0 major / 0 minor`；
  因此只读 ProjectControl assessment 已接受，但没有创建 technical writer、candidate namespace 或运行授权。r4 七个冻结
  文件、record/observation 缺失状态、accepted inputs 与 F3B2/F3B3 blocking 均保持不变；不得 retry、acquisition、service、
  T2/T3 或派发 F3B3。

- 首轮 independent plan review=`0 blocker / 0 major / 1 minor`：`run()` 的
  `install_signal_handlers()`/partial rollback 与进入主 `try/finally` 前的 signal boundary 未显式纳入 no-record
  matrix。该文字修正已加入 successor plan，并经同一独立 reviewer re-review=`0 blocker / 0 major / 0 minor`；本
  assessment 至此闭合。后继 technical dispatch、technical review、owner authorization 与运行仍须独立 gate，不得
  retry/acquisition/F3B3。

### F3B2 transfer no-record terminal-reason technical dispatch (2026-08-31, accepted)

- [F3B2 transfer no-record terminal-reason technical dispatch](TF00_F3B2_TRANSFER_NO_RECORD_TECHNICAL_DISPATCH.md)
  已建立并索引为 `TF00-F3B2-TRANSFER-NORECORD-D`，基于已接受的 no-record capability assessment 冻结独立
  `f3b2_transfer_diagnostic_norecord_r1/` namespace、exact envelope schema、7-artifact cardinality/order、`1560`
  秒 r4 deadline 与 source Digest、r24 authoritative verifier ordering、有限 terminal-region/code enum、offline
  synthetic matrix、digest-bound provenance 与 cleanup/proof/publication 顺序。首轮 independent plan review=`1
  blocker / 2 major / 0 minor`；修正后 independent exact re-review=`0 blocker / 0 major / 0 minor`，dispatch 计划已接受。
- dispatch 计划已通过独立 exact `0 blocker / 0 major / 0 minor` corrected plan review；r1 technical namespace 的 7 个
  static files、26 项 offline tests、pre-review verifier、内存编译与 marker-absence 检查通过。后继 candidate audit 发现
  signal handoff、verifier Digest、descriptor close、CLI interrupt、partial lifecycle、parent pin 与 replacement race 七项
  缺口；r1 保持 immutable rejected history，不得原位修复或运行。不修改 r4/helper/lock，不授权 retry/acquisition、网络、
  service、T2/T3、observation、disposition 或 F3B3；F3B2 继续 blocked。

### F3B2 transfer no-record successor r2 (2026-08-31, rejected immutable)

- [F3B2 transfer no-record successor r2](TF00_F3B2_TRANSFER_NO_RECORD_SIGNAL_ORDER_SUCCESSOR.md)
  已单独索引为 `TF00-F3B2-TRANSFER-NORECORD-CORR`。r1 candidate audit 暴露七项互相独立的本地边界缺口：
  signal mask 建立晚于 caller handler 恢复、candidate verifier 未以固定 Digest 锁定、descriptor close 错误被吞掉、
  CLI `KeyboardInterrupt` 未显式映射、lifecycle 创建失败可能残留 partial root、scratch parent 未在创建前以 fd pin、
  以及递归 cleanup 的 directory entry replacement race。新计划只修复这些 signal/provenance/ownership fail-closed
  边界；该 plan 已通过独立 exact `0 blocker / 0 major / 0 minor` review，r2 distinct namespace 的 7 个静态文件已冻结，
  37 项 offline tests、verifier CLI、内存编译、exact-tree/no-Git、marker absence 与 `git diff --check` 已通过；但
  immutable candidate audit 发现 publication deadline rollback、final unmask rollback 与 descriptor-close/tree-cleanup
  handoff 仍可能留下 residue，且 inherited offline matrix 证据不完整。r2 保持 rejected history，不得原位修复或运行。

### F3B2 transfer no-record publication and coverage successor r3 (2026-09-01, rejected immutable)

- [F3B2 transfer no-record publication and coverage successor r3](TF00_F3B2_TRANSFER_NO_RECORD_PUBLICATION_SUCCESSOR.md)
  已单独索引为 `TF00-F3B2-TRANSFER-NORECORD-PUB-CORR`。它针对 r2 audit 已确认的 marker/temp rollback deadline residue、
  final unmask rollback residue、descriptor close 后未重做 tree cleanup，以及 dispatch 要求的完整 offline matrix 覆盖缺口，
  保留 r2 已接受的 signal/provenance/ownership 边界并建立新的 `f3b2_transfer_diagnostic_norecord_r3` namespace。
  plan independent exact review=`0 blocker / 0 major / 0 minor`。r3 七文件 candidate 已冻结，60 项 offline tests、
  verifier CLI、内存编译、exact-tree/current/no-Git、marker/legacy/bytecode absence 与 `git diff --check` 已通过；
  immutable candidate exact review=`2 blocker / 2 major / 0 minor`：setup rollback 可由 raw `os.rmdir` 删除 replacement
  foreign directory；default Darwin publication 可在确认 removal unsupported 前链接有效 marker，随后 marker/temp rollback
  失败；signal latch 到 mask 建立之间仍有 delivered-signal 窗口；60 项测试没有覆盖完整 inherited matrix。r3 保持 immutable
  rejected history，不得原位修复或运行。

### F3B2 transfer no-record identity and publication successor r4 (2026-09-01, rejected immutable)

- [F3B2 transfer no-record identity and publication successor r4](TF00_F3B2_TRANSFER_NO_RECORD_IDENTITY_PUBLICATION_SUCCESSOR.md)
  已单独索引为 `TF00-F3B2-TRANSFER-NORECORD-ID-CORR`。它只修正 r3 review 已证明的四类缺口：在任何 candidate-owned
  filesystem object 前 side-effect-free gate regular-file/directory identity-preserving removal capability；所有 setup/normal/
  emergency/publication removal 禁止 raw pathname unlink/rmdir；publication 只允许 precommit validation + atomic last commit；
  signal mask 后重读 latch 并在 caller mask restoration 明确 handoff；逐项补齐 inherited matrix。默认 Darwin capability absent 时必须在 filesystem setup 前
  fail closed 且无 marker/temp。首轮 plan review=`2 blocker / 1 major / 0 minor`：post-link valid marker 无法失效、restored
  caller handler 下 post-unmask latch 不可实现，且 F3B1 exact matrix 写错。计划已在 candidate 创建前修正：所有 fallible
  obligations 前置，atomic no-replace publication 是最后操作；signal ownership 在 caller mask restoration 线性化；F3B1 六项
  Digest 逐项覆盖。当时等待 independent exact re-review；`0/0/0` 前不创建 r4 namespace，不授权网络、acquisition、retry、
  service、observation、disposition、report 或 F3B3。corrected-plan re-review=`1 blocker / 0 major / 1 minor`：accepted
  dispatch 仍要求 post-publication verification，且旧 summary wording 未同步；当时 r4 blocked，namespace absent。后继
  publication-order successor 现已 accepted=`0/0/0`，r4 已更新适用输入并完成 plan re-review。
  fresh r4 plan review=`0 blocker / 1 major / 0 minor`：新 successor 的 write/flush、pinned descriptor reread、same-inode
  byte drift、同一 raw-byte verifier 两次调用与 final commit proofs 未逐项进入 matrix；已在 candidate 创建前补齐，
  exact re-review=`0 blocker / 0 major / 0 minor`。七文件 static candidate 冻结后，82 项 offline tests 与静态验证通过。
  frozen-manifest independent pre-review=`1 blocker / 2 major / 0 minor`：lifecycle root 在 `mkdir` 后才取得 identity，
  可采纳 foreign replacement；test-only remove/publication adapter 不满足其声称验证的 identity/pinned-byte/
  atomic-no-replace contract；terminal partition、second-verifier false、r4 lock、r24 matrix 与 resource overflow 覆盖仍缺失。
  r4 immutable rejected；无 candidate Commit，不形成 formal acceptance review，且不授权 runtime。

### F3B2 transfer no-record ownership creation successor r5 (2026-09-01, blocked)

- [F3B2 transfer no-record ownership creation successor r5](TF00_F3B2_TRANSFER_NO_RECORD_OWNERSHIP_CREATION_SUCCESSOR.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-OWN-CORR`。它只处理 r4 pre-review 的 `1/2/0`：要求 capability 原子
  create-and-pin 并在 helper/use/cleanup 全区间保持 namespace identity；将 test-only adapter 明确限制为 runner protocol
  model、不得作为 Darwin primitive evidence；补齐 terminal、second-verifier false、r4 lock、r24 与 resource-overflow
  matrix。independent exact plan review=`0 blocker / 0 major / 0 minor`；七文件 frozen manifest、95/95 offline tests、
  verifier CLI、内存编译、exact-tree/current/no-Git、UTF-8/LF、absence 与 `git diff --check` 已闭合。formal exact-Commit
  review=`0 blocker / 1 major / 0 minor`：helper-no-trace 用例被 empty artifact-lock earlier gate 掩盖，unexpected
  `run()` result 未实际经过 `main()`。r5 immutable rejected；不授权 network/acquisition/retry/runtime/F3B3。

### F3B2 transfer no-record matrix completeness successor r6 (2026-09-01, blocked)

- [F3B2 transfer no-record matrix completeness successor r6](TF00_F3B2_TRANSFER_NO_RECORD_MATRIX_COMPLETENESS_SUCCESSOR.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-MATRIX-CORR`。它只修正 r5 formal review 的一个 Major：用 exact valid
  artifact lock 证明 helper `PhaseTrace` 缺失分支被实际到达并验证完整 route/output；让 unexpected `run()` result
  实际经过 `main()` 并断言 exit `2`/no output。independent exact plan review=`0/0/0`；ProjectControl 本地提交与
  clean-three-trees 检查后，七文件 frozen manifest、current/no-Git 96/96 tests、verifier CLI、编译、文本边界、
  exact-tree、absence 与 `git diff --check` 均通过；但 pre-Commit frozen-manifest audit=`0/1/0`：verifier 动态重算
  当前七文件 Digest，无 Git `README.md` 单文件漂移仍验证成功。r6 无 candidate Commit且 immutable rejected；不授权
  network/acquisition/retry/runtime/F3B3。

### F3B2 transfer no-record frozen-manifest authority successor r7 (2026-09-01, blocked)

- [F3B2 transfer no-record frozen-manifest authority successor r7](TF00_F3B2_TRANSFER_NO_RECORD_FROZEN_MANIFEST_AUTHORITY_SUCCESSOR.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-FREEZE-CORR`。它只处理 r6 frozen identity Major：以候选七文件之外、
  由 freeze/review context 提供 Digest 的 canonical manifest 终止信任链，并要求 verifier 载入前校验与完整 no-Git
  七文件逐一漂移/manifest 伪造负向矩阵。七文件+外部 manifest 与 recorded 103/103 static result 已冻结；此前 live
  reviews 均因目标漂移成为 `TARGET INVALID`，没有独立 formal r7 candidate verdict。后续 formal current-state
  review=`2/5/0` 独立确认 pre-load authority、same authenticated bytes 与 pathname traversal 风险，但不回填历史 verdict。
  r7 保持 frozen unaccepted evidence，无 candidate Commit，也不授权 network/acquisition/retry/runtime/F3B3。

### F3B2 transfer no-record pre-load authority successor r8 (2026-09-01, blocked)

- [F3B2 transfer no-record pre-load authority successor r8](TF00_F3B2_TRANSFER_NO_RECORD_PRELOAD_AUTHORITY_SUCCESSOR.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-PRELOAD-CORR`。它试图处理 r7 已独立确认的三类技术风险：建立候选之外、先于候选加载且
  由外部 review Digest 认证的 bootstrap；将同一 authenticated manifest bytes 与 pinned repository descriptor 传入
  verifier/runner；以逐段 `openat`/`O_NOFOLLOW`/`fstat` 排除 ancestor replacement。九技术路径在有效 plan review 与
  owner technical-writer authorization 均缺失时被并发 writer 创建；formal exact current-state review=`2/5/0`，r8
  immutable rejected，不得原位修复/测试/提交，也未授权任何 runtime/external action。

### F3B2 no-record review-provenance and rejected-asset consolidation (2026-09-02, accepted)

- [Review provenance and rejected-asset consolidation](TF00_F3B2_TRANSFER_NO_RECORD_REVIEW_PROVENANCE_REJECTED_ASSET_CONSOLIDATION.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-PC-CONSOLIDATE`。它只纠正不存在的 review provenance，并定义 r6-r8
  24 个 frozen rejected/unaccepted technical evidence 与 7 个 ProjectControl 文档的 31-path local consolidation。
  plan review=`0/0/0`；owner-authorized local Commit `f9a2f99f68ce7b7930627209c8c951865e5cf8d6` 的 independent
  exact-Commit review=`0/0/0` 与 clean three trees 已闭合。该结果只表示 Repository retention，不接受技术候选；r9 与
  runtime、network、acquisition、retry、F3B3 均未授权。

### F3B2 transfer no-record pre-load authority successor r9 (2026-09-02, accepted)

- [F3B2 no-record pre-load authority successor r9](TF00_F3B2_TRANSFER_NO_RECORD_PRELOAD_AUTHORITY_SUCCESSOR_R9.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-PRELOAD-R9`。它是 r8 `2 blocker / 5 major / 0 minor` rejection
  context 之后的 distinct plan-only successor，要求可复现 caller-owned launcher source、外部 Digest trust root、同一
  pinned descriptor namespace、r24 `verify_candidate()` 与 `metadata.declared_digest` 绑定，以及完整 launcher/bootstrap/
  manifest/descriptor/inventory/parser/terminal matrix。首轮 independent exact plan review=`0 blocker / 3 major / 0 minor`，修正后
  exact plan re-review=`0 blocker / 0 major / 0 minor`；owner-authorized local correction Commit `d6b3001d6506379d53af7ee9d45cb0c387fce688`
  的 exact-Commit review=`0/0/0`。r24 API 已核实为 `verify_candidate()` 返回 metadata/ADRs/digest、后续 `parse_record()` 绑定
  authority/record tuple。该 ProjectControl acceptance 不创建 r9 technical files，也未授权 technical writer、runtime、network,
  acquisition、retry 或 F3B3。

### F3B2 transfer no-record caller launcher source successor r10 (2026-09-02, accepted)

- [F3B2 no-record caller launcher source successor r10](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_SOURCE_SUCCESSOR_R10.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R10`。它只处理 accepted r9 所需 caller-owned launcher source 缺失：
  以单一路径、外部 Digest、同字节执行、descriptor/FIFO 矩阵和独立 source review 建立 source freeze，再交给 r9 handoff。
  首轮 independent exact plan review=`0 blocker / 1 major / 0 minor`，发现同字节执行证据与禁止执行 launcher 的矛盾；复核又发现 source 最大字节数、读取上限及 source-side 认证协议未定义；修正后 exact plan re-review=`0/0/0`，owner-authorized local Commit `3aa69326ef3fc6c65c9de32bcfe93d62e9ea33c5` 的 exact-Commit review=`0/0/0`。修正冻结 256 KiB source、64 KiB 单次读取、有限 read/EOF 预算及 source descriptor/no-follow/fstat 认证，并仅允许受控离线 synthetic harness（fake bootstrap、不加载真实 candidate、不联网）。该 ProjectControl acceptance 不创建 launcher、r9 technical files，也未授权 source writer、technical writer、runtime、network、acquisition、retry 或 F3B3。

### F3B2 transfer no-record caller launcher capability successor r11 (2026-09-02, accepted)

- [F3B2 no-record caller launcher capability successor r11](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CAPABILITY_SUCCESSOR_R11.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R11`。owner-authorized r10 source 已冻结为
  `0cb5a97b69e1019f775d90912891abde206353694f8a93102edc6702e1d9ce7c`（18250 bytes/564 lines），
  但两份 independent exact-source review 分别=`1 blocker / 3 major / 0 minor`、`0 blocker / 4 major / 0 minor`。
  union findings 是 harness/current-source Digest 循环、exception chain 与 raw overflow disclosure、bootstrap deadline
  后仍成功、raw borrowed root fd ownership/first-error cleanup overwrite，以及 size/deadline/redaction guard 前无界工作。
  r10 source immutable rejected且不得原位修复。r11 首轮两份 exact plan reviews 分别=`2/3/1`、`2/4/0`：source
  freeze/compile 顺序矛盾，r11 path 未重绑定 r9 active set，same-user child 不是 filesystem sandbox，IPC 后 child object
  未重新认证，deadline 缺 cleanup reserve/process-group，且 pipe/output matrix 不完整。修正后 owner-accepted exact
  source+harness freeze 先于任何 compile；r11 launcher 规范替换 r9 active ten-path set 的旧 member；child 只提供
  descriptor/lifecycle isolation，ambient access 仍由 authenticated reviewed-code contract、empty cwd/env、isolated mode、
  audit deny 与 matrix 约束；child 对收到的 exact object 重新核验 external Digest；work/TERM/KILL/reap 使用同一 deadline
  的预留 cutoff并覆盖完整 IPC/output cases。两份 corrected exact re-reviews 均=`0/0/0`，r11 ProjectControl 现为
  `accepted` as ProjectControl after owner-authorized local plan Commit `6867a99c5bd3a047f23f9561a29266c4e9723879` passed
  exact-Commit review=`0/0/0`。未创建 r11 source 或其余 r9 technical paths，未授权后续 ProjectControl Commit、source writer、
  source/technical Commit、runtime、network、acquisition、retry 或 F3B3。

### F3B2 transfer no-record caller launcher capability successor r12 (2026-09-03, blocked)

- [F3B2 no-record caller launcher capability successor r12](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CAPABILITY_SUCCESSOR_R12.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R12`。r11 exact source+harness review=`3 blocker / 8 major / 0 minor`：child
  audit hook 同时阻断自身 `import`/`exec`，harness fake bootstrap 清理顺序必然留下 residue，并存在 frame/broker/read budget、
  descriptor/process-group/pipe EOF、deadline reserve、redaction 与 first-gate cleanup 缺口。r12 是 distinct ProjectControl
  successor，只定义新 `r12_launcher.py` source namespace、inert caller harness 和完整静态矩阵；r11/r10 source 保持 immutable
  rejected preservation，r12 independent exact plan review=`0/0/0`。随后 owner-authorized r12 source
  `05427351c7f7ce7191eb81e5b9242fd564da82ed815059de6d034c2357e57fe8`（44975 bytes/1367 lines）与 task-local
  harness `ebd5d615b045df3a635e850c38806eddb409af0d82a6c97e6f3b81bb12b4af13`（12899 bytes/380 lines）完成静态冻结，未
  compile/import/invoke；exact source+harness review=`3 blocker / 4 major / 0 minor`。findings 是 Python callback 经 globals
  暴露并可重启 compile/exec capability、direct child 退出后 descendant process group 未终止、close 失败却被 ledger 记为 closed，
  以及 spawn/final cleanup deadline、raw traceback/首时钟 redaction 和 cleanup-only result 未闭合。r12 immutable rejected，
  不得原位修复、执行或提交为 accepted source。

### F3B2 transfer no-record caller launcher reviewed-code supervision successor r13 (2026-09-03, blocked)

- [F3B2 no-record caller launcher reviewed-code supervision successor r13](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_REVIEWED_CODE_SUPERVISION_SUCCESSOR_R13.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R13`。Exact plan review=`2 blocker / 3 major / 1 minor`：
  unreaped zombie 使 group-absence-before-reap 不可满足；r13 实质改变 manifest authority/load order 却未显式 supersede
  r9，并允许完整 manifest binding 前 compile；review-gate/owner-authorization 绝对前置矩阵、current active-launcher
  状态、显式 Deviation/Remaining risks 与状态日期也不完整。r13 immutable rejected，不得原位修复、创建 source 或
  扩展其授权。r12/r11/r10 保持 immutable rejected；未授权 Commit、compile/invoke、runtime、network、acquisition、
  retry 或 F3B3。

### F3B2 transfer no-record caller launcher manifest authority and reap-order successor r14 (2026-09-03, blocked)

- [F3B2 no-record caller launcher manifest authority and reap-order successor r14](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_MANIFEST_AUTHORITY_REAP_ORDER_SUCCESSOR_R14.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R14`。Exact plan review=`2 blocker / 0 major / 0 minor`：
  inherited SIGCHLD auto-reap、handler 或 competing wait 可在 TERM/KILL 前丢失 PID/PGID anchor，使 signal 可能命中
  reused group；r14 同时引用 rejected r13 matrix，重新引入 group-absence-before-reap 矛盾。r14 immutable rejected，
  不得原位修复、创建 source 或扩展授权。r13/r12/r11/r10 保持 immutable rejected；未授权 Commit、compile/invoke、
  runtime、network、acquisition、retry 或 F3B3。

### F3B2 transfer no-record caller launcher exclusive reaper and complete-matrix successor r15 (2026-09-03, blocked)

- [F3B2 no-record caller launcher exclusive reaper and complete-matrix successor r15](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_EXCLUSIVE_REAPER_COMPLETE_MATRIX_SUCCESSOR_R15.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R15`。Exact plan review=`0 blocker / 1 major / 0 minor`：
  fresh supervisor harness 没有 independently frozen external Digest 与 same-authenticated-byte execution binding；stale/
  replaced task-local harness 可在任何 downstream protection 前控制 SIGCHLD、wait、group signal、review gates 与 evidence。
  r15 immutable rejected，不得原位修复、创建 source 或扩展授权。r14-r10 保持 immutable rejected；未授权 Commit、
  compile/invoke、runtime、network、acquisition、retry 或 F3B3。

### F3B2 transfer no-record caller launcher exact-harness execution successor r16 (2026-09-03, blocked)

- [F3B2 no-record caller launcher exact-harness execution successor r16](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_EXACT_HARNESS_EXECUTION_SUCCESSOR_R16.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R16`。Exact four-file plan review=`0 blocker / 0 major / 0 minor`，
  但 local four-path candidate Commit exact review=`0 blocker / 1 major / 0 minor`：`STATUS.md`、`plans/README.md` 与本
  计划新增 r13-r15 当前索引/输入引用，而三个目标 plan 未进入 Commit tree，只存在为 untracked working-tree files；
  no-Git projection 因而丢失链接和声明的 ProjectControl chain。r16 candidate/Commit immutable rejected，不得 amend、
  原位补文件或授权 source。r15-r10 保持 immutable rejected；未授权任何后续 Commit、compile/invoke、runtime、network、
  acquisition、retry 或 F3B3。

### F3B2 transfer no-record caller launcher commit-tree completeness successor r17 (2026-09-03, blocked)

- [F3B2 no-record caller launcher commit-tree completeness successor r17](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_COMMIT_TREE_COMPLETENESS_SUCCESSOR_R17.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R17`。Exact four-file plan review=`0 blocker / 1 major / 0 minor`：
  `plans/README.md` 与 `STATUS.md` 的 R9 current dependency 仍称 r16 是待审 ProjectControl candidate，与同一索引中的
  r16 blocked/r17 in_progress 冲突，使 no-Git reader 无法唯一判断 current successor。r17 immutable rejected，不得
  原位修复、提交或授权 source。r16-r10 保持 immutable rejected；未授权 Commit、compile/invoke、runtime、network、
  acquisition、retry 或 F3B3。

### F3B2 transfer no-record caller launcher current-state and commit-tree completeness successor r18 (2026-09-03, accepted)

- [F3B2 no-record caller launcher current-state and commit-tree completeness successor r18](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CURRENT_STATE_COMMIT_TREE_COMPLETENESS_SUCCESSOR_R18.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R18`。Exact four-file plan review=`0 blocker / 0 major / 0 minor`；
  owner-authorized 精确 11 路径 local ProjectControl candidate Commit 的 independent exact-Commit review=`0/0/0`，现已
  accepted as ProjectControl。r18 修正全部 R9/current-successor 断言，不从 rejected r16/r17 引用规范内容，
  并完整重述 protected
  interpreter、exact-harness stdin、gates-before-source、SIGCHLD/sentinel exclusive reaper、material binding、safe group
  lifecycle 与 publication/no-record matrix。Candidate Commit 以四个 r18 ProjectControl 变更加七个 byte-identical
  rejected preservation paths 闭合 Commit tree；三份 Python source 的 Git inclusion 只保留 rejection provenance，
  不形成 authority 或执行许可。该 acceptance 仅覆盖 ProjectControl。later r18 source
  `0d0fe062...f46f86` 与 task-local harness `a691f5f1...034660` 在未 compile/import/invoke 的静态冻结后，
  independent exact review=`3 blocker / 4 major / 0 minor`：sentinel/PID ownership、post-fork child、result
  credit、first-gate cleanup、descriptor ledger、child closed-schema 与 audit deny 均未闭合。technical pair
  immutable rejected，不得原位修复、执行或提交为 accepted source；未授权 runtime、network、acquisition、retry
  或 F3B3。

### F3B2 transfer no-record caller launcher lifecycle, result and child-boundary successor r19 (2026-09-03, blocked)

- [F3B2 no-record caller launcher lifecycle, result and child-boundary successor r19](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_LIFECYCLE_RESULT_CHILD_BOUNDARY_SUCCESSOR_R19.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R19`。它以 accepted r18 ProjectControl plan 为 predecessor，
  重述 r18 technical review 的七类 correction，但 independent exact plan review=`0 blocker / 3 major / 0 minor`：
  readiness 缺少 parent-to-child anchor release barrier；`anchor_unknown` 错误移除 group-signal uncertainty 后仍安全的
  exact-child reap right；继承的 r18 matrix 仍要求 `r18 alone` current，与 r19 current assertion 冲突。r19 immutable
  rejected，不得原位修复、提交或授权 source；r18 source/harness 同样保持 immutable rejected。

### F3B2 transfer no-record caller launcher anchor, reaper and matrix successor r20 (2026-09-03, blocked)

- [F3B2 no-record caller launcher anchor, reaper and matrix successor r20](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_ANCHOR_REAPER_MATRIX_SUCCESSOR_R20.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R20`。它不消费 rejected r19 plan，完整重述适用 correction，
  并增加双向 anchor release barrier、正交 signal/reap state 与 phase-specific current-state matrix；但 independent exact
  plan review=`0 blocker / 1 major / 0 minor`：`capability-unavailable` 的 exit-zero primary-gate allowlist 未封闭枚举，
  harness 不能排除普通 failure 被归类为成功。r20 immutable rejected，不得原位修复、提交或授权 source。

### F3B2 transfer no-record caller launcher closed failure-credit successor r21 (2026-09-03, blocked)

- [F3B2 no-record caller launcher closed failure-credit successor r21](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CLOSED_FAILURE_CREDIT_SUCCESSOR_R21.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R21`。Exact four-path plan review=`1 blocker / 0 major /
  0 minor`：TERM success 后允许 pre-reap drain=`absent` 关闭 KILL latch 并跳过 group KILL，违反 accepted r18 的
  intact-anchor mandatory KILL 次序。r21 immutable rejected，不得原位修复、提交或授权 source。

### F3B2 transfer no-record caller launcher mandatory-KILL successor r22 (2026-09-03, blocked)

- [F3B2 no-record caller launcher mandatory-KILL successor r22](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_MANDATORY_KILL_SUCCESSOR_R22.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R22`。Exact four-path plan review=`0 blocker / 1 major /
  0 minor`：TERM `ESRCH` 只关闭 group latches 并进入 reap，未保留 non-clean anchor/exit-2 cleanup outcome，后续
  absent probe 可能错误恢复 success。r22 immutable rejected，不得原位修复、提交或授权 source。

### F3B2 transfer no-record caller launcher signal-error fail-closed successor r23 (2026-09-03, blocked)

- [F3B2 no-record caller launcher signal-error fail-closed successor r23](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_SIGNAL_ERROR_FAIL_CLOSED_SUCCESSOR_R23.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R23`。Exact four-path ProjectControl plan review=`0 blocker / 1 major /
  0 minor`：R9/current dependency prose 未区分 accepted r9/r10/r11 ProjectControl plans 与 rejected r10/r11 technical
  sources、r12 source/harness、r18 source/harness 及后续 rejected plans，导致 no-Git reader 无法唯一判断 current dependency。
  r23 immutable rejected，不得原位修复、提交或授权 source。

### F3B2 transfer no-record caller launcher plan-artifact-state successor r24 (2026-09-03, blocked)

- [F3B2 no-record caller launcher plan-artifact-state successor r24](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_PLAN_ARTIFACT_STATE_SUCCESSOR_R24.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R24`。Exact four-path ProjectControl plan review=`0 blocker / 0 major /
  1 minor`：r18 harness review provenance 被描述为非 reusable `r23 trust root`，但 rejected r23 未定义 trust root。
  r24 immutable rejected，不得原位修复、提交或授权 source。

### F3B2 transfer no-record caller launcher trust-root wording successor r25 (2026-09-04, blocked)

- [F3B2 no-record caller launcher trust-root wording successor r25](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_TRUST_ROOT_WORDING_SUCCESSOR_R25.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R25`。Exact plan review 与十一文件 candidate review 均=`0/0/0`，
  但 closeout exact-Commit review=`0 blocker / 0 major / 1 minor`：Repository matrix 把已创建、已审查且在 Validation
  中 closed 的十一文件 candidate 仍称为 future，错误暗示第二个 future candidate。r25 整体 immutable rejected，
  不得原位修复、提交或授权 source。

### F3B2 transfer no-record caller launcher candidate-phase state successor r26 (2026-09-04, accepted)

- [F3B2 no-record caller launcher candidate-phase state successor r26](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CANDIDATE_PHASE_STATE_SUCCESSOR_R26.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R26`。Exact plan review 与四路径 candidate exact-Commit review
  均=`0/0/0`。r26 从 accepted r18 独立重述 correction，并以 timeless `plan_review` / `candidate_commit` /
  `accepted_closeout` 三相矩阵区分精确四路径 writable delta 与 inherited complete-tree preservation；r19-r25 plans
  与 r18 source 保持 immutable rejected。r26 acceptance 以本 closeout exact-Commit review=`0/0/0` 为必要条件，且
  仅覆盖 ProjectControl；不授权 r26 source/harness、compile/import/invoke、tests、runtime、network、acquisition、
  retry 或 F3B3。

### F3B2 transfer no-record caller launcher trusted-result, signal-receipt and provenance successor r28 (2026-09-04, blocked)

- [F3B2 no-record caller launcher trusted-result, signal-receipt and provenance successor r28](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_TRUSTED_RESULT_SIGNAL_RECEIPT_PROVENANCE_SUCCESSOR_R28.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R28`。r26 frozen technical pair exact static review=`2 blocker /
  4 major / 0 minor`；distinct r27 exact plan review=`1 blocker / 2 major / 1 minor`：authenticated bytes 或 broker
  observation 的 OR 规则仍允许 executor success 被升级，signal count 仍在 actual syscall receipt 之前，rejected r26 harness
  retention 同时被定义为 mandatory/optional，且 tracked r27 plan 错误记录 transient exact Commit。r27 immutable rejected，
  byte-identical保持为untracked review evidence，不进入Commit或current index。r28 exact plan与candidate exact-Commit
  reviews均=`0 blocker / 0 major / 0 minor`，但closeout exact-Commit review=`0 blocker / 1 major / 0 minor`：本小节标题
  仍为`in progress`，与另外三份current reader的条件式`accepted`冲突，命中r28自己的`mixed phase status`停止条件。
  r28整体immutable rejected，不得原位修复、提交或授权source。

### F3B2 transfer no-record caller launcher current-reader phase consistency successor r29 (2026-09-04, blocked)

- [F3B2 no-record caller launcher current-reader phase consistency successor r29](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CURRENT_READER_PHASE_CONSISTENCY_SUCCESSOR_R29.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R29`。Exact plan review=`0/0/0`，但candidate exact-Commit
  review=`0 blocker / 1 major / 0 minor`：顶部及三个外部reader已进入`candidate_commit`，r29本体current-state与
  provenance段仍称`plan_review`，命中自身mixed-phase stop condition。r29整体immutable rejected，不得原位修复、
  amend、closeout或授权source。

### F3B2 transfer no-record caller launcher current-phase self-description successor r30 (2026-09-04)

- [F3B2 no-record caller launcher current-phase self-description successor r30](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CURRENT_PHASE_SELF_DESCRIPTION_SUCCESSOR_R30.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R30`。r30从accepted r26独立重述r26 technical review=`2 blocker /
  4 major / 0 minor`与r27 plan review=`1 blocker / 2 major / 1 minor`的全部correction，并关闭r28 plan/candidate
  reviews=`0 blocker / 0 major / 0 minor`后closeout review=`0 blocker / 1 major / 0 minor`及r29 plan
  review=`0 blocker / 0 major / 0 minor`后candidate review=`0 blocker / 1 major / 0 minor`的reader/self-description
  phase findings。Fresh independent exact plan、candidate exact-Commit与closeout exact-Commit reviews均=
  `0 blocker / 0 major / 0 minor`，因此r30 ProjectControl已完成`accepted_closeout`并保持accepted；它当前无active
  Repository phase或剩余授权。该acceptance只覆盖ProjectControl，不授权source/harness、compile/import/invoke、tests、push、runtime、network、
  acquisition、retry或F3B3。Later source `52cdca6d...93604`与task-local harness `4c1f1865...f1f7`的formal exact
  static review=`0 blocker / 2 major / 0 minor`：完整material set缺bootstrap/manifest/七成员，first-gate/cleanup
  closed schema未闭合；focused audit同为`0/2/0`并指出ordinary-success no-output缺项及eight-way AND的
  `PURE_MODEL`过度声明。r30 technical pair immutable rejected，不得原位修复、执行、测试、暂存或提交为accepted source。

### F3B2 transfer no-record caller launcher startup-gate and acknowledgement closure successor r41 (2026-09-06)

- r41 independent exact-plan review=`2 blocker / 1 major / 0 minor`：spawn所需pipes/task-root排在
  supervisor-only acquisitions之后，supplied harness内digest可在caller receipt前解锁内部访问，且完整closed
  result对自身pipe 02形成时序自引用。r41整体immutable rejected，不得原位修复、stage、Commit或授权source；
  其文件是untracked review provenance，无link/presence requirement。

### F3B2 transfer no-record caller launcher spawn, release and finalization closure successor r42 (2026-09-06)

- r42 independent exact-plan review=`1 blocker / 2 major / 0 minor`：一个遗留段落把repository units
  27..34同时置于gate前后；closed provisional schema未携带result binding所需的supervisor pipe-02
  receipt；pipe 03在同一provisional-success fiber被赋予两个不同protocol enum。r42整体immutable rejected，
  不得原位修复、stage、Commit或授权source；其文件是untracked review provenance，无link/presence requirement。

### F3B2 transfer no-record caller launcher spawn, release and finalization closure successor r43 (2026-09-06)

- r43 independent exact-plan review=`2 blocker / 2 major / 0 minor`：pipe-02 release未携caller
  unit-0..26 evidence与external 21-slot schedule；single monotonic boundary/cutoffs未在supervisor首次
  需要前跨exec；pathname exec未绑定authenticated descriptor；fixed-success release schema与
  invalid/false negative fibers冲突。r43整体immutable rejected，不得原位修复、stage、Commit或授权
  source；其文件是untracked review provenance，无link/presence requirement。

### F3B2 transfer no-record caller launcher descriptor-exec and authority-envelope successor r44 (2026-09-06)

- r44 independent exact-plan review=`3 blocker / 2 major / 0 minor`：pre-source failure可错误形成
  public result；descriptor-exec/ack/startup record缺kernel-loaded-image receipt；caller global descriptor/pipe
  projection越过观察权；208-row deadline漏image-capability cutpoint；E02使用未定义effect。Reviewer曾创建后
  删除`/tmp/veronica-r44-noindex-check.out`；repository/index未变，但违反r44 no-temp-side-effect stop
  condition，因此review非完全process-compliant。五项finding与流程偏差分别独立拒绝r44；r44整体immutable
  rejected，不得原位修复、stage、Commit或授权source，且无link/presence requirement。

### F3B2 transfer no-record caller launcher pre-source result and kernel-image successor r45 (2026-09-06)

- r45 independent exact-plan review=`0 blocker / 1 major / 0 minor`：唯一caller projection冻结于
  `release-presend`，但supervisor在`result-presend`无更新caller receipt时仍声称caller-owned pipe-03 read
  endpoint当前open，并据此构造global descriptor/pipe state与provisional success。Caller-final validation可阻止
  false public success，但provisional schema本身不可证明。r45整体immutable rejected，不得原位修复、stage、
  Commit或授权source；其文件是untracked review provenance，无link/presence requirement。

### F3B2 transfer no-record caller launcher caller-presend endpoint authority successor r46 (2026-09-06)

- r46 independent exact-plan review=`0 blocker / 1 major / 0 minor`：r46将pipe-03 write readiness与其他所有
  descriptor/pipe cleanup settled绑定，导致任一post-source `close_unknown`都无法形成合法provisional transport，
  `cleanup-only`与`primary-plus-cleanup` failure因而不可表示。r46整体immutable rejected，不得原位修复、stage、
  Commit或授权source；其文件是untracked review provenance，无link/presence requirement。

### F3B2 transfer no-record caller launcher result-transport and cleanup-separation successor r47 (2026-09-06)

- r47 independent exact-plan review=`0 blocker / 1 major / 0 minor`：r47只有四个semantic public-result fibers，
  没有exact ordered public record/完整field types，non-cleanup `primary`未绑定accepted r26的exact code，private
  `output_count`/`residue_count`也缺type/range与failure-fiber constraints。r47整体immutable rejected，不得原位
  修复、stage、Commit或授权source；其文件是untracked review provenance，无link/presence requirement。

### F3B2 transfer no-record caller launcher public-result schema closure successor r48 (2026-09-06)

- [F3B2 no-record caller launcher public-result schema closure successor r48](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_PUBLIC_RESULT_SCHEMA_CLOSURE_SUCCESSOR_R48.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R48`。其accepted closeout tuple是
  `{r48, accepted, accepted_closeout, four-path-closeout-ProjectControl}`；plan review与candidate exact-Commit
  review均=`0 blocker / 0 major / 0 minor`。owner已另行授权四reader content-first closeout、静态working/staged
  checks、精确stage四路径和一次本地closeout Commit，不授权push；本`accepted`标签仅在closeout exact-Commit
  review=`0/0/0`时生效。r48现为current accepted predecessor，但无active Repository phase或剩余授权。r31-r47全部
  rejected/excluded/non-input、非current、无active phase/剩余授权、无link/presence requirement。r48保留pipe-03
  transport/cleanup separation，并定义exact ordered `CallerFinalResult`、完整field domains、non-cleanup
  `primary == code`、公共/私有`output_count=0`与`residue_count=len(cleanup)`四-fiber规则。只有caller在实际
  frame/EOF、read close与exact-PID reap后才能合并final global state。当前accepted inputs仍无image-binding
  capability，故unit 26后、spawn前fail closed。当前无accepted active launcher/source/harness；未授权Python、
  compile/import/execute/tests、network、第五个staged path、另一Commit、push、retry或F3B3。

### F3B2 transfer no-record caller launcher pre-source capability assessment successor r49 (2026-09-06)

- [F3B2 no-record caller launcher pre-source capability assessment successor r49](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_PRESOURCE_CAPABILITY_ASSESSMENT_SUCCESSOR_R49.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R49`，independent exact-plan review=
  `0 blocker / 4 major / 0 minor`：三个external readers同时声明r48/r49为当前唯一；四项bundle漏interpreter audit与
  same-UID blockers；assessment phases没有exact tuples/authority/content-first gates；finite inventory没有
  reproducible discovery/exhaustion却可错误解锁custom。r49整体immutable rejected，不得原位修改；其frozen bytes
  继续由r55 candidate按hash保留为Repository review evidence，不授权任何后继技术或外部操作。

### F3B2 transfer no-record caller launcher complete capability assessment successor r50 (2026-09-06)

- [F3B2 no-record caller launcher complete capability assessment successor r50](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_COMPLETE_CAPABILITY_ASSESSMENT_SUCCESSOR_R50.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R50`，independent exact-plan review=
  `1 blocker / 4 major / 0 minor`：source absolute deadline自引用；phase数量冲突；TargetReadEnvelope没有
  invocation/output bounds与独立receipts；source discovery顺序不确定；accepted transition早于owner closeout
  authorization。r50整体immutable rejected，不得原位修改；其frozen bytes继续由r55 candidate按hash保留为Repository
  review evidence，不授权target/source reads、stage、Commit或任何后继技术。

### F3B2 transfer no-record caller launcher deterministic capability assessment successor r51 (2026-09-06)

- [F3B2 no-record caller launcher deterministic capability assessment successor r51](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_DETERMINISTIC_CAPABILITY_ASSESSMENT_SUCCESSOR_R51.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R51`，independent exact-plan review=
  `0 blocker / 4 major / 0 minor`：P5没有retained evidence bytes/extraction binding；source timeout receipts没有
  timing/quiescence proof；K1 exact composition未在reads前冻结；candidate/K4/dependency/overall decision reduction
  不闭合。r51整体immutable rejected，不得原位修改；其frozen bytes继续由r55 candidate按hash保留为review evidence。

### F3B2 transfer no-record caller launcher auditable capability assessment successor r52 (2026-09-06)

- [F3B2 no-record caller launcher auditable capability assessment successor r52](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_AUDITABLE_CAPABILITY_ASSESSMENT_SUCCESSOR_R52.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R52`，independent exact-plan review=
  `2 blocker / 3 major / 0 minor`：freeze Digest self-reference；failure cleanup没有bounded cutoff；target environment
  Digest未定义；claim可事后选rule且all-neutral可pass；claim/maturity/cardinality domains不闭合。r52整体immutable
  rejected，不得原位修改；其frozen bytes继续由r55 candidate按hash保留为review evidence。

### F3B2 transfer no-record caller launcher total capability assessment successor r53 (2026-09-06)

- [F3B2 no-record caller launcher total capability assessment successor r53](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_TOTAL_CAPABILITY_ASSESSMENT_SUCCESSOR_R53.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R53`，independent exact-plan review=
  `0 blocker / 2 major / 0 minor`：target stdout/stderr没有EOF/completeness terminal，exit-0可接受captured prefix；
  CandidateAssessment metadata与45条ClaimRecords没有严格typed equality，transitive preference count不唯一。r53整体
  immutable rejected，不得原位修改；其frozen bytes继续由r55 candidate按hash保留为review evidence。

### F3B2 transfer no-record caller launcher closed-projection capability assessment successor r54 (2026-09-06)

- [F3B2 no-record caller launcher closed-projection capability assessment successor r54](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CLOSED_PROJECTION_CAPABILITY_ASSESSMENT_SUCCESSOR_R54.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R54`；P0 independent exact-plan review=
  `0 blocker / 0 major / 0 minor`。其停止前tuple是
  `{r54, ready, environment_authorization_pending, nine-path-assessment-ProjectControl}`，token=
  `r54-environment-pending-v1`。P1随后确认当前command interface、accepted F1 probe与rejected launchers都不能提供R54要求的separate EOF/PID/
  cleanup receipts，因此controller prerequisite unavailable，r54停在P1并保持frozen bytes；不得伪造envelope或进入P2。

### F3B2 transfer no-record caller launcher target-reader controller bootstrap successor r55 (2026-09-06)

- [F3B2 no-record caller launcher target-reader controller bootstrap successor r55](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_TARGET_READER_CONTROLLER_BOOTSTRAP_SUCCESSOR_R55.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R55`，independent exact-plan review=
  `2 blocker / 4 major / 0 minor`：spawn没有pre-armed ownership/signal/bounded launch closure；leader reap后group
  mutation有PGID reuse风险；成熟候选比较不足；env/argv/envelope bounds不闭合；payload schema不完整；outer
  interface无EOF，self-frame不能排除hidden suffix。r55整体immutable rejected，不得原位修改；四个technical paths
  未创建，未运行Python/tests/process。R55 closeout时无active successor；随后由R56接续，且未授权R54 target reads、
  dependency adoption、stage、Commit、retry、F3B3或BP05。

### F3B2 transfer no-record caller launcher persistent-supervisor authority assessment successor r56 (2026-09-07)

- [F3B2 no-record caller launcher persistent-supervisor authority assessment successor r56](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_PERSISTENT_SUPERVISOR_AUTHORITY_ASSESSMENT_SUCCESSOR_R56.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R56`。Independent exact-plan review=`0 blocker / 6 major /
  0 minor`：non-exhaustive inventory可解锁custom；authority route无local-authority evidence/mapping且可绕过candidate-inherent
  fail；Contract/Application层级被合并；K1-K3 dependency acceptance未闭合；source timing与task-browser closure无可复核
  receipt。R56整体immutable rejected，hash=`54f20186537b165bc2390fb5b77b7bbc8095296d775d0c48da4cc48174604e6a`；P1
  从未执行，不授权external source、implementation、dependency、stage/Commit、retry、F3B3或BP05。

### F3B2 transfer no-record caller launcher deterministic routing authority assessment successor r57 (2026-09-07)

- [F3B2 no-record caller launcher deterministic routing authority assessment successor r57](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_DETERMINISTIC_ROUTING_AUTHORITY_ASSESSMENT_SUCCESSOR_R57.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R57`。Independent exact-plan review=`0 blocker / 5 major /
  0 minor`：AuthorityDelta无逐维quote binding/equality；receipt与SourceNote未绑定；CUA timeout分支不能构造完整receipt；P2
  无法验证writer自报调用；overall decision/rationale不total。R57整体immutable rejected，hash=
  `f05d8bf485fd1742e55cc2009ad16017d8a107ae847be1be11289cf958880667`；P1从未执行。

### F3B2 transfer no-record caller launcher independent-source-verified routing assessment successor r58 (2026-09-07)

- [F3B2 no-record caller launcher independent-source-verified routing assessment successor r58](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_INDEPENDENT_SOURCE_VERIFIED_ROUTING_ASSESSMENT_SUCCESSOR_R58.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R58`。Independent exact-plan review=`0 blocker / 4 major /
  1 minor`：Field 16混用Blueprint authority与ProjectControl；truncated snapshot错误要求重算full hash；truncated note可支撑
  route-critical prerequisite；七组quote refs被无语义依据地强制pairwise disjoint；缺少明确Deviation记录。R58整体immutable
  rejected，hash=`fbdd90c95a4d1b0ad38cf798fab9407c52fa5086e1170a1faa9025c60848c564`；P1从未执行。

### F3B2 transfer no-record caller launcher architecture-authority-separated source assessment successor r59 (2026-09-07)

- [F3B2 no-record caller launcher architecture-authority-separated source assessment successor r59](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_ARCHITECTURE_AUTHORITY_SEPARATED_SOURCE_ASSESSMENT_SUCCESSOR_R59.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R59`。Independent exact-plan review=`0 blocker / 5 major /
  0 minor`：node allowed classes与单值SourceNote冲突；历史accepted plans不能证明当前Contract/Application absence；quote未逐consumer
  绑定且unknown refs可绕过P2；architecture set遗漏canonical baseline/decisions。R59整体immutable rejected，hash=
  `09239aeaa6271b716b2f2937533d2d3c7ee24427811b7b60ec84c10b0f37e126`；P1从未执行。

### F3B2 transfer no-record caller launcher canonical-current-state-bound source assessment successor r60 (2026-09-07)

- [F3B2 no-record caller launcher canonical-current-state-bound source assessment successor r60](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CANONICAL_CURRENT_STATE_BOUND_SOURCE_ASSESSMENT_SUCCESSOR_R60.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R60`。P0 independent exact-plan review=`0 blocker / 0 major / 0 minor`；P1
  local nodes1..11与external nodes12..15已读，node16 Python URL create命中15秒timeout并触发stop，nodes17..18未启动。遗留tab已
  精确匹配关闭且最终tab list为空；无完整notes/reduction/P2或capability/route结论。R60 frozen hash=
  `81d8e51dde692c7933558098d10ca9664a85d72480dcead9b7d374bedc22af0c`，不得在R60内retry。

### F3B2 transfer no-record caller launcher bounded-quote-capture source assessment successor r61 (2026-09-07)

- [F3B2 no-record caller launcher bounded-quote-capture source assessment successor r61](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_BOUNDED_QUOTE_CAPTURE_SOURCE_ASSESSMENT_SUCCESSOR_R61.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R61`。P0 independent exact-plan review=
  `0 blocker / 1 major / 0 minor`：未被 reduction 引用的 external quote 可逃逸 P2 同 URL 复读与 provenance 验证。R61 frozen
  hash=`a4bfb8dff8b749c9578a29847486ec6b503bf057a1a926fcd5c38711b106a6c6`，P1/P2从未执行，不得原位修补。

### F3B2 transfer no-record caller launcher external-quote-liveness source assessment successor r62 (2026-09-07)

- [F3B2 no-record caller launcher external-quote-liveness source assessment successor r62](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_EXTERNAL_QUOTE_LIVENESS_SOURCE_ASSESSMENT_SUCCESSOR_R62.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R62`。P0 independent exact-plan review=`0/0/0`；P1 local nodes1..11已读，
  node12 create后因未声明变量丢失tab对象绑定，为关闭exact tab执行的`getTab`形成禁止的second snapshot。tab已关闭且final in-app
  list为空；nodes13..18未启动，无完整notes/reduction/P2。R62 frozen hash=
  `4e37b9730f9ab00ff2b9aec0f6ce37d966e7dbab8049cdae7380b868d70f84ea`，不得在R62内retry。

### F3B2 transfer no-record caller launcher persistent-tab-binding source assessment successor r63 (2026-09-07)

- [F3B2 no-record caller launcher persistent-tab-binding source assessment successor r63](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_PERSISTENT_TAB_BINDING_SOURCE_ASSESSMENT_SUCCESSOR_R63.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R63`。P0 independent exact-plan review=`0/0/0`；P1 local nodes1..11与
  external nodes12..15已读并通过同一持久对象direct close。Node16 Python URL create命中30秒timeout，nodes17..18未启动；唯一允许的
  inventory又因Mac锁定失败，故tab 11 closure与final tab list不可证明。无完整notes/reduction/P2或capability/route结论。R63 frozen
  hash=`c9f4ff8a92a670fa0c0033cae6d832e7adb230fd5586368d2b4d9ec1752d84a9`，不得在R63内cleanup/retry；R64 cleanup successor已在
  P0被拒绝。不授权implementation/dependency/stage/Commit/retry F3B2 target/F3B3/BP05。

### F3B2 transfer no-record caller launcher browser-tab cleanup recovery successor r64 (2026-09-07)

- [F3B2 no-record caller launcher browser-tab cleanup recovery successor r64](TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_BROWSER_TAB_CLEANUP_RECOVERY_SUCCESSOR_R64.md)
  已索引为`TF00-F3B2-TRANSFER-NORECORD-LAUNCHER-R64`。Independent exact-plan review=
  `1 blocker / 2 major / 0 minor`：可复用tab ID/URL未证明task ownership且getTab-to-close有TOCTOU；timeout create无terminal
  quiescence；blocked result/phase不闭合。R64未进入P1，未调用CUA/browser或关闭tab。Frozen hash=
  `7ca8a313dc4042f3fcd076a0951f4631ba5d55748c002306e1b914018bcf3324`。就R63/R64 browser-cleanup链而言，当前无active cleanup successor，可能遗留tab保持unknown；
  只允许owner人工UI处置或具备更强provider语义的distinct successor。不授权implementation/dependency/stage/Commit/retry F3B2
  target/F3B3/BP05。

### F4 Provider replaceability readiness (2026-09-07)

- [F4 Provider replaceability readiness](TF00_F4_PROVIDER_REPLACEABILITY_READINESS.md) 已索引为
  `TF00-F4-READINESS`。当前唯一断言是
  `CurrentF4Readiness={f4-readiness, blocked, maturity_eligibility_unresolved, four-path-static-ProjectControl}; token=f4-readiness-maturity-unresolved-v1`。
  Corrected P0与P1 exact bytes均已取得两份independent reviews=`0/0/0`；P2 record-only closeout/self-check已闭合；
  P2 closeout时无active writer，随后由已索引的maturity-resolution ProjectControl successor接续，不得直接进入
  technical work。
  该readiness不解除F3/F3B3/BP05 stop，也不消费R63/R64 partial reads或browser state。
- r24只要求两个materially different implementations满足同一minimal normalized boundary；F1又要求T-level
  pass具有预声明资格的mature candidate，但T5当前仅冻结future repository-owned standard-library pair definition。
  MCP SDK `2.1.1`同时支持stdio与Streamable HTTP只证明成熟protocol/SDK方向；shared core/transport wrapper仍可能
  命中r24 veto。aiohttp `3.14.3`与AnyIO `4.15.1`虽是Production/Stable framework/primitives，但成熟性不能
  自动提升新custom providers；三者都要求Python `>=3.10`。F1观察的Python 3.9.6已于2025-10-31 EOL，
  `stdlib`不能表述成无供应链或安全风险。
- 在maturity eligibility单独闭合前，不得创建`feasibility/tf00/f4/`、修改F1、引入dependency或运行
  Python/tests/provider/service/subprocess/listener，不形成T5 disposition/result/report。F4 readiness P0/P1 exact
  reviews与P2 record-only closeout已闭合，其blocked tuple保持frozen；后继resolution review只接受ProjectControl
  conclusion，不构成technical/runtime authorization。

### F4 Provider maturity and materiality resolution (2026-09-07)

- [F4 Provider maturity and materiality resolution](TF00_F4_PROVIDER_MATURITY_MATERIALITY_RESOLUTION.md) 已索引为
  `TF00-F4-MATURITY-MATERIALITY-RESOLUTION`。当前唯一断言是
  `CurrentF4MaturityMaterialityResolution={f4-maturity-materiality-resolution, blocked, source_controller_prerequisite_unavailable, four-path-static-ProjectControl}; token=f4-maturity-materiality-source-controller-prerequisite-unavailable-v1`。
- 第十八版三份原始P0 reviews=`2/2/0`,`2/2/0`,`2/5/0`，有效去重=`3/7/0`。可调用controller/writer、
  monotonic raw receipt和generic wall-time supervision三个缺口不能在其doc-only四路径Scope内修正；timeout/derivation/
  jq/cap/capacity/gate reducers也未闭合。本计划固定P0 blocked，P1/source access从未启动；第十八版只保留为
  immutable rejected design evidence，不得原位resume。
- 恢复必须先由distinct execution prerequisite chain形成accepted input，再由新的indexed resolution successor
  重锁全部输入、纠正七个文档Major并从P0重新review；
  旧owner source-read authorization不构成后继runtime授权。

### F4 source-research execution prerequisite resolution (2026-09-08)

- [F4 source-research execution prerequisite resolution](TF00_F4_SOURCE_RESEARCH_EXECUTION_PREREQUISITE.md) 已索引为
  `TF00-F4-SOURCE-RESEARCH-EXECUTION-PREREQUISITE`。当前唯一断言是
  `CurrentF4SourceResearchExecutionPrerequisite={f4-source-research-execution-prerequisite, blocked, delivery_plan_required, four-path-static-ProjectControl}; token=f4-source-research-execution-prerequisite-delivery-plan-required-v1`。
- 它是当前 delivery plan 的 terminal P2R predecessor，不再是 active Repository successor。首轮两份reviews=`0/6/0`,`2/4/0`，补充audit=`2/4/0`；standard方向未把
  unknown当success，但stale reader、delivery、selection/build、bound/reservation/cap/record与Commit finding未闭合。
  第二版两份re-reviews=`0/2/0`,`1/1/0`，有效去重=`1/2/0`：P1 review publication自引用、BoundaryRecord
  schema/encoding/evidence refs与attempt phase/node/index identity仍未闭合。第二版未进入P1。第三版重新发行只用于boundary
  identity/sizing的24-node universe，分离source/ProjectControl phases，冻结reservation三唯一键与24/24/48 reducer；record
  改为required-only closed grammar、fixed evidence allowlists与exact canonical byte domain；candidate review和terminal
  publication改为单向引用。第三版当时只允许P0 ProjectControl authoring/static re-review。Scope仍只判断standard bounded
  workflow是否可作为future candidate；不成立时仅路由distinct mature-solution comparison，不比较/选择/实现controller。
- 第三版两份re-reviews=`0/2/0`,`1/1/0`，有效去重=`1/2/0`：candidate snapshot未绑定完整evidence bytes且schema不可
  唯一重建，attempt reservation/outcome/disposition schema与reducer不闭合，第一条reread未被durable primary closure
  门控。第三版未进入P1。第四版已冻结required-only six-path evidence snapshot、三套attempt ledger records及冲突reducer、
  durable PrimarySourceClosure与first-reread admission。
- 第四版两份re-reviews=`1/3/0`,`1/0/0`，有效去重=`1/3/0`：unscoped terminal ledger invariant令第一条attempt不可达，
  no-exit reducer可误归failed，closure未绑定cleanup evidence且可被reread disposition绕过。第四版未进入P1；第五版已逐项
  闭合four-checkpoint lifecycle、no-exit reducer、two-stage root intent/binding、两phase cleanup/closure与all-reread
  admission。其首次frozen re-review在final verdict前因cleanup manifest preimage与partial/unknown phase-progress findings
  主动中止，不形成可消费review结果；后续pre-freeze audit又发现primary disposition缺durable basis。对应manifest、
  phase-advanceable predicate与phase-specific disposition basis现已闭合；corrected P0 candidate 的两份 fresh exact
  reviews 已各自=`0/0/0`，P0 随后闭合并进入 P1 record-only assessment。
- P1 已按固定 evidence registry 逐项归约：B01-B08 均为`positive`，唯一 result=`standard-workflow-candidate`；
  `record_revision=f4-standard-workflow-boundary-v1`，record SHA-256=
  `sha256:718e80d2661bcba465f75fd4b610baf8eab53d31e704bae16f967c15dabff2f1`。
  P1 candidate snapshot SHA-256=`sha256:dd93f205e2c16d288f72fac677ac3e03a4675fa7cc9c9f542f99f2293f8b980b`；
  `P1CandidateReviewState=passed; P1CandidateReviewCounts={slot1=0/0/0,slot2=0/0/0}; P1CandidateTerminalRoute=P2R`。
- P2R terminal canonical-plan SHA-256=`sha256:d92e03707b8d3e184f60a7737caa9e85df1b6a4a5e71c658b4e30fe83afdc4e5`；
  `terminal_bytes_independently_reviewed=false`。未创建/运行technical candidate，未访问network/source，未调用CUA/browser。
  当前已停在blocked handoff；DeliveryPrecondition闭合前不构成accepted input、future resolution或source authority。

### F4 source-research execution prerequisite delivery (2026-09-10)

- [F4 source-research execution prerequisite delivery](TF00_F4_SOURCE_RESEARCH_EXECUTION_PREREQUISITE_DELIVERY.md) 已索引为
  `TF00-F4-SOURCE-RESEARCH-EXECUTION-PREREQUISITE-DELIVERY`。当前唯一断言是
  `CurrentF4SourceResearchExecutionPrerequisiteDelivery={f4-source-research-execution-prerequisite-delivery, accepted, accepted_closeout, four-path-closeout-ProjectControl}; token=f4-source-research-execution-prerequisite-delivery-accepted-v1`。
- 同一交付候选的两份完整 P3 independent exact-Commit reviews 已各自=`0/0/0`；当前记录
  `CandidateReviewState=passed; CandidateReviewCounts={slot1=0/0/0,slot2=0/0/0}; CloseoutPreparationAuthorization=granted; CloseoutPublicationAuthorization=granted; CloseoutReviewState=passed; CloseoutReviewCounts={slot1=0/0/0,slot2=0/0/0}; CloseoutSnapshotSHA256=sha256:252d043234dca4a77e63ae6eebc3d001aaf9cad1060940f02bb2cb6caf02db14; CloseoutPublicationState=effective-on-commit-and-self-check`。
  P5准备四reader候选并双审，不stage/Commit；P6仅按计划有限替换并在获授权提交及self-check成功后生效。
  19项preservation与既有输入保持不变。
  历史P1四文件原文未重新验证；snapshot JSON重建匹配不补齐原文或历史review执行证据，两份P3 reviews均判定该限制
  不阻止本次delivery。不授权source/network/technical/runtime/T5/BP05。

### F4 standard-workflow Provider research (2026-09-10)

- [F4 standard-workflow Provider research](TF00_F4_STANDARD_WORKFLOW_RESEARCH.md) 已索引为 `TF00-F4-STANDARD-WORKFLOW-RESEARCH`。
  `CurrentF4StandardWorkflowResearch={f4-standard-workflow-research, blocked, research_execution_blocked, four-path-static-ProjectControl}; token=f4-standard-workflow-research-research_execution_blocked-v1`。
- `ReadinessReviewState=passed; ReadinessReviewCounts={slot1=0/0/0,slot2=0/0/0}; DispatchReviewState=passed; DispatchReviewCounts={slot1=0/0/0,slot2=0/0/0}; HostPreflightState=blocked; ResearchDispatchState=not-ready; SourceReadAuthorization=not-granted; ResearchResult=not-issued`。
  `RecoveryReviewState=failed; RecoveryReviewCounts={slot1=0/1/0,slot2=0/1/0}; RecoveryCorrectionState=reviewed; RecoveryCorrectionReviewState=passed; RecoveryCorrectionReviewCounts={slot1=0/0/0,slot2=0/0/0}; RecoveryCleanupState=completed; RecoveryCleanupRecord=sha256:c35ae3ea7b26aaa126efc880d834afe4657793309d8873fead5e704e22fee52c; PreflightRestartState=blocked; PreflightObservationCount=2; PreflightStop=H-B; PreflightToolBindingState=not-issued; R3R3CorrectionState=rejected; R3R3ReviewState=failed; R3R3ReviewCounts={slot1=0/4/1,slot2=1/5/1}; R3R3EffectiveCounts=1/5/1; R3R4CorrectionState=rejected; R3R4ReviewState=failed; R3R4ReviewCounts={slot1=0/2/1,slot2=0/0/0}; R3R4EffectiveCounts=0/2/1; R3TerminalState=blocked-no-r3r5; QuarantinedResidueState=preserved-no-mutation; ActivePreflightParentState=absent`。
  dispatch第六轮双审各自0/0/0；原本机preflight的H-A因actual H01 body缺末尾LF而停止，留下仅含空preflight子目录的0700 parent树。
  R3R1恢复候选双审各发现一项major：嵌套body传递未完整绑定，且intent前/postcheck失败记录域不闭合；candidate immutable rejected。
  R3R2已补全嵌套argv与全部恢复失败域，两份fresh独立审查均为0/0/0；owner-authorized cleanup已按exact-rmdir完成，
  RecoveryRecord SHA-256=`sha256:c35ae3ea7b26aaa126efc880d834afe4657793309d8873fead5e704e22fee52c`。随后owner-authorized restart的H-A为positive；
  H-B唯一调用返回durable exit 70、空stdout与完整18-byte `PREFLIGHT_UNKNOWN\n` stderr，sequence 1/2 observations已exact reread。
  按停止条件未运行H-C..H-J、C01..C16、cap变体或source，也未签发ToolBinding。当前residue含parent/preflight及c.out/c.err，cleanup未授权；
  R3R3 bounded diagnostic/recovery correction双审原始结果为`0/4/1`与`1/5/1`，有效去重`1/5/1`；0-byte读取blocker、
  TOCTOU/partial recovery、H03 compile-time失败域、case ID与canonical schema缺口未关闭，candidate immutable rejected。
  R3R4双审分别为`0/2/1`与`0/0/0`，有效结果`0/2/1`；failure observation无法表示无exit/截断stream，且
  runtime module额外输出未被record envelope闭合。candidate immutable rejected，R3按预先冻结的停止条件终止为
  `blocked-no-r3r5`，不运行attempt-2且不派生R3R5。无technical/Commit授权，历史P1证据限制、F3B2 blocked与BP05等待条件保留。
  project-level路线决策已退出custom shell/Perl standard-workflow，并独立索引
  [F4 controller route disposition](TF00_F4_CONTROLLER_ROUTE_DISPOSITION.md)。新切片只评估现有成熟controller/supervisor能力，
  固定D0-D3且任一失败即终止。`CurrentF4ControllerRouteDisposition={f4-controller-route-disposition, blocked, plan_review_failed, four-path-static-ProjectControl}; token=f4-controller-route-disposition-plan-review-failed-v1`；
  `RouteInput=retire-custom-standard-workflow; PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts={slot1=0/5/0,slot2=1/3/0}; PlanReviewEffectiveCounts=1/4/0; ControllerInventoryState=not-started; AssessmentState=not-started; TerminalDecision=not-issued; RouteTerminalState=blocked-no-automatic-successor; SourceReadAuthorization=not-granted; ExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`。
  D1双审结果为`0/5/0`与`1/3/0`，有效去重`1/4/0`；candidate universe、capability row/reducer、multi-qualified terminal、
  inconclusive/stop与closeout writer边界未闭合。候选immutable rejected，不进入D2且不自动新增步骤。
  owner随后显式要求解决finding，因此独立索引[F4 controller route disposition correction](TF00_F4_CONTROLLER_ROUTE_DISPOSITION_CORRECTION.md)；
  该切片不恢复前候选且不是自动successor。`CurrentF4ControllerRouteDispositionCorrection={f4-controller-route-disposition-correction, blocked, plan_review_failed, five-path-static-ProjectControl}; token=f4-controller-route-disposition-correction-plan-review-failed-v1`；
  `CorrectionInput=owner-explicit-resolution; PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts={slot1=1/4/1,slot2=1/3/2}; PlanReviewEffectiveCounts=2/6/2; InventoryState=not-started; AssessmentState=not-started; TerminalDecision=not-issued; RouteTerminalState=blocked-no-automatic-correction; SourceReadAuthorization=not-granted; ExecutionAuthorization=not-granted; NoAutomaticCorrection=true`。
  C1双审结果为`1/4/1`与`1/3/2`，有效去重`2/6/2`；publisher publication变换、command-surface self-use、discovery闭包、
  artifact schema/lifecycle、capacity与evidence referent drift等仍未闭合。candidate immutable rejected，不进入C2且不自动派生correction。
  owner随后明确授权在动作可控时连续完成新的固定四步路线，因此独立索引
  [F4 controller route disposition correction R2](TF00_F4_CONTROLLER_ROUTE_DISPOSITION_CORRECTION_R2.md)。
  `CurrentF4ControllerRouteDispositionCorrectionR2={f4-controller-route-disposition-correction-r2, blocked, plan_review_failed, five-path-static-ProjectControl}; token=f4-controller-route-disposition-correction-r2-plan-review-failed-v1`；
  `CorrectionInput=owner-explicit-complete-four-steps; PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts={slot1=1/2/1,slot2=2/3/1}; PlanReviewEffectiveCounts=3/3/2; PlanReviewSnapshotSHA256=sha256:f52e20c0a1adb617d589f6bbf88c94b93180b5152039a611d640e97fbf8c191a; PlanReviewRecordSHA256=sha256:287110aa764ae8c52bac91d8bf08794c002c244ea605233a42afa9c71df3c5db; InventoryState=not-started; AssessmentState=not-started; TerminalDecision=not-issued; RouteTerminalState=blocked-no-automatic-correction; SourceReadAuthorization=not-granted; ExecutionAuthorization=not-granted; NoAutomaticCorrection=true`。
  P1双审分别为`1/2/1`与`2/3/1`，有效去重`3/3/2`；capability语义、hash工具/candidate隔离、publication exactness、evidence derivation与referent/digest仍未闭合。candidate immutable rejected，P2/P3取消且不自动派生后继。P0 hash自检使用的`shasum`经Perl shebang间接启动了被评估runtime；未运行controller、target或preflight，未访问Provider source/network。
  owner随后授权继续正确的下一步。Blueprint子目录规则确认技术评估语义与机器证据不能写入Blueprint，因此不创建r25；独立索引
  [F4 controller qualification profile](TF00_F4_CONTROLLER_QUALIFICATION_PROFILE.md)。
  `CurrentF4ControllerQualificationProfile={f4-controller-qualification-profile, blocked, profile_review_failed, five-path-static-ProjectControl}; token=f4-controller-qualification-profile-review-failed-v1`；
  `ProfileInput=owner-explicit-authority-correction; ProfileCandidateState=rejected; ProfileReviewState=failed; ProfileReviewCounts={slot1=1/2/0,slot2=1/1/0}; ProfileReviewEffectiveCounts=1/3/0; ProfileReviewSnapshotSHA256=sha256:f948e57c5edf7bdc977da9879b48a8dd14f0157d9b8abda0fada524b0d930d33; InventoryState=not-authorized; TerminalDecision=not-issued; BlueprintChange=none; ContractChange=none; CandidateExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`。
  Q1双审分别为`1/2/0`与`1/1/0`，有效去重`1/3/0`；availability unknown reducer、全部evaluator identity、canonical JSON lexical rules与content digest仍未闭合。profile immutable rejected，不进入inventory且不自动派生后继。
  owner随后明确授权解决该`1/3/0`，因此独立索引
  [F4 controller qualification profile correction](TF00_F4_CONTROLLER_QUALIFICATION_PROFILE_CORRECTION.md)。
  `CurrentF4ControllerQualificationProfileCorrection={f4-controller-qualification-profile-correction, blocked, profile_review_failed, five-path-static-ProjectControl}; token=f4-controller-qualification-profile-correction-review-failed-v1`；
  `ProfileCorrectionInput=owner-explicit-q1-resolution; ProfileCandidateState=rejected; ProfileReviewState=failed; ProfileReviewCounts={slot1=1/1/0,slot2=0/0/0}; ProfileReviewEffectiveCounts=1/1/0; ProfileReviewSnapshotSHA256=sha256:8159d809a52d58fa4b4213fddcf8765fd8815265f4d28dd29ca152d930d6ed64; InventoryState=not-authorized; TerminalDecision=not-issued; BlueprintChange=none; ContractChange=none; CandidateExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`。
  C1双审分别为`1/1/0`与`0/0/0`，有效`1/1/0`；accepted publication与no-Commit冲突，observer还不能排除shebang interpreter。candidate immutable rejected，不进入inventory且不自动派生后继。
  owner随后明确授权解决该`1/1/0`，因此独立索引
  [F4 controller qualification profile delivery and observer correction](TF00_F4_CONTROLLER_QUALIFICATION_PROFILE_CORRECTION_R2.md)。
  `CurrentF4ControllerQualificationProfileCorrectionR2={f4-controller-qualification-profile-correction-r2, blocked, profile_review_failed, five-path-static-ProjectControl}; token=f4-controller-qualification-profile-correction-r2-profile-review-failed-v1`；
  `ProfileCorrectionInput=owner-explicit-c1-resolution; ProfileCandidateState=rejected; ProfileReviewState=failed; ProfileReviewCounts={slot1=0/1/0,slot2=0/0/0}; ProfileReviewEffectiveCounts=0/1/0; ProfileReviewSnapshotSHA256=sha256:80fbc5829545645ca5229cbf16cc95261d3f684d3662db651815c55a6895fad6; InventoryState=not-authorized; TerminalDecision=not-issued; BlueprintChange=none; ContractChange=none; CandidateExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`。
  R1双审分别为`0/1/0`与`0/0/0`，有效`0/1/0`；observer magic check与pathname exec之间缺少对象绑定，candidate immutable rejected，不进入inventory且不自动派生后继。
  owner随后明确授权解决该`0/1/0`，因此独立索引
  [F4 controller qualification profile descriptor-binding correction](TF00_F4_CONTROLLER_QUALIFICATION_PROFILE_CORRECTION_R3.md)。
  `CurrentF4ControllerQualificationProfileCorrectionR3={f4-controller-qualification-profile-correction-r3, blocked, profile_review_failed, five-path-static-ProjectControl}; token=f4-controller-qualification-profile-correction-r3-profile-review-failed-v1`；
  `ProfileCorrectionInput=owner-explicit-r1-resolution; ProfileCandidateState=rejected; ProfileReviewState=failed; ProfileReviewCounts={slot1=1/1/0,slot2=1/0/0}; ProfileReviewEffectiveCounts=2/1/0; ProfileReviewSnapshotSHA256=sha256:bc64ee7cf89b0a216a6c43e82f9e6d17cd534ca2cb26222701f2eb4a1491bd88; InventoryState=not-authorized; TerminalDecision=not-issued; BlueprintChange=none; ContractChange=none; CandidateExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`。
  R1双审分别为`1/1/0`与`1/0/0`，有效`2/1/0`；Bash ENOEXEC fallback、macOS fdesc exec语义与同inode内容漂移未闭合。candidate immutable rejected，不进入inventory且不自动派生后继。
  owner随后明确授权解决该`2/1/0`，因此独立索引
  [F4 controller qualification profile evaluator trust-boundary correction](TF00_F4_CONTROLLER_QUALIFICATION_PROFILE_CORRECTION_R4.md)。
  `CurrentF4ControllerQualificationProfileCorrectionR4={f4-controller-qualification-profile-correction-r4, blocked, profile_review_failed, five-path-static-ProjectControl}; token=f4-controller-qualification-profile-correction-r4-profile-review-failed-v1`；
  `ProfileCorrectionInput=owner-explicit-r3-resolution; ProfileCandidateState=rejected; ProfileReviewState=failed; ProfileReviewCounts={slot1=0/1/0,slot2=0/2/0}; ProfileReviewEffectiveCounts=0/2/0; ProfileReviewSnapshotSHA256=sha256:791750bb296dc17f3e7db6fc7077c7a863c94e4ea479a5948cbee2902fc17097; InventoryState=not-authorized; TerminalDecision=not-issued; BlueprintChange=none; ContractChange=none; CandidateExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`。
  R1双审分别为`0/1/0`与`0/2/0`，有效`0/2/0`；trust record的total schema与Mach-O allowlist/canonical mapping未闭合。candidate immutable rejected，不进入inventory且不自动派生后继。
  owner随后明确授权解决该`0/2/0`，因此独立索引
  [F4 controller qualification profile trust-record and magic correction](TF00_F4_CONTROLLER_QUALIFICATION_PROFILE_CORRECTION_R5.md)。
  `CurrentF4ControllerQualificationProfileCorrectionR5={f4-controller-qualification-profile-correction-r5, blocked, profile_review_failed, five-path-static-ProjectControl}; token=f4-controller-qualification-profile-correction-r5-profile-review-failed-v1`；
  `ProfileCorrectionInput=owner-explicit-r4-resolution; ProfileCandidateState=rejected; ProfileReviewState=failed; ProfileReviewCounts={slot1=0/1/0,slot2=0/1/0}; ProfileReviewEffectiveCounts=0/1/0; ProfileReviewSnapshotSHA256=sha256:b264692406970c75280dd8fbff5741812dac5428028cdffb8fc13a1126177f28; InventoryState=not-authorized; TerminalDecision=not-issued; BlueprintChange=none; ContractChange=none; CandidateExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`。
  R1双审均为`0/1/0`，有效`0/1/0`；post-end digest计算/写入与publication写入失败没有total终态。candidate immutable rejected，不进入inventory且不自动派生后继。
  owner随后明确终止micro-correction chain并授权重新规划第一项，因此独立索引
  [F4 controller static inventory and qualification assessment](TF00_F4_CONTROLLER_STATIC_INVENTORY_ASSESSMENT.md)。
  `CurrentF4ControllerStaticInventoryAssessment={f4-controller-static-inventory-assessment, ready, deeper_static_evidence_result_review_failed_route_closed, five-path-static-ProjectControl}; token=f4-controller-static-inventory-assessment-deep-static-evidence-review-failed-v1`；
  `PlanInput=owner-authorized-consolidated-replan; PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts={initial=1/4/0,final=1/0/0}; OwnerOverride=direct-read-only-inventory-after-plan-block; DirectInventoryState=completed; InventorySlots=112; InventoryPresent=2; InventoryAbsent=110; CandidateCount=11; AssessmentState=reviewed-complete; QualifiedCount=0; UnknownCount=7; NegativeCount=4; ResultReviewState=passed; ResultReviewCounts=0/0/0; ResultReviewSubjectSHA256=sha256:9bf2f185529c2b4a01260b173f6d228a50e682c227f3fcf22f1ec79cb109473d; TerminalDecision=bounded-universe-inconclusive; EvidenceExpansionAuthorization=owner-granted-official-docs-and-local-source-no-execution; DeepEvidenceState=completed-proposed-invalidated; DeepProposedQualifiedCount=0; DeepProposedUnknownCount=0; DeepProposedNegativeCount=11; DeepProposedDisqualifiedCount=10; DeepProposedExcludedCount=1; DeepProposedTerminalDecision=bounded-universe-no-qualified; DeepResultReviewState=failed; DeepResultReviewCounts=2/2/0; DeepResultReviewSubjectSHA256=sha256:eca59c4ec508eba395a50fd9dcac6c59df69be24801eebfba9f19d50605226d9; DeepProposalState=rejected-not-published; DeepReviewFindings=subject-execution-boundary,review-validity,evidence-candidate-binding,path-only-not-hard-contradiction; RepositoryAssetReadAuthorization=consumed-static-allowlist; ProviderSourceReadAuthorization=consumed-static-official-and-local-source; CandidateExecutionAuthorization=not-granted; NetworkAuthorization=consumed-official-docs; SubjectExecutionDeviation=shasum-started-perl; ReviewerExecutionDeviation=python3-hash-script; ResultPublicationState=deep-review-failure-published; RouteDisposition=closed-no-automatic-correction; ResultReviewModel=single-independent-no-correction; NoMicroSuccessorChain=true`。
  A1仍保留failed历史。owner随后授权的直接只读inventory已通过独立result review=`0/0/0`，其`bounded-universe-inconclusive`仍为当前有效decision。后续deeper evidence proposal的独立review=`2/2/0`，因subject/reviewer执行越界、evidence未绑定exact binary以及pathname不足以证明hard contradiction而失败；proposal未发布，route关闭且不自动修正。

### TF00 F4 route close and F5 next-unit selection (2026-09-16)

- owner接受F4当前`bounded-universe-inconclusive`并终止该静态controller路线。该结果只说明冻结的11个candidate中
  `0 qualified / 7 unknown / 3 disqualified / 1 excluded`；它不等于T5 `HypothesisDisposition`，也不把F4/T5提升为
  pass、fail或已完成technical result。
- F3B2的acquisition-transfer限制与F4的maturity/controller缺口彼此独立，继续修补任一路线都已产生过长的
  ProjectControl链。下一单元选择F5/T6 Sandbox lifecycle，因为它是主计划中F4之后的既定独立阶段，可在不消费
  F3/F4结果的情况下先做host/candidate readiness；F6/T7与F7 report仍在其后。
- 该选择不授权创建`feasibility/tf00/f5/**`、执行Apple `container`或其他sandbox/container/VM、访问network、安装
  dependency、修改host安全配置、运行technical test、形成T6 disposition或写TF00 report。已观察到Apple
  `container 1.3.0`只作为待重新锁定的候选线索，不是版本、安全、供应链、兼容或准入结论。
- F5固定三个user-visible步骤，不从finding自动派生micro-correction：
  1. 索引并完成F5 readiness/dispatch，锁定exact candidate、官方来源、版本/Digest、权限、资源、清理和停止条件，
     在同一步完成必要独立审查；
  2. 只在readiness通过后执行一次bounded sandbox lifecycle experiment并形成完整cleanup/result candidate；
  3. 对exact result做一次独立审查，通过时机械发布T6 disposition，失败时发布失败并关闭该attempt。

[F5 Sandbox lifecycle readiness and dispatch](TF00_F5_SANDBOX_LIFECYCLE_READINESS.md) 已索引。
candidate曾锁定Docker Desktop 4.87.0与cached official Alpine digest，并以repository-owned lifecycle/fencing
adapter作为reference harness；独立review确认其与F1冻结的T6 candidate family/两层reducer冲突，机械授权不完整，
且technical pre-review、deadline/cleanup、dependency review与reconnect negative fixture均未闭合。
`CurrentF5SandboxLifecycleReadiness={f5-sandbox-lifecycle-readiness, blocked, readiness_review_failed_route_closed, four-path-ProjectControl}; token=f5-sandbox-lifecycle-readiness-review-failed-route-closed-v1`；
`ReadinessCandidateState=rejected; ReadinessReviewState=failed; ReadinessReviewCounts=2/4/0; CandidateSelection=docker-desktop-4.87.0-plus-reference-harness; TechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=official-read-only-sources-consumed; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`。
第2步experiment与第3步result review/publication均取消；本attempt不自动新增correction或successor。

owner随后显式授权独立的四步T6路线，第1步索引
[F5 T6 baseline successor](TF00_F5_T6_BASELINE_SUCCESSOR.md)，但独立plan review=`2 blocker / 0 major / 0 minor`；
no-Docker边界与原F1 verifier间接执行Docker CLI冲突，且两阶段publication状态机不完整。该route已关闭，
未创建baseline files，也未授权technical candidate或bounded invocation。
`CurrentF5T6BaselineSuccessor={f5-t6-baseline-successor, blocked, plan_review_failed_route_closed, four-path-ProjectControl}; token=f5-t6-baseline-successor-plan-review-failed-route-closed-v1`；
`PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts=2/0/0; BaselineWriteAuthorization=not-granted; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`。
该 successor candidate 只拟重冻 T6 exact family set、mandatory reference fixtures 与两层 reducer；原F1六文件、
T1-T5/T7以及F2/F3结果保持不变。计划审查未通过，`feasibility/tf00/f5_baseline/**` 保持不存在。

owner于2026-09-17显式授权解决上述两个blocker，独立索引
[F5 T6 baseline successor correction](TF00_F5_T6_BASELINE_SUCCESSOR_CORRECTION.md)。
`CurrentF5T6BaselineSuccessorCorrection={f5-t6-baseline-successor-correction, blocked, plan_review_failed_route_closed, four-path-ProjectControl}; token=f5-t6-baseline-successor-correction-plan-review-failed-route-closed-v1`；
`CorrectionInput=owner-explicit-resolution-of-two-plan-blockers; PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts=1/2/1; BaselineCandidateState=not-created; BaselineValidationState=not-run; BaselineCandidateReviewState=not-run; BaselineWriteAuthorization=not-granted; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CurrentT6Baseline=none; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`。
该correction的独立P0 plan review=`1 blocker / 2 major / 1 minor`：P1残留/不可证明终态不完整，validation
failure错误删除可审查candidate，`stale-token-after-renew`缺no-CLI机器证明，counts缺pending sentinel例外。route已关闭，
未创建baseline files，未运行sandbox candidate，也不自动追加correction。

owner随后显式授权解决R1 findings，独立索引
[F5 T6 baseline successor correction R2](TF00_F5_T6_BASELINE_SUCCESSOR_CORRECTION_R2.md)。
`CurrentF5T6BaselineSuccessorCorrectionR2={f5-t6-baseline-successor-correction-r2, blocked, plan_review_failed_route_closed, four-path-ProjectControl}; token=f5-t6-baseline-successor-correction-r2-plan-review-failed-route-closed-v1`；
`CorrectionInput=owner-explicit-resolution-of-r1-findings; PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts=0/1/0; BaselineCandidateState=not-created; BaselineValidationState=not-run; BaselineArtifactState=absent; BaselineCandidateReviewState=not-run; BaselineWriteAuthorization=not-granted; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CurrentT6Baseline=none; ExternalScratchState=not-created; ReviewableDiffState=ProjectControl-only; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`。
R2独立P0 plan review=`0 blocker / 1 major / 0 minor`：CLI invocation counters未限定非负，`-1 == -1`
可伪造no-CLI pass；其余R1 findings均已闭合。route已关闭，未创建baseline files或运行sandbox candidate。

owner随后授权停止独立plan-review链，按根规则改为一次combined plan+candidate delivery；已索引
[F5 T6 combined baseline delivery](TF00_F5_T6_BASELINE_DELIVERY.md)。
`CurrentF5T6BaselineDelivery={f5-t6-baseline-delivery, accepted, t6-baseline-v1-accepted, four-path-ProjectControl-plus-six-baseline}; token=f5-t6-baseline-delivery-accepted-v1`；
`DeliveryInput=owner-authorized-combined-baseline-delivery; DeliveryCandidateState=accepted; ValidationState=passed; ValidationSummary=22-tests-plus-current-projection-r24-diff; CandidateReviewState=passed; CandidateReviewCounts=0/0/0; BaselineLocksSHA256=sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe; CurrentT6Baseline=f5-t6-baseline-v1; BaselineWriteAuthorization=consumed; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; ExternalScratchState=not-created; ReviewableDiffState=preserved; RouteDisposition=accepted-baseline-only; RemainingUserVisibleSteps=3; NoAutomaticCorrection=true`。

owner 随后授权固定三步路线中的 pre-execution technical candidate，当前由
[F5 sandbox technical candidate](TF00_F5_SANDBOX_TECHNICAL_CANDIDATE.md) 管理。
`CurrentF5SandboxTechnicalCandidate={f5-sandbox-technical-candidate, blocked, technical_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-candidate-review-failed-route-closed-v1`；
`TechnicalInput=f5-t6-baseline-v1; TechnicalCandidateState=rejected-preserved; OfflineValidationState=passed; ValidationSummary=34-tests-plus-current-runtime-projection-baseline-r24-diff; CandidateReviewState=failed; CandidateReviewCounts=1/3/0; TechnicalLocksSHA256=sha256:5ea55529982a31a4c3a539ff72a8272434e77191af4b685ef2ce771413554727; LicenseEntitlementState=owner-confirmation-required-before-create; SandboxTechnicalWriteAuthorization=consumed; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=official-read-only-sources-consumed; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=not-created; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`。
本阶段只创建并离线验证六个 technical files；Docker CLI、container、runtime outputs 与 external scratch 必须保持未执行/不存在。

owner 在该candidate独立review=`1 blocker / 3 major / 0 minor`并关闭后，显式授权独立
[F5 sandbox technical correction r2](TF00_F5_SANDBOX_TECHNICAL_CORRECTION.md)。
`CurrentF5SandboxTechnicalCorrection={f5-sandbox-technical-correction-r2, blocked, correction_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-correction-r2-review-failed-route-closed-v1`；
`CorrectionInput=owner-authorized-resolution-of-1-blocker-3-major; PredecessorCandidate=f5-sandbox-technical-candidate-v1-rejected-preserved; CorrectionCandidateState=rejected-preserved; OfflineValidationState=passed; ValidationSummary=44-tests-plus-current-pure-runtime-projection-baseline-r24-predecessor-six-diff; CandidateReviewState=failed; CandidateReviewCounts=1/1/0; CorrectionLocksSHA256=sha256:e35b01723bd277b15b340af7cb6ad985fd422a45e23ef4e422d54e0ed6a84762; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=official-read-only-sources-consumed; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=three-test-residues-removed-after-failed-review; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`。
independent exact review=`1 blocker / 1 major / 0 minor`：冻结时三个 test scratch residue 使 absence 声明不成立；
selector/pipe 异常又可留下活动 worker 与 supervisor cleanup 并发。三个 residue 已在 review 后精确清除；r2 六文件保持
rejected-preserved，不授权 invocation，本路线关闭且不自动创建 correction。

owner 随后授权独立 [F5 sandbox technical correction r3](TF00_F5_SANDBOX_TECHNICAL_CORRECTION_R3.md)，仅闭合 r2
review=`1 blocker / 1 major / 0 minor`指出的process-reap与test-residue问题。
`CurrentF5SandboxTechnicalCorrectionR3={f5-sandbox-technical-correction-r3, blocked, correction_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-correction-r3-review-failed-route-closed-v1`；
`CorrectionInput=owner-authorized-resolution-of-r2-1-blocker-1-major; PredecessorCandidate=f5-sandbox-technical-candidate-r2-rejected-preserved; CorrectionCandidateState=rejected-preserved; OfflineValidationState=passed; ValidationSummary=49-tests-plus-current-pure-runtime-projection-baseline-r24-r2-six-reap-residue-diff; CandidateReviewState=failed; CandidateReviewCounts=0/2/0; CorrectionLocksSHA256=sha256:9de44ee4818967d1cf697e1c95f40975b46946104f351b0628cfc620c23f7230; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=absent-after-49-tests; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`。
independent exact review=`0 blocker / 2 major / 0 minor`：test scratch residue 已闭合，但`Popen`后至protected `try`前仍有未回收异常窗口；无法证明reap时supervisor仍会进入reconciliation并可与存活leader并发。r3 six保持rejected-preserved，不授权invocation，本路线关闭且不自动创建correction。
本步骤未运行Docker；只在新`feasibility/tf00/f5_r3/**`中纠正异常后的process-group回收与测试临时目录收敛。

owner 随后授权独立 [F5 sandbox technical correction r4](TF00_F5_SANDBOX_TECHNICAL_CORRECTION_R4.md)，只闭合r3
review=`0 blocker / 2 major / 0 minor`指出的post-`Popen` ownership gap与unreaped-worker reconciliation gate。
`CurrentF5SandboxTechnicalCorrectionR4={f5-sandbox-technical-correction-r4, blocked, correction_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-correction-r4-review-failed-route-closed-v1`；
`CorrectionInput=owner-authorized-resolution-of-r3-0-blocker-2-major; PredecessorCandidate=f5-sandbox-technical-candidate-r3-rejected-preserved; CorrectionCandidateState=rejected-preserved; OfflineValidationState=passed; ValidationSummary=54-tests-plus-current-pure-runtime-projection-baseline-r24-r3-six-reap-residue-diff; CandidateReviewState=failed; CandidateReviewCounts=0/1/0; CorrectionLocksSHA256=sha256:e8b6a14340964152f8d38cedf83499fe3e977382d734b1e473c8a27e8e147146; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=absent-after-54-tests; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`。
independent exact review=`0 blocker / 1 major / 0 minor`：post-`Popen` gap与outer worker gate已闭合，但`docker_run`、`supervisor_cleanup`与scratch cleanup仍会丢失nested typed unreaped identity并继续cleanup/publication。r4 six保持rejected-preserved，不授权invocation，本路线关闭且不自动创建correction。
本步骤未运行Docker；只在新`feasibility/tf00/f5_r4/**`中建立zero-gap process ownership与reconciliation gate。

owner 随后授权独立 [F5 sandbox technical correction r5](TF00_F5_SANDBOX_TECHNICAL_CORRECTION_R5.md)，只闭合r4
review=`0 blocker / 1 major / 0 minor`指出的nested typed unreaped identity传播与all-group reap gate。
`CurrentF5SandboxTechnicalCorrectionR5={f5-sandbox-technical-correction-r5, blocked, correction_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-correction-r5-review-failed-route-closed-v1`；
`CorrectionInput=owner-authorized-resolution-of-r4-0-blocker-1-major; PredecessorCandidate=f5-sandbox-technical-candidate-r4-rejected-preserved; DependencyDriftDisposition=apple-container-present-unqualified-locked-no-invocation; CorrectionCandidateState=rejected-preserved; OfflineValidationState=passed; ValidationSummary=70-tests-plus-current-pure-runtime-projection-baseline-r24-r4-six-reap-ledger-residue-diff; CandidateReviewState=failed; CandidateReviewCounts=0/1/0; CorrectionLocksSHA256=sha256:cee035d8042317091caedf35c8ec65af348b3fb84af2eaf77e154c9c8cf4fd14; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=absent-after-70-tests; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`。
本步骤不运行Docker；只在新`feasibility/tf00/f5_r5/**`中闭合all-group absence gate及worker-to-supervisor identity transfer。
independent exact review=`0 blocker / 1 major / 0 minor`：record中的裸PID/PGID可能在supervisor消费前复用，remote emergency reap可误signal无关新进程组；r5 six保持rejected-preserved且不授权invocation。

owner随后授权独立 [F5 sandbox technical correction r6](TF00_F5_SANDBOX_TECHNICAL_CORRECTION_R6.md)，只闭合r5
review=`0 blocker / 1 major / 0 minor`指出的跨worker裸PID/PGID复用与误signal风险。
`CurrentF5SandboxTechnicalCorrectionR6={f5-sandbox-technical-correction-r6, accepted, bounded-experiment-result-reviewed-unknown, four-path-ProjectControl-plus-six-technical-plus-two-runtime}; token=f5-sandbox-technical-correction-r6-result-reviewed-unknown-v1`；
`CorrectionInput=owner-authorized-resolution-of-r5-0-blocker-1-major; PredecessorCandidate=f5-sandbox-technical-candidate-r5-rejected-preserved; CorrectionCandidateState=accepted-preexecution-input-consumed-once; OfflineValidationState=passed; ValidationSummary=75-tests-plus-current-pure-runtime-projection-baseline-r24-r5-six-passive-probe-reap-ledger-residue-diff; CandidateReviewState=passed; CandidateReviewCounts=0/0/0; CorrectionLocksSHA256=sha256:70208e72bb08b511edb04e27e2835542efebadfc9963578a0a287b403bbab5de; LicenseEntitlementState=owner-confirmed-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=consumed; NetworkAuthorization=workload-network-none; InstallAuthorization=not-granted; CommitAuthorization=not-granted; InvocationState=completed-result-reviewed-unknown; RuntimeRunId=234e09951fabea4263695cc2434ecbe3; RuntimeOutputState=observation-plus-result-present-reviewed-exact; RuntimeObservationSHA256=sha256:cc8a4ccb3c140cd9098ebb65f37cc965f263eb660590c8085c4355fae81f182b; RuntimeResultSHA256=sha256:831aa93ff23dee56784fe1cd07c2f27c3298239a0ee13320298b7c226524ad1b; RuntimeReduction=unknown; DockerCandidateDisposition=unknown; ReferenceDisposition=pass; WorkerReturnCode=1; SupervisorCleanupState=unknown; ContainerAbsenceState=unproven; ContainerReconciliationState=manual-action-required-not-authorized; ScratchCleanupState=succeeded; ExternalScratchState=absent-after-invocation; ResultReviewState=passed; ResultReviewCounts=0/0/0; ResultReviewManifestSHA256=sha256:536cf091b1f9917ab2c0cf4d293dbe02a8237587ed0e6b78ffe2d8cd2b8b4ebd; ReviewedResultState=accepted-as-exact-unknown; ResultPublicationState=ProjectControl-published-reviewed-unknown; TF00ProgressionState=blocked; InventoryQualificationAuthorization=not-granted; RetryAuthorization=not-granted; NoRetry=true; ReviewableDiffState=preserved; RouteDisposition=closed-reviewed-unknown-manual-reconciliation-required; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`。
本步骤不运行Docker；只在新`feasibility/tf00/f5_r6/**`把跨持久化边界的record消费降为无signal、被动bounded absence gate。
六个baseline files已冻结，22项tests、current/projection verifier、r24与diff通过；独立combined exact review=
`0 blocker / 0 major / 0 minor`。`f5-t6-baseline-v1`现为后继F5/T6 current baseline；该acceptance不授权
sandbox technical/runtime work、bounded invocation、network、install或commit，剩余固定三步。

owner随后授权独立 [F5 r6 exact-container reconciliation](TF00_F5_R6_CONTAINER_RECONCILIATION.md)，只处理r6 reviewed `unknown`结果中
三个exact task container的absence未证明状态，不改变T6结论。
`CurrentF5R6ContainerReconciliation={f5-r6-container-reconciliation, blocked, plan-review-failed-route-closed, four-path-ProjectControl}; token=f5-r6-container-reconciliation-plan-review-failed-route-closed-v1`；
`Input=f5-sandbox-technical-correction-r6-result-reviewed-unknown-v1; OwnerAuthorization=consumed-plan-only; ExactRunId=234e09951fabea4263695cc2434ecbe3; ExactNameCount=3; DockerCliSHA256=sha256:a6822407e207ff0b687419ccbe55700ffbf389d77de58ef625b3b1790d88747c; DockerDesktopLifecycleMutationAuthorization=not-granted; ExactContainerDeletionAuthorization=not-consumed; ExperimentRetryAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; PlanReviewState=failed; PlanReviewCounts=0/5/0; PlanReviewSubjectSHA256=sha256:47cc74d8710d8dafa50940e6f0249cf8050eea4720e420472d03472f8f9a6cf2; ReviewFindings=endpoint-lock,strict-absence,timeout-reap,authorization-clarity,post-execution-validation; ExecutionState=not-started; DockerInvocationState=not-run; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`。
只有独立plan review=`0/0/0`且daemon/version、完整ID、exact name、四项exact labels与隔离字段全部匹配时，才允许按full ID删除；
不启动daemon、不重跑实验、不处理foreign/ambiguous resource。

首版reconciliation plan独立review=`0/5/0`后保持blocked且未调用Docker。owner已明确授权的reconciliation目标随后索引为独立
[F5 r6 exact-container reconciliation correction](TF00_F5_R6_CONTAINER_RECONCILIATION_CORRECTION.md)，只闭合endpoint、absence、timeout/reap、authorization与post-validation五项finding。
`CurrentF5R6ContainerReconciliationCorrection={f5-r6-container-reconciliation-correction, accepted, reconciliation-complete-absence-proved, four-path-ProjectControl}; token=f5-r6-container-reconciliation-correction-accepted-v1`；
`CorrectionInput=f5-r6-container-reconciliation-plan-review-failed-0-5-0; OwnerAuthorization=consumed; ExactRunId=234e09951fabea4263695cc2434ecbe3; ExactNameCount=3; DockerCliSHA256=sha256:a6822407e207ff0b687419ccbe55700ffbf389d77de58ef625b3b1790d88747c; LocalEndpoint=unix:///Users/echo/.docker/run/docker.sock; FrozenProcessRunnerSHA256=sha256:d93897b85015a46f784ce610d4d995a16c716237874943b274f71c3da5607a15; DockerDesktopLifecycleMutationAuthorization=not-granted-not-used; ExactContainerDeletionAuthorization=not-consumed-no-present-containers; ExperimentRetryAuthorization=not-granted; NetworkAuthorization=local-unix-socket-only-consumed; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CorrectionPlanReviewState=passed; CorrectionPlanReviewCounts=0/0/0; CorrectionPlanReviewManifestSHA256=sha256:a306961c2d02e54d6371e6b36fb331d4e221dca3a9893fee152e12676787fd81; ExecutionState=succeeded; PreDockerLauncherDeviation=initial-module-search-path-missing-zero-docker-ledger-resumed-same-authorized-execution; DockerCallCount=4; DockerCallSummary=version-plus-two-full-inventories-plus-run-label-all-rc0-no-timeout-no-overflow-empty-stderr; EndpointIdentity=dev-16777234-inode-63926718-uid-501-gid-20-stable; BeforeStates=0:already-absent,1:already-absent,2:already-absent; DeletionCount=0; AfterStates=all-absent; ContainerAbsenceState=proved-after-reconciliation; DockerConfigScratchState=absent; ValidationState=passed; ValidationSummary=r6-eight-plus-current-allowlist-diff-cache-scratch; T6Disposition=unknown-unchanged; InventoryQualificationAuthorization=not-granted; RouteDisposition=accepted-container-absence-proved-t6-unchanged; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`。

owner随后授权完成F5终态路线判断；已索引
[F5 route disposition and F6 next-unit selection](TF00_F5_ROUTE_DISPOSITION_AND_F6_SELECTION.md)。
`CurrentF5RouteDispositionAndF6Selection={f5-route-disposition-and-f6-selection, accepted, f5-completed-reviewed-unknown-f6-selected, four-path-ProjectControl}; token=f5-route-disposition-and-f6-selection-accepted-v1`；
`RouteInput=f5-sandbox-technical-correction-r6-result-reviewed-unknown-v1-plus-f5-r6-container-reconciliation-correction-accepted-v1; InitialCandidateReviewState=failed; InitialCandidateReviewCounts=0/1/0; InitialCandidateManifestSHA256=sha256:15150c6f418fc6f2353188121035b87230c8047e45d0b07d8f80b3147e42b35e; InitialFinding=tf00-in-progress-versus-blocked-state-conflict; CorrectedCandidateReviewState=passed; CorrectedCandidateReviewCounts=0/0/0; CorrectedCandidateManifestSHA256=sha256:1c93ab45fc052bdb3aa5e27a2b3d0748bcbdffd0d30ddbc67b12d56ab7d2381a; T6Disposition=unknown-reviewed-unchanged; F5TerminalState=completed-reviewed-unknown; TF00CurrentState=blocked; T6RetryAuthorization=not-granted; NewT6RouteAuthorization=not-granted; NextUnitSelection=F6-T7-selected-readiness-not-dispatched; F6DispatchAuthorization=not-granted; F6TechnicalWriteAuthorization=not-granted; CloseoutProjectControlAuthorization=F6-readiness-plan-only; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; InventoryQualificationAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; ValidationState=passed; ValidationSummary=four-current-readers-plus-r6-eight-plus-reconciliation-plus-diff-cache-scratch; RemainingMacroStepsAfterThis=3; NoAutomaticSeparateCorrection=true`。
corrected v2 exact candidate已通过独立`0/0/0`审查；F5现以`completed-reviewed-unknown`收尾，F6/T7已选择为下一
closeout单元但未授权dispatch、技术写入或执行。剩余宏观阶段固定为F6/T7、T2/T3+T5 terminal-disposition audit、
F7 report/TF00 closeout三项；T6=`unknown`继续使TF00 progression/acceptance与BP05保持阻断。

owner随后授权F6/T7 readiness；已索引
[F6 T7 vendor-neutral observability readiness](TF00_F6_T7_OBSERVABILITY_READINESS.md)。
`CurrentF6T7ObservabilityReadiness={f6-t7-observability-readiness, accepted, t7-readiness-accepted-three-action-flow, four-path-ProjectControl}; token=f6-t7-observability-readiness-accepted-v1`；
`ReadinessInput=f5-route-disposition-and-f6-selection-accepted-v1; InitialPlanReviewState=failed; InitialPlanReviewCounts=0/2/0; InitialPlanManifestSHA256=sha256:e3840576c64c6e1166ae60339626a0ffa734226664ef91a1a682cc65434d14b3; InitialFindings=admission-failure-closeout-plus-listener-terminal-handoff; CorrectedPlanReviewState=passed; CorrectedPlanReviewCounts=0/0/0; CorrectedPlanManifestSHA256=sha256:248eb07b8ccdaeb861fb8857161bf17674c2cd8f1d2307c33ba5625202dc4923; TF00CurrentState=blocked; T7Disposition=not-formed; RequiredFamilies=otel-collector-plus-in-memory-telemetry-reference; CollectorVersionState=unresolved-requires-official-lock; CollectorArtifactForm=official-native-darwin-arm64-only-if-admitted; AdmissionFailureCloseout=immutable-preexecution-outcome-plus-no-candidate-record-plus-T7-unknown; ListenerHandoffGate=inherited-fd-or-kernel-port-zero-with-machine-readable-endpoint-else-preexecution-unknown; PlanWriteAuthorization=consumed; NextAction=artifact-admission-plus-combined-offline-candidate-plan; SuccessorDispatchAuthorization=not-granted; ArtifactResearchAuthorization=not-granted; ArtifactAcquisitionAuthorization=not-granted; BaselineTechnicalWriteAuthorization=not-granted; CandidateExecutionAuthorization=not-granted; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; ContainerAuthorization=not-granted; InstallAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; ValidationState=passed; ValidationSummary=four-current-readers-plus-r24-f1-route-hashes-plus-links-diff-cache-scratch; RemainingF6ActionsAfterReadiness=3; RemainingProjectMacroSteps=3; NoAutomaticStepExpansion=true`。
corrected v2 exact plan已通过独立`0/0/0`审查并accepted；它冻结F1 exact T7 families、r24 mandatory observation/veto、
native task-local Collector artifact admission、pre-execution unknown closeout、无TOCTOU listener gate、全终态cleanup与F6三段式内部流程。
T7仍未形成；下一动作是owner另行授权dispatch已accepted的F6 action 1，当前不授权网络、技术写入或Collector执行。

owner随后授权建立F6 action 1执行计划；已索引
[F6 T7 artifact admission and combined offline candidate](TF00_F6_T7_ARTIFACT_ADMISSION_OFFLINE_CANDIDATE.md)。
`CurrentF6T7ArtifactAdmissionOfflineCandidate={f6-t7-artifact-admission-offline-candidate, accepted, action-3-closeout-reviewed-unknown, four-path-ProjectControl-plus-nine-terminal}; token=f6-t7-artifact-admission-offline-candidate-closeout-reviewed-unknown-v1`；
`PlanInput=f6-t7-observability-readiness-accepted-v1; InitialPlanReviewState=failed; InitialPlanReviewCounts=1/6/0; InitialPlanManifestSHA256=sha256:26709db3ccc1ddda8ee77c7048966a7c46a1e70960e9c75556d6142ddc1c9947; InitialFindings=readiness-order-plus-process-lifecycle-plus-network-client-plus-offline-evidence-plus-publication-protocol-plus-gate-c-terminal-plus-fixture-completeness; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=0/2/0; CorrectedPlanManifestSHA256=sha256:8a91bb520561f71c0d339adebb03b8c72783d07c4ee03adb345ce590c07b0c56; CorrectedFindings=failure-evidence-retention-plus-abnormal-publication-reconciliation; SecondCorrectedPlanReviewState=failed; SecondCorrectedPlanReviewCounts=0/1/0; SecondCorrectedPlanManifestSHA256=sha256:a45478b751e7cd014f906ef486c0776549f5a4699039a0ca3c1ea7fcf8adea75; SecondCorrectedFindings=attempt-witness-temp-only-terminal-gap; ThirdCorrectedPlanReviewState=failed; ThirdCorrectedPlanReviewCounts=0/1/0; ThirdCorrectedPlanManifestSHA256=sha256:8860ff23ee6d73a8be0f1bcd12a5ad893a770ab8992e2355c507bf34f521a0be; ThirdCorrectedFindings=cleanup-unproven-no-replace-transition-conflict; FinalPlanReviewState=passed; FinalPlanReviewCounts=0/0/0; FinalPlanManifestSHA256=sha256:61fdfdd3dd27ab33377c8c8b67894b6290f2c3a1c344f0e4b7d6077d67ee1a15; TF00CurrentState=blocked; T7Disposition=unknown-reviewed; ExecutionBaseline=sha256:7098a3ce14478f21868ca61da6a27aab78a12cee; ActionIdentity=F6-actions-1-and-3-complete-action-2-skipped; CurrentGate=closed; GateAValidationState=passed; GateAValidationSummary=37-tests-plus-current-verifier-plus-compile-diff-no-side-effects; GateACandidateManifestSHA256=sha256:ecade2c989de63cd79b2247b3254dcd96b0c5edffe3067c61deac5ace3ff8f3a; GateAInitialReviewState=failed; GateAInitialReviewCounts=2/9/0; GateAInitialFindings=execution-lock-plus-admission-gates-plus-url-redaction-http-child-evidence-cache-archive-tests; GateACorrectedCandidateManifestSHA256=sha256:3d882216e51bb8c6d0ba8fca1683aac3da555c2aa222da8d56c8dd3fa5de751a; GateACorrectedReviewState=failed; GateACorrectedReviewCounts=3/5/0; GateACorrectedFindings=four-reader-execution-lock-plus-admission-success-false-positive-plus-sbom-path-escape-plus-stream-cap-plus-cleanup-classification-plus-evidence-cap-plus-bounded-macho-plus-adverse-tests; GateASecondCorrectedCandidateManifestSHA256=sha256:852c8dc99f882f90f94efd12232635d79c420398093ace61c616eca0a1195576; GateASecondCorrectedReviewState=failed; GateASecondCorrectedReviewCounts=1/2/0; GateASecondCorrectedFindings=multi-suffix-signature-detection-plus-rejected-header-evidence-plus-strict-total-transfer-cap; GateAThirdCorrectedCandidateManifestSHA256=sha256:74bf493546c5c8518d69931a167de1a0b96b2bf74adecc4d25d9b1c0fc54a047; GateAThirdCorrectedReviewState=passed; GateAThirdCorrectedReviewCounts=0/0/0; GateAFinalReviewCounts=0/0/0; GateAFinalCandidateManifestSHA256=sha256:74bf493546c5c8518d69931a167de1a0b96b2bf74adecc4d25d9b1c0fc54a047; GateAReviewState=passed; ProjectControlExecutionLock=external-manifest-required; GateBProjectControlManifestSHA256=sha256:2304c80c53e8c3b34419ff8352ca33de9c7e4d1718a9c0698c4d2d5e953ca323; PreAdmissionNamespace=f6_t7_admission_v1; TerminalPaths=admitted-offline-candidate-or-preexecution-unknown; PlanWriteAuthorization=consumed; Action1DispatchAuthorization=consumed; Action3DispatchAuthorization=consumed; NextAction=T2-T3-plus-T5-terminal-disposition-audit; AdmissionToolWriteAuthorization=consumed; OfficialSourceResearchAuthorization=consumed-single-attempt; ArtifactAcquisitionAuthorization=consumed-single-attempt; NetworkAuthorization=consumed-single-attempt; TechnicalWriteAuthorization=not-consumed-admission-failed; CollectorExecutionAuthorization=not-granted; CandidateRuntimeAuthorization=not-granted; ContainerAuthorization=not-granted; InstallAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; GateBExecutionState=completed-controlled-failure; GateBExitCode=2; GateBOutcomeReason=native-artifact-unavailable; GateBLatestStableTag=v0.161.0; GateBMatchingDarwinArm64AssetCount=0; AttemptWitnessSHA256=sha256:5ab9ddcb7d8efe834415d518c06cb8ac1d6776d03dad082222999f643c2cdf69; OfficialEvidenceBundleSHA256=sha256:1b8bd731e4b0cb31888c41ff5f46ca35e6854e9a7a8f5e312d6055e02c65b4ab; EvidenceManifestSHA256=sha256:96c4a67868afdbae92b0467fe2992572964a84f4115ba0a2de2e33347ff1f6ae; PreexecutionOutcomeSHA256=sha256:e8048ba5f8ee76695a48b9259c7d5c98d8fc18705d631631d0df17470d54a06a; Action1State=completed-controlled-preexecution-unknown; Action2State=skipped-admission-failed; Action3State=completed-terminal-evidence-reviewed; TerminalReviewState=passed; TerminalReviewCounts=0/0/0; TerminalReviewManifestSHA256=sha256:7fb4bed890015da91000da0aa0b95dfb5f9c85966132800b64b8176999c6cf49; ReviewedResultState=accepted-as-exact-unknown; F6State=completed-reviewed-unknown; RunRecordState=absent-preexecution; CandidateDispositionState=not-formed; F6ObservationResultState=absent; CollectorExecutionCount=0; CandidateState=absent; ScratchState=absent-after-reviewed-cleanup; ScratchCleanupState=succeeded; ValidationState=passed; ValidationSummary=terminal-review-0-0-0-plus-empty-candidate-reduction-plus-scratch-cleanup-plus-four-reader-diff; RemainingF6Actions=0; RemainingProjectMacroSteps=2; NoRetry=true; NoAutomaticStepExpansion=true`。
本轮只冻结static admission tool review、一次official-source research/acquisition、conditional pre-execution unknown或combined offline
candidate、exact allowlist/cache、supply-chain/listener gates与post-candidate review；未访问网络、未写technical files、未执行Collector。
final exact plan review=`0/0/0`，计划accepted；owner已dispatch action 1，当前只进行Gate A static candidate与离线审查。

### T2/T3 + T5 terminal-disposition audit (2026-09-19, accepted)

owner 已授权冻结剩余宏观阶段中的 terminal audit；独立计划已索引为
[T2/T3 and T5 terminal-disposition audit](TF00_T2_T3_T5_TERMINAL_DISPOSITION_AUDIT.md)。
`CurrentT2T3T5TerminalDispositionAudit={t2-t3-t5-terminal-disposition-audit, accepted, t2-t3-t5-reviewed-unknown, four-path-ProjectControl}; token=t2-t3-t5-terminal-disposition-audit-reviewed-unknown-v1`；
`AuditInput=f1-exact-reducer-plus-f3-current-terminal-facts-plus-f4-current-effective-result; InitialAuditReviewState=failed; InitialAuditReviewCounts=0/1/0; InitialAuditReviewManifestSHA256=sha256:c06a5b8ef0d58cb7db414678853d357b5e0520193a0989e55a02e7fa34b54cd9; InitialFinding=canonical-current-detail-not-synchronized; CorrectedAuditReviewState=passed; CorrectedAuditReviewCounts=0/0/0; CorrectedAuditReviewManifestSHA256=sha256:600bd5b72b0c43ccf17841db4b930f7e63d8c3a3c3e63c490dc664ed170f06c3; T2HypothesisDisposition=unknown; T3HypothesisDisposition=unknown; T5HypothesisDisposition=unknown; T2RunRecordState=absent-not-executed; T3RunRecordState=absent-not-executed; T5RunRecordState=absent-not-executed; T2CandidateDispositionState=not-formed; T3CandidateDispositionState=not-formed; T5CandidateDispositionState=not-formed; TemporalServerCandidateState=not-admitted; ProviderPairState=pair-definition-only; PassRuleState=not-satisfied; FailRuleState=not-satisfied; AuditReviewState=passed; TF00CurrentState=blocked; NextAction=F7-report-and-TF00-closeout; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; ValidationState=passed; ValidationSummary=four-current-readers-plus-f1-f3-f4-facts-plus-links-diff-no-side-effects; RemainingProjectMacroSteps=1; NoAutomaticStepExpansion=true`。
候选归约严格使用 F1：T2/T3 没有 admitted `temporal-server`、没有 runs 且 F3B3 未派发；T5 两个 provider
仍只有 pair definition，没有 technical candidate 或 runs。三项均不满足 pass，也没有所有 family 重现同一 accepted
BP04 failure code，故三个 T-level `HypothesisDisposition` 均归约为 `unknown`；缺失运行不得伪造成 candidate `fail` 或 candidate disposition。
首轮 exact review=`0/1/0`，唯一 canonical current-detail 同步 finding 修正后复审=`0/0/0`。本步骤未运行实验、未重试 F3/F4、未创建技术文件；audit accepted，唯一下一宏观阶段是 F7 report/TF00 closeout。

### F7 report and TF00 closeout (2026-09-20, accepted)

owner 已授权最后一个宏观阶段；独立计划已索引为 [F7 report and closeout](TF00_F7_REPORT_AND_CLOSEOUT.md)。
`CurrentTF00F7ReportCloseout={tf00-f7-report-closeout, accepted, report-reviewed-tf00-blocked-closeout, four-path-ProjectControl-plus-five-report}; token=tf00-f7-report-closeout-reviewed-v1`；
`CloseoutInput=t1-t4-pass-plus-t2-t3-t5-t6-t7-reviewed-unknown; TargetDispositionVector=T1-pass,T2-unknown,T3-unknown,T4-pass,T5-unknown,T6-unknown,T7-unknown; TargetTF00State=blocked; InitialPlanReviewState=failed; InitialPlanReviewCounts=2/1/0; InitialPlanReviewManifestSHA256=sha256:70240dc6e10fc324e23c62abec33e425276aefe20b0090431ae10c8ed8dcdfbf; InitialPlanReviewFindings=publication-state-map-plus-blueprint-authority-input-plus-negative-test-closure; InitialPlanReviewMinorFindings=none; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=1/0/0; CorrectedPlanReviewManifestSHA256=sha256:4c84e4938d8a7a018c974174a077262137df6f037520a57fd138728d352183d6; CorrectedPlanReviewFindings=incomplete-publication-state-map; CorrectedPlanReviewMinorFindings=none; FinalPlanReviewState=passed; FinalPlanReviewCounts=0/0/0; FinalPlanReviewManifestSHA256=sha256:500ed64fbe6d6bf4ae1689c8a789404b656e5af1188f929236902bbc5e5d90a8; FinalPlanReviewFindings=none; FinalPlanReviewMinorFindings=none; PlanState=accepted; ReportWriteAuthorization=consumed; A2ValidationState=passed; A2ValidationReason=none; ReportCandidateManifestSHA256=sha256:1eccedf935be7062ac5d44fec12fe7238786a1437ecdf7c9018a8f59a316d1ae; ReportSHA256=sha256:4ae5b5b67da7624a2f178df7476ab691e224168ba8983833f0173cc90c24e428; ReportInputsSHA256=sha256:47f4b43ad8807241df4b677855d9869b80330767cb9af94d03ae6283f28d2209; TF00ResultSHA256=sha256:440c4bf39a76cdb93d88c26de45d15d1c9ee595d7fde835c288245a2048389b9; VerifierSHA256=sha256:d02406a8a8da073d5b80a75c645a1e51f03dc2f158c532c838c2c01970238c5a; ReportTestsSHA256=sha256:f9e90290fc1d5afd8d7339e82a5f1ad1f1e9c2e978b5e112f7421123f333222c; ReportCandidateState=accepted; InitialReportReviewState=passed; InitialReportReviewCounts=0/0/0; InitialReportReviewManifestSHA256=sha256:1eccedf935be7062ac5d44fec12fe7238786a1437ecdf7c9018a8f59a316d1ae; InitialReportReviewFindings=none; InitialReportReviewMinorFindings=none; ReportCorrectionAuthorization=not-granted; CorrectedReportReviewState=not-started; CorrectedReportReviewCounts=none; CorrectedReportReviewManifestSHA256=none; CorrectedReportReviewFindings=none; CorrectedReportReviewMinorFindings=none; ReportReviewState=passed; TF00CloseoutState=blocked-reviewed-closeout; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; NextAction=none-TF00-closeout-complete; RemainingProjectMacroSteps=0; NoAutomaticStepExpansion=true; NoAutomaticCorrection=true`。
本阶段冻结 disposition vector 为 T1/T4=`pass`、T2/T3/T5/T6/T7=`unknown`，目标 TF00 终态为
`blocked-reviewed-closeout`。前三轮plan review分别为`2/1/0`、`1/0/0`与`1/1/0`；third correction final复审=`0/0/0`。
A2五个输出通过本地验证；九路径A3 exact review=`0/0/0`。TF00以T1/T4=`pass`、T2/T3/T5/T6/T7=`unknown`完成reviewed closeout，
剩余宏观步骤为0。没有 runtime/network/install/Commit 或 BP05 授权。

### Five-unknown resolution and BP05 readiness (2026-09-20, accepted)

owner已授权新路线第一个宏观阶段；独立assessment索引为 [Unknown resolution and BP05 readiness](TF00_UNKNOWN_RESOLUTION_AND_BP05_READINESS.md)。
`CurrentTF00UnknownResolutionBP05Readiness={tf00-unknown-resolution-bp05-readiness, accepted, five-unknown-resolution-route-reviewed, four-path-ProjectControl}; token=tf00-unknown-resolution-bp05-readiness-reviewed-v1`；
`Input=f7-reviewed-tf00-blocked-closeout-v1; DispositionVector=T1-pass,T2-unknown,T3-unknown,T4-pass,T5-unknown,T6-unknown,T7-unknown; AssessmentScope=T2-T3-T5-T6-T7-only; T2Route=distinct-temporal-successor-required; T3Route=combined-with-T2-distinct-temporal-successor-required; T5Route=mature-versus-custom-dual-provider-comparison-required; T6Route=current-f5-baseline-candidate-comparison-required; T7Route=official-container-or-source-artifact-successor-comparison-required; BlueprintRevisionDecision=not-required-on-current-evidence; BP05Readiness=blocked; ExecutionOrder=T6-then-T2-T3-then-T7-then-T5; Stage2Authorization=not-granted; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; InitialReviewState=failed; InitialReviewCounts=1/1/0; InitialReviewManifestSHA256=sha256:22692676e434f2979a76064aad78461b9a410f6d78bbf60161b8640370156687; InitialReviewFindings=t6-current-baseline-supersession-ignored-plus-t5-custom-route-preselected-before-comparison; CorrectedReviewState=passed; CorrectedReviewCounts=0/0/0; CorrectedReviewManifestSHA256=sha256:cb1bc4283c7b1014273b1c2e1c82940ec9bfa5ac696afb8d8450cd5df4bd5fb5; CorrectedReviewFindings=none; CorrectionBudget=consumed; NextAction=owner-authorization-required-for-stage2-U1-T6-current-baseline-candidate-decision; RemainingProjectMacroStages=2; NoAutomaticStepExpansion=true`。
本阶段只读消费F7 closeout并冻结T2/T3/T5/T6/T7 distinct-successor或upstream-revision触发条件；首轮独立审查的`1/1/0`指出T6遗漏accepted F5 baseline supersession、T5过早预选custom路线，唯一correction已改为T6 current F5 baseline comparison和T5 mature-versus-custom comparison，独立复审=`0/0/0`，本阶段已接受。不运行candidate、不联网、不修改Blueprint、不启动BP05。

### T6 current-baseline candidate decision (2026-09-20, in progress)

owner已授权Stage 2的U1；独立索引为 [T6 current-baseline candidate decision](TF00_T6_CURRENT_BASELINE_CANDIDATE_DECISION.md)。
`CurrentTF00T6CurrentBaselineCandidateDecision={tf00-t6-current-baseline-candidate-decision, accepted, apple-container-1.4.1-technical-successor-route-reviewed, four-path-ProjectControl}; token=tf00-t6-current-baseline-candidate-decision-reviewed-v1`；
`Input=tf00-unknown-resolution-bp05-readiness-reviewed-v1-plus-f5-t6-baseline-v1; Stage2State=in_progress-U1-accepted; CandidateFamilies=apple-container,boxlite,docker-desktop,t6-reference-harness; CurrentT6Baseline=f5-t6-baseline-v1; BaselineLocksSHA256=sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe; DecisionScope=current-version-platform-license-security-supply-chain-local-capability-and-exit-cost; Stage2U1ResearchAuthorization=consumed; NetworkAuthorization=official-read-only-research-and-review-correction-consumed; LocalInventoryAuthorization=read-only-version-file-and-app-metadata-consumed; RuntimeCandidateAuthorization=not-granted; ContainerAuthorization=not-granted; InstallAuthorization=not-granted; CredentialAuthorization=not-granted; TechnicalSuccessorAuthorization=not-granted; BaselineSuccessorAuthorization=not-granted; BP04Authorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; ResearchState=completed-with-security-source-correction; LocalInventory=macOS-26.6.2-arm64-plus-apple-container-1.4.1-plus-boxlite-absent-plus-docker-desktop-4.87.0; OfficialCurrent=apple-container-1.4.1,boxlite-0.10.2,docker-desktop-4.91.0; CandidateDecision=current-baseline-technical-successor-ready; SelectedMatureCandidate=apple-container-1.4.1-local-signed; MandatoryReference=t6-reference-harness-v1; DeferredCandidates=boxlite-0.10.2-install-and-security-metadata-gap-plus-docker-desktop-4.91.0-upgrade-entitlement-and-new-input-required; BaselineSuccessorDecision=not-required; UpstreamRevisionDecision=not-required; InitialReviewState=failed; InitialReviewCounts=0/1/0; InitialReviewManifestSHA256=sha256:0a602e69d540ec2d21993f92b72eb1e52500d419fa0473b112d24f3a09e959a8; InitialReviewFindings=apple-container-direct-advisory-set-omitted; CorrectionState=completed-direct-apple-container-policy-and-six-advisories; CorrectedReviewState=passed; CorrectedReviewCounts=0/0/0; CorrectedReviewManifestSHA256=sha256:9a8963c37b8cbe1eea55c71c00df13ab1eecb2b78e4e8dd4a67522f5bb85cc94; CorrectedReviewFindings=none; DecisionState=accepted; NextAction=owner-authorization-required-for-apple-container-1.4.1-technical-successor-plan; RemainingProjectMacroStages=2-including-stage2; NoAutomaticStepExpansion=true`。
本切片只允许official read-only research与local version/file/app metadata inventory；不运行candidate、连接daemon、创建container/VM、安装、读取credential、修改baseline/Blueprint/BP05或提交。

### F3B2 transfer no-record publication-order dispatch successor (2026-09-01, accepted)

- [F3B2 transfer no-record publication-order dispatch successor](TF00_F3B2_TRANSFER_NO_RECORD_PUBLICATION_ORDER_DISPATCH_SUCCESSOR.md)
  已索引为 `TF00-F3B2-TRANSFER-NORECORD-D-PUB-CORR`。它只纠正原 dispatch 的内部顺序冲突：canonical bytes 与 owned
  source inode 必须由同一 verifier 完整 precommit 验证，atomic no-replace move 证明 final output 与已验证 inode/bytes 相同，
  且 commit 为最后操作。其他 enum/schema/binding/deadline/signal/cleanup 边界不变。首轮 independent plan review=`0 blocker /
  0 major / 1 minor`，唯一 current-writer finding 已修正；exact re-review=`0 blocker / 0 major / 0 minor`，successor accepted。
  只授权 r4 更新适用输入并重新 plan review；不创建技术文件，不授权 network/acquisition/retry/F3B3，F3B2 继续 blocked。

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

## TF00 T6 Apple Container 1.4.1 technical successor（U4 result review failed）

owner已授权Stage 2的U2；独立索引为 [Apple Container 1.4.1 technical successor](TF00_T6_APPLE_CONTAINER_1_4_1_TECHNICAL_SUCCESSOR.md)。
`CurrentTF00T6AppleContainerTechnicalSuccessor={tf00-t6-apple-container-technical-successor, accepted, u4-result-review-failed, four-path-ProjectControl-plus-seven-technical-plus-two-runtime}; token=tf00-t6-apple-container-u4-result-review-failed-v1`；
`PlanInput=tf00-t6-current-baseline-candidate-decision-reviewed-v1; Stage2State=in_progress-U4-result-review-failed; TechnicalIdentity=tf00-t6-apple-container-technical-successor-r1; AppleCandidate=apple-container-1.4.1-local-signed-v1; MandatoryReference=t6-reference-harness-v1; CarryForwardDocker=docker-desktop-4.87.0-local-v1-reviewed-unknown-no-retry; BoxLiteRow=boxlite-unavailable-local-v2; Baseline=f5-t6-baseline-v1; BaselineLocksSHA256=sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe; AppleCLISHA256=sha256:50edb17e6f1016c135cb9eed6f60cf9302d0091b39d67e155e952201848ac9c4; Host=macOS-26.6.2-arm64; WorkloadImage=docker.io/library/alpine@sha256:fd791d74b68913cbb027c6546007b3f0d3bc45125f797758156952bc2d6daf40; PlanWriteAuthorization=consumed; OfficialSourceResearchAuthorization=consumed-with-review-correction; TechnicalCandidateWriteAuthorization=consumed-U3; RuntimeAuthorization=consumed-once; DaemonAuthorization=consumed-once; NetworkArtifactAuthorization=not-consumed; ContainerAuthorization=not-consumed; InstallAuthorization=not-granted; CredentialAuthorization=consumed-no-query; BP05Authorization=not-granted; CommitAuthorization=not-granted; U4Invocation=d42d8f3ae87de6b92dd9786dbf5ba770; U4CandidateManifestSHA256=sha256:9a4fa451164b9947842d675d6213a0155b6fcddf0330e3a02b891432dca94ee8; U4ObservationSHA256=sha256:c4c834ec1f2e2018177b71462624666cbbb1aeda2bcac19b374cc93099055908; U4ResultSHA256=sha256:6b0b151a396ef9768668272ba3e3a9ac170b7ff01aa3e7901cff9762441737b9; U4ReviewState=failed; U4ReviewCounts=0/1/0; U4Finding=u4-apple-cli-call-count-not-reconstructable; U4PublicationState=rejected; T6Disposition=unknown; TF00State=blocked; BP05Readiness=blocked; U3CandidateState=accepted-preexecution-only; U3CandidateFiles=7; U3RuntimeOutputs=absent-at-U3; U4RuntimeOutputs=present-for-review; U3OfflineVerifier=passed; U3OfflineTests=10; U3LocksSHA256=sha256:72c3b15303ef4327c087d3050c259cf6221c17efc0dd8f2ba66830c224f11c8c; U3ManifestSHA256=external-review-subject; U3ReviewState=passed; PlanState=accepted; NextAction=u4-result-correction-plan-review; RemainingStage2WorkPackets=1-U4-correction-plan-review; RemainingProjectMacroStages=2-including-stage2; NoAutomaticStepExpansion=true`。
本work packet只冻结U3 static seven-file candidate和U4 owner-gated one-shot invocation边界；不连接或启动Apple service，不拉取镜像，不创建container/VM/network，不写technical/runtime files，不修改baseline/Blueprint/BP05或提交。

### U4 result review closeout

U4唯一invocation=`d42d8f3ae87de6b92dd9786dbf5ba770`在foreign-state gate前置失败，`mutation_count=0`，没有Apple run、reference run、image pull、container/network mutation、BoxLite/Docker调用或Keychain query。两个runtime candidates的observation/result binding、foreign-state abort、cleanup状态与unknown reduction均可复核，但独立exact review为`0 blocker / 1 major / 0 minor`：`mutation.apple_cli_calls=2`无法由一条Apple CLI `status`和一条独立launchd query重构，缺少第二次CLI调用或ledger digest。该Major阻止publication；原invocation不可retry，runtime candidates不可原位修正。下一步只允许在owner授权后索引独立result-correction切片，并重新审查修正后的候选。

### TF00 T6 Apple Container U4 result correction (plan review pending)

独立索引为 [TF00 T6 Apple Container U4 result correction](TF00_T6_APPLE_CONTAINER_U4_RESULT_CORRECTION.md)。
`CurrentTF00T6AppleContainerU4ResultCorrection={tf00-t6-apple-container-u4-result-correction, accepted, correction-result-reviewed-unknown, four-path-ProjectControl-plus-two-runtime}; token=tf00-t6-apple-container-u4-result-correction-reviewed-unknown-v1`；
`CorrectionInput=u4-result-review-failed-v1; PredecessorInvocation=d42d8f3ae87de6b92dd9786dbf5ba770; PredecessorObservationSHA256=sha256:c4c834ec1f2e2018177b71462624666cbbb1aeda2bcac19b374cc93099055908; PredecessorResultSHA256=sha256:6b0b151a396ef9768668272ba3e3a9ac170b7ff01aa3e7901cff9762441737b9; PredecessorManifestSHA256=sha256:9a4fa451164b9947842d675d6213a0155b6fcddf0330e3a02b891432dca94ee8; CorrectionScope=mutation.apple_cli_calls-only; OriginalInvocationRetry=false; OriginalRuntimeFilesImmutable=true; CorrectedCandidateState=accepted-reviewed-unknown; PlanReviewState=passed; PlanReviewCounts=0/0/0; CandidateWriteAuthorization=granted-two-exact-paths; CandidateValidationState=passed; CandidateReviewState=passed; CandidateReviewCounts=0/0/0; CandidateReviewManifestSHA256=external-review-subject; CorrectedObservationSHA256=sha256:699c15f236c9e941f75c0d21c5047fb9e150e5ed97ba15f7462a14f4dc691dfa; CorrectedResultSHA256=sha256:22bfdea3503bef5fef472458d9b16f42ade8359649c60877d59b440e0ba138d6; ReviewedResultState=accepted-as-exact-unknown; ResultPublicationState=ProjectControl-published-reviewed-unknown; T6Disposition=unknown; TF00State=blocked; BP05Readiness=blocked; NetworkAuthorization=not-granted; AppleRuntimeAuthorization=not-granted; KeychainAuthorization=not-granted; CommitAuthorization=not-granted; RouteDisposition=accepted-reviewed-unknown; RemainingUserVisibleSteps=0; NoAutomaticRetry=true; NoInPlaceCorrection=true`。
本阶段只审查修正计划，不创建候选、不运行Apple/Docker/BoxLite、不访问Keychain或网络。

## TF00 Stage 2 U2 T2/T3 combined durable-runtime route

`CurrentTF00T2T3CombinedDurableRuntimeRoute={tf00-t2-t3-combined-durable-runtime-route, accepted, static-candidate-reviewed-preexecution-blocked, four-path-ProjectControl-plus-six-technical}; token=tf00-t2-t3-combined-durable-runtime-route-static-candidate-reviewed-v1`

`Input=tf00-unknown-resolution-bp05-readiness-reviewed-v1-plus-f1-exact-reducer-plus-r24; Stage2State=in_progress-U2-static-candidate-reviewed-preexecution-blocked; CandidateFamilies=temporal-server,python-state-machine-reference; T2Disposition=unknown; T3Disposition=unknown; SharedRuntimeCandidate=temporal-server-1.32.0-via-cli-1.9.1-sqlite-v1-preexecution-blocked; StaticCandidateManifestSHA256=sha256:cea45a71e3ed83cd4638d25dd772831f729eb53d5c85aeefe481d1b521587586; StaticCandidateFiles=6; PlanFreezeAuthorization=consumed; OfficialSourceResearchAuthorization=consumed-with-review-correction; CandidateWriteAuthorization=consumed; InitialCandidateReviewState=failed; InitialCandidateReviewCounts=0/5/0; InitialCandidateReviewManifestSHA256=sha256:b6ca83bd715ee1eaf74ad5e6b0cdd5a20d39922ebd3479fecf29d72e83da59f6; InitialCandidateFindings=migration-schema-lock-plus-provenance-validation-plus-command-isolation-plus-authority-separation-plus-reader-authorization-sync; InitialCandidateCorrectionState=completed; CorrectedCandidateReviewState=failed; CorrectedCandidateReviewCounts=0/4/1; CorrectedCandidateReviewManifestSHA256=sha256:d37b4857eb62c7f042439c238f22d6f341bf946af81e911a7a3bfbb7f4206a55; CorrectedCandidateFindings=migration-semantic-validation-plus-operational-envelope-plus-authority-authorization-lock-plus-evidence-identity-lock; CorrectedCandidateMinorFindings=reference-exec-validation; SecondCandidateCorrectionState=completed; SecondCorrectedCandidateReviewState=passed; SecondCorrectedCandidateReviewCounts=0/0/0; SecondCorrectedCandidateReviewManifestSHA256=sha256:cea45a71e3ed83cd4638d25dd772831f729eb53d5c85aeefe481d1b521587586; SecondCorrectedCandidateReviewFindings=none; StaticCandidateState=accepted-preexecution-only; CandidateValidationState=passed; CandidateValidationSummary=offline-verifier-plus-19-tests-plus-17-mutation-probes-plus-four-reader-json-diff-no-runtime; PythonSDKRequirement=>=3.10; HostPython=3.9.6; PreexecutionState=blocked-toolchain-artifact-runtime-and-fixture; NextAction=owner-authorization-required-for-toolchain-artifact-fixture-bounded-runtime-successor-plan; SuccessorPlanAuthorization=not-granted; ArtifactAcquisitionAuthorization=not-granted; RuntimeAuthorization=not-granted; RuntimeNetworkAuthorization=not-granted; InstallAuthorization=not-granted; CredentialAuthorization=not-granted; ResultPublicationAuthorization=not-granted; BP04Authorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; NoRetry=true; NoAutomaticStepExpansion=true`

当前 U2/T2+T3 已以独立计划 [T2/T3 combined durable-runtime route](TF00_T2_T3_COMBINED_DURABLE_RUNTIME_ROUTE.md) 冻结并接受为 preexecution ProjectControl 输入。official-source research 与六文件 static candidate write 已消费；首轮 review=`0/5/0` 与第二轮 review=`0/4/1` 的全部 finding 已修正，second-corrected manifest 的第三轮独立 review=`0/0/0`，静态候选接受为 preexecution-only input。Temporal CLI `1.9.1`/embedded Server `1.32.0`/SQLite execution schema `0.11` + visibility `0.1` 与 Python SDK `1.33.0` 已静态锁定；本机 Python `3.9.6` 不满足 SDK `>=3.10`，candidate 继续 `preexecution-blocked`。没有 artifact acquisition、安装、Temporal server/worker/workflow/database、runtime network、credential 或 result publication。下一步是在同一 U2 内索引 toolchain/artifact/fixture/bounded-runtime successor plan；T2/T3 继续为 `unknown`，Stage 2 后续固定 work packet 为 T7 与 T5，宏观阶段数保持 2。

### T2/T3 toolchain, artifact, fixture, and bounded-runtime successor plan (2026-09-21, in progress)

独立计划 [T2/T3 toolchain, artifact, fixture, and bounded-runtime successor](TF00_T2_T3_TOOLCHAIN_ARTIFACT_FIXTURE_BOUNDED_RUNTIME_SUCCESSOR.md) 已索引并通过独立 exact plan review=`0/0/0`。它只消费已审查的六文件 static candidate，绑定 manifest `sha256:cea45a71e3ed83cd4638d25dd772831f729eb53d5c85aeefe481d1b521587586`，并冻结 task-local Python `>=3.10`、Temporal CLI/SDK acquisition、runtime namespace、T2/T3 fixture/evidence separation、loopback/SQLite/resource envelope、cleanup 与 independent result review 的顺序。六文件 technical candidate 已在独立 namespace 创建，offline verifier、8 项 candidate tests、static verifier、19 项 static tests 与 `git diff --check` 均通过；但 independent technical-candidate review=`0/3/0`，candidate 已 `rejected-preserved`。三个 Major 为 authority/auth/Python lock、T2/T3 evidence identity/count separation、fixture authority/veto/observation semantic binding。没有 official-source research、下载、安装、fixture writer、server/worker/workflow/database/listener、runtime network、credential 或 result publication；下一步必须先取得 distinct correction plan authorization，T2/T3 仍为 `unknown`，Stage 2 仍保留 T7 与 T5 两个固定 work packet，宏观阶段总数不变。

`CurrentTF00T2T3ToolchainArtifactFixtureBoundedRuntimeSuccessor={tf00-t2-t3-toolchain-artifact-fixture-bounded-runtime-successor, blocked, technical_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-technical}; token=tf00-t2-t3-toolchain-artifact-fixture-bounded-runtime-successor-review-failed-route-closed-v1`

`Input=tf00-t2-t3-combined-durable-runtime-route-static-candidate-reviewed-v1; StaticCandidateManifestSHA256=sha256:cea45a71e3ed83cd4638d25dd772831f729eb53d5c85aeefe481d1b521587586; Stage2State=blocked-U2-technical-candidate-review-failed; T2Disposition=unknown; T3Disposition=unknown; HostPython=3.9.6; RequiredTaskLocalPython=>=3.10; StaticCandidateState=accepted-preexecution-only; TechnicalCandidateState=rejected-preserved; TechnicalCandidateNamespace=feasibility/tf00/t2_t3_runtime_v1; TechnicalCandidateFiles=6; TechnicalLocksSHA256=sha256:41393719fa053efa6b49d707002b2adb843e58b418e8b3ad5a49c120a47412e5; PlanWriteAuthorization=owner-authorized-consumed; PlanReviewState=passed; PlanReviewCounts=0/0/0; TechnicalCandidateWriteAuthorization=consumed; CandidateValidationState=passed; CandidateValidationSummary=offline-verifier-plus-8-tests-plus-static-verifier-plus-19-tests-plus-git-diff-check; TechnicalCandidateReviewState=failed; TechnicalCandidateReviewCounts=0/3/0; TechnicalCandidateReviewFindings=authority-provenance-and-authorization-locks-plus-t2-t3-evidence-identity-separation-plus-fixture-authority-veto-semantic-binding; OfficialSourceResearchAuthorization=not-granted; ToolchainArtifactAcquisitionAuthorization=not-granted; InstallAuthorization=not-granted; FixtureWriterAuthorization=not-granted; RuntimeAuthorization=not-granted; RuntimeNetworkAuthorization=not-granted; CredentialAuthorization=not-granted; ResultPublicationAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; NextAction=owner-authorization-required-for-distinct-technical-candidate-correction-plan; NoRetry=true; NoAutomaticStepExpansion=true`

### T2/T3 runtime candidate correction plan

`CurrentTF00T2T3RuntimeCandidateCorrection={tf00-t2-t3-runtime-candidate-correction, accepted, candidate-reviewed-preexecution-blocked, this-plan-plus-five-readers}; token=tf00-t2-t3-runtime-candidate-correction-candidate-reviewed-v1`

`Input=tf00-t2-t3-toolchain-artifact-fixture-bounded-runtime-successor-review-failed-route-closed-v1; PredecessorCandidate=tf00-t2-t3-runtime-candidate-v1; PredecessorLocksSHA256=sha256:41393719fa053efa6b49d707002b2adb843e58b418e8b3ad5a49c120a47412e5; StaticCandidateManifestSHA256=sha256:cea45a71e3ed83cd4638d25dd772831f729eb53d5c85aeefe481d1b521587586; OwnerAuthorization=consumed; PlanReviewState=passed; PlanReviewCounts=0/0/0; CorrectionCandidateState=accepted-preexecution-only; CorrectionCandidateNamespace=feasibility/tf00/t2_t3_runtime_v2; CorrectionLocksSHA256=sha256:dbc54ed785fe44b94fadfa4741e4c885036d9e32cda24b16bf6fe611a32765dd; CorrectionCandidateWriteAuthorization=consumed; CandidateValidationState=passed; CandidateValidationSummary=offline-verifier-plus-15-tests-plus-static-verifier-19-tests-plus-v1-regression-8-tests-plus-git-diff-check; CandidateReviewState=passed; CandidateReviewCounts=0/0/0; CandidateReviewSubjectSHA256=sha256:dbc54ed785fe44b94fadfa4741e4c885036d9e32cda24b16bf6fe611a32765dd; ArtifactAcquisitionAuthorization=not-granted; InstallAuthorization=not-granted; FixtureExecutionAuthorization=not-granted; RuntimeAuthorization=not-granted; RuntimeNetworkAuthorization=not-granted; CredentialAuthorization=not-granted; ResultPublicationAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; RouteDisposition=accepted-preexecution-only; NextAction=owner-authorization-required-for-toolchain-artifact-acquisition; NoRetry=true; NoAutomaticStepExpansion=true`

旧六文件 candidate 保持 immutable rejected-preserved。correction plan 与 v2 candidate 的独立 exact review 均为 `0/0/0`；新的六文件 `t2_t3_runtime_v2` namespace 已创建并通过 offline verifier、15 项 correction tests、static 19 项 tests、v1 regression 8 项 tests 与 `git diff --check`，locks digest 为 `sha256:dbc54ed785fe44b94fadfa4741e4c885036d9e32cda24b16bf6fe611a32765dd`，candidate 已接受为 preexecution-only input。它只处理 authority/provenance 与 authorization/Python blocker lock、T2/T3 evidence identity/count separation、fixture authority/veto/observation semantic binding，并新增 static `comparison` separation 与 reference `observation_only_fields` 的 exact projection；owner 已授权独立 toolchain/artifact acquisition 计划，其 plan corrected review=`0/0/0`；三文件 candidate 的独立 review=`1/3/0`，现为 rejected-preserved，路线关闭且下一步须 owner 授权 distinct correction plan。

### T2/T3 toolchain and artifact acquisition plan

`CurrentTF00T2T3ToolchainArtifactAcquisition={tf00-t2-t3-toolchain-artifact-acquisition, blocked, acquisition-technical-candidate-review-failed-route-closed, this-plan-plus-six-readers}; token=tf00-t2-t3-toolchain-artifact-acquisition-candidate-review-failed-route-closed-v1`

`Input=tf00-t2-t3-runtime-candidate-correction-candidate-reviewed-v1; StaticCandidateManifestSHA256=sha256:cea45a71e3ed83cd4638d25dd772831f729eb53d5c85aeefe481d1b521587586; CorrectionLocksSHA256=sha256:dbc54ed785fe44b94fadfa4741e4c885036d9e32cda24b16bf6fe611a32765dd; OwnerAuthorization=consumed; OfficialSourceResearchAuthorization=consumed; PlanReviewState=passed; InitialPlanReviewCounts=1/7/1; PlanCorrectionState=completed; CorrectedPlanReviewCounts=0/0/0; PythonSelection=cpython-3.14.7-source-build; ArtifactAcquisitionAuthorization=granted-not-consumed-candidate-review-failed; InstallAuthorization=granted-not-consumed-candidate-review-failed; AcquisitionTechnicalCandidateWriteAuthorization=consumed; AcquisitionTechnicalCandidateState=rejected-preserved; AcquisitionTechnicalCandidateNamespace=feasibility/tf00/t2_t3_toolchain_acquisition_v1; AcquisitionTechnicalCandidateFiles=3; AcquisitionTechnicalCandidateManifestSHA256=sha256:ba40afad8a603d5ed33d633b2ce817668379a2c62aa2c0f80a4be3bbc17240b8; CandidateValidationState=passed; CandidateValidationSummary=offline-verifier-plus-static-19-plus-v1-8-plus-v2-15-plus-git-diff-check; InitialAcquisitionTechnicalCandidateReviewState=failed; InitialAcquisitionTechnicalCandidateReviewCounts=1/3/0; InitialAcquisitionTechnicalCandidateFindings=process-signal-cleanup-plus-final-verifier-recomputation-plus-homebrew-linkage-and-macho-scope-plus-cli-release-license-provenance; AcquisitionTechnicalCandidateCorrectionAuthorization=not-granted; AcquisitionExecutionState=not-started; FixtureExecutionAuthorization=not-granted; RuntimeAuthorization=not-granted; RuntimeNetworkAuthorization=not-granted; CredentialAuthorization=not-granted; ResultPublicationAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; T2Disposition=unknown; T3Disposition=unknown; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; NextAction=owner-authorization-required-for-distinct-acquisition-technical-candidate-correction-plan; NoRetry=true; NoFallback=true; NoRuntime=true; NoAutomaticCorrection=true; NoAutomaticStepExpansion=true`

独立 [T2/T3 toolchain and artifact acquisition](TF00_T2_T3_TOOLCHAIN_ARTIFACT_ACQUISITION.md) 计划已索引。owner authorization 与 official-source research 已消费；计划选择官方 CPython `3.14.7` 源码 task-local build，并锁定 CLI、SDK 与完整四-wheel runtime dependency closure。计划初审=`1/7/1` 的 finding 已修正且 corrected exact review=`0/0/0`。三文件 acquisition technical candidate 已创建并通过 offline verifier、static 19 项、v1 8 项、v2 15 项测试与 `git diff --check`，但独立 exact review=`1 blocker / 3 major / 0 minor`；candidate 已 `rejected-preserved`。finding 为 process/signal cleanup Blocker，以及 final verifier、Homebrew linkage/Mach-O scope、CLI release/signing/license provenance 三个 Major。本路线关闭且不自动修正；未下载或安装，root/record 均不存在。下一步须 owner 授权 distinct correction plan；fixture execution、runtime、credential、result publication 与 T2/T3 disposition 仍未授权。

## Current T2/T3 acquisition candidate correction

The predecessor acquisition candidate remains immutable
`rejected-preserved`. The distinct [T2/T3 acquisition candidate correction](TF00_T2_T3_TOOLCHAIN_ARTIFACT_ACQUISITION_CORRECTION.md)
plan passed independent exact review=`0/0/0`. The owner authorized and
consumed the distinct v2 three-file candidate write. Its independent exact
review returned `1 blocker / 3 major / 0 minor`; the candidate is immutable
`rejected-preserved` and this route is closed without automatic correction.
The Blocker is unauthenticated direct use of internal watchdog/exec-wrapper
entry points after a future execution gate opens. The Majors are incomplete
exact dependency/installed-requirement validation, missing all-architecture
Mach-O inspection, and incomplete total/verification/cleanup deadline plus
resource-cap enforcement. No acquisition, install or runtime action started.

`CurrentTF00T2T3ToolchainArtifactAcquisitionCorrection={tf00-t2-t3-toolchain-artifact-acquisition-correction, blocked, candidate-review-failed-route-closed, this-plan-plus-seven-readers}; token=tf00-t2-t3-toolchain-artifact-acquisition-correction-candidate-review-failed-route-closed-v1`

`Input=tf00-t2-t3-toolchain-artifact-acquisition-candidate-review-failed-route-closed-v1; PredecessorCandidate=tf00-t2-t3-toolchain-acquisition-v1; PredecessorCandidateManifestSHA256=sha256:ba40afad8a603d5ed33d633b2ce817668379a2c62aa2c0f80a4be3bbc17240b8; PredecessorReviewCounts=1/3/0; OwnerAuthorization=consumed; InitialPlanReviewState=failed; InitialPlanReviewCounts=1/2/1; InitialPlanReviewSubjectSHA256=sha256:b578d1ddd607d636eee679d34337efbfd972fb745ad76e5cb7ea8dfedcc020bd; InitialPlanReviewFindings=process-identity-signal-publication-plus-metadata-claim-order-plus-inherited-contract-binding-plus-v1-hash-wording; PlanCorrectionState=completed; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=1/2/1; CorrectedPlanReviewSubjectSHA256=sha256:3a323cd040746099d2b3fd5b938d5d59194cbd16ee35d748dad9cbbbc03fe206; CorrectedPlanReviewFindings=host-sigwait-and-separated-supervisor-kill-plus-incomplete-inherited-overrides-plus-static-dynamic-final-verification-plus-status-link; SecondPlanCorrectionState=completed; SecondCorrectedPlanReviewState=failed; SecondCorrectedPlanReviewCounts=1/0/1; SecondCorrectedPlanReviewSubjectSHA256=sha256:98ccf89af24e663adfe213fe2a713b97ab5a42137622961d45729737fa1da98e; SecondCorrectedPlanReviewFindings=sigchld-zombie-pin-and-unresponsive-supervisor-plus-nine-item-wording; ThirdPlanCorrectionState=completed; ThirdCorrectedPlanReviewState=failed; ThirdCorrectedPlanReviewCounts=1/1/0; ThirdCorrectedPlanReviewSubjectSHA256=sha256:6823efa99e7988a3c9af19b99e90fb8fba01a8a1470c7d86810be4b2d23448c8; ThirdCorrectedPlanReviewFindings=active-command-parent-death-orphan-plus-process-observer-recursion; FourthPlanCorrectionState=completed; FourthCorrectedPlanReviewState=passed; FourthCorrectedPlanReviewCounts=0/0/0; FourthCorrectedPlanSHA256=sha256:58ba6a66b41e47305defd9362a5cfa0bfc0ca80038d4dfc121ee676cb191155d; FourthCorrectedPlanReviewSubjectSHA256=sha256:fdc4693e86b7bca262458b5fbbd24a50dd8a2f0903c6e1d1696b8cdaa876f2f5; CorrectionCandidateWriteAuthorization=consumed; CorrectionCandidateState=rejected-preserved; CandidateValidationState=passed-with-reviewer-nonrepeat-fault-observation; CandidateValidationSummary=offline-verifier-20-static-17-process-fault-19-mutation-plus-compile-plus-static-19-plus-v1-8-plus-v2-15-plus-direct-gates-plus-predecessor-projection-preservation-plus-git-diff-check-plus-reviewer-first-descendant-fault-nonzero-then-four-full-and-twenty-focused-passes; CorrectionCandidateLocksSHA256=sha256:c6b553b629c94616bb88d90c3cf547af1ca0a5079c53d03b073748d0f5d8ba51; CorrectionCandidateSubjectSHA256=sha256:8a7fdf35ce7fac1e301c65506b271046370c0ccc2c8c500c81e6dcc78380f83a; CandidateReviewState=failed; CandidateReviewCounts=1/3/0; CandidateReviewSubjectSHA256=sha256:8a7fdf35ce7fac1e301c65506b271046370c0ccc2c8c500c81e6dcc78380f83a; CandidateReviewFindings=internal-entrypoint-execution-bypass-plus-exact-dependency-and-installed-requirements-plus-all-architecture-macho-plus-complete-resource-deadline-and-cap-enforcement; CloseoutReviewState=passed; CloseoutReviewCounts=0/0/0; CorrectionCandidateNamespace=feasibility/tf00/t2_t3_toolchain_acquisition_v2; CorrectionCandidateFiles=3; ArtifactAcquisitionAuthorization=not-granted-by-correction-plan; InstallAuthorization=not-granted-by-correction-plan; AcquisitionExecutionState=not-started; FixtureExecutionAuthorization=not-granted; RuntimeAuthorization=not-granted; RuntimeNetworkAuthorization=not-granted; CredentialAuthorization=not-granted; ResultPublicationAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; T2Disposition=unknown; T3Disposition=unknown; PredecessorState=rejected-preserved; RouteDisposition=closed-no-automatic-correction; NextAction=owner-authorization-required-for-distinct-acquisition-candidate-correction-successor-plan; ReviewableDiffState=preserved; CorrectionCandidateImmutable=true; NoInPlaceCorrection=true; NoAutomaticCorrection=true; NoAcquisition=true; NoInstall=true; NoRuntime=true; NoAutomaticStepExpansion=true`

## Current T2/T3 acquisition correction successor R2

The owner authorized the distinct [T2/T3 acquisition candidate correction successor R2](TF00_T2_T3_TOOLCHAIN_ARTIFACT_ACQUISITION_CORRECTION_R2.md) as plan-only work. The reviews returned `2/4/0`, `0/2/1`, `2/1/0`, `2/2/0`, `2/1/0`, `2/1/0`, `2/1/0`, `2/1/0`, then `0/1/0`; the route is closed because locked `make -j2` transitive fanout cannot prove the inherited eight-descendant cap, while v3, acquisition, installation and runtime remain unauthorized.

`CurrentTF00T2T3ToolchainArtifactAcquisitionCorrectionR2={tf00-t2-t3-toolchain-artifact-acquisition-correction-r2, blocked, eighth-corrected-plan-review-failed-route-closed, this-plan-plus-eight-readers}; token=tf00-t2-t3-toolchain-artifact-acquisition-correction-r2-eighth-corrected-plan-review-failed-route-closed-v1`

`Input=tf00-t2-t3-toolchain-artifact-acquisition-correction-candidate-review-failed-route-closed-v1; OwnerAuthorization=consumed; PredecessorCandidate=tf00-t2-t3-toolchain-acquisition-v2; PredecessorCandidateState=rejected-preserved; PredecessorCandidateSubjectSHA256=sha256:8a7fdf35ce7fac1e301c65506b271046370c0ccc2c8c500c81e6dcc78380f83a; PredecessorReviewCounts=1/3/0; InitialPlanReviewState=failed; InitialPlanReviewCounts=2/4/0; InitialPlanReviewSubjectSHA256=sha256:af495c2be6ee886431b456ecbe822624100ed7121737763e1e81d750455fa2b0; InitialPlanReviewFindings=supervisor-preidentity-death-plus-total-cleanup-deadline-plus-target-signal-mask-plus-metadata-transfer-order-plus-record-verifier-order-plus-unlocked-lipo-architecture-set; PlanCorrectionState=completed; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=0/2/1; CorrectedPlanReviewSubjectSHA256=sha256:6b77242206433d35edd30358cb2e3ce7f2617d897aaa8a36e53d9f2e38ea8f67; CorrectedPlanReviewFindings=continuous-rss-and-root-cap-monitoring-plus-durable-postclaim-closeout-plus-scm-rights-fd-closure; SecondPlanCorrectionState=completed; SecondCorrectedPlanReviewState=failed; SecondCorrectedPlanReviewCounts=2/1/0; SecondCorrectedPlanReviewSubjectSHA256=sha256:e23aea547f505e5f27bd82da5a1dfe8fbba077b40a0b549829356876304e3e7c; SecondCorrectedPlanReviewFindings=postclaim-verifier-child-allowlist-plus-direct-parent-wait-closeout-plus-retained-raw-sample-stream; ThirdPlanCorrectionState=completed; ThirdCorrectedPlanReviewState=failed; ThirdCorrectedPlanReviewCounts=2/2/0; ThirdCorrectedPlanReviewSubjectSHA256=sha256:d95d71e88c904cb6d428113151b125b2a296f8f060fc4ce31541ded00233ae37; ThirdCorrectedPlanReviewFindings=launcher-lifetime-signal-boundary-plus-closeout-writer-terminal-evidence-plus-monitor-coverage-through-closeout-plus-raw-closeout-cap-separation; FourthPlanCorrectionState=completed; FourthCorrectedPlanReviewState=failed; FourthCorrectedPlanReviewCounts=2/1/0; FourthCorrectedPlanReviewSubjectSHA256=sha256:5225589e6973bac1bcaf57ed649c0f6da09225e600626eb4124d0f9700d03230; FourthCorrectedPlanReviewFindings=worker-supervisor-hard-stop-order-plus-postworker-launcher-death-orphans-plus-undefined-direct-caller-receipt-evidence; FifthPlanCorrectionState=completed; FifthCorrectedPlanReviewState=failed; FifthCorrectedPlanReviewCounts=2/1/0; FifthCorrectedPlanReviewSubjectSHA256=sha256:a66ca7b16b5bb67f90eed4898122004366dffea6de3cb47f47c5f4374a6fca4f; FifthCorrectedPlanReviewFindings=nonparent-reap-and-worker-kill-plus-controller-deadline-enforcer-plus-receipt-terminal-self-reference; SixthPlanCorrectionState=completed; SixthCorrectedPlanReviewState=failed; SixthCorrectedPlanReviewCounts=2/1/0; SixthCorrectedPlanReviewSubjectSHA256=sha256:456221564a3d6052fa3a8654b2b46bddcdf3c13ec07f2b50a63fc6933d45227c; SixthCorrectedPlanReviewFindings=pre-supervisor-controller-deadline-gap-plus-unowned-controller-pgid-plus-early-worker-kill-order; SeventhPlanCorrectionState=completed; SeventhCorrectedPlanReviewState=failed; SeventhCorrectedPlanReviewCounts=2/1/0; SeventhCorrectedPlanReviewSubjectSHA256=sha256:9d5ce1a7edecb4b78fbe82d05a74afeb5ca87d6662de7f0915a1fcf3b4e2b2c8; SeventhCorrectedPlanReviewFindings=stuck-controller-launcher-zombie-schedule-plus-early-terminal-supervisor-nine-descendant-peak-plus-terminal-supervisor-unowned-gate-fd; EighthPlanCorrectionState=completed; EighthCorrectedPlanReviewState=failed; EighthCorrectedPlanReviewCounts=0/1/0; EighthCorrectedPlanReviewSubjectSHA256=sha256:fa3226bdf5e05364e69b04939bf39b6cbe6bb302476de2a4d44a15359c329f69; EighthCorrectedPlanReviewFindings=make-j2-unbounded-transitive-descendant-fanout; CorrectionCandidateWriteAuthorization=not-granted; CorrectionCandidateState=not-created; CorrectionCandidateNamespace=feasibility/tf00/t2_t3_toolchain_acquisition_v3; ExecutionOutputState=record-closeout-receipt-not-created; ArtifactAcquisitionAuthorization=not-granted; InstallAuthorization=not-granted; AcquisitionExecutionState=not-started; FixtureExecutionAuthorization=not-granted; RuntimeAuthorization=not-granted; RuntimeNetworkAuthorization=not-granted; CredentialAuthorization=not-granted; ResultPublicationAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; T2Disposition=unknown; T3Disposition=unknown; RouteDisposition=closed-no-automatic-correction; NextAction=owner-authorization-required-for-distinct-process-budget-build-topology-authority-correction-plan; NoInPlaceCorrection=true; NoAcquisition=true; NoInstall=true; NoRuntime=true; NoAutomaticCorrection=true; NoAutomaticStepExpansion=true`

## Current T2/T3 process-budget and build-topology authority correction

The owner authorized the distinct [T2/T3 process-budget and build-topology authority correction](TF00_T2_T3_PROCESS_BUDGET_BUILD_TOPOLOGY_AUTHORITY_CORRECTION.md) as plan-only work after the R2 review returned `0/1/0`, then delegated the reviewed accept/reject decision. Plan reviews returned `1/1/0`, `0/1/0`, then `0/0/0`; closeout review returned `0/0/0`. The authority correction is accepted. The owner separately authorized v3 candidate writing; that authorization is consumed. The exact three-file candidate was independently reviewed at `5 blocker / 3 major / 0 minor` and is `rejected-preserved`; the route is closed with no automatic correction. Acquisition, installation and runtime remain unauthorized.

`CurrentTF00T2T3ProcessBudgetBuildTopologyAuthorityCorrection={tf00-t2-t3-process-budget-build-topology-authority-correction, accepted, v3-candidate-review-failed-route-closed, this-plan-plus-nine-readers}; token=tf00-t2-t3-process-budget-build-topology-v3-candidate-review-failed-route-closed-v1`

`Input=tf00-t2-t3-toolchain-artifact-acquisition-correction-r2-eighth-corrected-plan-review-failed-route-closed-v1; OwnerAuthorization=consumed-for-plan-only; AuthorityDecisionAuthorization=consumed-by-owner-delegation; R2State=blocked-preserved; R2ReviewCounts=0/1/0; R2ReviewSubjectSHA256=sha256:fa3226bdf5e05364e69b04939bf39b6cbe6bb302476de2a4d44a15359c329f69; R2Finding=make-j2-unbounded-transitive-descendant-fanout; AuthorityDecisionCandidate=replace-unenforceable-transitive-count-and-hard-aggregate-rss-claims-with-structural-process-envelope-plus-hard-core-and-descriptor-limits-plus-observational-memory; InitialPlanReviewState=failed; InitialPlanReviewCounts=1/1/0; InitialPlanReviewSubjectSHA256=sha256:3c68b9b2fa4ce3d55cd271f1b20c1d45f9949f35bfa4ba8441ac59758eb5b46d; InitialPlanReviewFindings=macos-rlimit-as-advisory-alias-plus-incomplete-phase-role-limit-mapping; PlanCorrectionState=completed; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=0/1/0; CorrectedPlanReviewSubjectSHA256=sha256:f1cb4ba8ed17e89e1719b05523fde8a5a65611d3566f46e8eb15650274a863a7; CorrectedPlanReviewFindings=receipt-cleanup-two-registered-group-state; SecondPlanCorrectionState=completed; SecondCorrectedPlanReviewState=passed; SecondCorrectedPlanReviewCounts=0/0/0; SecondCorrectedPlanReviewSubjectSHA256=sha256:6b72da02cef2ff4d1329adb8942c7764aa5d4f3d4ced7b24f203274d9382475e; CloseoutReviewState=passed; CloseoutReviewCounts=0/0/0; CloseoutReviewSubjectSHA256=sha256:cbdcddfcd71a9ba87d12a2cae32fac85a829600cad975a640b6c244f74d708e6; AuthorityAcceptanceReviewState=passed; AuthorityAcceptanceReviewCounts=0/0/0; AuthorityAcceptanceReviewSubjectSHA256=sha256:ea16e981a614250444429e9cdfb33f596908d1461e69042fce25941215576aa9; AuthorityDecisionState=accepted; AcceptedAuthority=structural-process-envelope-plus-hard-core-and-descriptor-limits-plus-observational-memory; CorrectionCandidateWriteAuthorization=consumed; CorrectionCandidateState=rejected-preserved; CandidateValidationState=passed-limited-offline-checks; CandidateReviewState=failed; CandidateValidationSummary=v3-offline-verifier-20-static-12-cli-gate-19-mutation-plus-compile-plus-static-19-plus-runtime-v1-8-plus-runtime-v2-15-plus-v2-preservation-plus-git-diff-check; CorrectionCandidateLocksSHA256=sha256:0e64dcd9dc828abb83cdf3dc787b125d6d969f4ddcf23937cf1be2c1c8e13397; CorrectionCandidateSubjectSHA256=sha256:ec69ac085c73f28ccffd0b11a1a048e16ca343aedb8f3f65a4e5fc61ca762d24; CandidateReviewCounts=5/3/0; CandidateReviewSubjectSHA256=sha256:ec69ac085c73f28ccffd0b11a1a048e16ca343aedb8f3f65a4e5fc61ca762d24; CandidateReviewFindings=python-probe-allowlist-plus-macho-magic-plus-supervision-cleanup-state-machine-plus-publication-linearization-plus-launcher-raw-wait-plus-observation-gap-plus-active-dependency-closure-plus-missing-fault-harness; ReviewableDiffState=preserved; CorrectionCandidateImmutable=true; NoInPlaceCorrection=true; NoAutomaticCorrection=true; CorrectionCandidateNamespace=feasibility/tf00/t2_t3_toolchain_acquisition_v3; ArtifactAcquisitionAuthorization=not-granted; InstallAuthorization=not-granted; AcquisitionExecutionState=not-started; FixtureExecutionAuthorization=not-granted; RuntimeAuthorization=not-granted; RuntimeNetworkAuthorization=not-granted; CredentialAuthorization=not-granted; ResultPublicationAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; T2Disposition=unknown; T3Disposition=unknown; RouteDisposition=closed-no-automatic-correction; NextAction=owner-decision-required-to-retire-route-or-authorize-distinct-successor; NoCandidateWrite=true; NoAcquisition=true; NoInstall=true; NoRuntime=true; NoAutomaticStepExpansion=true`

## TF00 Stage 2 U2 route-disposition candidate

Owner 已委托项目级最终判断；独立索引为 [Stage 2 U2 T2/T3 route disposition](TF00_STAGE2_U2_T2_T3_ROUTE_DISPOSITION.md)。

`CurrentTF00Stage2U2T2T3RouteDisposition={tf00-stage2-u2-t2-t3-route-disposition, accepted, stage2-terminal-blocked-stage3-closeout-selected, this-plan-plus-four-readers}; token=tf00-stage2-u2-t2-t3-route-disposition-reviewed-terminal-blocked-v1`

`Input=tf00-unknown-resolution-bp05-readiness-reviewed-v1-plus-tf00-t6-apple-container-u4-result-correction-reviewed-unknown-v1-plus-tf00-t2-t3-process-budget-build-topology-v3-candidate-review-failed-route-closed-v1; OwnerDecisionAuthorization=consumed-by-delegation; Decision=terminate-stage2-and-route-to-blocked-closeout; DispositionVector=T1-pass,T2-unknown,T3-unknown,T4-pass,T5-unknown,T6-unknown,T7-unknown; Stage2PacketState=U1-T6-terminal-reviewed-unknown,U2-T2-T3-terminal-route-retired,U3-T7-not-dispatched,U4-T5-not-dispatched; U2RouteDisposition=retired-no-successor; U3ExecutionDecision=not-dispatched-no-BP05-eligibility-effect; U4ExecutionDecision=not-dispatched-no-BP05-eligibility-effect; Stage2State=terminal-blocked-reviewed; Stage3State=selected-not-started; BP05Readiness=blocked; InitialPlanReviewState=failed; InitialPlanReviewCounts=0/0/2; InitialPlanReviewSubjectSHA256=sha256:c7fa6290bb853a3cb3c1acb404a026fff057afb4787f8ccede70dd8be4752449; InitialPlanReviewFindings=tracked-exact-head-plus-minor-only-correction-review-terminal-gap; PlanCorrectionState=completed; CorrectionBudget=consumed; CorrectedPlanReviewState=passed; CorrectedPlanReviewCounts=0/0/0; CorrectedPlanReviewSubjectSHA256=sha256:25e215b7613335cb673d88d4057446db740486e909555ecb947cf6eb66e7bec9; DecisionState=accepted; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CredentialAuthorization=not-granted; ResultPublicationAuthorization=not-granted; BP04Authorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; NextAction=stage3-tf00-recloseout-and-bp05-eligibility-plan; RemainingProjectMacroStages=1; NoAutomaticSuccessor=true; NoAutomaticStepExpansion=true`

处置已通过 corrected exact review=`0/0/0`。它保留完整 disposition vector，不重启 T2/T3，不把未派发的 U3/T7 或 U4/T5 归约成 `fail`、`pass` 或 `not_applicable`；Stage 2 已终止，唯一剩余宏观阶段为 Stage 3 blocked closeout。

## TF00 Stage 3 re-closeout and BP05 eligibility

Stage 2 已 reviewed terminal；最终宏观步骤独立索引为 [Stage 3 re-closeout and BP05 eligibility](TF00_STAGE3_RECLOSEOUT_AND_BP05_ELIGIBILITY.md)。

`CurrentTF00Stage3RecloseoutBP05Eligibility={tf00-stage3-recloseout-bp05-eligibility, accepted, v2-report-reviewed-blocked-terminal-closeout, this-plan-plus-three-readers-plus-five-report}; token=tf00-stage3-recloseout-bp05-eligibility-reviewed-blocked-terminal-v1`

`Input=tf00-stage2-u2-t2-t3-route-disposition-reviewed-terminal-blocked-v1; OwnerAuthorization=consumed; DispositionVector=T1-pass,T2-unknown,T3-unknown,T4-pass,T5-unknown,T6-unknown,T7-unknown; Stage2State=terminal-blocked-reviewed; TargetTF00State=blocked-terminal; TargetBP05Authorization=not-granted; InitialPlanReviewState=passed-with-minor; InitialPlanReviewCounts=0/0/1; InitialPlanReviewSubjectSHA256=sha256:1897e65bd3cb753b998c775ea66157d76b6f7929973c86639dca4e850a3ba67b; InitialPlanReviewFindings=stage3-plan-missing-non-goals-section; PlanCorrectionState=completed; CorrectedPlanReviewState=passed; CorrectedPlanReviewCounts=0/0/0; CorrectedPlanReviewSubjectSHA256=sha256:c60e5b8c388740477ab28508279738367fba1a7ea6620a4d90e11c0c888ddd00; ReportWriteAuthorization=consumed; ReportInputSchema=veronica-tf00-report-inputs-v2; ReportInputCount=39; ResultSchema=veronica-tf00-result-v2; ReportCandidateState=accepted; ReportValidationState=passed; ReportValidationSummary=portable-verifier-plus-23-tests-plus-compile-plus-no-git-export-plus-39-input-integrity-plus-git-diff-check; PreNormalizationReportSHA256=sha256:2dcb1fd13ffe92b2d418745d8b862075350fa8953982142d51f023c7c75034b3; PreNormalizationReportInputsSHA256=sha256:d6aca814cb5d99bb9b6736543c9c57e30f8ded0c2051fe23df6047787335649d; PreNormalizationTF00ResultSHA256=sha256:af65a4db41dbfae15056540d67b901ac9f138d6aee31a7e4d72be365b0c705f3; PreNormalizationVerifierSHA256=sha256:7d21cd1b8b7830447623c4c115039f21002ba6dd95de72265dd39bd4e0155cea; PostCommitInputNormalizationCorrection=accepted-self-reviewed-mechanical-one-byte-trailing-blank-removal; NormalizedInputPath=plans/TF00_F5_ROUTE_DISPOSITION_AND_F6_SELECTION.md; NormalizedInputBytes=8939; NormalizedInputSHA256=sha256:127aee04b01bb02ef68b66ee3d697902b539288e11ea8348305d27dda9eadab1; ReportSHA256=sha256:75e704d14f8cb1f7520e385aec5d843051fd7a34c09e9d53331a2d9f3e6530a4; ReportInputsSHA256=sha256:b78537b79c9fcf3af3948a28ff8da31c11b394aed19393cabd9a946661ab22f6; TF00ResultSHA256=sha256:d11e6fa7304cf4a55dba29e22f9bdf79911cb74ff6e359e5a9a22c738655c6f7; VerifierSHA256=sha256:95545aa7ea28862097b801e75a77fa709f60a4afc5a8253a4edfc2a0f39779db; ReportTestsSHA256=sha256:cbcf08eb41951c19cdb3b5a9a23a585df708980bafe2b25b880bf7c1d8fe9b6f; ReportReviewState=passed-with-minor; ReportReviewCounts=0/0/1; ReportReviewSubjectSHA256=sha256:0809569d663d735f4ab40ddae993c4c52fddab093a22bb4a57a7b4f34e70246a; ReportReviewFindings=stage3-plan-next-action-stale-after-report-write; ResultPublicationState=published-reviewed; TF00CloseoutState=blocked-terminal-reviewed; BP04RevisionRequired=false; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CredentialAuthorization=not-granted; BP04Authorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; NextAction=none-current-project-route-complete; RemainingProjectMacroStages=0; NoAutomaticStepExpansion=true`

plan reviews=`0/0/1`、`0/0/0`；v2 report review=`0/0/1`，唯一 stale NextAction Minor 已在机械 closeout中修正。五输出已接受，TF00=`blocked-terminal`，BP05未授权，剩余宏观步骤=0；仍不授权任何 candidate、runtime、network、install、credential、BP04、BP05 或 Commit。
