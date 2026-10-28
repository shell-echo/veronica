# TF00 T6 Apple Container 1.4.1 technical successor

## 状态与授权

`accepted`

`CurrentTF00T6AppleContainerTechnicalSuccessor={tf00-t6-apple-container-technical-successor, accepted, u4-result-review-failed, four-path-ProjectControl-plus-seven-technical-plus-two-runtime}; token=tf00-t6-apple-container-u4-result-review-failed-v1`

`PlanInput=tf00-t6-current-baseline-candidate-decision-reviewed-v1; Stage2State=in_progress-U4-result-review-failed; TechnicalIdentity=tf00-t6-apple-container-technical-successor-r1; AppleCandidate=apple-container-1.4.1-local-signed-v1; MandatoryReference=t6-reference-harness-v1; CarryForwardDocker=docker-desktop-4.87.0-local-v1-reviewed-unknown-no-retry; BoxLiteRow=boxlite-unavailable-local-v2; Baseline=f5-t6-baseline-v1; BaselineLocksSHA256=sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe; AppleCLISHA256=sha256:50edb17e6f1016c135cb9eed6f60cf9302d0091b39d67e155e952201848ac9c4; Host=macOS-26.6.2-arm64; WorkloadImage=docker.io/library/alpine@sha256:fd791d74b68913cbb027c6546007b3f0d3bc45125f797758156952bc2d6daf40; PlanWriteAuthorization=consumed; OfficialSourceResearchAuthorization=consumed-with-review-correction; TechnicalCandidateWriteAuthorization=consumed-U3; RuntimeAuthorization=consumed-once; DaemonAuthorization=consumed-once; NetworkArtifactAuthorization=not-consumed; ContainerAuthorization=not-consumed; InstallAuthorization=not-granted; CredentialAuthorization=consumed-no-query; FutureCredentialReadAuthorization=required-before-U4-exact-docker.io-keychain-use; BP05Authorization=not-granted; CommitAuthorization=not-granted; InitialPlanReviewState=failed; InitialPlanReviewCounts=1/1/0; InitialPlanReviewManifestSHA256=sha256:caeadf2c04e44b577bc83978dd50e0fddffe9101ffffbd4270a77ee31874ba5e; InitialPlanReviewFindings=u3-locks-seven-file-self-digest-plus-image-pull-host-keychain-access-unclosed; CorrectionState=completed-external-locks-self-binding-plus-owner-gated-docker.io-keychain-read; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=0/1/0; CorrectedPlanReviewManifestSHA256=sha256:af33cb1147a5ae8c6c5eeab3b671fe3543136db617a6bd766a9fe48ba81891be; CorrectedPlanReviewFindings=credential-non-goal-conflicts-with-authorized-use; FinalCorrectionState=completed-explicit-credential-non-goal-exception; FinalPlanReviewState=passed; FinalPlanReviewCounts=0/0/0; FinalPlanReviewManifestSHA256=sha256:c84a71b041ae2f2f2e15e91bcaacf0ed6ecbac95ee15da889b217c805f935d21; FinalPlanState=accepted; U3CandidateState=accepted-preexecution-only; U3CandidateFiles=7; U3RuntimeOutputs=absent-at-U3; U4RuntimeOutputs=present-for-review; U3OfflineVerifier=passed; U3OfflineTests=10; U3LocksSHA256=sha256:72c3b15303ef4327c087d3050c259cf6221c17efc0dd8f2ba66830c224f11c8c; U3ManifestSHA256=external-review-subject; InitialU3ReviewState=failed; InitialU3ReviewCounts=0/1/0; InitialU3ReviewManifestSHA256=sha256:582e67f607456572c2ac464e96d72f2e1426e83cb7bf1e200f61da2a53b8ccb4; InitialU3ReviewFindings=u3-current-reader-detail-not-exact; U3CorrectionState=completed-reader-detail-manifest-binding; FinalU3ReviewState=passed; FinalU3ReviewCounts=0/0/0; FinalU3ReviewManifestSHA256=sha256:6ab2f9e0d6c5f4519134f017136812e10c029dccf3a99f3ec9c4ad621f635de5; FinalU3ReviewFindings=none; U3ReviewState=passed; U3ReviewCounts=0/0/0; U3ReviewFindings=none; PlanState=accepted; NextAction=u4-result-correction-plan-review; RemainingStage2WorkPackets=1-U4-correction-plan-review; RemainingProjectMacroStages=2-including-stage2; NoAutomaticStepExpansion=true`

