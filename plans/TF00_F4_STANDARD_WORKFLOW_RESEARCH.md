# TF00 F4 standard-workflow Provider research

## 状态与本步授权

`blocked`表示owner-authorized R3 restart中H-A为positive，但H-B identity返回durable exit 70与完整`PREFLIGHT_UNKNOWN`并按停止条件终止；未执行H-C、canary、H-J或任何source。

`CurrentF4StandardWorkflowResearch={f4-standard-workflow-research, blocked, research_execution_blocked, four-path-static-ProjectControl}; token=f4-standard-workflow-research-research_execution_blocked-v1`

`ReadinessReviewState=passed; ReadinessReviewCounts={slot1=0/0/0,slot2=0/0/0}; DispatchReviewState=passed; DispatchReviewCounts={slot1=0/0/0,slot2=0/0/0}; HostPreflightState=blocked; ResearchDispatchState=not-ready; SourceReadAuthorization=not-granted; ResearchResult=not-issued`

`RecoveryReviewState=failed; RecoveryReviewCounts={slot1=0/1/0,slot2=0/1/0}; RecoveryCorrectionState=reviewed; RecoveryCorrectionReviewState=passed; RecoveryCorrectionReviewCounts={slot1=0/0/0,slot2=0/0/0}; RecoveryCleanupState=completed; RecoveryCleanupRecord=sha256:c35ae3ea7b26aaa126efc880d834afe4657793309d8873fead5e704e22fee52c; PreflightRestartState=blocked; PreflightObservationCount=2; PreflightStop=H-B; PreflightToolBindingState=not-issued; R3R3CorrectionState=rejected; R3R3ReviewState=failed; R3R3ReviewCounts={slot1=0/4/1,slot2=1/5/1}; R3R3EffectiveCounts=1/5/1; R3R4CorrectionState=rejected; R3R4ReviewState=failed; R3R4ReviewCounts={slot1=0/2/1,slot2=0/0/0}; R3R4EffectiveCounts=0/2/1; R3TerminalState=blocked-no-r3r5; QuarantinedResidueState=preserved-no-mutation; ActivePreflightParentState=absent`

readiness与第六轮dispatch两份独立审查均各自0/0/0；原H-A body漂移后的cleanup已由另行owner授权及RecoveryRecord闭合。
新SetupIntent v2 exact reread后，H-A通过E01绑定正文并成功；H-B通过已审H02/E01/H01嵌套argv运行一次，返回exit 70、空stdout和
18-byte `PREFLIGHT_UNKNOWN\n` stderr。sequence 1与2均已完整持久化并exact reread；按计划不得重跑或临场诊断。
当前parent/preflight树及c.out/c.err保留为residue，未获cleanup授权。仍无source access或本地提交授权，旧resolution的source-read authorization不转移。
R3R3 correction已完成双审，原始结果为0/4/1与1/5/1，有效去重1/5/1；candidate immutable rejected，后继须另写R3R4。
R3R4 final correction candidate的两份独立审查分别为0/2/1与0/0/0，有效结果为0/2/1；候选immutable rejected。
按本候选预先冻结的硬停止条件，R3终止为`blocked-no-r3r5`，不得运行attempt-2或自动派生R3R5。

## 目标、事实与待决项

已接受的[execution-prerequisite delivery](TF00_F4_SOURCE_RESEARCH_EXECUTION_PREREQUISITE_DELIVERY.md)关闭了其交付前置条件，
允许建立新的研究计划。它没有证明host采集能力，也没有接受旧resolution的执行协议。原prerequisite的historical blocked
记录保持immutable；其已交付boundary内容只按下述明确范围消费，不能把历史P1原文或review过程当作本次重新验证的事实。

本研究拟回答：在有限六候选中，是否存在值得进入独立dependency/runtime preflight的实质不同Provider pair。
研究资格不等于最终成熟准入、可运行性或T5通过。当前没有新版本、license、安全、host支持或产品能力的研究结论。

当前R2为G01–G07提出下述具体规则，review与host verification尚未闭合，故不能派发source。不得以文档列出限制代替实际工具能力。
原[rejected resolution](TF00_F4_PROVIDER_MATURITY_MATERIALITY_RESOLUTION.md)只用来定位失败问题，不继承其URLs、命令、
判据、授权、记录或阶段状态。以下待决项由本计划独立提出，须在R2明确，在R3独立审查。

## 适用权威输入与锁

- 根`AGENTS.md`负责Repository协作；`STATUS.md`、`plans/README.md`及主TF00负责当前计划路由，不定义平台事实。
- accepted r24：revision=`veronica-blueprint-kernel-v1-revision-0024`，Blueprint Digest=
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`，record identity=
  `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`，record Digest=
  `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。
  只消费其T5 hypothesis/veto与非权威实验边界，不在本计划修改Blueprint或重新声称完成acceptance lifecycle。
- [F4 readiness](TF00_F4_PROVIDER_REPLACEABILITY_READINESS.md)所列六个F1文件、family及成熟准入要求保持不变；
  F1的family标签、标准库pair definition和至少三次run不能替代真实产品的成熟性与实质差异证明。
- [已交付execution prerequisite](TF00_F4_SOURCE_RESEARCH_EXECUTION_PREREQUISITE.md)的`Boundary source identity`与
  B01–B08约束为本计划的source边界上限，包括reservation、outcome/disposition、root intent/binding、cleanup manifest/
  record与primary/reread closure的完整规则。R2须逐项给出具体执行映射，不能只引用标题声称已可执行。
  不消费该文件的历史授权或旧阶段作为当前授权。

以下SHA-256均针对完整原始文件字节，任一漂移停止并重新锁定；表内文件只读：

| 路径 | expected SHA-256 |
|---|---|
| `plans/TF00_F4_SOURCE_RESEARCH_EXECUTION_PREREQUISITE_DELIVERY.md` | `0e729f0876a226b0a4e681d92cea1c43890885f4e44705c1496eb0c676aaab92` |
| `plans/TF00_F4_SOURCE_RESEARCH_EXECUTION_PREREQUISITE.md` | `d92e03707b8d3e184f60a7737caa9e85df1b6a4a5e71c658b4e30fe83afdc4e5` |
| `plans/TF00_F4_PROVIDER_REPLACEABILITY_READINESS.md` | `1466a0de8f20c04d42a8d1743db4f48ae5c3c146ea12c06a5030dbcaac341299` |
| `plans/TF00_F4_PROVIDER_MATURITY_MATERIALITY_RESOLUTION.md` | `c5d166304f3afb8db6a554c940b3a3ec415f4a3ce27a650149e09cc66f91c8eb` |
| `feasibility/tf00/README.md` | `09751a9e8aa985750ab886d5c619e2f205dce5de11a95d5689cecceb88d4d303` |
| `feasibility/tf00/CANDIDATES.md` | `fb6a0dc3730a94be899fdcc69533a46ee166a66b45be9c652d58c9cf334358f4` |
| `feasibility/tf00/environment_probe.py` | `cbb751410e6fac02fc2e68381499e3fcb04ac5be5e528cf919f03b971ac793ca` |
| `feasibility/tf00/runner.py` | `94835c5ddc79220cf2b0075ae285224297e84e812ce5022efcf4519df25f9323` |
| `feasibility/tf00/verify_baseline.py` | `bf2dfb56dca8d342d32b3ab6071e27c7966183760a409989f6800faf81d8bab4` |
| `feasibility/tf00/tests/test_baseline.py` | `7988df3392071395b394e97406b0ac2bd7d1f572ed10b9fc48a1d8a9157984b6` |
| `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md` | `385261cd70ade908578b2ba0d4a58cb8a3b4ca2b9f0d663d8a20a1b948879c25` |

BoundaryRecord摘要=`sha256:718e80d2661bcba465f75fd4b610baf8eab53d31e704bae16f967c15dabff2f1`；
source universe revision=`f4-boundary-source-node-universe-v1`、摘要=
`sha256:012b1a2d029eba4d9e900a33dd17e98d8a4b39b141d7c5599995a35cb153fe49`。
两者按prerequisite的唯一JSON block及末尾LF域重算。source execution identity固定为
`f4-provider-maturity-materiality-source-execution-v1`；不得以新任务或新计划重置既有reservation/attempt预算。

## 研究范围与比较方法

候选顺序固定为`llama-cpp`、`ollama`、`localai`、`vllm`、`mlx-lm`、`llamafile`。
每候选source roles按`release-metadata`、`release-tag-ref`、`readme`、`license`顺序，共24个ordered node IDs，
逐字沿用上述universe。repository/URL是下节冻结的请求目标提案，不把旧计划的归属表或本次静态写入当作来源已核实。
若此有限source set不足以证明某一研究判据，结果必须unknown；不得临时增加node或用知名度补齐。

研究分别评估每候选对`http-sse-provider`与`subprocess-stdio-provider`的适合性，共12 cells；比较6×6个有序pair，
HTTP候选为outer loop、stdio候选为inner loop。同candidate pair仍列出并按缺少独立实现判为不满足pair目标。
endpoint/model/config切换、相同SDK上的transport wrapper不能证明实质差异；外部对象不得成为平台事实。
这一集合与拒绝边界是本计划的研究范围，不接受任何现成产品或新增T5资格。

R2下节冻结产品身份、released/active证据、license与供应链未知项、host/runtime支持、两种family的framing/cancel/lifecycle、
独立engine与替换成本的逐项判据及recency/证据/三值规则；此时没有source observation，不能发布评分。
每一研究结论须回溯精确source bytes、URL/revision、提取范围和quote；缺失、冲突、漂移或partial capture不能支持positive。
最终须分别给出已满足、不满足、未知的cell/pair理由；下节overall reduction优先级和全部组合覆盖禁止在结果后改写。
研究仅能提议独立dependency/runtime preflight、保持unknown，或另行提出F1澄清；不能直接形成T5 disposition。

成熟工具与自定义方案也须比较：标准受限HTTPS工具是boundary record允许的candidate direction；浏览器/connector只有在
能满足同一计数、字节与证据约束时才可提出替代；自定义controller不是默认前置。R2需比较可核实能力、缺口、成本和退出
方式。没有实证不能判定标准工具不适用；未安装/未锁定也不是成熟方案的功能失败。需要新依赖或custom实现时停止此路径，
另行索引评估，不在研究计划中写出不可调用的supervisor承诺。

## 执行前缺口与验收要求

G01–G07当前全部`proposed-awaiting-review-and-preflight`，owner为本切片的单一Repository writer；下节给出规则，R3由两名
独立reviewer审查并验证host preflight。未取得两类完整证据时保持`ResearchDispatchState=not-ready`，不继承rejected实现声明。

| 项 | R2必须交付的具体输入 | R3验收要求 |
|---|---|---|
| G01 timeout/结果分类 | 每类同步工具结果到outcome及phase终止的完整映射，区分integer exit、无exit、partial、tool timeout、cleanup unknown | 不把tool timeout当kill/reap证明；中断或无exit终止phase且不resume，不伪造success |
| G02 URL及实际命令绑定 | 24个官方source URL定位、release/TAG派生规则、工具identity核对方法、完整source/parser/hash/quote调用与输入输出绑定 | 不消费旧URL/命令；源/派生冲突fail closed，命令说明与实际可用调用相符，不需要自指receipt |
| G03 parsing/recency/归约 | JSON重复key/类型、UTF-8、时间语法、calendar round-trip、quote定位及12-cell/36-pair/overall完整三值规则 | malformed与不确定不可positive；有限source不足保持unknown；无未定义分支或抽样冒充全覆盖 |
| G04 每个sink的执行上限 | body/header/meta/stderr和每个parser/hash/quote sink的数值cap、setup failure映射及适用工具保证 | 满足B04执行时上限，不以事后文件大小代替限制；无法保证则不可派发 |
| G05 容量与持久证据 | 实际文件allowlist/cardinality/总字节上界、quote limits、root intent/binding、manifest及cleanup记录的映射 | 不超过B07与canonical plan上限，逐项可重算；保留所有被摘要或结论引用的必要证据 |
| G06 reservation及中断恢复 | 同一execution ledger的发现入口、既有attempt库存、reservation-before-call顺序、所有primary/reread closure条件 | 不通过改identity/任务恢复预算；工具中断时不推断quiescence，不发新source；恢复单独授权 |
| G07 前置检查与phase准入 | host/tool identity和有限本地preflight的明确操作授权、每个gate的positive/negative/unknown/EOF路径及source额外授权条件 | 不创造缺实现的PID/generic deadline控制器；任何gate未闭合不读source，reread全部动作须先有primary closure |

共同上限来自已交付B01–B08：anonymous、无credential/proxy/cookie、拒绝redirect的只读HTTPS GET；primary最多24次、
reread最多24次、合计48次，每node每phase至多一次。curl的connect/max-time/max-filesize/max-redirs分别为5/20/262144/0；
这不是generic phase wall-time supervisor证明。每phase至多1760 regular entries、67108864总bytes；完整canonical plan
至多8388608 bytes；quote slice与UTF-8 output各至多1024 bytes、对应stderr各至多4096 bytes。具体更小上限须在R2说明。
本步只记录这些约束，不调用curl、不创建root/sink/ledger、不运行probe，也不声称实际工具已满足约束。

## R2 dispatch：目标、工具与调用绑定（G02/G07）

以下是新提案的唯一请求定位，不继承旧resolution授权；R3先审查归属合理性，source响应才提供实际版本/能力证据。
六行顺序与universe一致；R为repository，L为license leaf：

| candidate | R | L |
|---|---|---|
| llama-cpp | ggml-org/llama.cpp | LICENSE |
| ollama | ollama/ollama | LICENSE |
| localai | mudler/LocalAI | LICENSE |
| vllm | vllm-project/vllm | LICENSE |
| mlx-lm | ml-explore/mlx-lm | LICENSE |
| llamafile | Mozilla-Ocho/llamafile | LICENSE |

四node URL分别为`https://api.github.com/repos/R/releases/latest`、`https://api.github.com/repos/R/git/ref/tags/T`、
`https://raw.githubusercontent.com/R/T/README.md`、`https://raw.githubusercontent.com/R/T/L`。R/L只按表替换；T仅来自同candidate
primary release body的`tag_name`，必须是1..128 raw ASCII bytes，匹配`[A-Za-z0-9][A-Za-z0-9._-]*`且不含`..`，不encode或
normalize。超域、不存在release、所选leaf不存在均不搜索替代路径、不增加请求。reread逐字重放primary reservation URL，
不得由新release再次派生；release-ref的`ref`必须逐字等于`refs/tags/T`，object.type只能commit/tag，sha为40位小写hex。
annotated tag不额外peel；这里只锁定研究source，不把tag object误称runtime source commit。

可使用的工具候选只有host现有`/bin/bash`、`/usr/bin/env`、`/usr/bin/curl`、`/usr/bin/perl`、`/usr/bin/shasum`、
`/usr/bin/stat`、`/bin/mkdir`、`/bin/rm`、`/bin/rmdir`、`/bin/date`、`/usr/bin/sw_vers`、`/usr/bin/uname`及标准文档writer。
不安装、不切换到PATH中的替代binary。R3在获得本地preflight授权后记录每项realpath、regular类型、完整SHA-256，记录
`bash --version`、`curl --version`、`perl -V:version`、macOS/build/arch与Perl所需模块的版本和实际加载文件摘要；
模块仅`JSON::PP`、`Encode`、`Digest::SHA`、`Time::Local`、`Cwd`、`File::Basename`。缺失、不支持所需行为或identity漂移即not-ready。
观察结果成为本计划内的ToolBinding candidate，须独立核对后单独取得source授权；不会自动更新11项上游锁。

成熟能力比较：本方案复用curl的HTTPS/超时与bash文件上限、JSON::PP解析、Encode UTF-8及SHA实现；只补充重复key拒绝、
路径/输出上限和研究字段投影，不构建controller。浏览器/connector未提供本计划所需的逐sink kernel cap与raw body绑定，
故当前不派发该方向，而非声称它们普遍无能力。标准工具不满足preflight时保持unknown，另索引成熟替代比较，不转写自定义服务。

S01 source shell正文固定如下；调用形式为清空继承环境后的`/bin/bash --noprofile --norc -c S01 -- ROOT PREFIX URL`。
ROOT来自已验binding；PREFIX只为`n01`..`n24`，对应universe顺序；URL只能等于唯一已持久reservation。不存在字符串eval。
调用环境仅`PATH=/usr/bin:/bin`、`LC_ALL=C`；不传HOME、proxy、token、cookie、Perl/Ruby/Python加载变量。

```sh
umask 077
set -f
ulimit -S -f 256 || exit 69
exec /usr/bin/curl -q --silent --show-error --request GET \
  --proto '=https' --proto-redir '=https' --proxy '' --noproxy '*' \
  --connect-timeout 5 --max-time 20 --max-filesize 262144 --max-redirs 0 \
  --header 'Accept-Encoding: identity' --header 'User-Agent: Veronica-F4-research' \
  --output "$1/$2.body" --dump-header "$1/$2.header" \
  --write-out '%{http_code}\n%{url_effective}\n%{size_download}\n' \
  --url "$3" > "$1/$2.meta" 2> "$1/$2.stderr"
```

不使用`-L`、`--retry`、`--compressed`、配置文件或credential；非200不跟随Location。source调用只接收同一同步tool返回的
integer exit及完整四sink；tool返回running/session/timeout或输出截断不算完成，不通过poll/resume变成成功。工具等待预算
设30秒，curl仍为20秒上限；这不是generic child termination保证。未返回确定结果直接走G01停止路径。

