# TF00 T2/T3 archive duplicate diagnosis

## Status and scope

`blocked / parser-path-observation-invalid`。Owner 已授权继续完成剩余工作。
本切片不放行重复路径，不形成资格结论，只查清已锁full archive的实际重复条目。
先审查v8失败结果和本诊断范围，再创建并审查离线技术候选，不增加原两个宏观关口。

## Applicable inputs

根AGENTS、STATUS、plans索引、[128MiB envelope](TF00_T2_T3_PREBUILT_ARCHIVE_WINDOW_ENVELOPE.md)。
v8技术与wheel已审，原始RESULT SHA-256=
`94ccbb20fd6d265abf69bcd24411a89b49565b2bb0a4b34cf4366bbc5adbe9fd`，5,175 bytes。
Python exact size/SHA与128MiB window已通过，随后archive-scan-started报tar-duplicate。
路径/type/内容是否相同未记录，不能推断供应链受损，也不能直接允许重复。
v8及更早技术/原始结果保持原字节；Blueprint r24、TF00 v2、T2/T3 unknown不变。

## Approach and ownership

复用已审bounded tar reader增加独立只读audit模式；保持普通scan的重复拒绝。
相比替换整个parser，窄诊断不会引入另一套PAX/路径/预算行为。Python标准tarfile
可供合成fixture交叉比较，但不在真实worker中替换现有限制或解包到原路径。
Audit不写任意member、不提取native、不评估install projection或许可证合格性。
对每个重复记录canonical raw path、成员序号、kind/size/SHA或link target，比较两次
manifest identity是否一致；即便相同也只报告事实，不提升为可接受归档。
仍拒绝越界路径、危险type、超预算/截断；终态输出含不超过原16MiB的重复清单与
完整扫描计数，不能把非零重复计数写成资格通过。

唯一writer白名单：本计划、STATUS、plans/README；本计划review后新目录
`feasibility/tf00/t2_t3_prebuilt_duplicate_audit_v1/` 的LOCKS.json、inspect_supplement.py、
tests/test_inspection.py；已审执行后WHEEL_RECOVERY_RESULT.md与RESULT.md。
临时目录仅`.t2t3-duplicate-audit-v1-*`。无关用户修改保留。

## Bounded execution and budgets

技术+wheel派发先独立审查；wheel获取后只运行已审256KiB stream probe，结果审查
通过后才允许一次Python full audit。不取CLI/protobuf，不发新advisory、不运行下载程序。
沿用exact wheel/Python URL与所有host/tool/size/SHA/redirect锁，不换来源、不重试。
wheel仍3metadata+1artifact；audit只1个Python release metadata+1个Python artifact。
历史artifact14次GET/309,948,527 bytes、metadata7,666,339 bytes，源码研究2次/
56,808 bytes单列；本轮transfer仍120MiB、metadata32MiB，累计cap435,777,647与
41,220,771 bytes。每metadata15s/8MiB、每artifact180s、阶段600s。
窗口精确128MiB、1GiB sampled RSS/50ms/30ms、CPU/FD/scratch/output边界沿用v8；
不因为audit而扩展进程、网络、凭据或写路径权限。只读扫描完成也保持not-qualified。
成功/失败均清理本次quarantine与scratch，原始结果独立review后再决定后继修正。

## Validation and review

git diff --check、路径/格式/旧摘要；合成重复regular（相同/不同bytes）、directory、
symlink及type变化/路径别名矩阵，ordinary模式全部拒绝、audit只报告不接受；越界/危险
type/预算仍拒绝；无native写入与无CLI/protobuf/advisory请求回归。保留真实sandbox
worker/sampler与双进程组清理测试。安全变更及实际结果由未参与编写者独立审查。

## Non-goals

不允许重复归档进入工具链资格，不修改任何领域事实或T2/T3结论，不安装/运行
Python/CLI/protobuf/Temporal，不启动listener、不push/PR/部署、不重试v8。

## Stop conditions

锁漂移、越界/危险archive type、资源或output超限、sandbox/RSS/cleanup异常、
请求失败或必要review未闭合，停止受影响阶段；不自动提高上限或再取artifact。

## Rollback

新显式修订，不重写历史；失败证据保留，只清理本任务证明拥有的临时目录。

## Deviation

本次不猜测重复条目无害，先一次扫描收集其完整事实；这不是重复放行策略。

## Remaining risk

实际重复可能包含冲突或不支持格式，archive仍可能不合格；即便重复解释清楚，
完整native/许可证/组件安全评估和T2/T3实验仍未完成。RSS仍是采样而非硬限制。

## Independent plan review

