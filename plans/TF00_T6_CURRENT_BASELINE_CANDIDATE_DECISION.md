# TF00 T6 current-baseline candidate decision

## 状态与授权

`accepted`

`CurrentTF00T6CurrentBaselineCandidateDecision={tf00-t6-current-baseline-candidate-decision, accepted, apple-container-1.4.1-technical-successor-route-reviewed, four-path-ProjectControl}; token=tf00-t6-current-baseline-candidate-decision-reviewed-v1`

`Input=tf00-unknown-resolution-bp05-readiness-reviewed-v1-plus-f5-t6-baseline-v1; Stage2State=in_progress-U1-accepted; CandidateFamilies=apple-container,boxlite,docker-desktop,t6-reference-harness; CurrentT6Baseline=f5-t6-baseline-v1; BaselineLocksSHA256=sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe; DecisionScope=current-version-platform-license-security-supply-chain-local-capability-and-exit-cost; Stage2U1ResearchAuthorization=consumed; NetworkAuthorization=official-read-only-research-and-review-correction-consumed; LocalInventoryAuthorization=read-only-version-file-and-app-metadata-consumed; RuntimeCandidateAuthorization=not-granted; ContainerAuthorization=not-granted; InstallAuthorization=not-granted; CredentialAuthorization=not-granted; TechnicalSuccessorAuthorization=not-granted; BaselineSuccessorAuthorization=not-granted; BP04Authorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; ResearchState=completed-with-security-source-correction; LocalInventory=macOS-26.6.2-arm64-plus-apple-container-1.4.1-plus-boxlite-absent-plus-docker-desktop-4.87.0; OfficialCurrent=apple-container-1.4.1,boxlite-0.10.2,docker-desktop-4.91.0; CandidateDecision=current-baseline-technical-successor-ready; SelectedMatureCandidate=apple-container-1.4.1-local-signed; MandatoryReference=t6-reference-harness-v1; DeferredCandidates=boxlite-0.10.2-install-and-security-metadata-gap-plus-docker-desktop-4.91.0-upgrade-entitlement-and-new-input-required; BaselineSuccessorDecision=not-required; UpstreamRevisionDecision=not-required; InitialReviewState=failed; InitialReviewCounts=0/1/0; InitialReviewManifestSHA256=sha256:0a602e69d540ec2d21993f92b72eb1e52500d419fa0473b112d24f3a09e959a8; InitialReviewFindings=apple-container-direct-advisory-set-omitted; CorrectionState=completed-direct-apple-container-policy-and-six-advisories; CorrectedReviewState=passed; CorrectedReviewCounts=0/0/0; CorrectedReviewManifestSHA256=sha256:9a8963c37b8cbe1eea55c71c00df13ab1eecb2b78e4e8dd4a67522f5bb85cc94; CorrectedReviewFindings=none; DecisionState=accepted; NextAction=owner-authorization-required-for-apple-container-1.4.1-technical-successor-plan; RemainingProjectMacroStages=2-including-stage2; NoAutomaticStepExpansion=true`

owner 已授权进入固定路线的 Stage 2。U1 是 Stage 2 的第一个内部 work packet，不增加宏观阶段数量。本切片只形成 T6 current-baseline candidate 决策和可派发输入；它不安装或运行 sandbox candidate，不创建 container/VM，不修改 baseline、Blueprint 或 BP05。

## Execution baseline and applicable authority

- execution baseline HEAD=`7098a3ce14478f21868ca61da6a27aab78a12cee`，detached HEAD；当前 working/staged/untracked 内容全部保留。
- accepted Blueprint=`veronica-blueprint-kernel-v1-revision-0024`，T6 语义仍由其 Lease、fencing、scope、destroy、reconnect、crash-recovery 与三个 veto 定义。
- accepted T6 current baseline=`f5-t6-baseline-v1`，`LOCKS.json`=`sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe`；exact families 为 `apple-container`、`boxlite`、`docker-desktop`、`t6-reference-harness`，pass rule=`any-mature-plus-reference`。
- accepted F5 r6 结果只证明旧 Docker candidate=`unknown`、reference=`pass`；旧 invocation已消费且 `NoRetry=true`。container reconciliation只证明三个旧 exact names absent。
- accepted unknown-resolution assessment要求 U1 先比较 current candidate/version/capability；若改变 T6 family/reducer，必须先走独立 F5 T6 baseline successor。