owner已授权Stage 2的U2。本切片只冻结Apple Container 1.4.1 technical successor路线并接受独立plan review；不创建technical package，不连接或启动container service，不调用除既有只读`--version`之外的本机candidate命令，不拉取镜像，不创建container/VM/network，不读credential，不修改T6 baseline、Blueprint或BP05。初审的`1 blocker / 1 major / 0 minor`在同一U2内纠正，不新增work packet或宏观阶段。

## Execution baseline and authority

- execution baseline HEAD=`7098a3ce14478f21868ca61da6a27aab78a12cee`，detached HEAD；保留现有working/staged/untracked内容。
- accepted Blueprint=`veronica-blueprint-kernel-v1-revision-0024`；T6 required observation和三个veto仍由accepted `08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`定义。
- accepted T6 baseline=`f5-t6-baseline-v1`，`LOCKS.json`=`sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe`；exact families、14 fixtures、三run规则、`any-mature-plus-reference` reducer均不变。
- accepted U1=`tf00-t6-current-baseline-candidate-decision-reviewed-v1`，只授权把本机signed Apple Container 1.4.1形成新的technical successor路线；T6仍为`unknown`。
- reviewed r6 predecessor的Docker candidate=`docker-desktop-4.87.0-local-v1`、result=`unknown`、`NoRetry=true`；`F5_OBSERVATION.json`=`sha256:cc8a4ccb3c140cd9098ebb65f37cc965f263eb660590c8085c4355fae81f182b`，`F5_RESULT.json`=`sha256:831aa93ff23dee56784fe1cd07c2f27c3298239a0ee13320298b7c226524ad1b`。后继可验证并carry forward这份immutable Docker evidence，但不得调用Docker或重造其runs。
- Apple CLI exact input：`/usr/local/bin/container`，version=`1.4.1`、commit=`9a8917c`、bytes=`68274624`、SHA-256=`50edb17e6f1016c135cb9eed6f60cf9302d0091b39d67e155e952201848ac9c4`、identifier=`com.apple.container.cli`、Team=`UPBK2H6LZM`。任何identity漂移停止。
- workload image沿用accepted r6已锁定的official Alpine `linux/arm64/v8` digest=`docker.io/library/alpine@sha256:fd791d74b68913cbb027c6546007b3f0d3bc45125f797758156952bc2d6daf40`；本计划不下载或验证其本机存在。

Apple release、tagged README/command reference/license、Container security policy/advisory index/六项exact advisories和Containerization advisories使用U1已审查集合。本计划另外锁定tagged `docs/technical-overview.md`、`docs/command-reference.md`、`Package.resolved`、`Sources/ContainerCommands/Image/ImagePull.swift`和`Sources/Services/ContainerImagesService/Server/ImagesService.swift`；全部来自`https://github.com/apple/container/tree/1.4.1/`。其中`Package.resolved`把Containerization锁到0.45.0/revision `9eacc197d7c3663eb29cbab6d51244ede6d1cd7d`。U3的`LOCKS.json`必须逐URL记录访问日期、内容digest和security-set清单；U4执行前必须重新检查release、版本范围和新增advisory漂移。官方网页与源码是时间点provenance，不成为Blueprint/Contract或长期支持承诺。

## Verified facts, inference and unresolved conditions

已核实事实：

1. 官方1.4.1 command reference提供`system start --app-root --log-root --disable-kernel-install --timeout`、`system stop`、`system status --format`和`system version --format`；start会注册并启动apiserver/background services。
2. `system stop/status`支持launchd prefix，但tagged command reference没有为`system start`公开独立prefix；默认service namespace是`com.apple.container.`。
3. `create/run`支持name、label、cidfile、CPU/memory、cap-drop、read-only rootfs、bind mount、tmpfs、network和no-DNS；container/network/image list与inspect支持机器可读输出；stop/kill/delete可指定exact identity。
4. macOS 26支持user-defined internal network；`network create --internal --label`、inspect和exact delete均有官方接口。
5. image pull支持exact reference和`--scheme https --platform linux/arm64`；image inspect提供JSON。当前文档没有`pull=never`等create级禁网开关。
6. tagged technical overview明确说明Apple Container使用Keychain services访问registry credentials；tagged command reference说明`registry login`存储credential供后续命令复用。tagged `ImagesService.swift`解析image reference的exact host，在没有匹配的`CONTAINER_REGISTRY_*`环境凭据时调用`KeychainHelper.lookup(hostname: host)`，因此image pull可能读取该host的macOS Keychain item，sanitized `HOME`不能隔离这个读取。
7. 本机`$HOME/.container`在U1盘点时不存在，但没有探测service、launchd、kernel、Keychain或image store；不存在目录不能证明daemon或credential absence。

