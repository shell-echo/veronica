# TF00 T2/T3 prebuilt archive window envelope

## Status and scope

`blocked / tar-duplicate-result-review-pending`。Owner 已授权持续解决剩余工作。
本切片仍属第1工具链资格关口；不新增架构阶段。v7原始失败与本资源边界独立审查均=`0/0/0`，已允许创建v8离线技术候选。
实际请求仍未授权。计划和技术通过不等于runtime或工具链资格通过。

## Applicable inputs

根AGENTS、STATUS、plans索引、[v7 window correction](TF00_T2_T3_ZSTANDARD_WINDOW_CORRECTION.md)。
v7技术与wheel/probe结果已审；原始RESULT已独立审查通过：SHA-256
`fa2b54f9912c35398896a892d854a0c08d2166d980138d7ddc7f3bc0068ad756`，5,011 bytes。
其exact Python artifact size/SHA验证后，native get_frame_parameters报告window
134,217,728 bytes；64MiB门槛因此拒绝，未流读归档，CLI/protobuf均未获取。
v7技术、结果及更早资产保持原字节；r24、TF00 v2、runtime v2领域事实不变。

## Decision and resource comparison

维持64MiB无法检查当前已锁full archive；改来源/自制重压缩会引入新的供应链和工具。
选择继续已审Zstandard wheel，仅把v8窗口限制明确设为实际需要的128MiB。
这是显式资源边界变化，必须经本计划及精确技术独立审查；不是默认无限窗口。
128MiB仍低于原1GiB采样RSS阈值，其他896MiB不是保证可用空间，也不是硬内存证明。
保留每50ms采样/30ms响应、1GiB超限停止、600s CPU/phase、32FD、512MiB scratch、
16MiB worker输出、22个16MiB固定slot，以及全部deny-default/cleanup边界。
解析对象/manifest/native映射仍可能使RSS超限；届时停止，不提高总RSS阈值。
frame window必须等于已观察到的128MiB且不超过锁定上限；不接受更大或漂移窗口。

## Ownership and bounded sequence

唯一writer白名单：本计划、STATUS、plans/README；审查通过后
`feasibility/tf00/t2_t3_prebuilt_supplement_v8/` 的LOCKS.json、inspect_supplement.py、
tests/test_inspection.py；已审执行后该目录WHEEL_RECOVERY_RESULT.md与RESULT.md；
临时目录仅 `.t2t3-prebuilt-v8-*`。用户无关修改不动。

v8复用已审v7，锁128MiB bytes/expected frame；更新历史账目与负向边界测试。
保留256KiB流式probe：65,536旧值必须拒绝，128MiB上限必须返回exact数据。
技术与一次wheel派发审查通过后最多3 metadata GET+1 exact wheel GET+1 probe。
实际probe证据独立通过后，唯一assets先只取Python并完成窗口/解码/投影/native检查，
通过才获取CLI/protobuf。原始结果独立审查后才形成资格判断，不提升T2/T3 unknown。

## Network and budgets

沿用v7所有精确URL/版本/size/SHA/redirect规则：六metadata URL各最多一次，
四artifact URL各最多一次，不取sdist、不重试、不换镜像、禁proxy/credential。
历史工件12次GET/254,625,290 bytes、metadata5,812,584 bytes；源码研究2次GET/
56,808 bytes单列。本轮仍120MiB transfer/32MiB metadata，累计cap为380,454,410/
39,367,016 bytes；OSV累计16次/16MiB，剩余最多15次，每响应2MiB/15s。
artifact各180s、metadata各15s、各阶段600s。当前仅写v8技术文件，尚无执行receipt。

## Validation and review

git diff --check、白名单/格式/旧摘要、离线验证、继承53tests及128MiB等值/超限/
期望窗口漂移回归，保留Python失败阻断CLI/protobuf GET与双进程组清理测试。
安全/资源变更由未参与编写者审查exact candidate；必要修正在同范围复审。
单元测试隔离与真实worker synthetic harness同v7，无实际下载包导入或联网。

## Non-goals

不修改Blueprint/Contract/Application/Module/TF00结论；不执行下载的Python/CLI/
protobuf/Temporal、不启动服务/listener、不push/PR/部署，不重试v7。

## Stop conditions

新输入漂移、window不等于128MiB、超预算、sandbox/RSS/cleanup异常、必要审查
未关闭、任何请求失败即停止受影响实际阶段。不能自动再扩大window/RSS或重复GET。

## Rollback

显式新修订，不重写历史；失败证据保留，只清理本任务证明拥有的临时目录。

## Deviation

