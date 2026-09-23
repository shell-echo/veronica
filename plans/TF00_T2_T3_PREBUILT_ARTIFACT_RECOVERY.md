# TF00 T2/T3 bounded prebuilt artifact recovery

## Status and decision boundary

`blocked / reviewed-not-qualified-route-closed`。这是已关闭的
[artifact inspection](TF00_T2_T3_PREBUILT_ARTIFACT_INSPECTION.md) 之后的一条独立路线，
仍属于第 1 个工具链资格关口，不新增 TF00 宏观关口。仓库所有者在得知旧路线因
传输错误关闭、后续需要另立可审查获取方案后要求继续。本路线只授权受限、只读的
发布方元数据与 artifact 获取、静态检查及 task-local scratch；任何下载内容
均不得执行、安装或成为 T2/T3 结果。计划及后续检查代码通过独立审查前，
不得开始八文件获取。终态只能是 `qualified-for-bounded-runtime-planning` 或
`not-qualified`，不自动创建下一条 correction/retry 路线。

## Applicable authority and inputs

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划、已接受的
  [source screen](TF00_T2_T3_PREBUILT_TOOLCHAIN_SOURCE_SCREEN.md) 与上一条
  [RESULT](../feasibility/tf00/t2_t3_prebuilt_artifact_inspection/RESULT.md)。
