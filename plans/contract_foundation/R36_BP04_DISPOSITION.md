# r36 BP04 当前父语义处置

本页记录 CT355 对 BP04 原 818 个父项的当前语义迁移。输入是 accepted r36
的 member08 与 11 个有效 BP04 ADR。当前文件把原 16 列逐值保留，并追加
current owner、phase、适用性、来源、工作和 context guard。它只表示 C2 当前
处置与 C3 缺口登记，不表示 BP04 原子穷尽、case 执行或全域 C2/C3 通过。

## 范围和可复核输入

原父表是 [bp04_obligations.csv](traceability/bp04_obligations.csv)，共 818 行，
每行的 `implementation_status` 仍为 `definition_gap`，`implementation_ref` 仍为
`none`。当前父表见 [r36_bp04_disposition.csv](traceability/r36_bp04_disposition.csv)，
每行由一条 `R4W-*` 工作记录对应，见 [r36_bp04_work.csv](traceability/r36_bp04_work.csv)。

342 个原 source unit 见 [r36_bp04_sources.csv](traceability/r36_bp04_sources.csv)。
其中 341 个当前文字逐字相同，`M08-U0003` 只有 Blueprint revision identity 从
0029 改为 0036。member08 的 97 个来源按当前成员行定位，DECISIONS 的 245 个
来源按每个 `ADR-CANONICAL-START` 与 `END` 的真实边界定位。DECISIONS 的 ADR
区间不使用统一偏移量。原 source unit 到父项的直接反向关系保留在
`direct_work_ids`，没有 obligation id 的标题、marker、表头和导航单位只保留
source 上下文关系。

七组 context guard 见 [r36_bp04_guards.csv](traceability/r36_bp04_guards.csv)。
guard 是实际消费条件的索引，不是把同名条件扇出成所有父项的新义务。每个 guard
保留精确当前 source 区间、owner、适用条件、阶段规则、正常与单点失败、unknown
和 replay 边界，以及反向 work 和 parent 集合。

## 当前 phase 路由

| 当前 phase | 父项数 | owner 和边界 |
|---|---:|---|
| common type-specific protocol | 62 | 各具体 type owner。append 不自动拥有 current head，versioned first 使用 absence，successor 使用精确 predecessor 与 CAS。 |
| source publication / publication attempts / incoming final application | 53 | source owner 写 source 与 Outbox。Publication 写 attempt 与 receipt。消费 owner 原子写 final receipt、自己的 successor、watermark 和新 Outbox。 |
| current BP03R1 decision to authorized A-path application | 41 | BP03R1 写语义决定。BP04 只消费 exact current allowed decision 的授权 A-path。 |
| new attempt / protected observations / explicit reconciliation | 50 | 新 attempt 重新核 route、OAD、Lease 和 safety。历史及迟到 evidence 保留原 cut，并独立核合法 collection。 |
| planning / lifecycle successor / bounded use / protected effect | 59 | lifecycle successor 使用 current、generation 和 fencing。timer 只是 observation。物理 fence acknowledgement 与 quiescence 单独核验。 |
| pending Context assignment to BP04 allocation/use and endpoint | 62 | pending assignment 只提出 bounds。BP04 发 technical holder Binding 与 Lease。BP01 admission、BP04 use 和 endpoint 各自串行。 |
| cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | 147 | proposal、Binding authorization、issued Binding、final effect authorization、admission、一次 Dispatch 和 endpoint 依次发生。Binding 不预存未来授权或 admission，有限 profile 不允许 resend。 |
| Provider observation / physical delivery / migration and recovery | 79 | Provider observation 不写 Dispatch outcome。新 send、chunk、resume 重新核 current eligibility、OAD 和 Handling。只有 exact succeeded migration 可进入 BP01 recovery。 |
| request parameters / admission / reservation lifecycle / protected release | 49 | request 是本次参数。admission immutable，reservation versioned。bucket policy head 不等 reservation head，Budget reference 不证明可用。 |
| event append / pre-read parameters / post-read item / affected-authority operability | 75 | event 不写 source。首次 read 不预存未来 item 字段。operability 按实际 affected authority 集合核 source、target、checkpoint 和 result。 |
| versioned observability policy / own stream / governed export | 53 | 各 producer 只写自己的 observation stream。export 前消费适用的 redaction、retention 和 no-export 决定。telemetry 不写 Usage。 |
| ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | 47 | RP 自有 current 与 measurement scope。TF00 实验和 App 选型属于后继非平台职责。 |
| non-authoritative TF00 hypothesis / pre-execution declaration / experiment case | 30 | 仅声明实验边界、比较、veto、停止和 cleanup。执行另行授权，实验不产生平台 fact、Gate 或 maturity。 |
| non-authoritative TF00 report after bounded execution | 1 | 后继实验完成后保留观察、失败、否决和 cleanup 报告。报告不写 RP 或 Gate。 |
| non-platform Application candidate comparison and dependency admission | 1 | 后继 Application 独立比较候选并锁定版本、来源、许可、安全、供应链和退出条件。 |
| required future fixtures; not executed | 9 | 仅登记未来 fixture 要求，保留 normal、single fault、stale、conflict、cross-lineage、wrong Digest 和 wrong current head。 |