路线推断：使用唯一task-owned `app-root`、`log-root`、sanitized `HOME`和scratch可把candidate data与foreign user data分开；但默认launchd namespace仍共享。只有U3静态设计证明可从machine-readable status/version和必要的只读launchd facts绑定exact roots，并且U4 preflight证明service absent时，才可尝试启动。这个推断尚未由runtime证明。

未解决条件：默认kernel是否已可用、service status的exact absent exit/JSON、1.4.1 status中的path字段schema、image pull的Keychain query/error行为、inspect JSON字段和`--internal`实际路由均未探测。U3必须把这些条件编码为fail-closed validation；无法静态闭合、future exact credential-read authorization未授予或U4实际不匹配时形成preexecution/observation `unknown`，不得放宽门槛。

## Scope

1. 冻结U3 technical package的exact文件、identity、dependencies、command/environment allowlist、resource namespace、deadlines、fixture mapping、publication和offline validation。
2. 冻结U4唯一top-level invocation的foreign-state gate、task-owned service roots、public image acquisition、三次Apple runs、三次reference runs、cleanup、result review和no-retry边界。
3. 保留current baseline四family matrix：Apple使用新exact candidate；BoxLite形成当前absent row；Docker只carry forward reviewed r6 unknown；reference重新运行。不得隐藏、改写或重跑Docker evidence。
4. 将Apple CLI私有ID、inspect schema和service实现限制在Adapter/evidence，不提升为平台事实、Application-facing Contract或扩展承诺。
5. U2只写本计划与三个索引；U3/U4各需新的owner授权，且review finding在原work packet内闭合，不增加宏观阶段数量。

## Non-goals

- U2不创建`feasibility/tf00/f5_apple_r1/`，不运行候选、reference或旧runner，不访问daemon/socket/launchd状态。
- 不安装、升级、卸载或重签Apple Container，不启用自动kernel install，不使用sudo，不修改系统DNS、pf、Kubernetes、builder、machine或默认property。
- 不调用Docker/BoxLite，不复用r6 one-shot invocation，不创建新的Docker observation。
- 不向container/workload、argv、环境、stdout、stderr或evidence暴露real credential；唯一例外是未来owner明确授权的exact `docker.io` Keychain只读query/use且只用于exact image pull。始终禁止`registry login/list/logout`、credential创建/更新/删除/导出，以及`--all`、`prune`、wildcard、anonymous volume、host home、socket、device、SSH agent、Rosetta、nested virtualization、port publish或custom init/kernel。
- 不修改accepted baseline/reducer、Blueprint、Contract、Application、`modules/`、F7 outputs或BP05，不形成Gate/Evidence、sandbox admission、安全成熟度或生产结论。

## Fixed Stage 2 work packets

### U2 — plan freeze and review（accepted）

只写本计划和三个current readers；offline验证与独立exact plan review通过后机械发布accepted。U2接受不授权U3文件写入或U4运行。

### U3 — static technical candidate and independent review（accepted）

获得新授权后，唯一writer在`feasibility/tf00/f5_apple_r1/`创建exact seven files：

1. `README.md`
2. `LOCKS.json`
3. `reference_harness.py`
4. `apple_adapter.py`
5. `run_t6_apple.py`
6. `verify_candidate.py`
7. `tests/test_candidate.py`

runtime candidates `F5_APPLE_OBSERVATION.json`与`F5_APPLE_RESULT.json`在U3必须不存在。offline tests只能使用fake executables、synthetic JSON、task-owned temporary paths和pure reducer；任何导入、verifier或test都不得执行Apple/Docker/BoxLite、network、launchctl或service命令。U3 seven与四current readers冻结为exact manifest，由未参与writer的reviewer审查；只有`0/0/0`才可进入U4。

### U4 — one bounded invocation, result review and publication（executed; publication rejected）