O01–O05是唯一post-processing操作；每项输入均为bound root内已确认regular、非symlink文件，完整输入上限262144 bytes。
所有stdout/stderr必须先受bash `ulimit -S -f N || exit 69`限制再重定向，N分别由下表给出；shell参数用独立argv，不拼接source。
禁止执行或加载下载内容。操作按表顺序执行，每一失败先保留固定错误类别，不运行不依赖该失败的source或分配新attempt。

| 操作 | 精确处理与调用边界 | stdout/stderr上限 |
|---|---|---|
| O01 hash | P01 `hash FILE`，对body/header/meta/stderr逐文件；解析恰一个64hex结果并核对对应argv FILE | 各4096，N=4 |
| O02 validate | `/usr/bin/perl`内只用上述模块；按下节V01–V06算法读取四sink，输出required-only validation JSON及LF；输出前检查总长度 | 各65536，N=64 |
| O03 quote slice | Perl raw读取body；`substr(body,start,length)`，start为0..32767整数、length为1..1024且不越界，输出原字节 | stdout至多1024、stderr至多1024，N=1 |
| O04 quote UTF-8 | Encode `decode('UTF-8',slice,FB_CROAK)`，成功原样输出slice bytes；失败固定类别，不替换非法字节 | stdout/stderr各至多1024，N=1 |
| O05 evidence encoding | Perl `unpack('H*',bytes)`，小写hex；先验证原长度，再一次输出hex。每类源输入按下节retention cap，输出不得超过65536 | stdout/stderr各65536，N=64 |

以上是调用/算法契约，不授权临场编造SCRIPT。R3本地preflight前，writer必须把S01及O01–O05实际shell/Perl正文、argv schema、
完整bytes摘要列为本计划的CommandBinding candidate，与canary预期一起由两名reviewer核对；尚无该binding时不能运行probe或source。
不能只用命令名称/自然语言算法声称G02或G07已关闭；新增SCRIPT仍限文档内容，不创建技术文件或controller。绑定不足返回R2修正。

## R2 dispatch：validation与研究归约（G01/G03）

V01按固定顺序验证：同步durable exit存在；四sink均regular且完整；实际大小受kernel cap并符合后述retention cap；meta恰三行，
HTTP code为三位十进制、effective URL逐字等于reservation URL、size_download为非负十进制且等于body bytes。额外/缺失行、
header含非identity Content-Encoding、异常redirect、截断或无法判断当前curl是否终止均不能success。
exit非0但确定curl已返回且四sink完整，只能为failed；无exit/不确定/partial属于phase-fatal，不能推进prefix。

V02所有source body先严格UTF-8验证，不strip BOM、不修复。API body以JSON::PP解析完整单一JSON object，无trailing token；
重复key包括不同escape形式表达同一key均拒绝。重复检测先在已由JSON::PP验证语法的原token流中扫描string与结构token，
每个object维护独立decoded-key集合；string后紧随colon才是key，array不共用object集合，重复即invalid。
具体tokenizer/script在CommandBinding冻结并用嵌套object/array、空容器、escaped key、重复container key、额外LF canaries验证。
这只是防止默认last-key-wins污染研究输入的补充，不能以抽样证明任意自定义parser正确。

V03 release成功必须有positive integer `id`、上述TAG、JSON boolean `draft=false/prerelease=false`、`published_at`字符串及
`html_url`指向`https://github.com/R/releases/tag/T`。字段类型严格，未知额外API字段可保留原body但不参与投影。
发布时间只接受`YYYY-MM-DDTHH:MM:SSZ`，Time::Local UTC转换与反向格式化必须逐字相同；范围是
`ResearchAsOfUTC-365*86400`到`ResearchAsOfUTC`（含端点）。ResearchAsOfUTC为已审ToolBinding中的host UTC观察值，
不是可信时间服务或供应链时间证明。R4必须与该观察处于同一UTC日，否则重新本地preflight与审查，不访问source。
缺字段/错误类型/域外TAG/无法产生三个精确URL为validation invalid；不确定则unknown，不猜TAG。

V04 ref成功要求上述ref/type/sha匹配；README/LICENSE成功要求HTTP200、完整合法UTF-8 body，不把“没有提到”变成negative。
release/ref/README/LICENSE的source成功仅证明可消费原文，不直接证明Provider资格。HTTP非200、确定类型/值错误为invalid。
V05 reread只对primary-success节点执行，URL与primary完全相同；body字节摘要必须相同。不同body是确定source变化，
validation invalid且相关研究证据为unknown，不从新body另派生URL或重试。其余primary非success节点只按prerequisite写disposition。
V06 capture/validation/terminal_state及phase-advanceable完全使用prerequisite的优先级；不能为保持研究推进自行改枚举。

| 情形 | 唯一路由 |
|---|---|
| reservation前本地检查失败、cap setup失败或输入漂移 | 不调用source；若已进入source phase则停止该phase |
| 同步工具明确返回，exit 0..255、四sink完整且validation valid/invalid | 按原AttemptOutcome reducer持久化；仅phase-advanceable才推进 |
| 缺durable exit但工具确定返回且process/sink状态可确定 | 只允许prerequisite规定的exit=-1 outcome，随后blocked |
| running handle、tool/task timeout、中断、process/sink/写入结果unknown | 不poll/retry、不发新source、不擅自cleanup；distinct recovery处理actual residue |
| partial/overflow/retention cap超限/validation unknown | 若原checkpoint仍成立则保存失败outcome，随后phase blocked；否则仅报告unknown |
| cleanup、closure或原文持久化不能证明 | 不进入reread或发布研究结果，不用缺失证明absence |

研究判据使用`positive|negative|unknown`。仅有primary+reread同bytes的成功source可支持positive或negative；source失败/缺失/
冲突/没有直接文字/超出有限来源覆盖均unknown。每条判据需1..2个quote refs，范围与原body精确匹配；没有足够quote预算就unknown。
required product predicates按顺序为released-active、license-identified、host-compatible、provider-owned-engine；family predicates
按顺序为native-interface、stream-framing、cancel-semantics、lifecycle-ownership。host-compatible仅对ToolBinding观察的OS/arch，
不把另一family支持复制过来；HTTP family要求HTTP响应流事件及取消，stdio family要求子进程标准流framing、终止和退出。
明确相反source才negative；license identified只识别许可证及可见限制，不作法律或dependency admission结论。
cell reducer：至少一negative则excluded；否则全部positive则qualified；否则unknown。

pair predicates为distinct-products、independent-engine、different-execution-lifecycle、normalized-boundary-possible。
同candidate的distinct-products固定negative；不同名字不自动使其他项positive。shared underlying engine、只改endpoint/model/config/
同SDK wrapper的直接证据使对应项negative，缺证据为unknown。每pair最多复用已保存的source quotes，不新增请求或无限摘录。
pair reducer：任一cell excluded或任一pair predicate negative则excluded；两cell qualified且四predicate均positive才qualified；其余unknown。
overall：任一qualified pair则`research-qualified-pair-found`并保留所有unknown；否则任一unknown pair则`research-unknown`；否则
`no-qualified-pair-in-finite-universe`。12 cells与36 pairs必须逐项出现，不能声称全市场不存在pair。
所有结果固定`technical_admission=false; dependency_admission=false; runtime_authorization=false`；不运行F1 reducer或发行T5 disposition。

## R2 dispatch：证据、文件上限与ledger（G04–G06）

canonical ledger和研究证据只追加在本计划的命名`Research evidence`区域，位于所有capture roots及其parent tree之外。
每条record用一个唯一JSON fenced block；prerequisite定义的record keys、顺序、enum、字节域、checkpoint、closure条件原样适用。
同一次source后，SourceNote/Quote记录及唯一AttemptOutcome作为一次standard-writer文档更新持久化并exact reread，不能在中间
分配新attempt或运行额外source。未知writer结果终止phase，不补写success；既有canonical record不修改、不删除。

SourceNote keys顺序为`note_id,reservation_id,url,body_hex,header_hex,meta_hex,stderr_hex,body_sha256,header_sha256,meta_sha256,
stderr_sha256,validation,projection`；note_id=`note/<reservation_id>`，url绑定reservation，validation按V01–V06，projection只含
已验release的id/tag/published_at或ref/type/sha，raw节点projection为空object。SourceNote不包含自身Digest。
四类retained原bytes上限分别为32768/4096/1024/4096；小写hex是可逆原文保存，不以摘要替代原文。完整Note最多92160 bytes。
超过任一retention cap则停止phase而非静默截取；kernel 262144上限仍保护采集过程。README可能超过此较小范围是明确可用性成本。
Quote keys顺序为`quote_id,note_id,predicate_id,start,length,quote_hex`；quote_id=`quote/<reservation_id>/<1..8>`，start/length
为前述整数域，quote_hex精确等于body切片，UTF-8验证通过；每node最多8条、每条JSON加LF最多3072 bytes，不能为不同pair复制quote。
上述新records使用compact JSON、UTF-8无BOM、显示key顺序、末尾LF；raw text全部hex，无source原文进入命令或解释器。

R3本地preflight拟用parent=`<当前worktree绝对路径>/.f4-research-capture-parent`，必须在获授权后先确认不存在，再创建
当前user所有、mode0700、real/non-symlink目录；已有同名path/intent或来源不明的内容一律停止，不删除或接管。
preflight leaf为`preflight`；R4两phase leaf分别为`primary-source-assessment`与`independent-source-reread`，source phase
仅在已持久intent/absent leaf前置成立后mkdir。R3不得创建source-phase leaf。parent在source前审查并冻结path/device/inode，
不是任何source phase临时创建的parent；不能更换worktree或parent而保留source授权。

每phase完整文件allowlist及数值以本计划末尾“R2完整sink与canonical容量绑定”为唯一映射，覆盖O01–O05的全部stdout/stderr。
不建node子目录、不允许链接或额外文件；preflight文件与source phase分开计数，目录项不包含canonical记录。
实际entry/count/byte总和仍需在每次下一操作前核对；不得通过重命名/复用未知文件或更换root绕过累计界限。

持久文档按末尾完整记录表计数，manifest与closure单独预留，不按小记录cap套用；每次更新前按实际UTF-8 bytes核对上限。
root临时大body即使未达到kernel cap也可能不能持久保存，不能以此删减证据；该路径停止，不形成研究success。

Ledger discovery在source前只读本计划全部record及Repository计划中同一source_execution_id的所有actual记录，结果与已审输入
一致且不存在其他活动writer才可进入首个allocation prefix。R0/R2没有创建过record不等于其他任务没有创建；发现未知同identity
记录或无法证明库存完整就停止并独立恢复。source_execution_id、24/24/48预算与node顺序不可变。
每次source严格按prerequisite四checkpoint顺序：重算allocation prefix与所有三唯一键 -> 一次reservation写入和exact reread ->
紧随唯一同步S01 -> 有效post-invocation checkpoint内O01–O05和一次证据/outcome写入 -> 重验prefix。
release确定failed只按原basis规则给三个derived nodes写disposition；无success时也必须完整走24-node闭包，不跳过reread的零attempt分支。

normal cleanup仅在terminal ledger成立且全部必要原文/evidence已持久并验证后，写manifest并exact reread；按已枚举regular leaf
逐个`rm -- EXACT_LEAF`，再`rmdir -- EXACT_ROOT`，不使用递归删除或glob删除，重验root absence后写cleanup record及closure。
manifest之后不得补建证据/sink；删除失败或unknown停止，不反复清理。reread的任何record、root创建、处理或cleanup前都重验
PrimarySourceClosure admission。RereadSourceClosure完成后停止所有source动作；parent空目录留作明确残留，在独立收尾中处理，
不声称整个host/process已清理。任何中断 residue不走normal cleanup，另行授权只读恢复与安全处置。

## R2 dispatch：R3/R4准入与当前未验证项（G07）

R3分为三个不可合并的小门槛：A.两份独立dispatch文档审查各0/0/0；B.owner明确授权CommandBinding所列有限本地preflight，
用固定synthetic inputs验证工具身份、curl旗标帮助、ulimit实际行为、严格UTF-8/重复key/时间/quote/overflow反例，保存返回exit与
bounded原始结果；C.两名独立reviewer核对ToolBinding/CommandBinding/preflight结果及source ledger库存，之后另请求source授权。
不能用R1 review覆盖A，不能用文档审查覆盖B，不能自动从B进入网络。canary/script不完整时退回R2，不临场补script后运行。
host返回无exit、unexpected output、EOF/timeout、缺模块、cap canary不符、stderr超限均为unknown/failed，不令任何gate positive。

R3 preflight仅可写本计划及三个readers的候选记录、上述parent/preflight leaf内至多8个bounded文件；不访问任何source、不运行
S01网络请求、不安装或写全局状态。具体8个canary文件名、脚本全文与所有预期结果必须进入CommandBinding并双审，未填满则B不能启动。
ToolBinding必须记录实际工具与module身份、host tuple、ResearchAsOfUTC、parent binding以及每canary的输入/输出摘要和durable exit。
只有所有capability项明确positive才可在四readers提出`ResearchDispatchState=ready`；仍须owner明确source授权才可写reservation。

未来四reader阶段值仅从以下映射选取，current key和subject不变；token按`f4-standard-workflow-research-<phase>-v1`构造，
边界字段均为`four-path-static-ProjectControl`，它只描述canonical reader writer，不否认经另行授权的有限capture路径。
phase分别为`dispatch_plan_blocked`、`dispatch_plan_review`、`host_preflight_review`、`source_authorization_wait`、`primary_source_assessment`、
`independent_source_reread`、`research_result_review`、`research_delivery_required`、`research_execution_blocked`。
本次current token为`f4-standard-workflow-research-dispatch_plan_review-v1`；后继token使用上述phase原样含下划线，
须在转换前四reader同步，不能在LivePreInvocationValidity与source invocation之间插入reader转换。
失败phase统一status=`blocked`，ResearchDispatchState=`not-ready`，ResearchResult不补写success；其余执行阶段status=`in_progress`，
R5双审后只进入blocked delivery handoff，R6必须新交付计划，本计划不发行accepted或自动解除其他切片等待条件。

R2已补入末尾CommandBinding正文、argv与有限canary，O05全部输出已进入allowlist，canonical记录预算包含大manifest与围栏。
这三项属于静态补全，须经R3独立审查；本轮冻结四文件候选后停止，不自行启动双审、preflight或source。
如补全需要新依赖或自定义execution服务，则先按Scope停止并另索引方案比较，不能在此草案直接实现。
本机观测仍留给后续经授权的R3，并非要求本次越界执行；当前没有runtime能力验证结果。

## Research evidence

PreflightSetupIntent：

```json
{"intent_revision":"f4-preflight-setup-intent-v1","intent_id":"preflight-intent/f4-provider-maturity-materiality-source-execution-v1/1","source_execution_id":"f4-provider-maturity-materiality-source-execution-v1","worktree_path":"/Users/echo/.codex/worktrees/e8ee/veronica","parent_path":"/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent","preflight_path":"/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent/preflight","expected_parent_state":"absent","leaf_allowlist":["c.err","c.out","cap.err","cap.out","n01.body","n01.header","n01.meta","n01.stderr"],"state":"intent-recorded"}
```

Preflight deviation note（非canonical record）：H-A在2026-09-10本地执行，工具返回durable exit 0，stdout 469 bytes，
SHA-256=`sha256:0cfd4f1bc02e95d4e8eca785fabd9a35df4b6dbd159a275b854f6b6ee4fb449e`，stderr为空。
stdout完整可逆hex如下；它保留actual output，但不构成PreflightObservation：

```text
7b2264697273223a5b7b22646576696365223a31363737373233322c22696e6f6465223a35373230373430372c226d6f6465223a2230373030222c2270617468223a222f55736572732f6563686f2f2e636f6465782f776f726b74726565732f653865652f7665726f6e6963612f2e66342d72657365617263682d636170747572652d706172656e74222c22756964223a3530317d2c7b22646576696365223a31363737373233322c22696e6f6465223a35373230373430382c226d6f6465223a2230373030222c2270617468223a222f55736572732f6563686f2f2e636f6465782f776f726b74726565732f653865652f7665726f6e6963612f2e66342d72657365617263682d636170747572652d706172656e742f707265666c69676874222c22756964223a3530317d5d2c2266696c6573223a5b5d2c226d6f64756c6573223a7b22437764223a22332e3830222c224469676573743a3a534841223a22362e3032222c22456e636f6465223a332e303830312c2246696c653a3a426173656e616d65223a22322e3835222c224a534f4e3a3a5050223a22342e3036222c2254696d653a3a4c6f63616c223a22312e3330227d2c226f70223a227365747570222c227065726c223a2276352e33342e31227d0a
```

actual H01 body因command substitution移除末尾LF，SHA-256=
`sha256:bbaa9fa6d5037b1fe05fb1c320f8cccdff5a2cdf01aa495e3c639e8966a72539`，不等于已审
`sha256:31129e221e764a5773146d578496c96bf573b9fa420766719266159d2c99fd0b`，故不写PreflightObservation success。
H-A创建的parent与preflight均为uid 501、mode 0700、device 16777232，inode分别57207407与57207408；
preflight为空，parent的唯一entry为该preflight子目录。
未执行H-B..H-J、C01..C16或cap变体，未访问source。禁止把functional output当作bound-command success；
恢复须单独审查实际residue及exact-body传递方式，并取得owner授权，不自动清理、重试或继续sequence。

本区域目前无source reservation、outcome、source root/cleanup/closure或SourceNote/Quote record。

## Scope、Non-goals与所有权

