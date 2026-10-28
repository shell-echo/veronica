# TF00 T2/T3 PAX parser correction and static qualification

## Status and scope

`accepted / reviewed-static-inspection-assessment-open`。Owner已授权自主完成剩余工作；本切片修复已证实的
PAX字段类型错误，并恢复第1工具链资格关口的静态补证，不增加宏观步骤。
先索引本计划再写新technical；原始audit结果、本计划、修复技术与一次wheel派发合并独立审查，
审查通过前不进行实际GET/import；actual wheel review通过后才执行一次assets。

## Applicable inputs

根AGENTS、STATUS、plans索引；[duplicate diagnosis](TF00_T2_T3_ARCHIVE_DUPLICATE_DIAGNOSIS.md)、
[128MiB envelope](TF00_T2_T3_PREBUILT_ARCHIVE_WINDOW_ENVELOPE.md)、
[supplemental qualification](TF00_T2_T3_PREBUILT_SUPPLEMENTAL_QUALIFICATION.md)的静态资格要求。
Audit RESULT SHA-256=`0598fc71e6995d56cd45227265ecb8900e69d993f2c715cf072f96f7aa404219`，
其路径观察受parser缺陷影响，不能证明归档冲突。v8技术为复用输入；旧technical/results均保持原字节。
Blueprint r24、TF00 v2、runtime v2 locks保持不变，T2/T3仍unknown，工具链not-qualified。

## Approach and alternatives

根因：pax_parse把key保留为bytes，scan_tar用str读取path/linkpath/size，扩展头被静默忽略。
新candidate把已验证key统一decode为ASCII，并以合成长路径、linkpath和size/PAX攻击fixture验证。
Python标准tarfile作为同fixture的只读语义对照，不在真实worker中替换bounded reader：完整替换
会改变扩展头分配、路径、类型、资源和沙箱边界；本次只修复精确类型错误且保留既有硬性拒绝。
PAX size仅接受与base header相等的冗余值，不新增真正size override支持；不一致fail closed。
真实扫描输出PAX extension/record/path/linkpath/size计数，并在projection检查前持久化扫描计数
和不超过20条差异样本，避免失败丢失诊断事实。
真实扫描继续拒绝canonical重复、危险type、路径逃逸、截断及资源超限；不允许重复、不截断路径。
修正后结果才可用于install projection；原始audit仅证明扫描过bytes，不能用于path/qualification。
保留现有归档/成员/内存/沙箱约束，恢复v8完整Python静态扫描、exact install projection、native
与许可证metadata收集；Python通过后才取CLI/protobuf并静态检查。仍不运行任何下载的目标工具。

## Ownership

唯一writer白名单：本计划、STATUS、plans/README；新目录
`feasibility/tf00/t2_t3_prebuilt_supplement_v9/` 的LOCKS.json、inspect_supplement.py、
tests/test_inspection.py、SOURCE_SCREEN.md，以及已审执行后的WHEEL_RECOVERY_RESULT.md、RESULT.md。
临时目录仅`.t2t3-prebuilt-v9-*`；本机main与无关修改不动。旧audit计划仅本次终态已记录，不再写技术。

## Execution, validation and review

沿用v8精确版本/URL/size/SHA、128MiB exact frame、1GiB sampled RSS/50ms/30ms、512MiB scratch、
600s phase/CPU、32FD、16MiB output与双进程组cleanup。wheel阶段3metadata+1wheel+256KiB stream probe；
actual wheel证据独立审查后才发assets许可。assets最多3metadata+Python/CLI/protobuf各1artifact；
Python优先，失败不取后两项；最多15次剩余OSV POST。无sdist、镜像替换、重试、runtime。
历史artifact16次/365,271,764 bytes、metadata9,483,882，source research2次/56,808bytes单列。
本轮额外transfer120MiB、metadata32MiB，累计cap491,100,884与43,038,314；OSV累计16次/16MiB，
每响应2MiB/15s；metadata各8MiB/15s、artifact各180s。失败终止并清理，原件独立审查后判断资格。
验证包括git diff --check、实际路径/格式/旧摘要、继承sandbox与cleanup测试；PAX path超过100bytes
共享前缀但完整path不同，PAX linkpath应用、size不一致拒绝、重复key/真正重复path、长路径逃逸
与扩展头预算；与stdlib tarfile只读解析比对。安全变更与实际结果均由未参与修改者审查精确提交。