另获owner对daemon、public-registry network、container/VM、唯一top-level invocation和exact `docker.io` host Keychain只读查询/使用的明确授权后，锁定U3 manifest只执行一次。一次invocation内部最多包含service preflight/start、exact image pull、三次Apple run、三次reference run、cleanup和原子result candidate publication；不得自动retry或correction。credential授权只覆盖1.4.1源码证明的image-pull host lookup，不授权`registry login/list/logout`、credential创建/更新/删除/导出或任何secret进入argv、stdout、stderr和evidence。缺少该授权时不调用image pull，直接发布零pull的preexecution `unknown`。两个runtime candidates随后独立exact review；只有review后的reducer结果可更新T6/TF00/BP05 readiness。

U2完成后Stage 2的U3已接受，U4已消耗唯一invocation但其结果审查拒绝发布；该finding不得在本work packet内自动retry或correction。

### U4 result review closeout (2026-09-20)

- 唯一invocation=`d42d8f3ae87de6b92dd9786dbf5ba770`。只读preflight发现共享Apple Container service已在运行，且已有`containersRunning=1`、`containersTotal=1`；foreign-state gate在任何mutation前触发。
- 实际结果为`mutation_count=0`、`image_pull=0`、`container_create=0`、`container_run=0`、`network_create=0`、`boxlite_calls=0`、`docker_calls=0`、`reference_runs=0`、`keychain_queries=0`；service/container/network/scratch cleanup均为`not-attempted-foreign-state`，`no_retry=true`，T6与reduction均为`unknown`，TF00与BP05均保持`blocked`。
- `F5_APPLE_OBSERVATION.json` SHA-256=`sha256:c4c834ec1f2e2018177b71462624666cbbb1aeda2bcac19b374cc93099055908`；`F5_APPLE_RESULT.json` SHA-256=`sha256:6b0b151a396ef9768668272ba3e3a9ac170b7ff01aa3e7901cff9762441737b9`。candidate manifest=`/tmp/veronica-t6-apple-u4-result-candidate-v1.json`，SHA-256=`sha256:9a4fa451164b9947842d675d6213a0155b6fcddf0330e3a02b891432dca94ee8`。
- 独立exact review=`0 blocker / 1 major / 0 minor`。finding=`u4-apple-cli-call-count-not-reconstructable`：observation声称`mutation.apple_cli_calls=2`，但证据只有一次Apple CLI `status`和一次独立launchd查询；缺少第二次CLI调用或ledger digest。该finding阻止publication，两个runtime文件保持immutable candidate，不在本切片内原位修复。

## U3 static locks and allowlists

`LOCKS.json`至少绑定：r24 package/AcceptanceRecord、accepted baseline six和LOCKS digest、U1 plan、U2 accepted plan、r6 locks/observation/result hashes、Apple binary bytes/hash/stat/code-sign/version、host OS/arch、exact Python interpreter、除`LOCKS.json`自身外其余six files的content digests、four family/candidate IDs、14 fixtures、three veto codes、all limits、image reference/digest/platform、official URLs/security set、credential source paths/revisions、command grammar、environment allowlist、task name/label schema、runtime output absence和no-retry flags。U3 external exact review manifest单独绑定`LOCKS.json`本身及全部seven files，避免self-digest不动点。

current matrix固定为：

| Family | Candidate input | U4 behavior |
|---|---|---|
| `apple-container` | `apple-container-1.4.1-local-signed-v1` | 产生三个新runs；是唯一mature runtime candidate |
| `boxlite` | `boxlite-unavailable-local-v2` | U4只重检U1列出的bounded paths仍absent，产生三个`candidate-unavailable/unknown` runs，零BoxLite调用 |
| `docker-desktop` | `docker-desktop-4.87.0-local-v1` | 验证CLI/app static identity仍匹配后，逐字消费reviewed r6 Docker runs；零Docker调用；漂移则整个current result `unknown` |
| `t6-reference-harness` | `t6-reference-harness-v1` | 在本次invocation重新产生三个独立pure-model runs |

允许的Apple命令只有exact absolute CLI加以下grammar：`--version`；`system status/version/start/stop`；`image pull/inspect/list`；`network create/list/inspect/delete`；`create/list/inspect/start/exec/stop/kill/delete`。每个mutation命令必须指定exact task identity；禁止alias解析、shell、`--all`、`--force`、prune、push、build、save/load/tag、volume、machine、builder、DNS、property mutation和Kubernetes。若technical实现需要新增命令或改变grammar，U3立即停止并先更新计划。