## Guard 语义

`G-provider-route` 适用于实际包含 Capability、Profile、Provider Binding、
configuration、applicability 或 eligibility 的 route。当前来源包含 member08
的 dispatch 与 cleanup 区段、member03、member09，以及 BP02-004-R2 和
BP02R3-001-R2 的 canonical payload。configuration-active 不等于 activation、
Dispatchability 或 OAD。历史 replay 保留原 route 和 cut，不刷新当前许可。

`G-oad-use` 只适用于实际消费 OAD 或解释授权引用的父项。共同 allocation 和
OAD key 由 BP03 原 owner 管理，各 slot 独立。有限 approval 的实际 use 才消费
对应 approval。没有 finite approval 时仍须遵守共同 key 和 current 规则，但不
发明 reservation。BP04 不选择 consume 或 release。

`G-history-collection` 覆盖 cancel request、acknowledgement、Provider cancellation、
user stop、disconnect、revocation、late success，以及 cleanup、delivery 和
Provider evidence 的历史归档。late evidence 可以在独立 collection、authentication、
handling 和 current collection authority 合法时保存。它不恢复 retry、eligibility、
ordinary use 或 completion。

`G-cleanup-finite` 适用于 allocation-scoped retirement。完整阶段顺序是 existing
cleanup attempt/current、Binding-creation authorization、issued Binding、final
effect authorization、cleanup admission、一次 Dispatch 和受保护 endpoint。各阶段
有自己的 claim 与 publication。只在 coordinator 检查而 endpoint 不检查时，不能
证明 effect 或 fence ordering。late success 保留 orphan 和 reuse 约束。

`G-event-read` 把首次 read 参数和读后 item binding 分开。首次 read 只带 stream、
已选 source cut、cursor 和必要 idempotency。读后才绑定实际 source identity、
revision、Digest、payload、retention 和 projection。cursor、replay 和 gap 不能
写 source current。

`G-operability` 要求 operation identity、source 与 target revision、authorization、
checkpoint、fencing、实际 affected authority 集合、每个边界的 result 和
reconciliation。tool exit、infrastructure health、restored bytes 或单个 Budget
watermark 都不能代替全部边界收敛。

`G-export` 只在实际 export 动作适用。export 前重新读取当前 redaction、retention、
no-export、目的地、purpose 和其他独立授权。backend 接受、采样、queue 成功和
telemetry object 都不产生 export authority 或 TechnicalUsage。

## 既有子覆盖和开放项

CT350 与 CT353 对 8 个 dispatch work 提供部分 knowledge、explicit successor、
late evidence 和 retry 关系。模型没有直接编码全部 Capability、Profile、真实
source、认证和 durable claim 字段。CT351 与 CT353 对 15 个 convergence work 提供
部分 typed callback/poll、pending、duplicate、conflict 和 late cut 关系。它们不
证明 Provider authentication、physical delivery、migration 或 BP01 recovery。
CT352 与 CT353 对 20 个 capacity work 提供部分 serial atomicity、denial、lifecycle、
CAS、history 和 replay 关系。它们不证明真实 bucket、policy、distributed race、
physical quiescence 或 durable service transaction。其余 775 个 work 的
`existing_subcoverage` 为 `none; original whole-case not executed`。818 个父项的
`c3_status` 都是 `open`，`case_status` 都是 `not_executed`。

32 个非平台行继续由 TF00 或后继 Application 负责，其中 10 个是实验 case。它们
不能转成 platform Gate、C6 或 BP04 runtime consumer。四来源映射、八 source proof、
五 phase proof、真实 source/current、合法 ordinary read、持久事务、producer 与
endpoint fencing 仍是开放的 C3 条件。C4 到 C7、运行 Gate 和生产成熟度另行治理。

## 验证范围

CT355 验证应重新计算原 818 父集合、原 16 列逐值保留、342 source unit、11 个
ADR canonical 边界、source/work/parent 的 direct 与 context 反向集合、guard 的
反向集合和 CSV 的 UTF-8、LF、列宽与 round-trip。当前盘点表应从目录中的 20 张
处置表实时重算。所有结果只证明本片处置材料的一致性，不关闭 C3 case，不发行
Contract，也不证明物理或运行前提。
