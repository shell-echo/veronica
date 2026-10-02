# TF00 T2/T3 Zstandard window correction

## Status, scope and ownership

`blocked / reviewed-128mib-window-terminal`。Owner 已授权连续处理剩余工作。
本切片只修复 v6 已实测的 archive window 拒绝，不增加原两个宏观关口。
唯一 writer 白名单：本计划、STATUS、plans/README，以及
`feasibility/tf00/t2_t3_prebuilt_supplement_v7/` 的 LOCKS.json、inspect_supplement.py、
tests/test_inspection.py，后续 WHEEL_RECOVERY_RESULT.md、RESULT.md；临时目录
仅 `.t2t3-prebuilt-v7-*`。v6 及更早技术/结果保留原字节。无关修改不动。
写入期间只允许合成离线测试；真实请求/import 须精确技术与派发独立审查通过。

## Applicable inputs and diagnosis

根 AGENTS、STATUS、计划索引；[v6 recovery](TF00_T2_T3_PREBUILT_DECODE_DIAGNOSTIC_RECOVERY_V6.md)
及其 code/lock/tests、两结果、DIAGNOSTIC_RESULT，全部在新锁内逐项绑定。
r24、TF00 v2、runtime v2 的领域事实和 T2/T3 unknown 不变。
v6 成功 import 后，在 archive 第一次流式 read 收到窗口内存拒绝，已清理。
已锁官方 c-ext/decompressor.c 显示 max_window_size 原值直接传给
ZSTD_DCtx_setMaxWindowSize，没有 KiB 转换。源码诊断2/2 GET共56,808 bytes，
没有执行源码。参数作为 bytes 使用的修正必须由 exact wheel 实验再次证实，
不能仅凭错误文本推断 archive 需要扩大资源预算。

## Correction and bounded sequence

1. 复用已审标准库 supervisor/解析器；不引入新依赖。锁改为明确的
   zstd_window_bytes=67,108,864（64 MiB），保留原 RSS 1 GiB/50ms、scratch
   512 MiB、CPU/FD/时间/输出预算。不是解除或提高原来意图中的64MiB窗口限制。
2. 真实 wheel probe 除原身份/origin验证外，加入固定256KiB明文的流式回归：
   frame window须为256KiB，以旧参数65,536流读必须因窗口限制拒绝；以修正参数
   67,108,864必须返回exact明文长度/hash。使用流式API，不能用单次decompress替代。
   保持压缩输入、输出、plain和内存边界；失败不允许获取大资产。
3. probe 证据独立审查后才派发唯一 assets。先只获取Python full并验证解码、
   归档frame window <=64MiB；成功后才获取CLI和protobuf。仍不运行下载的程序。
4. 原始静态结果独立审查后完成资格评估；实际前置未通过则保留blocked。

## Network and budgets

所有版本、精确URL/size/SHA、host/tool与redirect规则沿用v6锁；6个metadata URL
各最多1次GET，wheel及三个assets URL各最多1次工件GET；不取sdist、不重试。
wheel阶段只允许前三metadata+wheel+上述一次probe；assets须后续独立证据/派发审查。
v3+v5+v6工件已用199,302,053 bytes（10次GET）、metadata已用3,958,829 bytes；
两次源码诊断56,808 bytes单列。新一轮仍仅120MiB transfer/32MiB metadata，因此
代码累计cap分别325,131,173与37,513,261 bytes。OSV仍最多新增15次POST、
累计16次/16MiB；每响应2MiB/15s。每工件180s、每阶段600s，无proxy/credential。
当前无任何v7执行receipt；计划技术及限定wheel派发必须先独立审查。

## Validation and review

git diff --check、真实路径/格式/旧摘要、默认offline验证、继承隔离测试及新增
window单位、超窗、流式负例、Python先于其他GET的顺序回归。单元测试在OS沙箱；
真实worker合成测试沿用v6独立supervisor，worker/sampler各用生产deny-default沙箱。
安全/可靠性修改由未参与编写者审查exact candidate；修正也须复审。

## Non-goals

不修改Blueprint/Contract/Application/Module/TF00 disposition，不安装或运行
Python/CLI/protobuf/Temporal，不启动listener，不push/PR/部署，不重试v6。

## Stop conditions

输入/host漂移、超窗或预算、sandbox/RSS/清理异常、请求失败、必要审查未闭合时
停止受影响实际阶段。不得因大窗口错误自动提高64MiB上限；无隐含第二次GET。
当前授权内可做离线修正，但真实副作用范围变化必须先更新计划并复审。

## Rollback

新显式修订回滚，不重写历史；失败结果保留，删除仅限本任务已证明拥有的临时目录。

## Deviation

v6最小17-byte单次解码探针不能覆盖大窗口流式API；v7补足这一缺口并提前检查Python。
旧失败仍真实保留；不把v7实验结果回填为v5/v6成功。

