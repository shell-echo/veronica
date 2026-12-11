# CT317 r36 Scenario 精确选择与已知 claim 内容关系

## 状态、目标与权威输入

`accepted / r36-scenario-selection-content`。Root 唯一 writer，从干净 main
临时锁定 execution baseline 于会话；不依赖未合并的其它切片。目标是实际编码
一条有限 C3 内容边，不再只分派工作，不声称 Scenario source/use 全部完成。

输入为 [C1](contract_foundation/BLUEPRINT_INPUT_SCOPE.md) 选择的完整 accepted
[r36](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/README.md)、
[包外接受预期](contract_foundation/R36_BLUEPRINT_ACCEPTANCE.md)，member10:25–48、
64–99 与 S2–5/S15/S18，member01:39、216–223 和有效 BP05-001-R2。
机器测试前由已有版本 helper 严格核完整包、全部 effective ADR 与固定包外 tuple；
此验证只支持架构输入，不是 Scenario 真实来源信任。

## Scope、比较、Non-goals

比较：旧 CT46 head/revoke 与 r36 不符；CT281/282 的完整 native codec 锁 r34，
不改变 pin 或把旧 closure 冒 r36；标准库 dataclasses/精确等值/hashlib 足以编码
本片内容关系，不新增 JSON/wire 协议、parser、包、服务或通用 trust framework。
选择单独私有 typed Adapter；本片不创建正式 ContractManifest/inventory 或公共接口。

编码完整 Ref（type/issuer/space/namespace-owner/local-identity/revision/Digest）、
独立预选的完整 bytes、实际返回的完整 bytes、预选 logical issuance key 和有界已知
版本 claim 集合之间的关系。校验整个字节串 Digest，Ref/bytes 精确一致；相同版本
不能有不同 Digest；同一 logical identity 的不同版本允许共存，不能按版本大小择新。
logical key 只含 owning authority 与完整 logical identity，不含 revision/Digest。
显式缺失 required claim 返回 unresolved，已知冲突仍拒绝，unknown 不掩盖冲突。
已知 claim 集合不是全域 store，不建立“未见即不存在”。不发行/写库/补 claim。

正常内容匹配仍始终 unresolved，不能产生 authenticated/current/read/use/execution/
Witness/Gate 准入；重复比较只重得同一内容知识。输入结构和输出均使用不可变对象，
调用者不能把 source header 当真实角色。完整 bytes 是精确比较对象，本片不解析或
验证其 native Scenario/branch/coverage closure，合法获取和独立 expectation 必须另证。
不补时钟/window/current、注册事务/幂等/recovery、source wire/trust、普通读取/A-B/
actual/use；不允许通过该比较绕过这些关系。后继必须继续实际编码这些 C3，而非
用服务未部署或 unproven 清单代替必需规范。原 49 架构 case 不改标 executed。

## 所有权与白名单

12 tracked 路径：STATUS.md、plans/README.md、本计划；contract_foundation 下
R36_SCENARIO_SELECTION.md、CT317_REVIEW.md、SOURCE_INPUTS.md、ATOMIC_TRACE.md、
C2_C3_COMPLETION_PATH.md、CONTRACT_CLOSEOUT.md；spec/contract/source_inputs/
scenario_exact_selection/ 下 selection.py、README.md、tests/test_selection.py。
私有检查/收据只在 .checks/ct317-20261117/。不改 AGENTS、Blueprint、C1、旧32表、
旧 codec/schema/fixture/pins 或其它分支成果。没有新 runtime 或第三方依赖。

## 验证、独立双审与停止

在既有 host /usr/bin/python3 -I -S -B 下运行仅标准库的 repository 内容关系合成测试，
不启动受测领域/SDK/VM/密码软件，不使用缺失的 CT01 runtime 或其漂移环境，不下载。
这是本仓库结构/内容关系测试，不作 Application runtime 或 OS 隔离准入。测试不需要
第三方 parser；完整已接受 r36 的现有 helper 在执行前检查精确原 helper 字节及独立
tuple，再依原 strict accepted 协议验证。不得用 helper 替 Scenario source 建信任。

从原规范固定正常、拒绝、边界、unknown/replay：完整 exact Ref/bytes/whole hash，
每个 identity/issuer/type/版本/Digest/独立 key 维度替换、旧/大版本不 supersede、
同版本异内容（含另一已知 claim 与 claim 之间）、跨 logical 不误冲突、重复 claim/
缺 selected claim、unknown+known conflict、空/大/类型输入与 NFC/控制字符边界。
检查不可变结果/权限全 false，匹配与 replay 不升权。独立固定 bytes/摘要，不由生产
方法生成预期。当前及仅该组件的 no-Git 导出执行相同定向 suite；旧 suite 未变不重跑。
核实际路径、白名单、UTF8LF/AST/新增链接、git diff --check；不扩大为全量验证。

两名未参与实现者对精确 commit 分别独立语义/边界双审，先从原文推出预期；
default/gpt-6-astra/high/fork_turns=none，仅只读取证，不写/联网/改 refs/执行作者代码/
再委派。必要 finding 未闭、原输入漂移、并发 writer、新架构含义或原 runtime 误准入即停。

## 发布、Rollback与风险

检查/双审闭合后记录实际范围，提交推送、建 PR 并核本地/upstream/实际远端一致；
按当前约定最终人工亲自合并。Rollback 用新显式提交，不改共享历史。
只清本片自有无用途可再生产物，保必要证据。完整 C2/C3、剩余传递核查与 CT309
不由此完成；来源/current/合法读/独立信任/物理事务/OS/kernel/资源硬界及运行前置
未闭时，安装和真实执行保持关闭。当前无范围偏差；验证与审查结果见下。

## 已完成的定向检查

完整r36/60 effective ADR/独立包外tuple严格accepted核对通过。当前和仅三文件
no-Git组件各29项标准库合成内容测试通过；12路径/11本地链接目标、UTF8LF/AST/
Git检查通过。未用或修复缺失的旧CT01 runtime，未装包/下载/启动真实执行。
此为局部内容子关系，不是S1–S20或49架构case执行；精确candidate独立语义/边界双审各P1/P2/P3及blocker/major/minor=0/0/0，无必要finding。

独立审查未执行作者测试，也未直接读取私有收据；29+29/accepted输入核对
按作者提供运行证据处理，双审为原文→实现/断言的独立静态复核。显式配置已请求，
独立后端型号元数据不可见，不以请求值作证明。最终登记仅九Markdown同步状态，
三组件文件不变，复用已覆盖最终代码的测试与实质审查，不因提交/推送重跑。

最终登记语义复核指出一项minor：曾把“未直接读取收据”的原因写成视图未暴露，
但查询路径不足以证明该原因。现仅记录可证事实：审查者未直接读取，按作者提供
运行证据处理；不重跑测试，不猜测环境。实质代码/测试和已完成实质双审保持。

上述minor修正的两路精确增量复核均0/0/0，原minor关闭，无新增finding；
最终低风险关闭登记仅记已返回结论，提交者核两文件/未变代码/UTF8LF/Git。