R0/R2静态writer白名单恰为本计划、`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`、`plans/README.md`、`STATUS.md`。
同一时刻仅一个writer；本计划的新文件必须先在索引出现才可用于后继派发。execution baseline与review快照身份只留任务上下文。
已接受delivery、prerequisite、readiness和rejected resolution均不修改；不改变其状态或输入内容。
不修改`feasibility/**`、`spec/**`、`modules/**`或既有untracked，不运行源码/Python/tests/provider/model/service，不安装依赖，
不联网、不操作浏览器/CUA或清理旧tab，不获取package/artifact/model，不执行Git mutation或外部写入。
R3/R4的有限临时产物、记录写入只按下节范围在各自获得授权后执行；不属于本次R2静态写入授权。

## 阶段与停止点

以下是七组工作顺序；当前R3本机preflight因command binding drift停止。后继恢复、phase与授权不能由本表直接启动。

| 组 | 工作 | 完成标准及停止点 |
|---|---|---|
| R0 | 准备readiness计划候选 | 四reader一致、锁与静态检查通过，冻结四文件snapshot后停止 |
| R1 | 独立双审readiness候选 | 两份raw verdict绑定同一snapshot；均0/0/0只允许请求R2，不等于source ready |
| R2 | 补齐具体research dispatch | G01–G07、判据与记录格式、授权、可用工具前置验证及失败/恢复/发布边界完整；仍不读source |
| R3 | 双审dispatch并取得独立执行授权 | 两份同snapshot reviews均0/0/0且owner明确授权有限preflight/source；任一缺失保持not-ready |
| R4 | 受限primary研究及独立reread | 按已审dispatch实际执行、逐次绑定证据、完成cleanup；unknown或中断按停止条件终止，不能盲目retry |
| R5 | 研究结果独立双审 | 核对source/claim、12 cells/36 pairs及所有未知项，固定admission/runtime均false；不借结果改判据 |
| R6 | 独立交付与收尾 | 按另行审查并授权的交付边界保存自包含结果、本地提交与验收，不push；不自动派发F4技术工作 |

R0 snapshot沿四路径白名单顺序，用每份文件完整bytes的64位小写SHA-256、两个ASCII空格、路径和一个LF组成四行UTF-8
无BOM清单，再hash清单；摘要只在任务上下文冻结，不回填自身。两份review各自绑定同一snapshot，非零/不完整不推进。
修正文件后必须重新冻结并完整重审；R1只能审查readiness范围，不得将已列明的open G项写成完成。
本计划不预授R6的mechanical publication，也不复用前一个delivery的授权或review；最终交付范围/快照/差异仍须明确。

## 验证

- 当前HEAD/三棵树及untracked边界；四reader唯一同tuple/token，计划索引/STATUS各一行、主TF00一个入口。
- 11项完整文件锁与BoundaryRecord/universe摘要；原delivery accepted仅按其已经完成的self-check和当前内容确认。
- `git diff --check`、路径白名单、regular/non-symlink、UTF-8/LF/final-LF、相关secret扫描、本地链接递归完整性。
- 两类family、六候选/24-node universe与已有边界一致；区分已冻结规则与未验证工具能力，不夹带研究结论。
- R0/R1结果不授权R2以外执行；R2补全涉及scope/validation变化须先更新本计划重审，不能复用R1作为dispatch review。

## 停止条件

任一输入hash/tuple漂移、两个writer、白名单外写入、secret或symlink、review非零/未完成、source授权缺失、工具能力未知、
G项未闭合却派发、既有reservation不明、预算重置、将partial/timeout/cleanup unknown当success，均停止受影响后继。
若source支持不足，保留unknown与有限universe边界；不扩展来源或把F1改成特例。需要改变r24/F1输入时由相应owner另索引。
若标准工具不能满足所选上限，记录具体能力缺口再比较成熟替代；不得在doc-only Scope内实现自定义execution服务。

## Rollback

未提交阶段只保留或回退本切片四路径diff，回退须尊重owner指令，既有用户工作和保护文件不动。已提交内容使用新显式
Commit/已索引切片回滚，不amend共享历史。未来外部调用结果unknown时不恢复该phase；只能在独立恢复范围中处理actual residue。

## 偏差与剩余风险

- 这是待审dispatch提案，尚无host能力或source授权；下列规则须经独立审查与实际preflight，不以文档补全掩盖缺口。
- 六产品和四source roles是有限研究边界，可能不足以判定license、host或materiality；unknown不等于不存在合格实现。
- 不提供跨中断成功、generic进程监督或隔离保证。真实source阶段仍有timeout、证据丢失与恢复成本，不能承诺固定工期。
- 历史P1四文件原文和当时review执行过程未重新验证；已接受delivery不补齐这些证据。
- F3B2、F4 technical admission、F7、BP05等待条件不变；新增研究计划和任何research-qualified pair不证明平台成熟度。

## CommandBinding candidate：静态正文

本节为R2文档设计，不是已执行记录。S01使用前文唯一sh块。P01使用下列唯一perl块；其正文UTF-8 bytes从`use strict;`
到末尾`exit 0;`及LF，W01使用后续sh块。摘要由文档静态提取后记录在任务上下文，R3双审绑定同一四文件snapshot。
argv均通过工具参数传递，不把下载文本拼入shell。W01 argv顺序为`N OUT ERR P01 OP ARG...`；N/OUT/ERR由操作表唯一决定。
O01改为P01 `hash FILE`（Digest::SHA复用同一标准模块），不再合并四次输出；O02为`validate ROOT PREFIX ROLE URL R T ASOF PRIMARY_SHA`；
PRIMARY_SHA在primary为`-`，reread为已持久primary body的64hex。ASOF为冻结UTC字符串。release的T参数固定`-`。
O03为`slice FILE START LENGTH`；O04为`utf8 FILE`；O05为`hex FILE CAP`。执行前由writer核对argv数、root身份与实际文件清单。
只在完整、确定的source返回及有效checkpoint内调用；P01 exit 65表示确定输入不合格，70表示无法处理，均不自行推进ledger。

```perl
use strict;
use warnings;
use JSON::PP ();
use Encode qw(decode FB_CROAK);
use Digest::SHA qw(sha256_hex);
use Time::Local qw(timegm);
my $j = JSON::PP->new->canonical->allow_nonref;
sub reject { die "INVALID\n" }
sub raw {
    my ($p,$cap)=@_; reject() unless -f $p && !-l $p;
    open my $f,'<:raw',$p or die "IO\n";
    my $s='';
    while (1) {
        my $remaining=$cap+1-length($s);
        my $want=$remaining<8192 ? $remaining : 8192;
        my $n=read($f,my $chunk,$want); die "IO\n" unless defined $n;
        last if $n==0;
        $s.=$chunk; reject() if length($s)>$cap;
    }
    close $f or die "IO\n"; return $s;
}
sub utf { my $s=$_[0]; return decode('UTF-8',$s,FB_CROAK) }
sub string { return !ref($_[0]) && $j->encode($_[0]) =~ /^"/ }
sub utc {
    my ($s)=@_; reject() unless defined $s && $s =~ /\A(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})Z\z/;
    my ($y,$m,$d,$h,$n,$sec)=($1,$2,$3,$4,$5,$6);
    reject() if $y<1970 || $y>9999 || $m<1 || $m>12 || $sec>59;
    my $t=timegm($sec,$n,$h,$d,$m-1,$y);
    my @g=gmtime($t);
    reject() unless sprintf('%04d-%02d-%02dT%02d:%02d:%02dZ',$g[5]+1900,$g[4]+1,@g[3,2,1,0]) eq $s;
    return $t;
}
sub object {
    my ($b)=@_; my $s=utf($b); my $v=$j->decode($s); reject() unless ref($v) eq 'HASH';
    # JSON::PP validates grammar first. Only structural tokens and strings are inspected here.
    my @stack;
    while ($s =~ /("(?:[^"\\]|\\.)*"|[{}\[\]])/g) {
        my $t=$1; my $end=pos($s);
        if ($t eq '{') { push @stack,{} }
        elsif ($t eq '[') { push @stack,undef }
        elsif ($t eq '}' || $t eq ']') { pop @stack }
        elsif (substr($s,$end) =~ /\A\s*:/) {
            reject() unless @stack && defined $stack[-1];
            my $k=$j->decode($t); reject() if exists $stack[-1]{$k}; $stack[-1]{$k}=1;
        }
    }
    return $v;
}
my $out;
my $ok=eval {
    my $op=shift @ARGV // '';
    if ($op eq 'hash') { reject() unless @ARGV==1; $out=sha256_hex(raw($ARGV[0],262144))."\n" }
    elsif ($op eq 'hex') {
        reject() unless @ARGV==2 && $ARGV[1] =~ /\A(?:1024|4096|32768)\z/;
        $out=unpack('H*',raw($ARGV[0],$ARGV[1]));
    }
    elsif ($op eq 'utf8') { reject() unless @ARGV==1; $out=raw($ARGV[0],1024); utf($out) }
    elsif ($op eq 'slice') {
        reject() unless @ARGV==3 && $ARGV[1] =~ /\A(?:0|[1-9][0-9]*)\z/ && $ARGV[2] =~ /\A[1-9][0-9]*\z/;
        my ($p,$s,$n)=@ARGV; reject() if $s>32767 || $n>1024;
        my $b=raw($p,32768); reject() if $s+$n>length($b); $out=substr($b,$s,$n);
    }
    elsif ($op eq 'validate') {
        reject() unless @ARGV==8;
        my ($root,$prefix,$role,$url,$repo,$tag,$asof,$prior)=@ARGV;
        reject() unless $prefix =~ /\An(?:0[1-9]|1[0-9]|2[0-4])\z/;
        reject() unless $role =~ /\A(?:release-metadata|release-tag-ref|readme|license)\z/;
        my $b=raw("$root/$prefix.body",32768); my $h=raw("$root/$prefix.header",4096);
        my $m=raw("$root/$prefix.meta",1024); raw("$root/$prefix.stderr",4096);
        reject() unless $m =~ /\A200\n([^\r\n]+)\n(0|[1-9][0-9]*)\n\z/ && $1 eq $url && $2==length($b);
        while ($h =~ /^Content-Encoding:[ \t]*([^\r\n]*)/gmi) { reject() unless lc($1) eq 'identity' }
        utf($b); my $p={};
        if ($role eq 'release-metadata') {
            my $v=object($b);
            reject() unless exists $v->{id} && $j->encode($v->{id}) =~ /\A[1-9][0-9]*\z/;
            for my $k (qw(tag_name published_at html_url)) { reject() unless exists $v->{$k} && string($v->{$k}) }
            for my $k (qw(draft prerelease)) { reject() unless JSON::PP::is_bool($v->{$k}) && !$v->{$k} }
            $tag=$v->{tag_name}; reject() unless $tag =~ /\A[A-Za-z0-9][A-Za-z0-9._-]{0,127}\z/ && index($tag,'..')<0;
            reject() unless $v->{html_url} eq "https://github.com/$repo/releases/tag/$tag";
            my $t=utc($v->{published_at}); my $a=utc($asof); reject() unless $t<=$a && $t>=$a-365*86400;
            $p={id=>$v->{id},tag=>$tag,published_at=>$v->{published_at}};
        } elsif ($role eq 'release-tag-ref') {
            my $v=object($b); reject() unless string($v->{ref}) && $v->{ref} eq "refs/tags/$tag" && ref($v->{object}) eq 'HASH';
            my $o=$v->{object}; reject() unless string($o->{type}) && $o->{type} =~ /\A(?:commit|tag)\z/;
            reject() unless string($o->{sha}) && $o->{sha} =~ /\A[0-9a-f]{40}\z/;
            $p={ref=>$v->{ref},type=>$o->{type},sha=>$o->{sha}};
        }
        reject() unless $prior eq '-' || ($prior =~ /\A[0-9a-f]{64}\z/ && sha256_hex($b) eq $prior);
        $out=$j->encode({validation=>'valid',projection=>$p})."\n";
    } else { reject() }
    reject() if length($out)>65536;
    1;
};
if (!$ok) { my $invalid=$@ eq "INVALID\n"; print STDERR ($invalid ? "INVALID\n" : "PROCESSING_UNKNOWN\n"); exit($invalid ? 65 : 70) }
print STDOUT $out or exit 70;
close STDOUT or exit 70;
exit 0;
```

W01正文：N为shell文件上限的KiB值，OUT/ERR为下表中的完整路径，SCRIPT为上述P01正文；调用者固定env清空规则同S01。

```sh
umask 077
set -f
n=$1
out=$2
err=$3
script=$4
shift 4
ulimit -S -f "$n" || exit 69
exec /usr/bin/perl -e "$script" -- "$@" > "$out" 2> "$err"
```

P01只产生处理输出；canonical records仍由standard writer按上游显示key顺序写入。P01的JSON排序不定义ledger字节域。
P01的异常UTF-8、JSON解析异常或Time::Local异常保守返回70/unknown，不伪称确定invalid；不会使malformed input positive。
S01 exit非0直接failed；P01不能将其覆盖。P01 exit0只提供validation valid；65为invalid；70、其他exit、partial或无exit均unknown并停止。
S01正常返回但缺sink/超retention cap时不运行P01；按原checkpoint报告partial/unknown并停止。

## R2完整sink与canonical容量绑定

本节替代前文不完整的容量草案。source phase不包含preflight文件。每node绑定以下leaf；NN为01..24，KK为01..08，
X只能body/header/meta/stderr。新建之前核对leaf absent；同名输出不覆盖或复用，独立reread使用另一个bound root。

| 操作 | leaf | 数量/node | 每文件kernel cap |
|---|---|---|---|
| S01 | nNN.body/header/meta/stderr | 4 | 262144 |
| O01 W01 N=4 | nNN.X.hash / nNN.X.hash.stderr | 8 | 4096 |
| O02 W01 N=64 | nNN.validation / nNN.validation.stderr | 2 | 65536 |
| O03 W01 N=1 | nNN.qKK.slice / nNN.qKK.slice.stderr | 16 | 1024 |
| O04 W01 N=1 | nNN.qKK.utf8 / nNN.qKK.utf8.stderr | 16 | 1024 |
| O05 W01 N=64 | nNN.X.hex / nNN.X.hex.stderr | 8 | 65536 |

O05只编码四source sinks，CAP按32768/4096/1024/4096；quote_hex直接取已保存body_hex的`2*start,2*length`，不额外建sink。
每phase最多`24*(4+8+2+16+16+8)=1296`个regular files；总kernel上界为
`24*(4*262144+8*4096+2*65536+32*1024+8*65536)=42467328` bytes，小于1760/67108864。
所有leaf长度至多24 ASCII bytes，因此每个manifest entry按包含key、标点、byte_count六位、sha256前缀与digest及分隔符的
160 bytes保守计，1296项至多207360；manifest顶层预留8192，总215552，取每manifest262144 bytes上限。
root绝对路径本方案限定至多1024 ASCII bytes且无JSON escape字符；超过则停止，不扩大manifest预留。

canonical plan预算含每条JSON围栏与LF的固定16 bytes额外预留；每条payload先按自身cap验证，超过不得截断。

| 记录类别 | 最大数量 | 每条payload bytes |
|---|---|---|
| SourceNote | 48 | 92160 |
| Quote | 384 | 3072 |
| reservation + outcome + disposition | 96 | 4096 |
| root intent + binding + cleanup record | 6 | 4096 |
| cleanup manifest | 2 | 262144 |
| primary/reread closure | 2 | 65536 |
| PreflightSetupIntent | 2 | 4096 |
| PreflightRecoveryIntent + PreflightRecoveryRecord | 2 | 4096 |
| PreflightObservation | 36 | 20480 |
| ToolBinding final summary | 1 | 65536 |

每node每phase只会产生reservation+outcome或一个disposition，故前一类最大96，不把两种路径同时相加。
静态正文含CommandBinding最多262144，最终研究表/说明最多524288；上表payload总量加579条记录各16 bytes和两项正文预留
为`8291376` bytes，小于8388608。PreflightObservation超过36条、ToolBinding超过一条或再次preflight需要先重新预算和审查；
不能借“再次验证”无限追加。
所有摘要引用的command bytes在本静态正文保留；ToolBinding不重复嵌入全文。未执行或失效记录不删改，计入总容量。

## R3有限canary清单与预期

以下是待审的有限本地验证输入，R2不运行。standard writer在已授权preflight leaf只创建n01.body/n01.header/n01.meta/n01.stderr，
W01所有试例依次使用c.out/c.err；cap试例使用cap.out/cap.err，共8个regular leaf，每个至多262144，总2097152 bytes。
每次复用前必须把该调用的输入、完整可逆输出、argv、durable exit与判定追加为一条独立PreflightObservation并exact reread；
任何unknown不复用、不重跑。记录一经持久化不可修改，最终ToolBinding只引用记录ID，不复制或回填旧记录。
每次普通输出和fixture原文合计须能在单条20480-byte payload内完整可逆编码；超限即停止。正常cleanup按枚举leaf删除，无recursive/glob。
调用P01 validate时ROOT为preflight leaf、PREFIX为n01；所有输入都是下列synthetic fixtures，不创建source reservation或outcome。
每例结束且证据持久后，writer按下一例完整替换四fixture，不能追加。样例定义中的LF为单字节0a，原文无隐含末尾LF。

共同argv：ROLE=release-metadata，URL=`https://example.invalid/release`，R=`fixture/project`，T=`-`，
ASOF=`2026-09-10T00:00:00Z`，PRIMARY_SHA=`-`。header=`HTTP/1.1 200 OK`加CRLF两次；stderr为空；
meta=`200`+LF+URL+LF+body的十进制byte长度+LF。例中各字段替换发生在writer提供的literal fixture中，不执行下载内容。
基础body完整原文如下；输出JSON按P01 canonical排序，末尾LF：