## Non-goals

不放行真实重复、不变更Blueprint/Contract/Application/Module/TF00结论；不安装或运行目标
Python/CLI/protobuf/Temporal、不启动listener、不push/PR/部署；不把静态补证提升为T2/T3通过。

## Stop conditions

输入/来源漂移、PAX与标准语义不符、unsafe archive、projection mismatch、native/source/license/
security未闭合、资源/沙箱/cleanup异常、请求失败或必要review未闭合时停止受影响阶段。
不自动扩大预算或重复GET；失败保留原件和精确原因，下一动作据实更新计划。

## Rollback

新显式修订；不改旧候选或共享历史。只清理本任务证明拥有的临时目录。

## Deviation

此前PAX测试只覆盖大小/截断，未证明扩展path实际应用；本次补全语义交叉测试。
合并对计划与technical的执行前独立审查，减少无必要的中间派发，不跳过真实结果审查。

## Remaining risk

修复PAX不保证actual完整归档和旧install_only一致，也不保证许可证/native/security合格。
RSS仍为采样约束；工具链资格、真实T2/T3实验与BP05均未完成。

## Offline validation

新v9三文件已创建；59项测试通过（56项外层沙箱，3项production sandbox supervisor），
包含真正触发PAX的完整长路径、长linkpath、global/local优先级、equal size及size冲突；
与stdlib的path/type/size/SHA交叉比对通过。新增失败持久化计数与20条差异样本回归通过。
默认offline、旧输入摘要、路径与格式检查通过；暂无结果/quarantine/receipt/实际请求。
计划、旧audit原件与technical/唯一wheel派发待独立审查。

## Publisher transformation correction before dispatch

