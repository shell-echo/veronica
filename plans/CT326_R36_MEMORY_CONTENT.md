# CT326 r36 Memory 原生内容、完整选择与有序 cut

## Scope、阶段与所有权

`in_progress / r36-memory-content`。主会话唯一writer，已accepted CT325内容树上的
独立分支；execution baseline临时锁于会话，不声称main已消费。目标是CT313所列
MM-W01–12/30–34与事务前置内容的有限C3：两概念独立typed完整内容、canonical bytes/
integrity、record原source/provenance/representation、cut有序全record闭包，完整独立
expected bytes/Ref及allocation+identity key比较。输出永远unresolved/不可usable；
内容关系不能补出真实源、current或合法读取。全域C2/C3继续，M1–M7不标已执行。

## 适用权威输入与预期

领域唯一输入[完整accepted r36](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)及
[独立接受预期](contract_foundation/R36_BLUEPRINT_ACCEPTANCE.md)，重点member01第26行、
member02 79–145及有效ADR-BP01-004-R2完整六维/两key/事务/新消费规则；member06保
原BP03数据owner/普通read边界。CT313 [当前Memory处置](contract_foundation/R36_MEMORY_DISPOSITION.md)
只分派已明要求。旧context_v1/r27与Context revision/r28保持原scope/锁，不当r36依据。

## 方案比较、设计与Non-goals

复用已准入CPython/jsonschema2020-12/referencing/RFC8785及严格bounded JSON codec；
不新增Ajv/Node生态或手写通用parser/JCS。独立memory_r36私有profile只把已明两概念
编码为有限声明，不发行公共wire/Contract/type或新authority。record是immutable version，
cut是自己独立immutable identity（无mutable head）；两key含exact Context allocation及
完整逻辑identity，不含payload Digest，不用record current冒外源current。完整refs的
issuer/namespace只是声明，source不因标签被认证。text/plain UTF8 material为本片有限
representation；原文内容不做trim/NFC规范化，结构identity另按精确NFC规则检查。

record保destination governing lineage、最大/本次declared subject-purpose-scope bounds、
完整原source ref/cut/lineage/representation和transformation reason/omission/uncertainty。
只核declared bounds不超max及有限字段一致性；创建固化/后继比较/新identity import还须
后继事务协议。cut保有序record refs、selection representation/loss/omission及exact consumer，
实际与独立expected双方都要完整canonical record闭包；不接受projection代root或缺成员。
未知/未认证的lawful knowledge不能产usable cut，全部输出permission flags固定false。

不改原32CSV、C1、Blueprint、旧codec/锁/工具；不注册fact、不造current/head或claim
store，不编码或验证physical durability、absence/CAS/merge事务、idempotency/publication/
unknown commit恢复、source信任/机制/真实密码、BP03 predicates/普通合法read/每次use，
这些是后继强制C3而非Application豁免；无真实SDK/service/OS/资源/网络/安装执行。

## 白名单、验证与独立审查

tracked白名单：本计划、plans/README.md、STATUS.md；contract_foundation下
R36_MEMORY_CONTENT.md、CT326_REVIEW.md、C2_C3_COMPLETION_PATH.md；
spec/contract/source_inputs/memory_r36/下run.py、memory.py、memory.schema.json、
source_binding.json、README.md、tests/test_memory.py。私有证据仅.checks/ct326-20261118/。
外部/其它路径只读。复用CT319 admitted-tools exact视图，无下载/安装/旧漂移树清理。

先核launcher独立接受tuple/schema/helper/codec/bootstrap pin，使用-I -S -B和minimal env，
完整工具/accepted输入pre/post。从原要求构造正常/拒绝/边界：两kind/owner/identity/
allocation分离、完整Ref和key、重复/冲突/重排/缺多record、双方独立全内容、source ref/
cut/integrity/lineage/representation、payload非canonical/duplicate keys/数字/Unicode/
资源界、material原bytes/Digest/omission、bounds子集、历史重复无新许可及false flags。
current/必要文件无Git同输入，AST/schema/UTF8LF/路径/链接/git diff --check。旧无变化
suite只复用原证据，不扩为领域M1–M7或完整Contract闭包。

提交实质candidate后两位未参与设计/实现者先从原文推正常/边界/失败，再静态审精确
Commit。复用default/gpt-6-astra/high/fork_turns=none，只读、不写/执行作者supplier
代码测试/联网/改refs/再委派。实际backend metadata不可见如实说明；必要finding
全闭才accepted/push。最终Markdown仅登记有效结果并定向检查，不重复无变化suite。

## 停止、Rollback、偏差及剩余

输入/范围/验证实质变化先停并更新计划；工具漂移、并发写入、引用不精确、unknown
获许可、owner/key越界、必要finding或真实运行误提升时停受影响动作，保可审diff与
恢复条件。Rollback用新显式Commit不重写历史。用户授权commit/push/PR沿用；PR发布
渠道缺失如实记录，最终人工合并，禁止auto-merge。当前无偏差。全域父/传递C2、
强制C3和C4–C7、source/current/独立信任/合法read/物理事务/OS/kernel/资源/运行Gate
未闭，安装执行关闭。任务自有可再生无Git副本用后清理，保必要收据。