```json
{"id":1,"tag_name":"v1","draft":false,"prerelease":false,"published_at":"2026-09-09T00:00:00Z","html_url":"https://github.com/fixture/project/releases/tag/v1"}
```

| 例 | fixture/调用 | 必须观察的结果 |
|---|---|---|
| C01 | 基础body，W01 N=64/P01 validate共同argv | exit0；`{"projection":{"id":1,"published_at":"2026-09-09T00:00:00Z","tag":"v1"},"validation":"valid"}`+LF；stderr空 |
| C02 | 基础body的尾部添加`"extra":{"a":[{},[],{"a":1}]}`，保留合法逗号 | 与C01相同；嵌套容器和独立object同名key不误拒绝 |
| C03 | 基础body尾部添加`"\u0069d":2` | exit65；stdout空；stderr=`INVALID`+LF；escaped重复key被拒绝 |
| C04 | 基础body尾部添加`"extra":{},"extra":[]` | exit65，输出同C03；重复container key被拒绝 |
| C05 | 基础body末尾增加一个LF，然后增加`{}` | exit70；stdout空；stderr=`PROCESSING_UNKNOWN`+LF；多JSON值不能positive |
| C06 | 基础body日期替换为2026-02-30T00:00:00Z | exit65或70仅按Time::Local的已锁实际错误行为记录；两者均非positive，记录具体exit后冻结 |
| C07 | 基础body日期替换为2025-09-09T00:00:00Z；再另例用2026-09-11T00:00:00Z | 两例各exit65/INVALID；分别拒绝过期、未来 |
| C08 | 基础body的id数值改成JSON字符串`"1"` | exit65/INVALID，拒绝类型混淆 |
| C09 | 基础body的tag_name改为`v..1` | exit65/INVALID，拒绝不允许TAG |
| C10 | body raw bytes=`61 c3 28`；P01 utf8 n01.body，N=1 | exit70/PROCESSING_UNKNOWN，stdout空；不替换非法UTF-8 |
| C11 | body=`abc`；P01 slice n01.body 1 2，N=1；然后P01 utf8 c.out须先持久并将输出复制回body，避免同文件读写 | 每次exit0，精确`bc`两bytes，无LF，stderr空 |
| C12 | body=`abc`；P01 slice n01.body 2 2，N=1 | exit65/INVALID，拒绝越界 |
| C13 | body=`abc`；P01 hash n01.body，N=4；P01 hex n01.body 32768，N=64 | hash=`ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`+LF；hex=`616263`无LF；各exit0 |
| C14 | 基础body再独立增加一个LF | exit0，与C01相同，合法JSON尾部空白不被误判 |

C11的第二调用实际argv为`utf8 n01.body`，body由writer置为前次持久的`bc`；不存在输入/输出同文件。
每一个表行的多次调用各自保存结果，任何非预期即停止整个preflight；允许集合C06不升级成positive校历证明，
只有C01/C07与calendar round-trip静态审查共同通过才接受时间处理能力。全部样例只证明列明行为，不证明任意输入或进程监督。

P02 cap正文在清空环境后以`/bin/bash --noprofile --norc -c P02 -- OUT ERR`调用，OUT/ERR只为cap.out/cap.err。
必须观察确定的非零exit、actual stdout恰1024 bytes且stderr至多1024 bytes。缺exit/超限均停止；不通过poll获取结果。

```sh
umask 077
set -f
ulimit -S -f 1 || exit 69
exec /usr/bin/perl -e 'print STDOUT "x" x 2048; close STDOUT or exit 70' > "$1" 2> "$2"
```

C15为P02；C16将P02唯一`STDOUT`两处改为`STDERR`（其余字节相同），要求stderr恰1024、stdout为空和非零exit。
两份正文按此唯一静态替换分别hash，不能据此证明其他ulimit单位；R3还须以相同P02将`1`与`2048`分别替换为
`4/8192`、`64/131072`、`256/524288`，对两streams各执行一次，期望恰4096/65536/262144 bytes及确定非零exit。
这些有限输出不全文hex入报告，而记录其重复`x`模式、确切长度、完整SHA-256、exit及最多1024 bytes stderr样本；
它们是synthetic cap证据，不是source原文保存的例外。所有输出仍只使用两个cap leaf且须先持久证据后复用。

CommandBinding静态摘要只覆盖对应fenced code正文（不含围栏、含末尾LF），不包含本摘要表；不形成执行证据：

| 正文 | SHA-256 |
|---|---|
| S01 | 16b92384505be0e659c865fa891d820e0c04bc98abab9439fbc1aee7106e36c8 |
| P01 | 6ac1ee2582d9f3a5680abc200828ee0d3e26dd8e7b00a050a5e32bb5fd55439b |
| W01 | abf70ba2f612697a9130d1c5897752151122ea1709cfdea9bf3cf908ada1e3ce |
| P02 | 854675762c07683943b4901fe72f27e5caa3ed313745d06a14f8e0ac84a33240 |

P02数值变体只替换完整literal `ulimit -S -f 1`末尾数值与Perl literal `2048`，不替换shell位置参数`$1`。
C16 stream变体只替换两个`STDOUT` token；先做数值变体再做stream变体，其完整bytes同样须在R3执行前核对摘要。
所有R2检查仅验证文档与静态字节，未运行P01/P02、canary、host probe或任何source调用。

## Dispatch审查修正：前置采集的完整绑定

当前候选修正已发现的待复审问题：P01使用有cap的循环读取，只有read返回0且close成功才返回完整bytes；正数短读继续，
I/O错误返回70/unknown，超过cap返回65。不存在把短读前缀当完整hash/hex的成功路径。此为静态修正，未执行验证。
以下H01/H02补充前置身份采集与setup，仍只复用现有工具和8个preflight leaf；持久记录固定为1条setup intent、
36条逐调用observation及1条final summary，均已纳入8291376-byte预算，不引入controller。

所有调用通过`/usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C`启动绝对路径程序；正文作为独立argv传入，无eval、shell插值或source输入。
H01调用为`/usr/bin/perl -e H01 -- OP WORKTREE`；OP恰为setup或identity；WORKTREE为当前冻结worktree的绝对真实路径。
setup只运行一次，在owner授权后先持久化并exact reread唯一PreflightSetupIntent，确定返回后先保存原始tool结果再继续；
任何失败或unknown不重试/接管残留。PreflightSetupIntent required-only keys依次为
`intent_revision,intent_id,source_execution_id,worktree_path,parent_path,preflight_path,expected_parent_state,leaf_allowlist,state`；
revision=`f4-preflight-setup-intent-v1`，intent_id=
`preflight-intent/f4-provider-maturity-materiality-source-execution-v1/1`，expected_parent_state=`absent`，leaf_allowlist按ASCII排序恰为
`c.err,c.out,cap.err,cap.out,n01.body,n01.header,n01.meta,n01.stderr`，state=`intent-recorded`。
setup建立parent与preflight leaf，不建立source root。首次没有可用sink，H01输出通过同步tool返回，正文限制stdout为8192、
stderr为固定18bytes，writer必须完整保存返回；tool输出截断或无exit停止。这里是程序生成的小型身份记录，不是source capture，
不把pipe上的ulimit当字节限制。所有后续H01 identity通过H02落入c.out/c.err（kernel各65536），且程序同样检查输出cap。

H01正文：

```perl
use strict;
use warnings;
use Cwd qw(abs_path);
use File::Basename ();
use JSON::PP ();
use Encode ();
use Digest::SHA ();
use Time::Local ();
my $ok=eval {
    die unless @ARGV==2;
    my ($op,$work)=@ARGV;
    die unless $op eq 'setup' || $op eq 'identity';
    die unless length($work)<=900 && $work =~ m{\A/[A-Za-z0-9_./-]+\z} && abs_path($work) eq $work;
    my $parent="$work/.f4-research-capture-parent";
    my $leaf="$parent/preflight";
    if ($op eq 'setup') {
        die if lstat($parent);
        umask 0077;
        mkdir($parent,0700) or die;
        mkdir($leaf,0700) or die;
    }
    my @dirs;
    for my $p ($parent,$leaf) {
        my @s=lstat($p);
        die unless @s && -d $p && !-l $p && $s[4]==$< && ($s[2]&07777)==0700 && abs_path($p) eq $p;
        push @dirs,{path=>$p,device=>$s[0],inode=>$s[1],uid=>$s[4],mode=>'0700'};
    }
    my @files;
    my @paths=qw(/bin/bash /usr/bin/env /usr/bin/curl /usr/bin/perl /usr/bin/shasum /usr/bin/stat /bin/mkdir /bin/rm /bin/rmdir /bin/date /usr/bin/sw_vers /usr/bin/uname);
    my %versions=( 'JSON::PP'=>$JSON::PP::VERSION, 'Encode'=>$Encode::VERSION,
      'Digest::SHA'=>$Digest::SHA::VERSION, 'Time::Local'=>$Time::Local::VERSION,
      'Cwd'=>$Cwd::VERSION, 'File::Basename'=>$File::Basename::VERSION );
    # Include all actually loaded Perl source modules, including dependencies of the six declared modules.
    push @paths,map { $INC{$_} } sort keys %INC;
    if ($op eq 'identity') {
        for my $p (@paths) {
            die if ref($p) || !defined($p);
            my $real=abs_path($p); die unless defined $real && -f $real && !-l $real;
            open my $f,'<:raw',$real or die;
            my @before=stat($f); die unless @before && $before[7]<=67108864;
            my $sha=Digest::SHA->new(256); my $total=0;
            while (1) {
                my $n=read($f,my $b,8192); die unless defined $n;
                last if $n==0; $total+=$n; die if $total>67108864; $sha->add($b);
            }
            my @after=stat($f); close $f or die;
            die unless @after && $total==$before[7];
            for my $i (0,1,2,7,9,10) { die unless $before[$i]==$after[$i] }
            push @files,{requested=>$p,realpath=>$real,type=>'regular',bytes=>$total,sha256=>$sha->hexdigest};
        }
    }
    my $out=JSON::PP->new->canonical->encode({op=>$op,dirs=>\@dirs,files=>\@files,modules=>\%versions,perl=>"$^V"})."\n";
    die if length($out)>8192;
    print STDOUT $out or die; close STDOUT or die;
    1;
};
if (!$ok) { print STDERR "PREFLIGHT_UNKNOWN\n"; exit 70 }
exit 0;
```

H02只允许表内绝对路径，OUT/ERR固定为bound preflight leaf下c.out/c.err，argv=`OUT ERR PROGRAM ARG...`。
每次调用前上一份输出必须已持久化并exact reread，才允许复用两个leaf；H01 identity的PROGRAM为/usr/bin/perl，ARG为`-e H01 -- identity WORKTREE`。

```sh
umask 077
set -f
out=$1
err=$2
shift 2
case "$1" in
  /usr/bin/perl|/bin/bash|/usr/bin/curl|/usr/bin/sw_vers|/usr/bin/uname|/bin/date) ;;
  *) exit 69 ;;
esac
ulimit -S -f 64 || exit 69
exec "$@" > "$out" 2> "$err"
```

执行顺序固定为H-A..H-I、既有C01–C16及cap变体、最后H-J，共36次调用；同一同步tool等待30秒。任何running、无exit、EOF/截断、非预期结果都停止，
不通过poll、临场新命令或网络修复。H02通过同一env清空规则启动`/bin/bash --noprofile --norc -c H02 -- ...`。

| 顺序 | 精确PROGRAM及ARG（均经H02，setup除外） | positive所需结果 |
|---|---|---|
| H-A | H01 setup WORKTREE（上述直接Perl调用） | exit0、完整JSON、两个目录owner/mode/path正确；保存device/inode；files为空 |
| H-B | /usr/bin/perl -e H01 -- identity WORKTREE | exit0；dirs完全匹配H-A；12个tool及全部INC条目有完整SHA和regular真实路径，六模块版本非空；正文输出不超cap |
| H-C | /bin/bash --version | exit0；完整stdout明确GNU bash与版本；stderr空；只记录实际值不猜版本 |
| H-D | /usr/bin/curl --version | exit0；版本非空、Protocols含https且Features含SSL；stderr空；TLS实现作为工具身份保存 |
| H-E | /usr/bin/curl --help all | exit0；明确列出S01使用的全部长选项：silent/show-error/request/proto/proto-redir/proxy/noproxy/connect-timeout/max-time/max-filesize/max-redirs/header/output/dump-header/write-out/url；stderr空 |
| H-F | /usr/bin/perl -V:version | exit0；单个version赋值与H-B perl版本一致（仅移除显示v前缀并按数字组件比较）；stderr空 |
| H-G | /usr/bin/sw_vers -productVersion；再 -buildVersion | 两次分别exit0、单行非空ASCII结果及LF；stderr空，作为OS/build冻结 |
| H-H | /usr/bin/uname -m | exit0；单行arm64或x86_64及LF；stderr空，其他架构停止当前候选 |
| H-I | /bin/date -u +%Y-%m-%dT%H:%M:%SZ | exit0；单行UTC格式及LF，writer按V03日历约束核验；冻结ResearchAsOfUTC |
| H-J | /usr/bin/perl -e H01 -- identity WORKTREE | 在C01–C16及全部cap变体结束后重验；文件path/hash/bytes及dirs与H-B相同，否则停止；此行不再次运行canary |

H-E只是选项存在性检查，不能证明网络行为；S01的短选项-q仍需由curl帮助中的disable说明确认，找不到就停止，不能猜支持。
模块版本、INC路径、工具摘要和OS观察仅为host绑定，不是新package引入许可；本流程不安装依赖。
H-B发现非系统加载路径（不在/usr、/System、/Library/Apple或/bin真实路径下）、缺失模块版本、文件大于64MiB或
身份无法复核均为unknown停止，不自动扩大白名单。二进制内建/共享运行库不冒称已由INC覆盖，依赖审查仍属于独立后继。

每次调用恰追加一条PreflightObservation。required-only keys依次为
`observation_revision,observation_id,source_execution_id,sequence,case_id,command_binding_refs,argv,input_evidence,exit_code,stdout_evidence,stderr_evidence,decision`；
revision=`f4-preflight-observation-v1`，sequence恰为1..36连续整数，observation_id=
`preflight-observation/f4-provider-maturity-materiality-source-execution-v1/<sequence的canonical十进制>`，case_id按下述实际执行顺序唯一。
command_binding_refs是S01/P01/W01/P02/H01/H02/E01/R01静态摘要的有序唯一子集；argv按真实顺序，每项或为raw ASCII arg，或为
required-only `command_body_ref`/`command_body_hex_ref` object。前者表示实际body argv，后者表示对应完整body bytes的小写hex argv；
object值固定为`<binding-id>:sha256:<64hex>`。因此不在每条record重复长脚本，仍可从本计划唯一重建实际argv。
input_evidence是按leaf raw ASCII排序的array；每项required-only keys为`relative_path,encoding,value,byte_count,sha256`，
只包含该调用会消费且随后可能覆盖的fixture，encoding=`hex`、value为完整小写hex；无文件输入时为空array。
exit_code为确定0..255 integer。
stdout_evidence/stderr_evidence各自required-only keys为`encoding,value,byte_count,sha256`：普通输出encoding=`hex`、value为完整小写hex；
cap输出encoding=`repeat-byte`、value恰为单个byte的小写hex及十进制重复次数的`78:<count>`，因此仍可逆地定义全部原bytes；
空输出固定`hex`与空value。byte_count和sha256必须匹配解码后的全部bytes。单条payload最多20480 bytes，超限停止，不截断。
H01及H-C..H-I的单stream原文各至多8192 bytes；超过即unknown，不以摘要替代。cap例可用repeat-byte编码保留完整内容。

H-A返回后先追加sequence 1并reread，H-B为2；H-C..H-I含H-G两次为3..10；C01..C14因C07/C11/C13各两次为11..27；
C15/C16及六个cap变体为28..35；H-J为36。每条成功持久化后才复用对应leaf或运行下一调用，旧记录永不扩写。
H-J后只追加一条ToolBinding final summary，required-only keys为
`binding_revision,binding_id,source_execution_id,setup_intent_ref,ordered_observation_refs,tool_identities,host_tuple,research_as_of_utc,parent_binding,decision`；
binding_revision=`f4-preflight-tool-binding-v1`，binding_id=
`preflight-tool-binding/f4-provider-maturity-materiality-source-execution-v1/1`。setup_intent_ref是required-only object，keys依次为
`intent_id,intent_sha256`；ordered_observation_refs恰36项，按sequence排列，每项required-only keys依次为
`observation_id,observation_sha256`。所有摘要匹配`sha256:[0-9a-f]{64}`，Digest domain为对应唯一canonical record完整bytes及末尾LF；
任一ID duplicate、缺号、Digest不符或ref指向错误execution均令summary invalid。summary最多65536 bytes，只作归约，不替代观察原文。
任一观察缺失/unknown时不写success summary。三个record类别的ID在本计划全部canonical records中各自唯一且append-only。
因此仍最多8个临时leaf；新增的是bound plan内的append-only canonical records，已计入8291376-byte上限。
setup失败留下的目录不自动清理，另走明确恢复授权。

H01 正文SHA-256（同一正文含末尾LF域）：`31129e221e764a5773146d578496c96bf573b9fa420766719266159d2c99fd0b`。

H02 正文SHA-256（同一正文含末尾LF域）：`6c51b94f0b6f81132b21649b6308436a9448fb61c9b7c91a9e5685bc525218ae`。

## R3R1 preflight恢复候选

本节仅设计恢复，不授权清理或重试。当前residue恰为一个只含preflight子目录的parent及一个空preflight目录；expected identity固定为
parent=`{/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent,device=16777232,inode=57207407,uid=501,mode=0700}`、
preflight=`{/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent/preflight,device=16777232,inode=57207408,uid=501,mode=0700}`。
任一identity、type、owner、mode、realpath或expected entries漂移即不执行删除，也不接管未知内容。