外部版本、下载入口、许可证和安全状态会漂移。本切片只把本轮访问到的官方来源及访问日期当作研究证据；它们不会自动成为 Application dependency lock、Contract、GateResult、生产批准或长期兼容承诺。

## Scope

1. 对三个 mature families及 mandatory reference分别核实 current release、官方平台要求、许可证/entitlement、来源与完整性入口、安全维护入口、升级/退出成本和本机只读可用性。
2. 比较当前 family内的成熟实现与 repository reference，不把已安装等同于 qualified，也不把未安装等同于技术不可行。
3. 决定 U1 输出：`current-baseline-technical-successor-ready`、`f5-t6-baseline-successor-required` 或 `upstream-revision-required`，并给出事实与推断分离的理由。
4. 如选择 current-baseline technical successor，冻结后继计划必须重新锁定的 candidate identity、版本/Digest、license、source/security/supply-chain、Adapter boundary、资源和 cleanup 输入；本切片不创建这些 technical files。
5. final decision candidate由未参与 writer 的 reviewer对 exact 四路径和证据映射做独立审查；review finding只在 U1 内处理，不增加宏观阶段数量。

## Non-goals

- 不调用 candidate daemon/API，不执行 image pull、container create/start/stop/delete、VM、sandbox workload、旧 runner或reference harness。
- 不下载、安装、升级、卸载或修改 Apple Container、BoxLite、Docker Desktop及宿主配置；不读取凭据或确认商业 entitlement。
- 不重跑 F5 r6，不复用旧 one-shot授权，不改变旧 observation/result，不形成新的 RunOutcome、CandidateDisposition或 T6 disposition。
- 不修改 `f5-t6-baseline-v1`、Blueprint、Contract、Application、`modules/`、Gate/Evidence或BP05。
- 不把“current source存在”“本机命令存在”或“reference曾pass”提升为隔离、安全、cleanup、可移植性或生产成熟度结论。

## Read-only research and inventory boundary

网络只允许访问候选项目或供应商的官方 release、documentation、license、security、installation/platform-support与artifact-integrity页面；禁止下载 artifact、执行安装脚本、登录、提交表单、写远端状态或使用非官方内容作为结论事实。

本机只读 inventory只允许：OS/architecture、常规 executable path与文件元数据、CLI `--version`/`version`中不连接 daemon 的形式、应用 bundle `Info.plist`、code-signing/static hash及已存在路径。任何命令若需要启动/连接 daemon、创建 VM/container、访问网络、获取凭据或改变配置，立即停止并记录 `not-probed`。

## Comparison matrix and decision rules

| Family | 必须核实 | 可进入后继 technical successor 的最低条件 | 当前不合格不会证明的结论 |
|---|---|---|---|
| Apple Container | official release、macOS/Apple silicon要求、license/security/source、local CLI identity | 当前官方版本与本机平台兼容；来源和版本可锁；Adapter可覆盖14 fixtures且不提升私有对象为authority | 未安装/版本旧不证明family失败 |
| BoxLite | official release、host/virtualization要求、license/security/source、local CLI identity | 当前版本在本机平台有官方支持；artifact和依赖可锁；生命周期/cleanup可被bounded supervisor证明 | 本机不存在不证明family失败 |
| Docker Desktop | current release、subscription entitlement边界、security/source/SBOM入口、local app/CLI identity | owner后续单独确认适用entitlement；版本/image/daemon endpoint可锁；新candidate与旧r6有实质新输入且不是retry | 旧r6 `unknown`不证明Docker family失败或通过 |
| T6 reference harness | accepted local identity、fixture/reducer compatibility | 后继按current baseline保留mandatory reference并重新生成独立runs | reference-only pass不能决定T6 |

决策优先级固定：