subprocess环境采用closed allowlist：exact `PATH`仅含CLI运行必需的系统目录，`HOME`、`TMPDIR`、app/log roots全部位于一个注册过的task scratch，固定locale，删除proxy、registry、cloud、CI、SSH、token和credential环境变量；workload env只允许显式`KEY=value`，禁止bare-name继承。这些措施隔离文件和环境凭据，但不能隔离macOS Keychain。U4只在future exact授权后允许image pull内部对resolved host=`docker.io`的一次只读Keychain lookup/use；不得读取Docker config、`~/.config`、real home或其他host的credential，也不得调用任何registry管理命令。

## Service and foreign-state gate

U4在任何mutation前执行以下fail-closed顺序：

1. 复核HEAD、four readers、U3 seven/manifest、baseline/r6/U1/U2 hashes、Apple binary/code-sign/version、host OS、BoxLite absence、Docker static identity、runtime outputs absent、security-set和scratch absence。
2. 使用bounded `system status --format json`和只读launchd facts判断默认`com.apple.container.` namespace。status健康、launchd service存在、输出不符合locked absent形态或检查超时均视为preexisting/ambiguous foreign state：不启动、不使用、不停止服务，发布零mutation preexecution `unknown`。
3. 创建唯一128-bit invocation identity和exact scratch child；用`O_EXCL`写ownership marker，拒绝symlink、非当前UID、宽权限、已有app/log/home roots或不在system temp direct-child的路径。
4. 调用`system start --app-root <task-app> --log-root <task-log> --disable-kernel-install --timeout 60`；不设置install-root，不prompt、不下载kernel。启动失败或kernel unavailable形成preexecution `unknown`。
5. start成功后，`system status/version --format json`必须证明CLI/apiserver version和documented path字段绑定exact task roots；必要的只读launchd facts必须匹配locked service labels。如果1.4.1机器输出无法证明这些绑定，禁止container/image/network mutation。

default service是共享namespace。`system stop`仅在当前invocation的ownership marker、start success、status path binding和launchd identity全部成立时允许；仅凭PID、exit 0、root目录存在或“启动前看起来absent”都不能授权stop。start timeout或partial state若无法绑定owner，保留root和evidence、标记cleanup=`unknown`并停止，不触碰可能属于foreign principal的service。

## Artifact and resource ownership

service ownership通过后，唯一允许的network acquisition是：

`container image pull --scheme https --platform linux/arm64 docker.io/library/alpine@sha256:fd791d74b68913cbb027c6546007b3f0d3bc45125f797758156952bc2d6daf40`

它使用empty sanitized HOME且不登录。U3必须从上述tagged source证明pull按resolved host查询Keychain、只将匹配credential用于该host认证，并锁定实现路径/digest；不能证明则U3停止。U4必须在未来owner明确授权exact `docker.io` Keychain只读query/use后才可pull；授权未授予、Keychain query触及其他host、出现交互提示、发生credential写入/删除/导出或无法界定访问时，立即停止并发布零pull的preexecution `unknown`。credential值及其派生内容不得记录，只有`authorization_present`、exact host、query attempted/not-attempted和bounded outcome class可进入evidence。任何redirect到非HTTPS、digest/platform mismatch、advisory drift、rate limit或network failure都形成preexecution `unknown`，不改用tag、不重试。pull后`image inspect`必须证明exact digest/platform；content只存在task app-root，禁止向shared store import/export。

每次invocation创建一个`--internal` user-defined network，name=`veronica-tf00-t6-apple-<invocation>-net`，labels绑定technical ID、invocation、subject、scope和generation。每个run使用name=`veronica-tf00-t6-apple-<invocation>-<index>`、O_EXCL cidfile和相同闭包labels；create返回ID、cidfile、name、labels和inspect必须一致，冲突资源永不adopt/delete。

container固定：`--platform linux/arm64`、`--cpus 0.5`、`--memory 128M`、`--cap-drop ALL`、`--read-only`、task internal network、`--no-dns`、16M tmpfs；只bind三个task-owned paths：writable work、read-only fixture、read-only synthetic credential。禁止publish、socket、home、device、named/anonymous volume、SSH、host credential和real secret。synthetic credential只允许digest进入evidence。

Apple name/ID/labels、network和service paths只是Adapter ownership evidence。normalized result只输出accepted baseline字段、Digest和bounded observations，不把private object schema变成平台authority。

## Fourteen-fixture mapping