v7已修复单位/API覆盖问题，但full archive实际窗口大于原意图上限；本计划显式
处理这一新增的实测资源需求，旧失败不改写。

## Remaining risk

RSS只有采样保障，完整归档扫描、原生静态检查、许可证和内嵌组件/advisory仍未完成。
128MiB窗口可接受不代表整体工具链资格、T2/T3或Blueprint已经通过。

## Technical candidate validation

v8三文件已创建，53项隔离/真实沙箱合成测试通过，默认offline验证通过；
128MiB等值、64MiB漂移及大于128MiB拒绝均有回归。历史输入原字节未改。
当前没有v8结果、quarantine/scratch或execution receipt；技术与一次wheel派发待独立审查。

## Reviewed wheel dispatch

精确v8技术及本计划限定的一次wheel派发独立审查=`0 blocker / 0 major / 0 minor`；
53项测试/默认offline复验通过。当前仅发行wheel许可，assets等待actual probe审查。

V8TechnicalReview=passed; CodeSHA256=b6586c0f2e55c153abe19b17256866fc2a47347a334a3d2776116bf3535ebc6a; LocksSHA256=f05575ee2f72dec76e13e4389e692a246e867c85ef0d59bb7888354adf7444ae; TestsSHA256=fe2d0fade16c49a9e3f43e4816a6250b4ab092c67e7fbecc94a0dee4c8955585; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480

V8WheelExecutionReview=consumed-and-revoked; CodeSHA256=b6586c0f2e55c153abe19b17256866fc2a47347a334a3d2776116bf3535ebc6a; LocksSHA256=f05575ee2f72dec76e13e4389e692a246e867c85ef0d59bb7888354adf7444ae; TestsSHA256=fe2d0fade16c49a9e3f43e4816a6250b4ab092c67e7fbecc94a0dee4c8955585; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480

## Actual v8 wheel result and proposed assets dispatch

唯一wheel调用成功，原始结果SHA-256=`d19cbd9cf0a93ab28d319591ca368b349f18fc05b3f9a89c6e264aa67ba04de1`。
实际cext/native/origin/canary与流式probe通过：262,144-byte明文，48-byte frame，
65,536参数负例拒绝、134,217,728参数返回exact明文length/SHA。
3metadata/1artifact请求成功，共251,322/640,560 bytes，无新advisory。
累计transfer=255,265,850、metadata=6,063,906，advisory仍1次/2bytes；源码56,808单列。
wheel按结果内identity保留在新quarantine，scratch缺失；wheel receipt消费撤销。
请求独立review actual wheel/probe与一次已计划assets：三metadata/三工件各一次，
先Python窗口等值/流解码/投影/native通过，才取CLI/protobuf；最多15个OSV POST。
其他限制不变，无下载程序/runtime执行；实际RESULT仍须审查。

## Reviewed assets dispatch

实际wheel/probe及本计划唯一assets派发独立审查=`0 blocker / 0 major / 0 minor`。
按已审Python优先顺序执行，禁止runtime，任何失败停止，最终RESULT需审查。

V8WheelEvidenceReview=passed; WheelSHA256=d19cbd9cf0a93ab28d319591ca368b349f18fc05b3f9a89c6e264aa67ba04de1

V8AssetsExecutionReview=consumed-and-revoked; CodeSHA256=b6586c0f2e55c153abe19b17256866fc2a47347a334a3d2776116bf3535ebc6a; LocksSHA256=f05575ee2f72dec76e13e4389e692a246e867c85ef0d59bb7888354adf7444ae; TestsSHA256=fe2d0fade16c49a9e3f43e4816a6250b4ab092c67e7fbecc94a0dee4c8955585; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480; WheelSHA256=d19cbd9cf0a93ab28d319591ca368b349f18fc05b3f9a89c6e264aa67ba04de1

## Actual archive scan stop

唯一assets调用在exact Python GET/size/SHA与128MiB窗口等值通过后开始扫描，
因`tar-duplicate`停止。原始RESULT SHA-256=
`94ccbb20fd6d265abf69bcd24411a89b49565b2bb0a4b34cf4366bbc5adbe9fd`。
3metadata/1artifact成功，共1,602,433/54,682,677 bytes；累计transfer309,948,527、
metadata7,666,339，无新advisory、CLI/protobuf GET或runtime。scratch/quarantine缺失，
assets receipt撤销。v8技术与原始两结果不变，不重试。
具体重复路径/type/内容未被记录，不能判断是否相同或冲突；后继只提议
[duplicate diagnosis](TF00_T2_T3_ARCHIVE_DUPLICATE_DIAGNOSIS.md)，不会自动允许重复。