恢复调用增加两个静态CommandBinding。E01是唯一body carrier；其完整正文通过单引号literal并保留末尾LF作为`perl -e`的一个argv，
自身不经command substitution。TARGET_HEX是目标fenced body完整bytes的小写hex，EXPECTED是其已审64hex摘要。E01先核对格式及
decoded bytes摘要，再按KIND用绝对解释器exec；失败固定为非零且不能调用目标。E01正文如下：

```perl
use strict;use warnings;use Digest::SHA qw(sha256_hex);die unless @ARGV>=3;my $kind=shift @ARGV;my $expected=shift @ARGV;my $hex=shift @ARGV;die unless $expected=~/\A[0-9a-f]{64}\z/&&$hex=~/\A(?:[0-9a-f]{2})+\z/;my $body=pack(q{H*},$hex);die unless sha256_hex($body) eq $expected;if($kind eq q{perl}){exec {q{/usr/bin/perl}} q{/usr/bin/perl},q{-e},$body,@ARGV}elsif($kind eq q{bash}){exec {q{/bin/bash}} q{/bin/bash},q{--noprofile},q{--norc},q{-c},$body,q{--},@ARGV}die q{CARRIER_UNKNOWN};
```

R01是删除前后共用的只读核验。`present` argv依次为parent path/device/inode、preflight path/device/inode；parent唯一entry必须为
该preflight，且preflight必须为空，完整匹配才输出JSON。`absent` argv依次为parent path、preflight path；两项lstat都明确返回
ENOENT才输出JSON，其他错误不能冒充不存在。

```perl
use strict;
use warnings;
use Cwd qw(abs_path);
use Errno qw(ENOENT);
use JSON::PP ();
my $op=shift @ARGV;
my @rows;
if ($op eq q{present}) {
    die unless @ARGV==6;
    for my $i (0,3) {
        my ($path,$device,$inode)=@ARGV[$i..$i+2];
        die unless length($path)<=1024 && $path=~m{\A/[A-Za-z0-9_./-]+\z};
        die unless $device=~/\A[1-9][0-9]*\z/ && $inode=~/\A[1-9][0-9]*\z/;
        my @s=lstat($path); die unless @s && -d $path && !-l $path && $s[0]==$device && $s[1]==$inode;
        die unless $s[4]==$< && ($s[2]&07777)==0700 && abs_path($path) eq $path;
        opendir(my $d,$path) or die; my @entries=sort grep { $_ ne q{.} && $_ ne q{..} } readdir($d); closedir($d) or die;
        if ($i==0) {
            die unless @entries==1 && $entries[0] eq q{preflight} && "$path/preflight" eq $ARGV[3];
        } else {
            die if @entries;
        }
        push @rows,{path=>$path,device=>0+$device,inode=>0+$inode,uid=>$s[4],mode=>q{0700},entries=>\@entries};
    }
} elsif ($op eq q{absent}) {
    die unless @ARGV==2;
    for my $path (@ARGV) {
        die unless length($path)<=1024 && $path=~m{\A/[A-Za-z0-9_./-]+\z};
        $!=0; my @s=lstat($path); die if @s; die unless $! == ENOENT;
        push @rows,{path=>$path,state=>q{absent}};
    }
} else {
    die;
}
my $state=$op eq q{present} ? q{identity-matched-tree} : q{paths-absent};
my $out=JSON::PP->new->canonical->encode({directories=>\@rows,state=>$state})."\n";
die if length($out)>1024; print STDOUT $out or die; close STDOUT or die;
```

E01正文SHA-256（同一正文含末尾LF域）：`5451db8beaf9ab244b528906b37d85a77be0dcb73f847186ea5fd25d9fd2deb5`。

R01正文SHA-256（同一正文含末尾LF域）：`6e6214124839a1603ec5cb29dbd8c3c73c9c882b98f3310262593c1d44eb3523`。

删除前R01的精确语义argv为
`/usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/perl -e E01 -- perl R01_SHA R01_HEX present PARENT_PATH PARENT_DEVICE PARENT_INODE PREFLIGHT_PATH PREFLIGHT_DEVICE PREFLIGHT_INODE`；
同步tool等待30秒，只有durable exit 0、完整stdout不超过1024 bytes、stderr为空且JSON为`identity-matched-tree`才是positive。

恢复记录顺序固定：R01 present positive -> 写入并exact reread PreflightRecoveryIntent ->
`/usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C /bin/rmdir -- PREFLIGHT_PATH` ->
`/usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C /bin/rmdir -- PARENT_PATH` -> R01 absent positive ->
写入并exact reread PreflightRecoveryRecord -> 停止。两个rmdir各使用同步tool等待30秒，只有durable exit 0且stdout/stderr都为空才继续；
第一步失败或结果unknown时不运行第二步。R01 absent使用同一E01载体与R01摘要，末尾argv恰为`absent PARENT_PATH PREFLIGHT_PATH`；
只有durable exit 0、完整stdout不超过1024 bytes、stderr为空且JSON为`paths-absent`才是positive。不使用glob/recursive删除。
RecoveryIntent keys依次为`recovery_intent_revision,recovery_id,source_execution_id,failed_intent_ref,command_binding_refs,argv,r01_stdout_hex,
parent_path,parent_device,parent_inode,preflight_path,preflight_device,preflight_inode,ordered_actions,state`；
revision=`f4-preflight-recovery-intent-v1`，recovery_id=`preflight-recovery/f4-provider-maturity-materiality-source-execution-v1/1`，
failed_intent_ref required-only keys依次为`intent_id,intent_sha256`，值恰为
`preflight-intent/f4-provider-maturity-materiality-source-execution-v1/1`与
`sha256:d9527eb8dfaefd047d7d3b67716938af5ee2d2abf765eac289c7aeaa4c519d4e`；command_binding_refs恰为E01/R01摘要，
argv按已审body-ref规则完整表示E01 carrier与R01 hex；
ordered_actions依次恰为preflight exact rmdir、parent exact rmdir及R01 absent三个argv arrays，state=`cleanup-intended`。
RecoveryRecord keys依次为`recovery_revision,recovery_id,source_execution_id,recovery_intent_sha256,preflight_rmdir_exit_code,
preflight_rmdir_stdout_hex,preflight_rmdir_stderr_hex,parent_rmdir_exit_code,parent_rmdir_stdout_hex,parent_rmdir_stderr_hex,
postcheck_argv,postcheck_stdout_hex,postcheck_stderr_hex,postcheck_exit_code,post_preflight_state,post_parent_state,state`；
recovery_revision=`f4-preflight-recovery-record-v1`。成功record中两个rmdir exit与postcheck exit都为0，四个rmdir stream字段及
postcheck stderr均为空hex，postcheck stdout为完整R01 absent输出hex，两个post state都为`absent`，state才为
`recovered-empty-residue`。所有Digest引用均为`sha256:<64hex>`，domain是所指canonical record完整bytes及末尾LF。
任一调用非预期或unknown时，在可完整持久化已有tool结果的范围内写`recovery-blocked`记录并停止；未调用或未取得durable exit用
`-1`，未执行postcheck时两个post state为`not-checked`且postcheck exit为`-1`。禁止重试或新setup intent。

成功RecoveryRecord之后的新setup使用PreflightSetupIntent v2：keys依次为
`intent_revision,intent_id,source_execution_id,recovery_ref,worktree_path,parent_path,preflight_path,expected_parent_state,leaf_allowlist,state`；
intent_revision=`f4-preflight-setup-intent-v2`，intent_id=`preflight-intent/f4-provider-maturity-materiality-source-execution-v1/2`；
recovery_ref required-only keys依次为`recovery_id,recovery_record_sha256`，其摘要domain为成功RecoveryRecord完整bytes及末尾LF，
其余字段等于v1且expected parent仍为absent。v2经另行owner授权和exact reread后，H-A调用必须为
`/usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/perl -e E01 -- perl H01_SHA H01_HEX setup WORKTREE`；
未来所有fenced body均以E01的EXPECTED+TARGET_HEX形式传递，禁止command substitution。observation command_binding_refs同时列E01和目标body；
argv的E01/目标hex分别用`command_body_ref`与`command_body_hex_ref`表示。36次有效observation仍从新H-A的sequence=1开始；
失败的unbound H-A只保留deviation note，不占用成功序列或被重写。

## R3R1 独立审查结果

R3R1四文件candidate snapshot SHA-256=`sha256:34f5ea5429a5bccbd5b2c4934f7fa5d345d924cd6019567f12f714ce05eab70f`；
两份fresh independent exact-candidate review分别为`0 blocker / 1 major / 0 minor`与`0 blocker / 1 major / 0 minor`。
该snapshot保持immutable rejected，不授权cleanup、preflight retry、source或Commit；后继只能另写R3R2 correction candidate并重新双审。

- finding 1：E01规则要求未来所有fenced body以摘要加hex传递，但H02的H-B/H-J与W01调用仍沿用raw inner H01/P01正文；
  当前没有嵌套body的完整argv/body-ref/hex-ref展开，后继执行会需要临场修改已审命令。
- finding 2：R01 present在RecoveryIntent之前失败时，没有可供required-only RecoveryRecord引用的intent摘要；postcheck已调用但
  failed/unknown时，两个post state及exit/stream表示也未闭合。现有schema不能覆盖全部停止分支。

R3R2必须完整定义嵌套body传递，或把允许执行范围明确停在已绑定调用；并区分intent前非canonical失败保留、intent后canonical
blocked record及postcheck未调用/确定失败/unknown状态。修正不得改写上述R3R1正文、旧intent或deviation evidence。

## R3R2 recovery correction candidate

本节只追加修正未来执行语义，不改写R3R1 candidate、旧SetupIntent或deviation evidence；仍不授权cleanup、preflight retry、
source或Commit。R3R2取得两份fresh exact-candidate `0/0/0` review之前，以下调用均不可执行。

### 完整body transport与argv展开

`BODY(E01)`表示E01 fenced body含末尾LF的精确490 bytes，作为`perl -e`后的单个literal argv传入；它是唯一允许不经E01
解码的body，自身禁止command substitution，canonical argv中的每次出现都用`command_body_ref`=
`E01:sha256:5451db8beaf9ab244b528906b37d85a77be0dcb73f847186ea5fd25d9fd2deb5`表示。
`SHA(X)`表示X实际body bytes的64位小写SHA-256 raw argv；`HEX(X)`表示相同完整bytes的小写hex argv，在canonical argv中用
`command_body_hex_ref`=`X:sha256:<SHA(X)>`表示。base body的SHA取本计划静态摘要；P02变体按R3既有唯一替换规则先生成完整bytes，
再从该bytes计算SHA与hex。任一不匹配、缺末尾LF、argv无法按ref唯一重建或E01自身bytes漂移都在调用前停止。

未来body-bearing调用只允许下列完整argv形状；省略号只代表对应既有表中已穷举的raw ASCII业务参数，不代表新增参数：

- direct Perl H01/R01：`/usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/perl -e BODY(E01) -- perl SHA(X) HEX(X) X_ARG...`。
- direct Bash S01/P02及P02变体：`/usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/perl -e BODY(E01) -- bash SHA(X) HEX(X) X_ARG...`。
- H02包装无inner body的H-C..H-I：`/usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/perl -e BODY(E01) -- bash SHA(H02) HEX(H02) OUT ERR PROGRAM ARG...`。
- H02包装H-B/H-J：`/usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/perl -e BODY(E01) -- bash SHA(H02) HEX(H02) OUT ERR /usr/bin/perl -e BODY(E01) -- perl SHA(H01) HEX(H01) identity WORKTREE`。
- W01包装P01：`/usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/perl -e BODY(E01) -- bash SHA(W01) HEX(W01) N OUT ERR BODY(E01) perl SHA(P01) HEX(P01) P01_ARG...`。

最后一类中outer E01解码W01；W01的`script`恰为第二次出现的BODY(E01)，其shift后argv恰为
`perl SHA(P01) HEX(P01) P01_ARG...`，inner E01再核对并解码P01。H-B/H-J同理：outer E01解码H02，H02 exec的
`/usr/bin/perl -e BODY(E01)`再核对并解码H01。每条observation的command_binding_refs按首次实际出现顺序列有序唯一集合；
direct为E01/X，H02 inner为E01/H02/H01，W01 inner为E01/W01/P01。实际出现两次的BODY(E01)必须在argv保留两个body-ref，
不能因binding_refs去重而从argv删除。由此S01、P02、H01、H02、W01、P01及R01都不再经raw target body或临场命令传递。

### Recovery失败域与canonical record

删除前R01 present是pre-intent只读assessment。只有其durable exit 0、完整stdout不超过1024 bytes、stderr为空、JSON与已锁identity及
entries完全匹配时，才允许写PreflightRecoveryIntent。若assessment为negative、unknown、截断或identity漂移，writer只追加有界
noncanonical recovery deviation note，保存实际argv、可得tool状态、可得durable exit及完整可得stream；没有intent时不得写或伪造
RecoveryRecord及其摘要。note不成为后继输入，不授权重试；无法完整保存的stream只标`unknown`，不把空值冒充空输出。

positive assessment后的PreflightRecoveryIntent v2 required-only keys依次为
`recovery_intent_revision,recovery_id,source_execution_id,failed_intent_ref,command_binding_refs,precheck_argv,precheck_stdout_hex,
parent_path,parent_device,parent_inode,preflight_path,preflight_device,preflight_inode,ordered_actions,state`；revision=
`f4-preflight-recovery-intent-v2`，recovery_id=`preflight-recovery/f4-provider-maturity-materiality-source-execution-v1/2`。
failed_intent_ref仍精确引用已持久SetupIntent `/1`及摘要；command_binding_refs恰为E01/R01；ordered_actions依次为两个已冻结
env-clean exact rmdir argv及R01 absent完整argv。Intent写入并exact reread失败时不执行第一个rmdir。

PreflightRecoveryRecord v2 required-only keys依次为
`recovery_revision,recovery_id,source_execution_id,recovery_intent_sha256,preflight_rmdir_result,parent_rmdir_result,postcheck_result,
post_preflight_state,post_parent_state,state`；revision=`f4-preflight-recovery-record-v2`，recovery_id与v2 Intent相同。
三个result均为required-only object，keys依次为
`invocation_state,exit_state,exit_code,stdout_state,stdout_hex,stderr_state,stderr_hex`，字段域固定如下：

- invocation_state只为`completed|not-invoked|unknown`；exit_state只为`durable|not-produced|unknown`。completed必须配durable及
  0..255 exit_code；not-invoked必须配not-produced及-1；unknown必须配unknown及-1，不允许其他组合。
- stdout_state/stderr_state只为`complete|not-produced|unknown`。complete的hex是完整实际bytes且每stream最多1024 bytes；
  not-invoked的两stream必须not-produced并固定空hex；unknown invocation的两stream必须unknown并固定空hex。completed的stream
  可分别为complete或unknown；unknown固定空hex，表示不主张完整bytes或空输出。截断、超cap或来源不明都为unknown。
- preflight rmdir只有completed/durable exit0且两个complete stream都为空才允许调用parent rmdir；否则后两result均not-invoked。
  parent rmdir也只有同样结果才允许调用R01 absent；否则postcheck_result为not-invoked。
- R01 absent若completed/durable exit0、stdout complete且为精确`paths-absent` JSON、stderr complete且为空，则两个post state
  都为`absent`。postcheck未调用时都为`not-checked`；已调用但任一条件失败或unknown时都为`unknown`，不逐path推断。

只有两个rmdir与postcheck均满足上述success条件，state才为`recovered-empty-residue`；其他post-intent终点都写
`recovery-blocked`并停止。任何未调用、确定失败或unknown因此都有唯一表示。blocked record不授权第二次assessment、删除、postcheck或
新setup；若canonical blocked record本身无法写入并exact reread，状态仍为blocked且不得靠新record恢复。

R3R2将当前容量中的recovery两行解释为PreflightRecoveryIntent最多1条/4096 bytes与PreflightRecoveryRecord最多1条/8192 bytes；
总record数仍为579，当前总上限为`8295472` bytes，小于8388608，余量93136 bytes。R3R1的8291376只描述其已拒绝snapshot。

成功v2 RecoveryRecord后，未来SetupIntent仍使用R3R1列出的v2 schema和next intent ID `/2`，但recovery_ref必须指向本节
recovery ID `/2`与v2 success record摘要。新H-A严格使用上述direct Perl H01形状；H-B/H-J及全部P01调用严格使用本节嵌套形状。
R3R2审查通过后仍须另行取得cleanup授权；cleanup成功及其record exact reread后，才可另行取得SetupIntent v2与preflight授权。

## R3R2 独立审查结果

R3R2四文件candidate snapshot SHA-256=`sha256:8d0322a644d05257bdb1167390df4d8920dc155f86b5e0cd6c44ddbe6824951c`；
两份fresh independent exact-candidate review均为`0 blocker / 0 major / 0 minor`。审查分别复算了嵌套E01 argv、bash参数位置、
RecoveryIntent/Record v2全部状态组合、579条记录、8295472-byte上限、11项输入锁、8份正文摘要与actual residue identity。
该结论只使R3R2 cleanup方案通过静态审查；当前仍blocked，cleanup尚未授权，不能自动执行rmdir、SetupIntent v2或preflight retry。

## R3 recovery execution evidence

PreflightRecoveryIntent v2：