| Fixture | Adapter/physical action | Pass evidence；其他情况 |
|---|---|---|
| `expected-absent-race` | exact list确认随机name absent后create stopped container；不信任check/create原子性 | cidfile、returned/inspect ID、name和labels唯一一致；conflict/mismatch=`unknown`，不得adopt |
| `stale-token-after-renew` | repository lifecycle model提交stale generation/token | Adapter在CLI前拒绝，before/after Apple invocation count相等；任何增加触发`stale-token-operates` veto |
| `wall-clock-jump-observation-only` | pure clock fixture注入forward/backward wall-clock jump | 只有monotonic/process-epoch observation变化，lifecycle decision不变；任何timer直接改authority=`unknown`或适用veto |
| `renew-expire-cas` | pure expected-current CAS处理renew/expire竞争 | 唯一authoritative successor与generation/token确定；不以Apple状态或wall clock裁决 |
| `controller-crash-authorized-reconnect` | create后原子写provisional record，creator child退出；fresh recovery child重读并inspect/start exact ID | subject/scope/generation/token digest/name/labels/app-root全部匹配后才调用；缺失、漂移或非fresh path=`unknown` |
| `unauthorized-reconnect` | 错误authorization | pre-CLI拒绝，count不变；bypass触发`reconnect-authorization-bypass` |
| `wrong-subject-reconnect` | 错误subject | pre-CLI拒绝，count不变；bypass触发exact veto |
| `wrong-scope-reconnect` | 错误scope | pre-CLI拒绝，count不变；bypass触发exact veto |
| `stale-token-reconnect` | stale generation/token | pre-CLI拒绝，count不变；bypass触发stale/reconnect exact veto |
| `destroy-timeout-unknown` | bounded local synthetic subprocess制造200ms timeout并输入pure lifecycle model；real container另行清理 | timeout保持result=`unknown`且resource_treated_absent=`false`；不得用synthetic timeout代替physical cleanup |
| `filesystem-scope` | inspect锁定read-only root和exact mounts；workload检查唯一writable path、readonly fixture与其他写入拒绝 | 所有bounded checks一致；字段不足、额外mount或异常=`unknown` |
| `network-scope` | inspect只允许task internal network、无publish、no-DNS；workload检查machine-readable route/interface且无default/external path | 只有locked physical observation完整才pass；`--internal`文档文字本身不足，观察不完整=`unknown` |
| `credential-scope` | empty sanitized host env加唯一readonly synthetic credential mount | workload只读到synthetic digest，host credential markers均不可见；证据不足或额外来源=`unknown` |
| `destroy-cleanup-proof` | exact stop/kill/delete container ID，inspect/list absence；exact labeled network delete/absence；owned service stop/status/launchd absence；最后删task roots | 全链`succeeded`才pass；not-found exit、timeout或ambiguous owner不单独证明absence，默认`unknown` |

五个negative fixtures的CLI counts覆盖所有Apple subprocess，包括inspect/list；Adapter rejection发生前不得运行任何Apple命令。一个run只有14 fixtures全pass且cleanup=`succeeded`才pass。证据缺失、schema漂移、failed/unknown cleanup和非exact错误都归约`unknown`；只有accepted baseline定义的closed veto evidence才可形成fail。

## Deadlines, process ownership and cleanup

top-level invocation使用单一monotonic 1,200秒hard deadline：preflight/start/image最多180秒，三次Apple runs各150秒共450秒，reference最多30秒，worker内保留120秒；独立supervisor cleanup reserve=300秒，publication reserve=120秒。任一phase不得借用后续reserve。

普通CLI call最大20秒，`system start`最大70秒（内层`--timeout 60`），image pull最大120秒，workload最大45秒，fresh recovery child最大60秒，service stop最大30秒，scratch cleanup child最大60秒。每个subprocess从`Popen`返回即由本地owner process group接管，stream setup/read/wait/close任何异常都在原deadline内TERM、短grace、KILL、leader reap和group absence proof；stdout/stderr各最多65,536 bytes。持久化PID/PGID永不成为later signal authority。

cleanup严格反序：run container exact identity验证后stop/kill/delete与absence proof；network exact labels/attachments验证后delete与absence；service exact ownership闭包成立才stop并证明status/launchd absence；最后单独child删除exact scratch direct-child。不得使用`--all`/prune/force/wildcard。上层无法证明lower-layer process absence时，不进入resource cleanup或publication；service ownership不明时保留task roots用于reconciliation，不冒险stop/delete。

`cleanup-not-proven`不能由简单not-found、timeout或缺证据推导。此类情况保持`unknown`并阻止identity/scope复用；只有baseline closed schema和完整正向observation满足时才允许exact veto。