v8失败原件与本计划独立审查=`0 blocker / 0 major / 0 minor`；允许创建离线技术候选。
尚无新wheel/assets执行receipt；只读诊断不形成工具链资格。

## Offline technical candidate

新目录三文件已创建；58项合成测试通过（55项外层deny-default sandbox，3项直接启动
production sandbox worker/sampler），默认offline验证、路径/格式与旧摘要检查通过。
Audit全流扫描仅输出重复identity与计数，无投影/metadata捕获/native提取；ordinary
scan仍拒绝重复。网络仅wheel四请求与Python两请求，禁止CLI/protobuf/advisory。
当前尚无实际请求、下载包import或execution receipt；请求独立审查technical及计划内唯一wheel派发。

## Reviewed wheel dispatch

精确technical与唯一wheel派发独立审查=`0 blocker / 0 major / 0 minor`；58测试、offline及旧摘要
复核通过。仅允许3锁定metadata、1exact wheel与沙箱内256KiB流式probe；assets尚未获许可。

AuditTechnicalReview=passed; CodeSHA256=39f6af85b452096f35e423a4506d4d3687abfb8bb46d3385e920b007ed5a361e; LocksSHA256=894758265f226ddcb34b50b65346dabfeb9c5bc41fe1b3e3ff7dadfaa2fc7932; TestsSHA256=9e98b3170a19c139be3b96ed68ffb2bb939f0bbe1df986b304693d84b81be857; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480

AuditWheelExecutionReview=consumed-and-revoked; CodeSHA256=39f6af85b452096f35e423a4506d4d3687abfb8bb46d3385e920b007ed5a361e; LocksSHA256=894758265f226ddcb34b50b65346dabfeb9c5bc41fe1b3e3ff7dadfaa2fc7932; TestsSHA256=9e98b3170a19c139be3b96ed68ffb2bb939f0bbe1df986b304693d84b81be857; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480

## Actual wheel and proposed audit dispatch

唯一wheel/probe成功，原始结果SHA-256=`9d4af10c32e49efa6f983f680529afe635749ab1a5266ddb12995ff47e15db35`，4696 bytes。
256KiB明文/48bytes frame，旧65,536参数拒绝、128MiB参数exact解码；native/origin/canary通过。
3metadata=251,322 bytes，wheel=640,560 bytes；累计transfer310,589,087、metadata7,917,661，
advisory仍1次/2bytes，source research单列56,808 bytes。scratch已删除；wheel按原始结果identity
保留在独立quarantine，wheel receipt已消费撤销。请求独立审查实际结果及一次Python-only audit派发：
1metadata、1exact Python artifact，128MiB窗口等值与全流只读重复扫描；无CLI/protobuf/advisory，
无native提取、projection或qualification。无assets receipt，最终RESULT仍须审查。

## Reviewed Python-only audit dispatch

actual wheel/probe原件与唯一Python-only audit派发独立审查=`0 blocker / 0 major / 0 minor`。
仅1metadata+1exact Python artifact及受限只读扫描；完成后原件需审查，不形成资格或runtime授权。

AuditWheelEvidenceReview=passed; WheelSHA256=9d4af10c32e49efa6f983f680529afe635749ab1a5266ddb12995ff47e15db35

AuditAssetsExecutionReview=consumed-and-revoked; CodeSHA256=39f6af85b452096f35e423a4506d4d3687abfb8bb46d3385e920b007ed5a361e; LocksSHA256=894758265f226ddcb34b50b65346dabfeb9c5bc41fe1b3e3ff7dadfaa2fc7932; TestsSHA256=9e98b3170a19c139be3b96ed68ffb2bb939f0bbe1df986b304693d84b81be857; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480; WheelSHA256=9d4af10c32e49efa6f983f680529afe635749ab1a5266ddb12995ff47e15db35

## Actual observation and discovered parser defect

只读scan完成，原始RESULT=`0598fc71e6995d56cd45227265ecb8900e69d993f2c715cf072f96f7aa404219`，
9,730 bytes；报告3659个member、245,913,600展开bytes及4个重复观察。
这些不是可信的真实重复结论：pax_parse保留bytes字段名，scan_tar却以str查path/linkpath/size，
导致PAX长路径被忽略。三项license的SHA在旧recovery中对应不同完整文件名，不能据此判定归档冲突。
1Python metadata=1,566,221bytes、1artifact=54,682,677bytes；累计transfer365,271,764、
metadata9,483,882，advisory仍1次/2bytes。scratch/quarantine均清理，receipt撤销。
没有native提取/projection/资格；旧技术与原始结果保持原字节。后继见
[PAX parser correction](TF00_T2_T3_PAX_PARSER_CORRECTION.md)，须修复并交叉验证后重新观察。