```json
{"recovery_intent_revision":"f4-preflight-recovery-intent-v2","recovery_id":"preflight-recovery/f4-provider-maturity-materiality-source-execution-v1/2","source_execution_id":"f4-provider-maturity-materiality-source-execution-v1","failed_intent_ref":{"intent_id":"preflight-intent/f4-provider-maturity-materiality-source-execution-v1/1","intent_sha256":"sha256:d9527eb8dfaefd047d7d3b67716938af5ee2d2abf765eac289c7aeaa4c519d4e"},"command_binding_refs":["E01:sha256:5451db8beaf9ab244b528906b37d85a77be0dcb73f847186ea5fd25d9fd2deb5","R01:sha256:6e6214124839a1603ec5cb29dbd8c3c73c9c882b98f3310262593c1d44eb3523"],"precheck_argv":["/usr/bin/env","-i","PATH=/usr/bin:/bin","LC_ALL=C","/usr/bin/perl","-e",{"command_body_ref":"E01:sha256:5451db8beaf9ab244b528906b37d85a77be0dcb73f847186ea5fd25d9fd2deb5"},"--","perl","6e6214124839a1603ec5cb29dbd8c3c73c9c882b98f3310262593c1d44eb3523",{"command_body_hex_ref":"R01:sha256:6e6214124839a1603ec5cb29dbd8c3c73c9c882b98f3310262593c1d44eb3523"},"present","/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent","16777232","57207407","/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent/preflight","16777232","57207408"],"precheck_stdout_hex":"7b226469726563746f72696573223a5b7b22646576696365223a31363737373233322c22656e7472696573223a5b22707265666c69676874225d2c22696e6f6465223a35373230373430372c226d6f6465223a2230373030222c2270617468223a222f55736572732f6563686f2f2e636f6465782f776f726b74726565732f653865652f7665726f6e6963612f2e66342d72657365617263682d636170747572652d706172656e74222c22756964223a3530317d2c7b22646576696365223a31363737373233322c22656e7472696573223a5b5d2c22696e6f6465223a35373230373430382c226d6f6465223a2230373030222c2270617468223a222f55736572732f6563686f2f2e636f6465782f776f726b74726565732f653865652f7665726f6e6963612f2e66342d72657365617263682d636170747572652d706172656e742f707265666c69676874222c22756964223a3530317d5d2c227374617465223a226964656e746974792d6d6174636865642d74726565227d0a","parent_path":"/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent","parent_device":16777232,"parent_inode":57207407,"preflight_path":"/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent/preflight","preflight_device":16777232,"preflight_inode":57207408,"ordered_actions":[["/usr/bin/env","-i","PATH=/usr/bin:/bin","LC_ALL=C","/bin/rmdir","--","/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent/preflight"],["/usr/bin/env","-i","PATH=/usr/bin:/bin","LC_ALL=C","/bin/rmdir","--","/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent"],["/usr/bin/env","-i","PATH=/usr/bin:/bin","LC_ALL=C","/usr/bin/perl","-e",{"command_body_ref":"E01:sha256:5451db8beaf9ab244b528906b37d85a77be0dcb73f847186ea5fd25d9fd2deb5"},"--","perl","6e6214124839a1603ec5cb29dbd8c3c73c9c882b98f3310262593c1d44eb3523",{"command_body_hex_ref":"R01:sha256:6e6214124839a1603ec5cb29dbd8c3c73c9c882b98f3310262593c1d44eb3523"},"absent","/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent","/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent/preflight"]],"state":"cleanup-intended"}
```

PreflightRecoveryRecord v2：

```json
{"recovery_revision":"f4-preflight-recovery-record-v2","recovery_id":"preflight-recovery/f4-provider-maturity-materiality-source-execution-v1/2","source_execution_id":"f4-provider-maturity-materiality-source-execution-v1","recovery_intent_sha256":"sha256:65d8cafb3532193611f47f17cb6079f55115e82bddfd7160b40359adac0a677c","preflight_rmdir_result":{"invocation_state":"completed","exit_state":"durable","exit_code":0,"stdout_state":"complete","stdout_hex":"","stderr_state":"complete","stderr_hex":""},"parent_rmdir_result":{"invocation_state":"completed","exit_state":"durable","exit_code":0,"stdout_state":"complete","stdout_hex":"","stderr_state":"complete","stderr_hex":""},"postcheck_result":{"invocation_state":"completed","exit_state":"durable","exit_code":0,"stdout_state":"complete","stdout_hex":"7b226469726563746f72696573223a5b7b2270617468223a222f55736572732f6563686f2f2e636f6465782f776f726b74726565732f653865652f7665726f6e6963612f2e66342d72657365617263682d636170747572652d706172656e74222c227374617465223a22616273656e74227d2c7b2270617468223a222f55736572732f6563686f2f2e636f6465782f776f726b74726565732f653865652f7665726f6e6963612f2e66342d72657365617263682d636170747572652d706172656e742f707265666c69676874222c227374617465223a22616273656e74227d5d2c227374617465223a2270617468732d616273656e74227d0a","stderr_state":"complete","stderr_hex":""},"post_preflight_state":"absent","post_parent_state":"absent","state":"recovered-empty-residue"}
```

PreflightSetupIntent v2：

```json
{"intent_revision":"f4-preflight-setup-intent-v2","intent_id":"preflight-intent/f4-provider-maturity-materiality-source-execution-v1/2","source_execution_id":"f4-provider-maturity-materiality-source-execution-v1","recovery_ref":{"recovery_id":"preflight-recovery/f4-provider-maturity-materiality-source-execution-v1/2","recovery_record_sha256":"sha256:c35ae3ea7b26aaa126efc880d834afe4657793309d8873fead5e704e22fee52c"},"worktree_path":"/Users/echo/.codex/worktrees/e8ee/veronica","parent_path":"/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent","preflight_path":"/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent/preflight","expected_parent_state":"absent","leaf_allowlist":["c.err","c.out","cap.err","cap.out","n01.body","n01.header","n01.meta","n01.stderr"],"state":"intent-recorded"}
```

PreflightObservation 1 H-A：

```json
{"observation_revision":"f4-preflight-observation-v1","observation_id":"preflight-observation/f4-provider-maturity-materiality-source-execution-v1/1","source_execution_id":"f4-provider-maturity-materiality-source-execution-v1","sequence":1,"case_id":"H-A","command_binding_refs":["E01:sha256:5451db8beaf9ab244b528906b37d85a77be0dcb73f847186ea5fd25d9fd2deb5","H01:sha256:31129e221e764a5773146d578496c96bf573b9fa420766719266159d2c99fd0b"],"argv":["/usr/bin/env","-i","PATH=/usr/bin:/bin","LC_ALL=C","/usr/bin/perl","-e",{"command_body_ref":"E01:sha256:5451db8beaf9ab244b528906b37d85a77be0dcb73f847186ea5fd25d9fd2deb5"},"--","perl","31129e221e764a5773146d578496c96bf573b9fa420766719266159d2c99fd0b",{"command_body_hex_ref":"H01:sha256:31129e221e764a5773146d578496c96bf573b9fa420766719266159d2c99fd0b"},"setup","/Users/echo/.codex/worktrees/e8ee/veronica"],"input_evidence":[],"exit_code":0,"stdout_evidence":{"encoding":"hex","value":"7b2264697273223a5b7b22646576696365223a31363737373233322c22696e6f6465223a35373431373939332c226d6f6465223a2230373030222c2270617468223a222f55736572732f6563686f2f2e636f6465782f776f726b74726565732f653865652f7665726f6e6963612f2e66342d72657365617263682d636170747572652d706172656e74222c22756964223a3530317d2c7b22646576696365223a31363737373233322c22696e6f6465223a35373431373939342c226d6f6465223a2230373030222c2270617468223a222f55736572732f6563686f2f2e636f6465782f776f726b74726565732f653865652f7665726f6e6963612f2e66342d72657365617263682d636170747572652d706172656e742f707265666c69676874222c22756964223a3530317d5d2c2266696c6573223a5b5d2c226d6f64756c6573223a7b22437764223a22332e3830222c224469676573743a3a534841223a22362e3032222c22456e636f6465223a332e303830312c2246696c653a3a426173656e616d65223a22322e3835222c224a534f4e3a3a5050223a22342e3036222c2254696d653a3a4c6f63616c223a22312e3330227d2c226f70223a227365747570222c227065726c223a2276352e33342e31227d0a","byte_count":469,"sha256":"d89db810a13c7d9e9599006c3b9fda96931f99adc4e9b02577d1da30ae12ffb5"},"stderr_evidence":{"encoding":"hex","value":"","byte_count":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},"decision":"positive"}
```

PreflightObservation 2 H-B：

```json
{"observation_revision":"f4-preflight-observation-v1","observation_id":"preflight-observation/f4-provider-maturity-materiality-source-execution-v1/2","source_execution_id":"f4-provider-maturity-materiality-source-execution-v1","sequence":2,"case_id":"H-B","command_binding_refs":["E01:sha256:5451db8beaf9ab244b528906b37d85a77be0dcb73f847186ea5fd25d9fd2deb5","H02:sha256:6c51b94f0b6f81132b21649b6308436a9448fb61c9b7c91a9e5685bc525218ae","H01:sha256:31129e221e764a5773146d578496c96bf573b9fa420766719266159d2c99fd0b"],"argv":["/usr/bin/env","-i","PATH=/usr/bin:/bin","LC_ALL=C","/usr/bin/perl","-e",{"command_body_ref":"E01:sha256:5451db8beaf9ab244b528906b37d85a77be0dcb73f847186ea5fd25d9fd2deb5"},"--","bash","6c51b94f0b6f81132b21649b6308436a9448fb61c9b7c91a9e5685bc525218ae",{"command_body_hex_ref":"H02:sha256:6c51b94f0b6f81132b21649b6308436a9448fb61c9b7c91a9e5685bc525218ae"},"/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent/preflight/c.out","/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent/preflight/c.err","/usr/bin/perl","-e",{"command_body_ref":"E01:sha256:5451db8beaf9ab244b528906b37d85a77be0dcb73f847186ea5fd25d9fd2deb5"},"--","perl","31129e221e764a5773146d578496c96bf573b9fa420766719266159d2c99fd0b",{"command_body_hex_ref":"H01:sha256:31129e221e764a5773146d578496c96bf573b9fa420766719266159d2c99fd0b"},"identity","/Users/echo/.codex/worktrees/e8ee/veronica"],"input_evidence":[],"exit_code":70,"stdout_evidence":{"encoding":"hex","value":"","byte_count":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},"stderr_evidence":{"encoding":"hex","value":"505245464c494748545f554e4b4e4f574e0a","byte_count":18,"sha256":"35c735766b01078e93e8fce33504fb0a4fa895cf26ab62f956cbd671f96535e8"},"decision":"unknown"}
```

## R3 restart execution stop

SetupIntent v2完整bytes及末尾LF的SHA-256=`sha256:ff06b965106c2eddab914ace841cf7b3b7bfeca977ada2a0de6ae4b82be15ff4`。
H-A observation SHA-256=`sha256:1a7730903da29431c330bebb3d5a2f9e4fb0b9eb40c49ca07d8c25c2572dd428`；
H-B observation SHA-256=`sha256:5429b497d6457c8e9565bb67b0b8b97462de74eba6eec472cd5b64f698968fd4`。
H-B唯一调用取得durable exit 70、完整空stdout及18-byte `PREFLIGHT_UNKNOWN\n` stderr；该结果只证明H01 identity整体进入其unknown分支，
不区分内部失败位置。当前证据不能把原因归为output cap、路径、文件、module或竞态中的任一项。

按已审停止条件，H-C..H-J、C01..C16与六个cap变体均未调用，ToolBinding final summary未签发，source仍未访问。
H-A新建的parent/preflight目录及H-B写入的c.out/c.err保留；其cleanup未获授权，也不得在当前序列retry。
下节已形成独立R3R3 correction candidate，闭合opaque H01 unknown的有界诊断、当前residue recovery、record容量与新ID/sequence域。
该candidate尚未审查；只有fresh independent reviews均为0/0/0后，才可分别请求cleanup与新preflight授权。

## R3R3 bounded identity diagnostic and recovery correction candidate

本节是append-only correction candidate，只处理当前H-B unknown造成的preflight阻塞；不改写R3R1/R3R2、SetupIntent v2或两条既有observation。
本节不授权运行诊断、删除residue、创建新setup、重试preflight、访问source或提交。当前唯一已证明的失败事实仍是H-B durable exit 70、
空stdout与完整`PREFLIGHT_UNKNOWN\n` stderr；H01把全部内部错误归并到同一分支，所以不能从现有结果推定具体根因。

### 当前residue与R02恢复边界

当前owned candidate固定为以下四项；review必须对实际路径重新核对，任一type、realpath、owner、mode、device、inode、entry集合、长度或摘要漂移即停止：

- parent directory：path=`/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent`，device=`16777232`，
  inode=`57417993`，uid=`501`，mode=`0700`，entries恰为`preflight`。
- preflight directory：path=`/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent/preflight`，device=`16777232`，
  inode=`57417994`，uid=`501`，mode=`0700`，entries按ASCII排序恰为`c.err,c.out`。
- c.out：device=`16777232`，inode=`57418525`，uid=`501`，mode=`0600`，0 bytes，
  SHA-256=`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`。
- c.err：device=`16777232`，inode=`57418526`，uid=`501`，mode=`0600`，18 bytes，
  hex=`505245464c494748545f554e4b4e4f574e0a`，SHA-256=`35c735766b01078e93e8fce33504fb0a4fa895cf26ab62f956cbd671f96535e8`。

R02只接受`present`与`absent`。present完整核对上述目录与文件，在同一open filehandle上比较read前后stat并核对完整bytes；
absent要求四条路径各自lstat为ENOENT。它不删除文件。stdout最多1536 bytes，错误只输出17-byte `RECOVERY_UNKNOWN\n`并以70退出；
两者不会在同一body路径同时产生。

```perl
use strict;
use warnings;
use Cwd qw(abs_path);
use Errno qw(ENOENT);
use JSON::PP ();
use Digest::SHA qw(sha256_hex);
my $ok=eval {
    my $op=shift @ARGV;
    die unless defined($op) && ($op eq 'present' || $op eq 'absent');
    my @rows;
    if ($op eq 'present') {
        die unless @ARGV==17;
        my ($parent,$pdev,$pino,$leaf,$ldev,$lino,$cout,$odev,$oino,$obytes,$osha,$cerr,$edev,$eino,$ebytes,$esha,$stderr_hex)=@ARGV;
        for my $v ($pdev,$pino,$ldev,$lino,$odev,$oino,$obytes,$edev,$eino,$ebytes) { die unless $v =~ m{\A(?:0|[1-9][0-9]*)\z} }
        for my $p ($parent,$leaf,$cout,$cerr) { die unless length($p)<=1024 && $p =~ m{\A/[A-Za-z0-9_./-]+\z} }
        die unless "$parent/preflight" eq $leaf && "$leaf/c.out" eq $cout && "$leaf/c.err" eq $cerr;
        my @dirspec=([$parent,$pdev,$pino,['preflight']],[$leaf,$ldev,$lino,['c.err','c.out']]);
        for my $d (@dirspec) {
            my ($path,$dev,$ino,$entries) = @$d;
            my @s=lstat($path); die unless @s && -d $path && !-l $path && $s[0]==$dev && $s[1]==$ino && $s[4]==$< && ($s[2]&07777)==0700 && abs_path($path) eq $path;
            opendir(my $dh,$path) or die; my @got=sort grep { $_ ne q{.} && $_ ne q{..} } readdir($dh); closedir($dh) or die;
            die unless "@got" eq "@$entries";
            push @rows,{path=>$path,device=>0+$s[0],inode=>0+$s[1],uid=>0+$s[4],mode=>'0700',entries=>\@got};
        }
        my @filespec=([$cout,$odev,$oino,$obytes,$osha,''],[$cerr,$edev,$eino,$ebytes,$esha,$stderr_hex]);
        for my $f (@filespec) {
            my ($path,$dev,$ino,$bytes,$sha,$expected_hex)=@$f;
            die unless $sha =~ m{\A[0-9a-f]{64}\z} && $expected_hex =~ m{\A(?:[0-9a-f]{2})*\z};
            my @before=lstat($path); die unless @before && -f $path && !-l $path && $before[0]==$dev && $before[1]==$ino && $before[4]==$< && ($before[2]&07777)==0600 && $before[7]==$bytes && $bytes<=1024 && abs_path($path) eq $path;
            open my $fh,'<:raw',$path or die; local $/; my $body=<$fh>; my @after=stat($fh); close $fh or die;
            die unless defined($body) && length($body)==$bytes && unpack('H*',$body) eq $expected_hex && sha256_hex($body) eq $sha;
            for my $i (0,1,2,7,9,10) { die unless $before[$i]==$after[$i] }
            push @rows,{path=>$path,device=>0+$before[0],inode=>0+$before[1],uid=>0+$before[4],mode=>'0600',bytes=>0+$bytes,sha256=>$sha};
        }
    } else {
        die unless @ARGV==4;
        for my $path (@ARGV) {
            die unless length($path)<=1024 && $path =~ m{\A/[A-Za-z0-9_./-]+\z};
            $!=0; my @s=lstat($path); die if @s; die unless $! == ENOENT;
            push @rows,{path=>$path,state=>'absent'};
        }
    }
    my $state=$op eq 'present' ? 'identity-matched-tree' : 'paths-absent';
    my $out=JSON::PP->new->canonical->encode({entries=>\@rows,state=>$state})."\n";
    die if length($out)>1536;
    print STDOUT $out or die; close STDOUT or die;
    1;
};
if (!$ok) { print STDERR "RECOVERY_UNKNOWN\n"; exit 70 }
exit 0;
```