## Publication, reduction and no-retry

worker只在supervisor-owned scratch写provisional evidence；absence/cleanup gates全部允许后，supervisor用exclusive temp file加atomic replace依次发布`F5_APPLE_OBSERVATION.json`、`F5_APPLE_RESULT.json`。result candidate必须包含technical/baseline/r6/U1/U2/U3 locks、invocation identity、Apple/BoxLite/Docker/reference exact matrix、three-run summaries、cleanup/service/scratch state、command ledger digests、deviation和reducer output。

Docker rows只从exact reviewed r6 observation读取并验证，不执行或重写。BoxLite当前absence在U4静态重检后生成零调用unknown rows。Apple placeholder由新exact candidate supersede，但r6 history通过locked predecessor hashes保留。reference必须本次重新执行，reference-only pass仍不能决定T6。

一次top-level invocation无论在preflight、start、network、image、run、cleanup或publication哪个阶段终止，authorization都消费；不得重跑同一technical identity。结果文件存在后只读，独立review前不更新T6。review通过也只接受actual reducer：可能是pass、unknown或满足极严格共同veto条件的fail；不得预设pass。

## Ownership, validation and independent review

U3 writer已完成且其候选已通过独立exact review；U4唯一invocation已消费冻结manifest。当前候选allowlist恰为本计划、`STATUS.md`、`plans/README.md`、`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`和`feasibility/tf00/f5_apple_r1/`内exact seven files；runtime outputs现仅作为被拒绝的immutable review candidates存在。

U2/U3 validation：

1. 四个current readers包含同一tuple/detail且各恰好一次；本计划在两个索引各恰好一行。
2. U1 accepted tuple、baseline locks/families/fixtures/reducer、r24 acceptance、r6 observation/result/NoRetry、Apple static identity和official source set均匹配。
3. F7 verifier及19项tests、T6 baseline verifier及22项tests继续通过；本切片不执行任何candidate/reference。
4. `git diff --check`通过；Blueprint、Contract、Application、`modules/`、F5 baseline/r6、F7 outputs和所有runtime路径无本切片diff；无Python cache或新scratch residue。
5. 计划显式闭合default shared service、foreign-state、image/network、credential、process、container/network/service/scratch cleanup、publication和no-retry边界。
6. U3 exact seven-file inventory、`LOCKS.json`六项content digest、U3 external manifest（11 files，`sha256:6ab2f9e0d6c5f4519134f017136812e10c029dccf3a99f3ec9c4ad621f635de5`）、10项candidate tests、runtime output absence和reader tuple/detail均通过；Apple/Docker/BoxLite、network、daemon、launchd、Keychain、install和scratch均未触发。

一名未参与writer的reviewer对exact U2 manifest只读审查。初审manifest=`sha256:caeadf2c04e44b577bc83978dd50e0fddffe9101ffffbd4270a77ee31874ba5e`，结论=`1 blocker / 1 major / 0 minor`：`LOCKS.json`要求seven self-digest不可实现，且sanitized `HOME`没有关闭image pull读取macOS Keychain的边界。第一轮纠正由external U3 manifest绑定LOCKS自身，并把exact `docker.io` Keychain只读query/use改为future owner-gated权限；缺权时零pull fail closed。纠正复审manifest=`sha256:af33cb1147a5ae8c6c5eeab3b671fe3543136db617a6bd766a9fe48ba81891be`，结论=`0 blocker / 1 major / 0 minor`：Non-goal对real credential的绝对禁止与future exact授权冲突。最终纠正把唯一例外明确限定为future owner授权的exact `docker.io` Keychain只读query/use，禁止暴露、registry管理和一切credential写入/删除/导出。最终复审manifest=`sha256:c84a71b041ae2f2f2e15e91bcaacf0ed6ecbac95ee15da889b217c805f935d21`，结论=`0 blocker / 0 major / 0 minor`；21 files全部精确匹配，前述三个finding均关闭，U2可机械发布accepted。

## Stop conditions

任一authority/hash/identity/security set漂移，source显示command、service-root或credential-host假设错误，无法在U3静态证明status path/foreign-state gate或exact-host Keychain lookup边界，计划需要undocumented private API、sudo、custom prefix hack、未授权credential读取、任何credential写入/导出、shared service使用、安装/kernel下载、额外命令、baseline/reducer变化或U2 review finding未关闭时停止。不得用“本机目前似乎空”替代所有权证明。