- Accepted Blueprint r24 `veronica-blueprint-kernel-v1-revision-0024`，Digest
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`；
  BP04 reliability / ADR-BP00-005-R2、TF00 v2 T2/T3=`unknown`、
  `bp05_authorized=false` 与 F1 mature-family/三次运行规则。
- [runtime v2 static lock](../feasibility/tf00/t2_t3_runtime_v2/LOCKS.json)
  `sha256:dbc54ed785fe44b94fadfa4741e4c885036d9e32cda24b16bf6fe611a32765dd`
  的 Python `>=3.10`、Temporal CLI `1.9.1`、SDK `1.33.0`。旧
  [acquisition v3 lock](../feasibility/tf00/t2_t3_toolchain_acquisition_v3/LOCKS.json)
  仅提供 CLI、SDK 和四个 wheel 的 exact name/size/SHA-256/URL 比较值；
  不继承其失败候选、过程设计或授权。

## Read-only diagnosis and source recheck

旧 RESULT 仅保存第 5 个请求的 `URLError unclassified`，没有可复核的底层
异常或已保留字节；无法追溯具体失败原因。2026-09-23 的独立定点探测从 PyPI
release JSON 再次匹配 `nexus_rpc-1.4.0-py3-none-any.whl` 的 name、29,645 bytes、
SHA-256 `14c953d3519113f8ccec533a9efdb6b10c28afef75d11cdd6d422640c40b3a49`
及 URL，然后对该 URL 做一次限量 GET；返回 29,645 bytes，Digest 匹配，
约 1.9 秒，没有落盘、安装或执行。这只能证明**本次**定点传输成功，不能把旧
`URLError` 归因为瞬态故障，也不能证明其他七个文件或完整工具链合格。

同日重新查询发布方 GitHub/PyPI API，对 source screen 的 Python artifact 与
旧 v3 lock 的其余七项逐一比较 exact name、size、SHA-256、URL；PyPI 项还
比较未 yank 状态。八项元数据均匹配，压缩文件合计 82,522,277 bytes；
`protobuf` 元数据的首次请求未成功，第二次成功。元数据请求的可恢复波动只
能作为传输不稳定风险，不能反推旧请求的根因。执行时须重新查询，不能消费
本段记录作为当时的网络或安全状态。

## Scope and ownership

当前计划候选只写本计划、`plans/README.md`、`STATUS.md`。计划审查通过后，
同一 writer 仅可再写 `feasibility/tf00/t2_t3_prebuilt_recovery_v1/inspect_artifacts.py`、
`feasibility/tf00/t2_t3_prebuilt_recovery_v1/tests/test_inspection.py` 与
`feasibility/tf00/t2_t3_prebuilt_recovery_v1/RESULT.md`；这些文件与三份计划读者
组成后继执行白名单。程序须先通过离线测试和未参与写入者的 exact candidate
Commit 审查，才可进行一次真实八文件检查。仅执行期间允许随机
`feasibility/tf00/.t2t3-prebuilt-recovery-*` task-local scratch，退出时删除。
不得修改旧 inspection、source screen、runtime/acquisition candidates、r24、
TF00 report 或无关 tracked/untracked 内容；保留既有
`.f4-research-capture-parent/`。execution baseline 仅在任务上下文临时锁定。

固定八项为 source screen 的 Python `20260901` macOS arm64 `install_only`、
CLI `1.9.1` 的 `checksums.txt` 与 macOS arm64 archive、SDK `1.33.0` arm64
wheel，以及锁定版本的 `nexus-rpc`、`protobuf`、`types-protobuf`、
`typing-extensions` wheels。Python exact URL/size/Digest 取 source screen，
其余七项 exact URL/size/Digest 取只读 v3 lock；执行时若发布方元数据
不再精确匹配，直接 `not-qualified`，不得选替代版本或镜像。

## Bounded execution and decision

1. 先审查程序源代码、离线负向测试与下载后清理路径。测试必须覆盖错误 URL/
   host、redirect、HTTP/timeout、截断/超额字节、Digest mismatch、路径穿越、
   link/device、ZIP/tar bomb、成员上限、静态工具超时和异常后 scratch 清理；
   离线测试不得访问网络或执行下载内容。审查有 blocker/major 时不运行真实获取。
2. 对八项按上述次序重新查询发布方元数据。每个 API 至多两次请求、单次连接
   最多 15 秒、响应最多 12 MiB，失败后不得进入 artifact GET。只允许 HTTPS
   exact URL，初始 GitHub/PyPI 主机须与锁一致；每一跳 redirect 都必须在
   GitHub `release-assets.githubusercontent.com` 或 PyPI
   `files.pythonhosted.org` allowlist 内，总跳数不超过 3。不读取 credential，
   不使用非发布方镜像。
   每个文件至多两次 GET：只对已分类的连接/读超时或暂时性 HTTP 5xx
   允许一次重试，先关闭响应并删除 partial；DNS/TLS/host/redirect 异常、
   HTTP 4xx、size/Digest 不符均不重试。每次连接限 15 秒、单次传输限
   180 秒，全部获取自首个 GET 起限 600 秒，总传输字节限 180,000,000；
   每次最多 1 MiB chunk 流式计数。失败记录阶段、异常类别及安全的状态码，
   不打印带凭据的 URL 或环境变量值。任何上限/异常终止 `not-qualified`。
3. 八项全部字节匹配后才静态读取 archive/wheel；绝不调用安装器或执行文件。
   每个 tar/wheel 最多 25,000 members，累计最多 35,000；单 member 声称及
   实际展开均不超过 256 MiB，单文件包实际流式展开不超过 512 MiB，累计
   不超过 768 MiB；member 数在读取正文前计数，正文以最多 1 MiB chunk
   实测。拒绝绝对/`..`/重复路径、设备/FIFO、越界 link，不 materialize
   archive link。scratch 中压缩文件与受控 Mach-O 提取文件合计最多 512 MiB，
   Mach-O 提取最多 384 MiB、单文件最多 256 MiB；仅写 `0600` regular
   files。每次 `lipo`/`otool` 最多 10 秒，静态检查自首个 archive open 起
   最多 300 秒。
4. 逐项核对 bundle/wheel license texts、wheel METADATA 的依赖与许可证、
   Mach-O slices/动态依赖、CLI 内嵌 Server 版本/来源；`checksums.txt` 中
   CLI archive 名称须恰好一次且 Digest 等于实物。SDK PyPI integrity
   provenance 须将 exact wheel SHA-256 绑定已核对的 publisher repository、
   workflow 和 commit。重新核对五个 PyPI release 的 vulnerabilities、
   CPython/Python-build/CLI/SDK/Server 官方发布安全记录或公开 advisory，
   以及识别出的内嵌组件版本。空列表不等于无漏洞；不明 license、依赖、
   来源、内嵌组件或未评估 finding 均判 `not-qualified`。
5. 在 `RESULT.md` 自包含记录实际完成的阶段、已验证及未验证事项、终态与
   剩余风险。任何正常/异常出口均清理 scratch，再独立确认无残留目录、目标
   `7233/7243/9090` listener 或相关进程。结果须通过独立 exact candidate
   Commit 审查；未关闭 blocker/major 不得发布正向资格结论。

只有全部静态与来源条件闭合且审查通过，结果才可为
`qualified-for-bounded-runtime-planning`。这仅允许另行规划第 2 个受限实验
关口，不授予 runtime、fixture、结果发布或 BP05 权限。失败只关闭本路线，
T2/T3 仍为 `unknown`，不得把传输错误当作技术假设的 negative evidence。

## Non-goals

不改变 Blueprint/Contract/Application/Module 或旧候选，不安装包、启动
CLI/Server/worker、打开 listener、访问 credential、执行 T2/T3 fixture、
访问生产/业务环境或发布平台 Gate/Evidence。本计划审查阶段只写三份
ProjectControl 文档，不下载八项，也不创建 scratch。

## Validation and review

计划审查前核对当前 branch/HEAD/三棵树、上述 authority digest、三个文件
allowlist、UTF-8/LF/final LF、链接及 `git diff --check`。本计划涉及供应链、
安全和可靠性，须由未参与写入者审查精确 candidate Commit；审查通过后
计划才可标为 `ready`。技术程序的离线测试与独立审查、真实运行、结果审查
是本计划内的后续执行活动，不得把计划审查提升为工具链资格。

计划 exact candidate 独立审查=`0 blocker / 0 major / 0 minor`。八项身份与
合计字节复算、三路径白名单、authority digest、链接/格式和 Git 检查通过；
reviewer 未下载或执行 artifact。该计划审查当时仅计划就绪，技术程序尚未
写入。本计划准备切片剩余 0 步，后续仍在第 1 个资格关口内。

受限 `inspect_artifacts.py` 与 `tests/test_inspection.py` 已在本计划白名单内形成
technical candidate；14 项离线测试通过，覆盖来源/redirect、传输停止、
archive 边界、工具超时和 scratch 清理。程序仍待独立 exact candidate Commit
审查，**未**进行八文件获取；测试结果不是工具链资格。

技术 candidate 的首次独立审查=`0 blocker / 2 major / 1 minor`。Major 是 tar
原始展开的跨包累计预算漏计，以及 scratch 删除后只留 2 KiB license preview、
缺少受限成员/组件与 CLI 内嵌版本证据，无法支持正向资格；Minor 是几项关键
gate 的离线测试不足。真实获取继续暂停。允许在本计划同一技术白名单内**一次**
修正这三项并重新独立审查；这不重试网络、不开新路线或宏观关口。修正须覆盖
跨 tar/zip 总展开计数与 PAX/header-only 负向测试；保留有总量上限的完整
license/成员/组件/内嵌版本证据，并明确 provenance/advisory 未闭合时只能
`not-qualified`；增加发布元数据、CLI checksum、redirect hop 与真实静态工具
输出/回收测试。若该次复审仍有 blocker/major，路线以 `not-qualified` 关闭，
不得再修正或执行八文件获取。

同范围修正已完成：tar 原始字节与 zip 正文共用跨包 `streamed_expanded`
预算；完整候选 license 文本、逐成员 Digest/类型清单、CLI 内嵌版本 marker
和 Mach-O 结果受 16 MiB 结果上限约束，静态证据在 scratch 清理后写入
`RESULT.md`。程序保持 `ToolchainQualification=not-qualified`，直到独立
source/provenance/advisory 与组件审查实际闭合；任何缺口都不能改为正向资格。
19 项离线测试通过，包含跨 tar PAX/header-only、publisher/CLI checksum、
redirect hop、完整 license 后缀、内嵌版本和真实静态工具输出回收。

修正 technical candidate 独立复审=`0 blocker / 0 major / 0 minor`；三项
finding 已关闭，19 项离线测试、五路径范围和格式检查通过。RESULT 与 scratch
在审查时均不存在。现在仅允许本计划的一次真实八文件获取与静态检查；
这不预判资格或 T2/T3 结果。

唯一真实八文件获取及静态检查已执行一次，8/8 文件均在第一次 GET 中与锁定
size/SHA-256 匹配，共传输 82,522,277 bytes；CLI checksum 匹配，扫描
3,294 个成员。scratch 清理后无同前缀目录、7233/7243/9090 listener，
独立 `pgrep` 检查亦未发现 inspector、T2/T3 runner 或 Temporal `start-dev`
残留进程。
[RESULT](../feasibility/tf00/t2_t3_prebuilt_recovery_v1/RESULT.md) 保存受限
成员、license、Mach-O、metadata 与来源核对证据，并提出
`ToolchainQualification=not-qualified`：Python bundle 中 Tcl/Tk/Itcl/Thread
组件许可证/来源映射、原生依赖解析、内嵌 Server 精确身份和完整安全通告评估
未闭合。PyPI 对 exact SDK wheel 的 provenance 已另外核对。这个结论待独立
exact candidate Commit 审查；不能进入第 2 个 runtime 关口。T2/T3=`unknown`，
BP05 不变，本路线不自动扩展。

初次 RESULT exact review=`0 blocker / 0 major / 1 minor`。唯一 Minor
`REC-RESULT-R1-m1` 是 RESULT/计划未记录已执行的相关进程残留检查；复查仍无
匹配进程，现已在两处补全。此同范围记录修正的独立 exact re-review=
`0 blocker / 0 major / 0 minor`；JSON、资格判断和获取次数未变化。
本路线以 `not-qualified` 关闭，剩余 0 步；第 1 个工具链资格关口仍未通过，
第 2 个受限 runtime 关口未启动。后继若要继续须另立具体、可审查的
来源/许可证/原生依赖/内嵌组件/安全评估方案，不自动重试或扩充本路线。

## Stop conditions

上游 accepted input 或锁漂移、发布元数据不匹配、一次允许修正后的程序复审
仍有 blocker/major、预算/来源/路径/清理边界不可强制、任何传输或静态检查异常、
所需许可证/来源/
安全证据未闭合、结果审查 blocker/major：停止受影响的后继写入，保留
可审查差异并记录 `not-qualified`。本路线无自动重试以外的扩容、替代镜像、
更换版本或 successor。

## Rollback

提交前只撤销本路线白名单差异；提交或被下游消费后以新显式修订纠正，
不重写共享历史。scratch 必须在每个执行终态清理。

## Deviation

旧路线的一次性失败与其禁止自动重试保持有效。本路线是用户要求继续后
独立索引的新获取协议；定点诊断的成功不修补旧结果，也不改变 F1、
TF00 disposition 或 BP05 状态。

## Remaining risk

旧 `URLError` 根因不可追溯；当前可访问不保证后续八文件成功。即便静态
资格通过，也不证明运行时行为、安全无漏洞或 T2/T3 假设；仍须第 2 个
真实 service/worker/fixture、三次独立运行、故障收敛、reducer 与报告
关口。T5/T6/T7 和 BP05/CT00 仍受阻。