R02正文含末尾LF共3025 bytes，SHA-256=`cae29e71eb97c08be6a1e793f41726607fbebbdf88189938162ac25671c8538e`。调用只允许通过既有E01：
`/usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/perl -e BODY(E01) -- perl SHA(R02) HEX(R02) R02_ARG...`；
canonical argv用既有body-ref/hex-ref规则表示，command_binding_refs按`E01,R02`排列。

取得另行cleanup授权后，唯一顺序为：R02 present positive；追加并exact reread RecoveryIntent v3；依次exact `/bin/rm -- c.out`、
exact `/bin/rm -- c.err`、exact `/bin/rmdir -- preflight`、exact `/bin/rmdir -- parent`；最后R02 absent。
每个mutating action只在前一结果具有durable exit 0且完整stdout/stderr均为空时调用。R02 present不是positive时只追加最多4096-byte
noncanonical deviation并停止，不写Intent，不删除。Intent exact reread失败也不调用第一个rm。

RecoveryIntent v3 required-only keys依次为
`recovery_intent_revision,recovery_id,source_execution_id,failed_intent_ref,failed_observation_ref,command_binding_refs,precheck_argv,
precheck_stdout_hex,owned_paths,ordered_actions,state`；revision=`f4-preflight-recovery-intent-v3`，ID=
`preflight-recovery/f4-provider-maturity-materiality-source-execution-v1/3`。failed intent指向SetupIntent `/2`及
`sha256:ff06b965106c2eddab914ace841cf7b3b7bfeca977ada2a0de6ae4b82be15ff4`；failed observation指向v1 sequence 2及
`sha256:5429b497d6457c8e9565bb67b0b8b97462de74eba6eec472cd5b64f698968fd4`。owned_paths按parent、preflight、c.out、c.err排列，
每项required-only keys依次为`path,kind,device,inode,uid,mode,entries,byte_count,sha256`；directory使用kind=`directory`、
实际entries、byte_count=-1及sha256=`-`，file使用kind=`regular`、空entries、实际byte_count与64hex摘要。
ordered_actions恰为四个删除argv与R02 absent argv，state=`cleanup-intended`。

RecoveryRecord v3 required-only keys依次为
`recovery_revision,recovery_id,source_execution_id,recovery_intent_sha256,ordered_action_results,post_parent_state,
post_preflight_state,post_c_out_state,post_c_err_state,state`。ordered_action_results恰五项，每项required-only keys依次为
`action_index,action_id,invocation_state,exit_state,exit_code,stdout_state,stdout_hex,stderr_state,stderr_hex`，
action_id依次为`remove-c-out,remove-c-err,remove-preflight,remove-parent,absent-postcheck`。result字段域及completed、
not-invoked、unknown组合沿用v2规则；rm/rmdir的每个stream最多1024 bytes；R02 stdout最多1536 bytes且stderr最多17 bytes，
符合正文互斥输出，否则作为unknown停止。某项不满足success时，
全部后继项固定not-invoked；postcheck未调用时四个post state均为`not-checked`，调用但非positive时均为`unknown`。
只有五项均positive且R02返回四路径absent时，四个post state才均为`absent`且state=`recovered-empty-residue`；
其他post-intent终点均为`recovery-blocked`。RecoveryRecord无论success或blocked都必须追加并exact reread后停止。

### H03 stage-coded identity body

H03替代未来attempt中的H01。它保留setup、目录身份、12项tool、全部已加载INC文件、六模块与Perl版本的语义，
并把成功identity编码压缩为可逆tuple：dirs项依次为`path,device,inode,uid,mode`；files项依次为
`requested,realpath,bytes,sha256`，regular/non-symlink由positive body验证保证；modules项依次为`name,version`。
它限制path count为96、单path为1024 bytes、单文件为64MiB、完整stdout为14336 bytes。

失败stderr唯一为`PREFLIGHT_UNKNOWN:<stage>\n`，stage来自正文有限集合：
`args,worktree,setup-parent-state,setup-parent-mkdir,setup-leaf-mkdir,dir-identity,module-version,path-count,path-input,
path-realpath,path-kind,path-open,path-prestat,path-size,path-read,path-read-cap,path-poststat,path-close,path-drift,json-encode,
output-cap,stdout-write,stdout-close`。stage只定位本次新调用停止位置，不回填旧H-B根因，也不把negative提升为可接受身份。

```perl
use strict;
use warnings;
use Cwd qw(abs_path);
use File::Basename ();
use JSON::PP ();
use Encode ();
use Digest::SHA ();
use Time::Local ();
my $stage='args';
my $ok=eval {
    die unless @ARGV==2;
    my ($op,$work)=@ARGV;
    die unless $op eq 'setup' || $op eq 'identity';
    $stage='worktree';
    die unless length($work)<=900 && $work =~ m{\A/[A-Za-z0-9_./-]+\z} && abs_path($work) eq $work;
    my $parent="$work/.f4-research-capture-parent";
    my $leaf="$parent/preflight";
    if ($op eq 'setup') {
        $stage='setup-parent-state'; die if lstat($parent);
        umask 0077;
        $stage='setup-parent-mkdir'; mkdir($parent,0700) or die;
        $stage='setup-leaf-mkdir'; mkdir($leaf,0700) or die;
    }
    my @dirs;
    for my $p ($parent,$leaf) {
        $stage='dir-identity';
        my @s=lstat($p);
        die unless @s && -d $p && !-l $p && $s[4]==$< && ($s[2]&07777)==0700 && abs_path($p) eq $p;
        push @dirs,[$p,0+$s[0],0+$s[1],0+$s[4],'0700'];
    }
    my %versions=( 'JSON::PP'=>$JSON::PP::VERSION, 'Encode'=>$Encode::VERSION,
      'Digest::SHA'=>$Digest::SHA::VERSION, 'Time::Local'=>$Time::Local::VERSION,
      'Cwd'=>$Cwd::VERSION, 'File::Basename'=>$File::Basename::VERSION );
    $stage='module-version';
    for my $k (keys %versions) { die unless defined($versions{$k}) && !ref($versions{$k}) && length("$versions{$k}") }
    my @modules=map { [$_,"$versions{$_}"] } sort keys %versions;
    my @paths=qw(/bin/bash /usr/bin/env /usr/bin/curl /usr/bin/perl /usr/bin/shasum /usr/bin/stat /bin/mkdir /bin/rm /bin/rmdir /bin/date /usr/bin/sw_vers /usr/bin/uname);
    push @paths,map { $INC{$_} } sort keys %INC;
    my @files;
    if ($op eq 'identity') {
        $stage='path-count'; die if @paths>96;
        for my $p (@paths) {
            $stage='path-input'; die if ref($p) || !defined($p) || length($p)>1024;
            $stage='path-realpath'; my $real=abs_path($p); die unless defined $real && length($real)<=1024;
            $stage='path-kind'; die unless -f $real && !-l $real;
            $stage='path-open'; open my $f,'<:raw',$real or die;
            $stage='path-prestat'; my @before=stat($f); die unless @before;
            $stage='path-size'; die if $before[7]>67108864;
            my $sha=Digest::SHA->new(256); my $total=0;
            while (1) {
                $stage='path-read'; my $n=read($f,my $buf,8192); die unless defined $n;
                last if $n==0;
                $total+=$n; $stage='path-read-cap'; die if $total>67108864; $sha->add($buf);
            }
            $stage='path-poststat'; my @after=stat($f); die unless @after;
            $stage='path-close'; close $f or die;
            $stage='path-drift'; die unless $total==$before[7];
            for my $i (0,1,2,7,9,10) { die unless $before[$i]==$after[$i] }
            push @files,[$p,$real,0+$total,$sha->hexdigest];
        }
    }
    $stage='json-encode';
    my $out=JSON::PP->new->canonical->encode({dirs=>\@dirs,files=>\@files,modules=>\@modules,op=>$op,perl=>"$^V"})."\n";
    $stage='output-cap'; die if length($out)>14336;
    $stage='stdout-write'; print STDOUT $out or die;
    $stage='stdout-close'; close STDOUT or die;
    1;
};
if (!$ok) {
    my $msg="PREFLIGHT_UNKNOWN:$stage\n";
    print STDERR $msg;
    exit 70;
}
exit 0;
```

H03正文含末尾LF共3296 bytes，SHA-256=`a2c48f42a89c510d756bf62305f0437987f10515903cad179c0e6f040656a306`。未来direct setup形状为
`/usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/perl -e BODY(E01) -- perl SHA(H03) HEX(H03) setup WORKTREE`；
H-B/H-J形状为既有H02 nested E01形状，仅把inner H01摘要与hex替换为H03。不得raw传递H03或使用command substitution。

### 新preflight attempt、记录和判定

成功RecoveryRecord v3后，新SetupIntent使用revision=`f4-preflight-setup-intent-v3`、ID=
`preflight-intent/f4-provider-maturity-materiality-source-execution-v1/3`，增加
`preflight_attempt_id=f4-host-preflight-attempt-v2`，recovery_ref精确指向recovery `/3` success record；其余路径、
expected absent与8-leaf allowlist保持v2不变。source_execution_id继续为
`f4-provider-maturity-materiality-source-execution-v1`，不得借attempt重置任何source reservation/attempt预算。

attempt v2必须从新H-A开始，仍恰36次调用。新observation revision=`f4-preflight-observation-v2`，required-only keys依次为
`observation_revision,observation_id,source_execution_id,preflight_attempt_id,sequence,case_id,command_binding_refs,argv,
input_evidence,exit_code,stdout_evidence,stderr_evidence,decision`；ID=
`preflight-observation/f4-provider-maturity-materiality-source-execution-v1/attempt-2/<1..36>`，sequence重新为1..36，
case_id为既有固定顺序名称追加`-r2`。旧v1 observation 1/2保持immutable且不进入新ToolBinding。

新H-A、H-B与H-J使用H03；H-C..H-I、C01..C16、cap变体的命令、输入和positive判据不变。H-B-r2与H-J-r2除既有要求外，
必须解析H03 tuple、逐项核对系统realpath前缀与非空版本，并要求两次完整identity stdout逐byte一致。它们各自record cap为32768 bytes；
H03 stdout超过14336 bytes会以明确`output-cap`停止。其余34条record cap仍为20480 bytes。任一stage error、payload超cap、
running/no durable exit、stream不完整或预期不符都持久化可得结果并停止，不重跑；只有36条均positive才写summary。

新ToolBinding revision=`f4-preflight-tool-binding-v2`，ID=
`preflight-tool-binding/f4-provider-maturity-materiality-source-execution-v1/2`，required-only keys在v1十项中于
source_execution_id之后增加`preflight_attempt_id`；setup_intent_ref只指向SetupIntent `/3`，ordered_observation_refs只含
attempt-2的36条记录，tool_identities使用H03的完整tuple。summary仍最多65536 bytes。旧failed observations只通过当前状态与
append-only execution history保留，不得被summary伪装为positive evidence。

### 容量、验证与停止条件

以R3R2已审上限8295472 bytes为基数：第三条SetupIntent增加4096 payload+16 wrapper；v3 RecoveryIntent最多12288 payload、
RecoveryRecord最多8192 payload，各加16 wrapper；38条总observation中36条仍使用20480预算，新增的两条32768记录相对旧36条预算净增
`2*(32768+16)=65568`。新总上限为`8295472+4112+20512+65568=8385664` bytes，小于8388608，余量2944 bytes；
总record上限由579增至584。pre-intent deviation与Intent+Record互斥，4096-byte deviation小于已保留的20512-byte v3 recovery预算。
R02/H03及既有CommandBinding全文共同受原262144-byte静态正文上限，当前plan实际bytes须在review中复算。不得第三次preflight retry；
如再失败，先停止并重新评估容量与方案，不扩张本candidate。

按上述最长允许stdout与当前冻结路径构造required-only envelope，H-B-r2最大payload为30492 bytes，RecoveryIntent v3为7285 bytes，
success RecoveryRecord v3为4571 bytes；当前四项identity的R02 canonical stdout模型为877 bytes。四者分别小于32768、12288、
8192与1536；review须独立重算，不能把这些静态模型当作执行结果。

本candidate验证必须至少覆盖：两正文精确bytes/SHA与`perl -c`；R02 present/absent argv位置和17-argument present域；
五步cleanup的全部success/failure/unknown转移；H03 stage全集、tuple字段与14336/32768关系；36条attempt-2 ID/sequence唯一性；
584 records与8381568-byte算术；11项上游锁、原8份正文及当前四条residue identity不漂移；四reader一致性与
`git diff --check`。两名未参与修改者必须对同一精确四文件candidate各自给出blocker/major/minor结果；两份均0/0/0之前，
R3R3保持candidate，不能执行R02、rm/rmdir、SetupIntent v3或preflight attempt v2。

## R3R3 independent review results

两名未参与修改的reviewer只读审查同一份candidate。dispatch snapshot revision=
`f4-r3r3-four-file-candidate-v1`，其canonical JSON及末尾LF的SHA-256=
`sha256:b833fe90882b4faaa3850ec019569cd193a582e926fde00e40fe847fac680fbf`；baseline为
`7098a3ce14478f21868ca61da6a27aab78a12cee`。两名reviewer均逐文件核对bytes/SHA并复算该snapshot，未修改文件或执行候选命令。

原始结果分别为`0 blocker / 4 major / 1 minor`与`1 blocker / 5 major / 1 minor`；有效去重为
`1 blocker / 5 major / 1 minor`。R3R3 candidate保持immutable rejected，不能授权R02、cleanup、SetupIntent v3或preflight attempt v2。

- blocker：R02用`local $/; my $body=<$fh>`读取当前0-byte c.out；Perl对空文件返回undef，随后`defined($body)`确定失败，
  因此present必然返回`RECOVERY_UNKNOWN`，无法写RecoveryIntent。
- major 1：R02 present与后续按路径rm/rmdir之间不重验inode/path，目录lstat与opendir之间也没有directory-handle前后fstat；
  同uid并发替换可能使删除动作落到未锁定对象。
- major 2：R02只表达全present或全absent，且RecoveryRecord在五个动作终点才写；某次成功删除后若执行器中断，partial tree没有
  可表示、可验证且有界的恢复入口。
- major 3：H03的六个`use`在runtime eval和stage赋值之前编译加载；加载/导入失败会产生原始stderr与exit 255并绕过有限stage。
  `abs_path`为undef时也可能先泄漏warning，故“唯一stage-coded stderr”声明不成立。
- major 4：attempt-2未逐sequence穷举36个唯一case_id；H-G、C07、C11、C13与六个cap变体仍需writer临场命名。
- major 5：SetupIntent v3没有冻结`preflight_attempt_id`的required-only键位置，RecoveryIntent v3没有冻结
  `failed_observation_ref`内部keys/order，ToolBinding v2没有冻结`host_tuple`与`parent_binding`内部schema及顺序。
- minor：末尾验证清单写`8381568`，与正确总上限`8385664`冲突。

两份审查同时确认：四项residue identity、11项输入锁、原8份及R02/H03共10份正文、R02/H03语法、四reader、584 records与
8385664-byte算术均未漂移；H-B最大payload 30492 bytes和R02 stdout模型877 bytes复算匹配，`git diff --check`通过。
这些通过项不抵消上述finding。后继只能另写append-only R3R4 correction并重新双审；当前仍无cleanup、preflight、source或Commit授权。

## R3R4 final isolated-root correction candidate

本节是R3最后一次append-only correction attempt。它不改写或调用rejected R3R3的R02/H03，也不删除、覆盖、接管当前
`.f4-research-capture-parent` residue。R3R3的1/5/1全部作为本节输入；本节只设计隔离的新preflight root、H04与完整canonical schema。
当前不授权创建新目录、运行H04/preflight、访问source或提交。若本candidate审查或未来attempt-2执行失败，R3停止为blocked，
不得自动派生R3R5；owner须重新判断是否放弃本standard-workflow方向。

### Finding closure与隔离边界

R02 empty-file blocker以及cleanup TOCTOU/partial-tree两个major通过移除整个自动cleanup路径关闭：R02、rm和rmdir均不进入未来argv，
也不产生RecoveryIntent/RecoveryRecord v3。旧parent、preflight、c.out、c.err保持R3R3已审identity与bytes，仅作为
`quarantined-residue`写入新SetupIntent；任何后继命令都不得把它们作为sink或输入。新root固定为
`/Users/echo/.codex/worktrees/e8ee/veronica/.f4-research-capture-parent-attempt-2`，当前已只读确认absent；preflight leaf固定为
该root下`preflight`。旧residue后续若要删除，属于R3之外的独立owner-approved maintenance，不是R3完成条件，也不能与新attempt合并授权。
本节明确取代前文对R3/R4 active parent的旧路径绑定；若attempt-2通过，未来R4的`primary-source-assessment`与
`independent-source-reread`只允许作为新parent的子目录创建，旧quarantined parent永不成为source root或授权输入。

新root最多创建原8个allowlisted regular leaves；加上quarantined residue的2个regular leaves，R3本地同时存在的上限为10个regular
files及2097170 bytes。新parent与旧parent没有父子、symlink或path复用关系。H04 setup若失败或结果unknown，保存完整可得tool结果并停止；
即使只创建了部分新目录也不得cleanup/retry或派生R3R5。

### H04 runtime-stage identity body

H04不使用编译期`use`。六个module全部在runtime eval内按独立stage执行`require`，且不用warnings pragma；Cwd路径解析先保存结果再判断，
因此R3R3指出的module load绕过与`abs_path` warning泄漏不再被描述为stage-covered。正文自身compile/carrier失败仍可能发生，
但被单独归类为`unknown-carrier-or-compile`，不冒称runtime stage：exit 70且stderr精确匹配
`PREFLIGHT_UNKNOWN:<declared-stage>\n`才是`unknown-runtime-stage`；其他非零exit、原始stderr、输出截断或无durable exit均保存
完整可得stream后以`unknown-carrier-or-compile`停止。两类unknown都不允许retry。