只读核对旧recovery显示无stdlib test，而full audit观察含test路径。发布方固定版本
[release.rs](https://raw.githubusercontent.com/astral-sh/python-build-standalone/20260901/src/release.rs)
的convert_to_install_only除路径改名前缀，还删除libpython静态库、PYTHON.json指定测试包及
固定测试extension shared_lib；旧纯prefix比较前提不完整。暂停派发并先修正本计划输入。
允许一次只读raw source GET（128KiB/15s，无redirect/proxy/import），只记录SHA、长度、
来源/许可及自包含转换规则到SOURCE_SCREEN；不执行或安装源码。该请求独立于artifact预算，
与先前source research分列；浏览器只读研究不声称已计量传输bytes。
新candidate按固定发布方转换规则生成内存manifest，所有保留项仍逐path/type/size/SHA或link
与旧install_only exact比较，不以“交集相同”放行；每个排除项须有明确规则和计数。
测试覆盖不允许排除的缺失/增加/内容变更、测试包前缀边界、测试扩展metadata及路径逃逸；
只允许在有效PYTHON.json identity和exact已锁full artifact下应用。排除元数据不形成领域权威。
同一v9尚未运行、未接受、未发行receipt，更新后交新exact commit独立审查；旧v8/audit不修改。

## Initial candidate review and measured source input

Initial exact review=`0 blocker / 1 major / 0 minor`；PAX-V9-R1-M1为发布方projection规则缺失。
PAX修复本身通过核对；无receipt或实际下载。source文本只读GET完成，30,407 bytes，
SHA-256=`f86793a63f077806d64697fdbd870abd31df2d918a39596c77127875bf8f5186`；
自包含规则见新namespace SOURCE_SCREEN.md并由LOCKS绑定。与旧56,808bytes源码研究分列。
当前修正该未接受candidate，计划输入/验证以本节及publisher transformation节为准。

## Corrected candidate validation

发布方转换规则已锁到LOCKS与SOURCE_SCREEN：9个固定测试扩展、exact stdlib path、
metadata测试包后代和libpython静态库规则；所有保留条目仍全量exact比较，排除项逐条带规则。
missing/malformed/duplicate/path escape与near-miss拒绝已测试。修正后61项测试通过
（58项外层sandbox及3项production sandbox supervisor）；offline、旧hash、格式/path/diff通过。
旧59项结果不替代本次61项验证。无新工件、receipt、scratch或quarantine。待新exact独立复审。

## Corrected independent review and wheel dispatch

Corrected exact review=`0 blocker / 0 major / 0 minor`，PAX-V9-R1-M1关闭；61tests/offline复核通过。
只发行一次3metadata+1wheel及沙箱stream/native probe；实际wheel结果review前不发行assets许可。

V9TechnicalReview=passed; CodeSHA256=44861bf5d018346c75df6a8bce519df0ec0d5c56184b2ae876393661c456ed29; LocksSHA256=79d24b844b1e3f389df1404cd8871d22d81f80871be0c78a1c559c501eb6e9bb; TestsSHA256=1b48ba5cc52dbd36c651666704b4bf9b2b97dfdab705f55c0907aaef0627636b; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480

V9WheelExecutionReview=consumed-and-revoked; CodeSHA256=44861bf5d018346c75df6a8bce519df0ec0d5c56184b2ae876393661c456ed29; LocksSHA256=79d24b844b1e3f389df1404cd8871d22d81f80871be0c78a1c559c501eb6e9bb; TestsSHA256=1b48ba5cc52dbd36c651666704b4bf9b2b97dfdab705f55c0907aaef0627636b; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480

## Actual wheel and proposed static assets dispatch

The one-shot wheel and native/stream probe succeeded. Raw result SHA-256 `ac240e25362472163164c8b4e6e11abbfdc4c749f8d5076db3e4b19a38afa15e`, 4922 bytes.
The 256KiB probe rejected 65,536 and decoded exactly with the 128MiB bound.
Three metadata requests used 251,322 bytes; the wheel used 640,560 bytes.
Lifetime transfer=365,912,324; metadata=9,735,204; advisory remains 1 request/2 bytes.
Source research 56,808 and 30,407 bytes remains separate. Scratch is absent; the wheel
is held by the raw result identity in quarantine. Wheel execution receipt is revoked.
Actual evidence and the planned assets dispatch await independent review: at most
three metadata and three artifacts, with Python PAX/projection/native checks before
CLI/protobuf fetches; at most 15 remaining OSV requests. No install/runtime/qualification.

## Reviewed static assets dispatch

Actual wheel evidence and the one-shot assets dispatch independently reviewed 0/0/0.
Python corrected PAX, publisher projection and native inspection must pass before
CLI/protobuf acquisition. The final raw result requires review; no runtime authority.

V9WheelEvidenceReview=passed; WheelSHA256=ac240e25362472163164c8b4e6e11abbfdc4c749f8d5076db3e4b19a38afa15e

V9AssetsExecutionReview=consumed-and-revoked; CodeSHA256=44861bf5d018346c75df6a8bce519df0ec0d5c56184b2ae876393661c456ed29; LocksSHA256=79d24b844b1e3f389df1404cd8871d22d81f80871be0c78a1c559c501eb6e9bb; TestsSHA256=1b48ba5cc52dbd36c651666704b4bf9b2b97dfdab705f55c0907aaef0627636b; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480; WheelSHA256=ac240e25362472163164c8b4e6e11abbfdc4c749f8d5076db3e4b19a38afa15e

## Actual static assets result

The one-shot assets invocation completed. Raw RESULT SHA-256
`f88157b856e2bfab013f16fff9e945790480f3d2b7be88331a3b5c7650578945`, 769,537 bytes.
Python: 3,659 members / 245,913,600 expanded bytes; 46 PAX path overrides applied.
Publisher exclusions: 1,659 test-package members, 6 test extensions, 2 static libraries.
The remaining 1,662 entries exactly match the old install-only manifest, with zero differences.
CLI 2-entry and protobuf 63-entry projections also match; 11/1/1 native inspections passed.
All 3 artifacts and 3 metadata succeeded. Protobuf OSV returned no IDs; this is not proof of safety.
Go inventory contains 219 modules and remains not-closed because the old per-package request
budget cannot cover it; Python embedded component versions and human license/source review
also remain open. No target runtime was executed, and qualification remains not-qualified.
Lifetime transfer=464,246,754; metadata=11,337,637; advisory=2 requests/4 bytes.
Source research remains 56,808 plus 30,407 bytes, separately accounted.
Scratch/quarantine are absent; assets receipt is consumed and revoked. No retry.
Raw result awaits independent review. The next indexed slice is
[component and license assessment](TF00_T2_T3_COMPONENT_LICENSE_ASSESSMENT.md), consuming
these records without fetching the same executable artifacts again.

## Static result review

Independent raw v9 result review found no blocker/major/minor. Transport, corrected PAX, exact
projections, native checks, accounting and cleanup are accepted as static observations only.
Toolchain remains not-qualified pending the separately indexed component/license assessment.