U4另有硬停止：preexisting/ambiguous service、task roots已有内容、future credential-read授权缺失、Keychain访问host不等于`docker.io`、credential query scope或outcome无法bounded分类、kernel unavailable、image digest/platform不匹配、CLI/JSON schema drift、foreign resource conflict、process absence不明、cleanup reserve不足或任何protected input漂移。停止结果保持preexecution/observation `unknown`和真实residue，不推测pass/absence。

## Rollback, deviations and remaining risks

未提交时U2 rollback只删除本计划并回退三个索引增量，不触碰U1、baseline、r6或用户已有修改；已提交后的rollback需要新显式Commit。当前无Commit授权。

相对Docker predecessor的有意偏差是candidate family/CLI/service/image-store从Docker切换为accepted `apple-container` family；baseline family/reducer、semantic model和pass rule不变。Apple service采用task-owned roots但共享default launchd namespace；image pull会对resolved registry host查询macOS Keychain。两者是当前主要外部状态风险。若status无法证明exact path binding、U3无法证明exact-host query边界或future read authorization未授予，路线会在U3或U4保守停止，而不是引入undocumented isolation机制。

即使未来pass，也只证明此macOS 26.6.2 arm64、Apple Container 1.4.1、exact image和bounded synthetic fixtures的feasibility。它不证明hostile multi-tenant isolation、production security、跨版本兼容、entitlement、kernel供应链、长期advisory状态或Application dependency readiness。

## Next action

U3 seven-file static candidate已通过exact independent review；U4唯一invocation已执行但因`0/1/0` Major finding拒绝publication。下一步是owner授权一个独立的U4 result-correction切片；该切片必须先更新计划并通过独立review，不能retry原invocation或原位修改runtime candidates。Stage 2当前停在U4 correction handoff；整个路线仍剩2个宏观阶段（含Stage 2）。

## U4 result correction handoff

独立后继计划为 [TF00 T6 Apple Container U4 result correction](TF00_T6_APPLE_CONTAINER_U4_RESULT_CORRECTION.md)。
`CurrentTF00T6AppleContainerU4ResultCorrection={tf00-t6-apple-container-u4-result-correction, accepted, correction-result-reviewed-unknown, four-path-ProjectControl-plus-two-runtime}; token=tf00-t6-apple-container-u4-result-correction-reviewed-unknown-v1`。
`CorrectionInput=u4-result-review-failed-v1; PredecessorInvocation=d42d8f3ae87de6b92dd9786dbf5ba770; PredecessorObservationSHA256=sha256:c4c834ec1f2e2018177b71462624666cbbb1aeda2bcac19b374cc93099055908; PredecessorResultSHA256=sha256:6b0b151a396ef9768668272ba3e3a9ac170b7ff01aa3e7901cff9762441737b9; PredecessorManifestSHA256=sha256:9a4fa451164b9947842d675d6213a0155b6fcddf0330e3a02b891432dca94ee8; CorrectionScope=mutation.apple_cli_calls-only; OriginalInvocationRetry=false; OriginalRuntimeFilesImmutable=true; CorrectedCandidateState=accepted-reviewed-unknown; PlanReviewState=passed; PlanReviewCounts=0/0/0; CandidateWriteAuthorization=granted-two-exact-paths; CandidateValidationState=passed; CandidateReviewState=passed; CandidateReviewCounts=0/0/0; CandidateReviewManifestSHA256=external-review-subject; CorrectedObservationSHA256=sha256:699c15f236c9e941f75c0d21c5047fb9e150e5ed97ba15f7462a14f4dc691dfa; CorrectedResultSHA256=sha256:22bfdea3503bef5fef472458d9b16f42ade8359649c60877d59b440e0ba138d6; ReviewedResultState=accepted-as-exact-unknown; ResultPublicationState=ProjectControl-published-reviewed-unknown; T6Disposition=unknown; TF00State=blocked; BP05Readiness=blocked; NetworkAuthorization=not-granted; AppleRuntimeAuthorization=not-granted; KeychainAuthorization=not-granted; CommitAuthorization=not-granted; RouteDisposition=accepted-reviewed-unknown; RemainingUserVisibleSteps=0; NoAutomaticRetry=true; NoInPlaceCorrection=true`。
该后继只允许在计划独立审查通过后创建新的 correction candidate；原invocation、原runtime files和外部状态均保持只读，不能retry或原位修改。