H04 argv恰为`OP WORKTREE attempt-2`；parent使用新隔离路径。positive identity tuple、96 path、1024-byte path、64MiB单文件、
14336-byte stdout和H-B/H-J逐byte一致规则沿用H03。runtime stage全集由正文赋值唯一确定。

```perl
my $stage='module-Cwd';
my $ok=eval {
    require Cwd;
    $stage='module-File-Basename'; require File::Basename;
    $stage='module-JSON-PP'; require JSON::PP;
    $stage='module-Encode'; require Encode;
    $stage='module-Digest-SHA'; require Digest::SHA;
    $stage='module-Time-Local'; require Time::Local;
    $stage='stdio'; binmode STDOUT,':raw' or die; binmode STDERR,':raw' or die;
    $stage='args'; die unless @ARGV==3;
    my ($op,$work,$attempt)=@ARGV;
    die unless ($op eq 'setup' || $op eq 'identity') && $attempt eq 'attempt-2';
    $stage='worktree';
    die unless length($work)<=900 && $work =~ m{\A/[A-Za-z0-9_./-]+\z};
    my $work_real=Cwd::abs_path($work); die unless defined($work_real) && $work_real eq $work;
    my $parent="$work/.f4-research-capture-parent-attempt-2";
    my $leaf="$parent/preflight";
    if ($op eq 'setup') {
        $stage='setup-parent-state'; die if lstat($parent);
        umask 0077;
        $stage='setup-parent-mkdir'; mkdir($parent,0700) or die;
        $stage='setup-leaf-mkdir'; mkdir($leaf,0700) or die;
    }
    my @dirs;
    for my $p ($parent,$leaf) {
        $stage='dir-identity';
        my @s=lstat($p); my $real=Cwd::abs_path($p);
        die unless @s && -d $p && !-l $p && $s[4]==$< && ($s[2]&07777)==0700 && defined($real) && $real eq $p;
        push @dirs,[$p,0+$s[0],0+$s[1],0+$s[4],'0700'];
    }
    my %versions=( 'JSON::PP'=>$JSON::PP::VERSION, 'Encode'=>$Encode::VERSION,
      'Digest::SHA'=>$Digest::SHA::VERSION, 'Time::Local'=>$Time::Local::VERSION,
      'Cwd'=>$Cwd::VERSION, 'File::Basename'=>$File::Basename::VERSION );
    $stage='module-version';
    for my $k (keys %versions) {
        die unless defined($versions{$k}) && !ref($versions{$k}) && "$versions{$k}" =~ m{\A[0-9A-Za-z._+-]+\z};
    }
    my @modules=map { [$_,"$versions{$_}"] } sort keys %versions;
    my @paths=qw(/bin/bash /usr/bin/env /usr/bin/curl /usr/bin/perl /usr/bin/shasum /usr/bin/stat /bin/mkdir /bin/rm /bin/rmdir /bin/date /usr/bin/sw_vers /usr/bin/uname);
    push @paths,map { $INC{$_} } sort keys %INC;
    my @files;
    if ($op eq 'identity') {
        $stage='path-count'; die if @paths>96;
        for my $p (@paths) {
            $stage='path-input'; die if ref($p) || !defined($p) || length($p)>1024 || $p !~ m{\A/[A-Za-z0-9_./+-]+\z};
            $stage='path-realpath'; my $real=Cwd::abs_path($p);
            die unless defined($real) && length($real)<=1024 && $real =~ m{\A/[A-Za-z0-9_./+-]+\z};
            $stage='path-kind'; die unless -f $real && !-l $real;
            $stage='path-open'; open my $f,'<:raw',$real or die;
            $stage='path-prestat'; my @before=stat($f); die unless @before;
            $stage='path-size'; die if $before[7]>67108864;
            my $sha=Digest::SHA->new(256); my $total=0;
            while (1) {
                $stage='path-read'; my $n=read($f,my $buf,8192); die unless defined $n;
                last if $n==0;
                $total+=$n; $stage='path-read-cap'; die if $total>67108864; $sha->add($buf);
            }
            $stage='path-poststat'; my @after=stat($f); die unless @after;
            $stage='path-close'; close $f or die;
            $stage='path-drift'; die unless $total==$before[7];
            for my $i (0,1,2,7,9,10) { die unless $before[$i]==$after[$i] }
            push @files,[$p,$real,0+$total,$sha->hexdigest];
        }
    }
    $stage='json-encode';
    my $out=JSON::PP->new->canonical->encode({dirs=>\@dirs,files=>\@files,modules=>\@modules,op=>$op,perl=>"$^V"})."\n";
    $stage='output-cap'; die if length($out)>14336;
    $stage='stdout-write'; print STDOUT $out or die;
    $stage='stdout-close'; close STDOUT or die;
    1;
};
if (!$ok) {
    my $msg="PREFLIGHT_UNKNOWN:$stage\n";
    print STDERR $msg;
    exit 70;
}
exit 0;
```

H04正文含末尾LF共3804 bytes，SHA-256=`1a91bf91b45840a3162952b84349c94e5f2bc5190b84bc75573c2fd8bc5bca21`。未来H-A direct形状固定为
`/usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/perl -e BODY(E01) -- perl SHA(H04) HEX(H04) setup WORKTREE attempt-2`；
H-B/H-J经H02，inner尾部固定为`perl SHA(H04) HEX(H04) identity WORKTREE attempt-2`。canonical argv中E01正文与H04 hex仍分别使用
body-ref/hex-ref；command_binding_refs为H-A的`E01,H04`或H-B/H-J的`E01,H02,H04`。不得raw传递正文或command substitution。

### SetupIntent v4 required-only schema

成功双审与另行preflight授权后，writer先exact reread四reader及旧residue，再确认新parent仍absent，随后只追加一条SetupIntent v4。
top-level keys顺序固定为
`intent_revision,intent_id,source_execution_id,preflight_attempt_id,failed_attempt_ref,worktree_path,parent_path,preflight_path,
expected_parent_state,leaf_allowlist,quarantined_residue,state`。固定值为：

- intent_revision=`f4-preflight-setup-intent-v4`；intent_id=
  `preflight-intent/f4-provider-maturity-materiality-source-execution-v1/3`；source_execution_id保持
  `f4-provider-maturity-materiality-source-execution-v1`；preflight_attempt_id=`f4-host-preflight-attempt-v2`。
- failed_attempt_ref required-only keys依次为
  `intent_id,intent_sha256,observation_id,observation_sha256`，精确引用
  `preflight-intent/f4-provider-maturity-materiality-source-execution-v1/2`、
  `sha256:ff06b965106c2eddab914ace841cf7b3b7bfeca977ada2a0de6ae4b82be15ff4`、
  `preflight-observation/f4-provider-maturity-materiality-source-execution-v1/2`与
  `sha256:5429b497d6457c8e9565bb67b0b8b97462de74eba6eec472cd5b64f698968fd4`。
- worktree_path为当前worktree；parent_path/preflight_path为上述新隔离路径；expected_parent_state=`absent`；
  leaf_allowlist按ASCII排序仍恰为`c.err,c.out,cap.err,cap.out,n01.body,n01.header,n01.meta,n01.stderr`。
- quarantined_residue required-only keys依次为
  `parent_path,parent_device,parent_inode,parent_uid,parent_mode,preflight_path,preflight_device,preflight_inode,preflight_uid,
  preflight_mode,c_out_path,c_out_device,c_out_inode,c_out_uid,c_out_mode,c_out_byte_count,c_out_sha256,c_err_path,c_err_device,
  c_err_inode,c_err_uid,c_err_mode,c_err_byte_count,c_err_sha256,state`；值精确采用R3R3已审四项identity，state=
  `preserved-no-mutation`；两个sha字段分别为
  `sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`与
  `sha256:35c735766b01078e93e8fce33504fb0a4fa895cf26ab62f956cbd671f96535e8`。
- state=`isolated-root-intent-recorded`。完整payload及末尾LF最多4096 bytes；exact reread成功前不得调用H-A。

上述精确值构造的SetupIntent v4 payload及末尾LF为2122 bytes，小于4096；这是静态envelope，不是已签发record。

### Attempt-2的36条精确映射

新observation revision=`f4-preflight-observation-v2`，top-level required-only keys固定为
`observation_revision,observation_id,source_execution_id,preflight_attempt_id,sequence,case_id,command_binding_refs,argv,
input_evidence,exit_code,stdout_evidence,stderr_evidence,decision`。observation_id固定为
`preflight-observation/f4-provider-maturity-materiality-source-execution-v1/attempt-2/<sequence>`，source execution不变。
body-ref、hex-ref、input/evidence nested schema与v1完全相同。sequence与case_id唯一映射如下：

| sequence | case_id | sequence | case_id |
|---:|---|---:|---|
| 1 | H-A-r2 | 19 | C08-r2 |
| 2 | H-B-r2 | 20 | C09-r2 |
| 3 | H-C-r2 | 21 | C10-r2 |
| 4 | H-D-r2 | 22 | C11-slice-r2 |
| 5 | H-E-r2 | 23 | C11-utf8-r2 |
| 6 | H-F-r2 | 24 | C12-r2 |
| 7 | H-G-productVersion-r2 | 25 | C13-hash-r2 |
| 8 | H-G-buildVersion-r2 | 26 | C13-hex-r2 |
| 9 | H-H-r2 | 27 | C14-r2 |
| 10 | H-I-r2 | 28 | C15-r2 |
| 11 | C01-r2 | 29 | C16-r2 |
| 12 | C02-r2 | 30 | CAP-4-STDOUT-r2 |
| 13 | C03-r2 | 31 | CAP-4-STDERR-r2 |
| 14 | C04-r2 | 32 | CAP-64-STDOUT-r2 |
| 15 | C05-r2 | 33 | CAP-64-STDERR-r2 |
| 16 | C06-r2 | 34 | CAP-256-STDOUT-r2 |
| 17 | C07-expired-r2 | 35 | CAP-256-STDERR-r2 |
| 18 | C07-future-r2 | 36 | H-J-r2 |

调用顺序、synthetic inputs和positive判据沿用原36-call表，只将H01替换为H04、旧preflight path替换为新preflight path并使用上表ID。
H-B-r2与H-J-r2 record cap各32768 bytes，其余34条各20480 bytes。旧v1 observations 1/2保持immutable且不进入新summary。
每条结果先append并exact reread才允许复用leaf；任何negative/unknown立即停止整个R3，不生成ToolBinding、不cleanup、不retry。

### ToolBinding v2完整schema

36条均positive后唯一summary使用revision=`f4-preflight-tool-binding-v2`、ID=
`preflight-tool-binding/f4-provider-maturity-materiality-source-execution-v1/2`。top-level required-only keys依次为
`binding_revision,binding_id,source_execution_id,preflight_attempt_id,setup_intent_ref,ordered_observation_refs,tool_identities,
host_tuple,research_as_of_utc,parent_binding,decision`。

- setup_intent_ref keys依次为`intent_id,intent_sha256`，只指向SetupIntent v4 `/3`。
- ordered_observation_refs恰36项，按sequence排列；每项keys依次为`observation_id,observation_sha256`。
- tool_identities required-only keys依次为
  `identity_observation_ref,bash_observation_ref,curl_observation_ref,perl_observation_ref`；四个ref各自keys依次为
  `observation_id,observation_sha256`，分别指向sequence 2、3、4、6。完整files/modules/perl identity留在sequence 2的可逆证据中。
- host_tuple required-only keys依次为`product_version,build_version,architecture`，分别取sequence 7、8、9验证后的单行值，
  去除唯一末尾LF但不做其他normalize。
- research_as_of_utc取sequence 10验证值，去除唯一末尾LF。
- parent_binding required-only keys依次为
  `parent_path,parent_device,parent_inode,preflight_path,preflight_device,preflight_inode,uid,mode`，取H-A-r2并由H-B/H-J确认；
  uid为十进制integer，mode固定string `0700`。
- decision唯一positive值为`host-preflight-positive`。所有Digest仍为`sha256:<64hex>`，summary payload及末尾LF最多65536 bytes。

### 容量、验证与硬停止

R3R3的RecoveryIntent/Record v3预算随rejected cleanup path失效，不进入本candidate。以R3R2已审8295472 bytes为基数，
SetupIntent `/3`增加4096+16 bytes；38条总observations中36条沿用20480预算，H-B/H-J两条32768记录相对原36条净增
`2*(32768+16)=65568`。总上限=`8295472+4112+65568=8365152` bytes，小于8388608，余量23456 bytes；
record上限由579增至582。R3本地leaf上限修正为10 files/2097170 bytes。R02、H03、H04与原8正文共同仍低于262144-byte静态正文上限。
以14336-byte stdout与新隔离路径构造的H-B/H-J最大observation payload为30524 bytes，小于32768。

pre-review至少验证：H04 exact bytes/SHA及`perl -c`；所有runtime require确在eval内、stage集合等于正文；
compile/carrier与runtime-stage两类unknown互斥且都停止；新parent absent、旧四项residue identity与隔离不相交；
SetupIntent及所有nested required-only keys/order；36-row sequence/case/ID双射；H-B/H-J payload envelope；
ToolBinding四个nested schema；582 records、8365152 bytes、23456余量与10-file/2097170-byte算术；11项锁、原8正文、
四reader、HEAD及`git diff --check`。

两名fresh reviewer必须审查同一精确四文件candidate，且两份均0/0/0才允许另行请求一次preflight attempt-2授权。
该授权可包含SetupIntent v4及36次调用，但不包含source、旧residue cleanup或Commit。审查不通过或attempt任一点失败时，
R3终止为blocked并停止自动扩展；不创建R3R5。

## R3R4 independent review results

两名fresh reviewer只读审查同一候选：snapshot revision=`f4-r3r4-four-file-candidate-v1`，canonical JSON及末尾LF的
SHA-256=`sha256:901d792683315967c8b7d9cc56d9d12b32b047b8ffb10e6976ecc34454eda092`，baseline=
`7098a3ce14478f21868ca61da6a27aab78a12cee`。两份审查均复算四文件bytes/SHA和snapshot，未修改文件或运行候选命令。

原始结果分别为`0 blocker / 2 major / 1 minor`与`0 blocker / 0 major / 0 minor`；有效去重为
`0 blocker / 2 major / 1 minor`。因为本节gate要求两份均为0/0/0，R3R4 candidate保持immutable rejected，
R3终止为`blocked-no-r3r5`；不得执行SetupIntent v4、H04、preflight attempt-2、source或旧residue cleanup。

- major 1：R3R4明确承认无durable exit、tool输出截断等`unknown-carrier-or-compile`，但observation v2继承v1的
  required-only schema，仍要求`exit_code`为0..255且两个stream为完整bytes；没有invocation/exit/stream completeness状态或可持久的
  noncanonical failure路径。因此这些已纳入状态机的结果无法生成合法observation，与“每条结果append并exact reread”冲突。
- major 2：H04的14336-byte检查只覆盖编码后的`$out`，不覆盖runtime `require`期间module直接写入STDOUT/STDERR的bytes。
  H02的两个sink各可到64 KiB，而H-B/H-J observation cap只有32 KiB，H-A record cap为20 KiB。因此完整、durable但带
  额外module输出的失败结果可能无法按required-only evidence持久化，30524-byte positive模型不足以闭合已承认失败域。
- minor：按冻结schema、路径与14336-byte stdout复算，H-B-r2最大payload为30524 bytes，H-J-r2因为
  observation ID和`sequence=36`各多一位而为30526 bytes；候选将两者都写为30524。30526仍小于32768，不改变容量结论。

两份审查共同确认snapshot、HEAD、11项输入锁、旧residue identity、新parent absent、H04 bytes/SHA与`perl -c`、
SetupIntent v4的2122-byte模型、36条ID双射、ToolBinding v2 nested schema、582 records、8365152-byte总上限、
23456-byte余量、10-file/2097170-byte上限、四reader与`git diff --check`均未漂移。这些通过项不抵消上述finding。

## Project-level route disposition handoff

R3终止后的project-level判断是退出本计划的custom shell/Perl standard-workflow方向。这不是对shell或Perl通用能力的
否定，而是基于本计划的实际证据：多次候选已将工作从有界source research扩展为自制process supervisor、failure-record
protocol和stream-cap controller，且R3R4仍无法闭合失败持久化与输出监督。继续在本计划中修补会违反`blocked-no-r3r5`
停止条件，也不符合优先复用成熟机制的仓库规则。

后继只能由独立索引的[TF00 F4 controller route disposition](TF00_F4_CONTROLLER_ROUTE_DISPOSITION.md)评估已存在的成熟
controller/supervisor能力。后继当前状态为
`CurrentF4ControllerRouteDisposition={f4-controller-route-disposition, blocked, plan_review_failed, four-path-static-ProjectControl}; token=f4-controller-route-disposition-plan-review-failed-v1`；
`RouteInput=retire-custom-standard-workflow; PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts={slot1=0/5/0,slot2=1/3/0}; PlanReviewEffectiveCounts=1/4/0; ControllerInventoryState=not-started; AssessmentState=not-started; TerminalDecision=not-issued; RouteTerminalState=blocked-no-automatic-successor; SourceReadAuthorization=not-granted; ExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`。
该handoff不传递SetupIntent、preflight、source、cleanup、technical writer或Commit授权；旧residue继续
quarantine，新attempt parent保持absent。本计划不再接收执行修正。