## Remaining risk

实际archive window及全归档扫描尚未确认；许可证、内嵌依赖/advisory资格仍可能不闭合。
RSS仍是采样监测，静态检查不是T2/T3运行证据，也不保证Blueprint完成。

## Current validation

53项测试通过（50项隔离单元测试、3项真实沙箱合成worker/sampler测试），
默认offline验证通过；window bytes/stream API、超窗拒绝、Python失败阻止后续GET
均有回归。现无v7结果、临时目录、执行receipt或实际请求；需独立技术与wheel派发审查。

## Reviewed wheel dispatch

独立技术及本计划的一次wheel派发审查=`0 blocker / 0 major / 0 minor`。
53项测试及offline复验通过。只发行以下精确许可，assets仍须实际probe证据审查。

V7TechnicalReview=passed; CodeSHA256=87189ccaae0898e167838242a8c660a6ddc6e31d91fcbf36c9841e6cf0e29748; LocksSHA256=8f2eb93429601e549864386f488932d5a3a010af0d77b505155c4a46c25238de; TestsSHA256=43db94dac87fd4f1aeaf389bf9b9fe0ebf007156aa03a78e3c0ad44ed6271da1; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480

V7WheelExecutionReview=consumed-and-revoked; CodeSHA256=87189ccaae0898e167838242a8c660a6ddc6e31d91fcbf36c9841e6cf0e29748; LocksSHA256=8f2eb93429601e549864386f488932d5a3a010af0d77b505155c4a46c25238de; TestsSHA256=43db94dac87fd4f1aeaf389bf9b9fe0ebf007156aa03a78e3c0ad44ed6271da1; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480

## Actual streaming probe and proposed assets dispatch

唯一wheel/probe成功：原始WHEEL_RECOVERY_RESULT SHA-256=`e11d0dff4436a99a355640858af84c2c36728bb11dca3bb0afc9716be7a81688`。
3 metadata GET/251,322 bytes、1 wheel GET/640,560 bytes均成功，未发advisory。
实际exact cext 0.25.0 对262,144-byte frame，65,536窗口流读拒绝，67,108,864窗口
流读返回正确length/SHA；证实旧值不代表预期64MiB。该结果只证明API边界，不假称
full archive已成功，也不证明旧v5执行到了相同阶段。累计transfer=199,942,613，
metadata=4,210,151，advisory仍1次/2bytes。源码研究56,808 bytes单列。
wheel receipt已撤销，quarantine按原始结果身份保留，scratch缺失。

提请独立审查实际wheel/probe证据与唯一assets派发：保持已审三metadata/三工件
每URL最多一次、15个OSV POST上限；先Python full解码/投影/native检查通过才
取CLI/protobuf。只做静态检查，不运行下载的程序/Temporal。实际RESULT仍须独立审查。

## Reviewed assets dispatch

实际wheel/probe证据与一次assets派发独立审查均=`0 blocker / 0 major / 0 minor`。
唯一调用保持上述Python优先顺序与所有限制，最终结果仍须审查。

V7WheelEvidenceReview=passed; WheelSHA256=e11d0dff4436a99a355640858af84c2c36728bb11dca3bb0afc9716be7a81688

V7AssetsExecutionReview=consumed-and-revoked; CodeSHA256=87189ccaae0898e167838242a8c660a6ddc6e31d91fcbf36c9841e6cf0e29748; LocksSHA256=8f2eb93429601e549864386f488932d5a3a010af0d77b505155c4a46c25238de; TestsSHA256=43db94dac87fd4f1aeaf389bf9b9fe0ebf007156aa03a78e3c0ad44ed6271da1; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480; WheelSHA256=e11d0dff4436a99a355640858af84c2c36728bb11dca3bb0afc9716be7a81688

## Actual full archive window failure

唯一assets调用在exact Python GET/size/SHA成功后，以明确`archive-window-exceeds-64mib`
停止；真实frame window=134,217,728 bytes。未流读full archive，未获取CLI/protobuf，
没有新advisory/安装/runtime。3metadata/1artifact请求成功，共1,602,433/54,682,677 bytes。
累计transfer=254,625,290、metadata=5,812,584；scratch/quarantine已缺失，receipt撤销。
原始RESULT SHA-256=`fa2b54f9912c35398896a892d854a0c08d2166d980138d7ddc7f3bc0068ad756`。
v7技术与两结果保持原字节，不重试。后继只提议显式
[128MiB resource envelope](TF00_T2_T3_PREBUILT_ARCHIVE_WINDOW_ENVELOPE.md)，须审查后才写技术候选。

原始失败结果及后继128MiB计划独立审查均=`0 blocker / 0 major / 0 minor`。
v7已终态收口；后继仅获得离线技术写入范围，不继承v7执行receipt。