1. 保留 accepted current family/reducer，只在 family内选择新的 exact candidate输入。
2. 如果 current family无法表达必要但仍符合 r24 的成熟候选，才提出 F5 T6 baseline successor，并记录具体 family/reducer缺口。
3. 只有所有符合当前 Blueprint 的成熟路径都触发同一 accepted veto，或实现必须改变 Lease/fencing/scope等权威语义，才提出 BP04 upstream revision。
4. 单纯未安装、版本不匹配、license待owner确认、旧运行证据缺失或研究成本高只能导致未选择/待准入，不能推导 architecture failure。

## Official-source evidence（访问日 2026-09-20）

下表只记录供应商或项目维护者的官方页面。版本事实以本次访问为界；这些页面没有证明本机 runtime 行为、T6 fixture 通过、组织 entitlement 或未来兼容性。

| Family | Official source | 本轮可核实事实 | 仍未证明 |
|---|---|---|---|
| Apple Container | [1.4.1 release](https://github.com/apple/container/releases/tag/1.4.1)、[1.4.1 README](https://github.com/apple/container/blob/1.4.1/README.md)、[command reference](https://github.com/apple/container/blob/1.4.1/docs/command-reference.md)、[Apache-2.0 license](https://github.com/apple/container/blob/1.4.1/LICENSE)、[Container security policy](https://github.com/apple/container/security/policy)、[Container advisories](https://github.com/apple/container/security/advisories)、[Containerization advisories](https://github.com/apple/containerization/security/advisories) | current release=`1.4.1`，2026-09-09发布，commit=`9a8917c`且release页显示verified；要求Apple silicon和macOS 26；1.4.1绑定Containerization 0.45.0并修复release列出的两项底层安全问题；Container项目六项current advisory的affected/patched边界均排除1.4.1（见下表）；CLI文档提供create/start/stop/kill/delete/list/exec以及name、label、cidfile、CPU/memory、cap-drop、read-only rootfs、mount/tmpfs等接口；license为Apache-2.0 | 未运行`container system start`，未验证14 fixtures、镜像获取、网络、cleanup、crash recovery或宿主状态隔离；security policy说明报告与处理流程，但没有承诺固定修复时限或版本支持窗口；README也明确项目仍在active development并可能有breaking changes |
| BoxLite | [repository](https://github.com/boxlite-ai/boxlite)、[v0.10.2 release](https://github.com/boxlite-ai/boxlite/releases/tag/v0.10.2)、[CLI reference](https://github.com/boxlite-ai/boxlite/blob/main/docs/reference/README.md)、[Apache-2.0 license](https://github.com/boxlite-ai/boxlite/blob/main/LICENSE)、[security policy](https://github.com/boxlite-ai/boxlite/security/policy)、[security advisories](https://github.com/boxlite-ai/boxlite/security/advisories) | current release=`0.10.2`，2026-09-16发布，commit=`5175aac`且release页显示verified；官方说明支持Apple-silicon macOS、macOS 12+、Hypervisor.framework、Python 3.10+和daemonless embedded使用；release提供CPython 3.10至3.13的macOS arm64 wheel及SHA-256；CLI文档包含run/exec/list/inspect/serve；license为Apache-2.0 | security policy的文字称修复最新minor，但support table仍只列`0.9.x`，与0.10.2不一致；部分历史advisory的patched-version字段为空。未验证0.10.2 runtime、14 fixtures或cleanup |
| Docker Desktop | [release notes](https://docs.docker.com/desktop/release-notes/)、[Mac installation/system requirements](https://docs.docker.com/desktop/setup/install/mac-install/)、[Desktop license](https://docs.docker.com/subscription-billing/desktop-license/)、[security announcements](https://docs.docker.com/security/security-announcements/) | current release notes列出`4.91.0`（2026-09-14）及Apple-chip artifact/checksum；`4.87.0`也有官方发布记录；官方许可条款区分个人、教育、非商业开源、小型企业及需付费的组织使用；官方维护安全公告入口 | 未确认当前组织使用情形、entitlement、daemon状态或4.91.0行为；本机4.87.0正是旧r6 exact candidate，不构成新输入 |
| T6 reference harness | accepted repository baseline `f5-t6-baseline-v1`和既有r6 evidence | family、fixtures、reducer和mandatory-reference角色已由accepted baseline锁定；旧reference result=`pass` | reference-only pass不能决定T6，也不能替代mature candidate的三次独立运行 |

Apple Container项目自身的advisory集合必须与底层Containerization advisory分开锁定。2026-09-20访问到的六项current advisory如下；“1.4.1判断”只是把官方affected/patched版本字段与候选版本比较，不等于全面安全审计：

| Advisory | Severity | Official affected versions | Official patched version | 1.4.1判断 |
|---|---|---|---|---|
| [GHSA-wg28-286f-56v6](https://github.com/apple/container/security/advisories/GHSA-wg28-286f-56v6) | moderate | `>=0.3.0, <=1.1.0` | `1.2.0` | 不在affected range内且高于patched version |
| [GHSA-xwgf-4rc5-p4m4](https://github.com/apple/container/security/advisories/GHSA-xwgf-4rc5-p4m4) | moderate | `<1.2.0` | `1.2.0` | 不在affected range内且高于patched version |
| [GHSA-g57j-434g-5xj2](https://github.com/apple/container/security/advisories/GHSA-g57j-434g-5xj2) | low | `<1.2.0` | `1.2.0` | 不在affected range内且高于patched version |
| [GHSA-2v2q-4q35-h585](https://github.com/apple/container/security/advisories/GHSA-2v2q-4q35-h585) | moderate | `<=1.1.0` | `1.2.0` | 不在affected range内且高于patched version |
| [GHSA-39g5-644c-qwcg](https://github.com/apple/container/security/advisories/GHSA-39g5-644c-qwcg) | low | `<=0.12.2` | `0.12.3` | 不在affected range内且高于patched version |
| [GHSA-m5rp-xcpf-r8m7](https://github.com/apple/container/security/advisories/GHSA-m5rp-xcpf-r8m7) | moderate | `<=0.12.1` | `0.12.3` | 不在affected range内且高于patched version |

这六项没有推翻1.4.1作为technical successor输入的判断，但会改变后继证据要求：后继计划必须锁定Container自身的policy、advisory index和六个exact advisory URL，并在执行前重新检查版本范围或新增advisory漂移。只锁定Containerization底层页面不再视为完整。

## Local read-only inventory

盘点只读取版本、路径、文件、签名和应用元数据；没有连接daemon、启动服务、创建container/VM、下载artifact、安装、读取credential或改配置。存在socket或binary只记为存在，不推断服务状态。

| Item | Read-only observation | 边界 |
|---|---|---|
| Host | macOS `26.6.2`，`arm64` | 满足Apple Container文档的架构与OS最低要求；不代表runtime已qualified |
| Apple Container | `/usr/local/bin/container`；`container --version` exit 0=`container CLI version 1.4.1 (build: release, commit: 9a8917c)`；bytes=`68274624`；SHA-256=`50edb17e6f1016c135cb9eed6f60cf9302d0091b39d67e155e952201848ac9c4`；code-sign identifier=`com.apple.container.cli`、Team=`UPBK2H6LZM`、Apple authority；该hash与旧r6记录的present-unqualified依赖完全相同；`$HOME/.container`不存在 | 没有调用system/start/list或任何daemon/API；服务、首次初始化和runtime状态=`not-probed` |
| BoxLite | `command -v`无结果；`$HOME/.local/bin/boxlite`、`/usr/local/bin/boxlite`、`/opt/homebrew/bin/boxlite`、`/Applications/BoxLite.app`、`$HOME/.boxlite`均不存在 | “本机未发现”不等于family不可行；没有安装或下载 |
| Docker Desktop | `/Applications/Docker.app` version=`4.87.0`、build=`236836`、bundle=`com.docker.docker`；CLI=`29.7.2` build=`a7dcaa6`；CLI SHA-256=`a6822407e207ff0b687419ccbe55700ffbf389d77de58ef625b3b1790d88747c`；Docker Inc签名、Team=`9BNSXJN65R`；版本与hash均匹配旧r6 candidate；`$HOME/.docker/run/docker.sock`存在 | 没有调用`docker version/info/ps`或连接socket；daemon和runtime状态=`not-probed` |
| Candidate toolchains | active `python3=3.9.6`；mise有3.10/3.12/3.13 shim但未选择；未发现cargo/rustc | BoxLite当前官方Python最低版本高于active Python；选择安装方法本身需要后继授权和锁定 |

本机盘点未发现会改变accepted baseline的漂移。r6虽为Apple row发布三个`unknown`占位run，但其`LOCKS.json`明确写为`qualification_state=not-invoked-not-qualified`，observation中每个run均为`candidate_available=false`、`failure_code=candidate-unavailable`且CLI调用数为0；因此Apple runtime没有被调用。新的technical successor必须提供此前不存在的Apple adapter、执行边界与runtime observation，不能沿用这些占位记录。相反，原样复用本机Docker 4.87.0、旧adapter和旧observation只会重复已消费输入，属于禁止的retry。

## Comparison result and U1 decision candidate

以下前四项是由官方资料和本机盘点直接得到的事实：

1. Apple Container 1.4.1是本轮官方current release，本机exact version/commit/hash/签名与该release identity一致，且宿主满足文档平台要求；无需安装或升级即可把它作为后继计划的锁定输入。
2. BoxLite 0.10.2有官方macOS arm64 artifact、hash和开源license，但本机不存在可用CLI，active Python低于最低版本，且官方security support table与current release不一致。
3. Docker Desktop官方current release为4.91.0；本机4.87.0与旧r6 exact candidate相同，旧结果为`unknown`且`NoRetry=true`。
4. accepted T6 baseline已经包含以上三个mature families与mandatory reference；本轮没有发现必须改变family集合、fixture、reducer、Lease、fencing、scope、destroy、reconnect或crash-recovery语义的事实。

基于这些事实，本切片作出可被独立审查的路线判断：

- `CandidateDecision=current-baseline-technical-successor-ready`。
- 选择`apple-container-1.4.1-local-signed`作为下一份technical successor计划的mature candidate，并继续绑定`MandatoryReference=t6-reference-harness-v1`。这是“后继计划输入可形成”的判断，不是runtime资格、T6 pass或安全成熟度结论。
- BoxLite 0.10.2保留为deferred alternative。恢复条件是单独授权并锁定安装/工具链方案、artifact hash和来源，同时澄清官方security support metadata；本轮不安装。
- Docker Desktop 4.91.0保留为deferred alternative。恢复条件是形成与旧r6实质不同的输入（至少升级后的exact candidate或经审查的新observation design），重新绑定当前license/组织使用事实，并获得升级/执行授权；本机4.87.0不得原样重试。
- `BaselineSuccessorDecision=not-required`：所选方向已属于accepted exact family `apple-container`，family和reducer均不变。
- `UpstreamRevisionDecision=not-required`：没有证据证明所有成熟路径触发共同veto，也没有发现必须改变r24权威语义的实现要求。

## Required inputs for the next technical successor plan

本轮不会创建或执行该后继。它在获得新的owner授权后，至少要冻结并接受独立审查：

1. exact local CLI=`1.4.1`、commit=`9a8917c`、SHA-256、code-sign identity/team，以及上述官方release/source/license、Container policy/advisory index/六个exact advisories和Containerization advisories；任何identity或security-set漂移即停止。
2. `container system start/stop`的边界、首次启动可能产生的image/network/download、服务和state-root所有权、已有foreign state保护，以及失败后的恢复方式。
3. task-owned image digest、name/label/id命名域、14-fixture逐项Adapter mapping；不得把Apple私有对象提升为Blueprint、Contract或Application-facing authority。
4. bounded supervisor deadlines、可诊断失败证据、cleanup与absence proof、三次独立mature runs加mandatory reference；不继承旧Docker invocation或结果。
5. runtime、container、必要网络/artifact获取的逐项授权；未获得授权前保持`not-probed`。

后继technical计划仍可能因首次启动副作用、镜像获取、适配缺口、cleanup无法证明或安全状态漂移而停止。此U1 decision只把不确定性收敛到一个可审查的执行方向。

## Ownership, validation and review

primary task是唯一writer；可写路径恰为本计划、`STATUS.md`、`plans/README.md`、`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`。官方来源摘要只记录在本计划，不新增下载缓存或外部研究资产。

验证要求：

1. 四个 current reader包含同一 tuple/detail且各恰好一次；计划在两个索引中各恰好一行。
2. official-source表逐项记录URL、访问日期、可核实事实与不确定项；本机inventory记录命令边界、exit code和事实，不推断daemon/runtime状态。
3. accepted baseline locks、family、reducer、旧r6 result和NoRetry保持不变；F7 verifier与19项测试、F5 baseline verifier与22项测试继续通过。
4. `git diff --check`通过；`spec/blueprint/`、`spec/contract/`、`modules/`、F5 baseline、r6 technical/runtime与F7 outputs无本切片diff。
5. 无artifact下载、安装、candidate runtime、container/VM、credential、BP04/BP05 writer、Commit或外部写副作用。

最终 exact candidate由独立 reviewer核对来源归属、时间敏感事实、candidate比较、NoRetry/new-input边界、decision route与副作用。只有 review=`0/0/0` 才可接受 U1 decision并派发对应后继计划；finding 未关闭时 U1保持 `blocked`，不进入技术实现。

## Independent review and acceptance

首轮exact review的manifest为9,097 bytes、SHA-256=`0a602e69d540ec2d21993f92b72eb1e52500d419fa0473b112d24f3a09e959a8`，结果=`0 blocker / 1 major / 0 minor`。唯一finding=`apple-container-direct-advisory-set-omitted`：原candidate只锁定底层Containerization advisories，没有锁定Apple Container项目自身的policy、advisory index和六项exact advisories。首轮候选不接受，但其decision route没有被finding推翻。

correction补齐六项affected/patched边界、1.4.1适用性判断、policy限制及后继重查要求。corrected exact review manifest为12,143 bytes、SHA-256=`9a8963c37b8cbe1eea55c71c00df13ab1eecb2b78e4e8dd4a67522f5bb85cc94`，独立复审=`0 blocker / 0 major / 0 minor`，finding全部关闭。reviewer同时复算四reader、16个文件、accepted baseline、r6零Apple调用、Docker `unknown + NoRetry`、本机static identity、19项F7 tests、22项T6 baseline tests、diff和cache边界，均通过。

因此U1只接受以下Repository route decision：`apple-container-1.4.1-local-signed`进入下一份独立technical successor计划，mandatory reference保持`t6-reference-harness-v1`；BoxLite和Docker继续deferred；无需baseline successor或BP04 revision。T6仍为`unknown`，TF00仍为`blocked`，BP05仍不具备资格。没有technical successor写入、runtime、daemon、container/VM、network artifact、install、credential、BP05或Commit授权。

## Stop conditions

official source无法确定身份、候选要求需要未授权安装/daemon探测/credential、当前 baseline或r6输入漂移、研究显示必须改变family/reducer、证据不足以区分新candidate与旧retry、四reader不同步或review有未关闭 blocker/major时停止。停止保留真实的 `not-probed`/`unresolved`，不得补写推测。

## Rollback and remaining risks

未提交时只回退本切片四路径ProjectControl增量，不触碰已有实验、baseline和用户其他修改；已提交后的回滚需新显式Commit。当前无Commit授权。

官方资料不能证明本机实际 entitlement、runtime稳定性、14 fixtures适配或cleanup。一次只读版本探测也不能证明daemon没有副作用或candidate可执行；这些必须留给经审查且单独授权的 technical successor。U1完成不会关闭 T6 `unknown`，也不会自动授权 U2、BP04或BP05。

## Next action

U1已接受。下一步需要owner授权创建并审查Apple Container 1.4.1 technical successor计划；该授权只写计划与静态technical candidate，不自动授权runtime。Stage 2和整个路线仍剩2个宏观阶段（含当前Stage 2）。
