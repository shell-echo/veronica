# CT296 原投影完整内容与 DCD 数据 lineage 绑定

## 状态、目标与权威输入

`accepted / projection-source-content`。Root 唯一 writer，从已核 clean main 临时锁定
execution baseline 于会话。[CT295](CT295_CLASSIFICATION_CONTENT_BINDING.md) 已绑定完整
DCD/独立期望/完整 DHD v2/原 payload-OAD-consumer；DCD.source 仍未消费原投影 bytes。
本片把完整原投影、独立完整 source selection 与 DCD 的 source/数据 lineage 连接。

权威仍 [C1完整 accepted r34](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)：member04:28–57
定义投影的原 issuer、source identity/revision/Digest、适用 lineage 与 fail-closed；
104–117/470–478/565–570 定义 reader 授权链与 ordinary read 边界；member06:41–103
区分数据侧 lineage/owner 和 Handling actor/action/source，不能反向授权。
[OA-G23–30/31–36/53](contract_foundation/R34_OAD_DISPOSITION.md) 与
[完整 C2/C3 退出](contract_foundation/CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)不变。
r35/r36 与 Memory/Provider/approval-use owner/key 未获决定，不自行补定。

## 候选比较与 Scope

已核成熟 CommercialGrantContent/CommercialGrantStatusContent、native check/decode/
whole-content Ref 可直接复用；不重写原 schema、issuer/lineage、upstream-role 或 parser。
旧 commercial.bind/selection/joint 还承担 spawn authorization、query、源 cut 和 Grant/status
配对关系，不能伪造旧载体来接普通 read，也不能强令两个独立读取目标属于同一原 Grant。
选在 projection_classification_binding 扩充薄 source Adapter；不再增加另一组通用 wrapper，
不新增包、工具、SDK、服务、issuer/current/key、业务事实或通用 SourceContext。

新 source.bind 接原 CT295 的所有 raw，再接 source_raws/source_selection_raws 两个成对
集合。source body 只选上述两种 native 内容，按明确 kind 调固定 codec，不以 caller
encoding 选择 parser。独立 ProjectionContentSelection 含固定 encoding、expected_ref
及完整 expected_content；期望须独立供给，不能从收到 body 生成。expected_content 是
完整 canonical native payload 的字面选择，whole Ref 必须和 expected_ref 自洽；它不是
允许任意局部 gap 匹配另一份 body 的部分模板。实际 whole Ref/完整内容也必须匹配它。

解析全部 DHD 实际/独立期望中的已知 source（包括另一 coverage）以及 DCD 实际/期望
source；所有已知 exact source 都须有且只有一份 body/selection，不只处理 actual target。
不同 projection 可以来自独立原 Grant/status，不强造其配对；重复、缺失、多余 body 拒绝。
全输入同版本 Ref 冲突检查；相同原 issuer+immutable source identity/revision 的 payload
Digest 必须一致，复用旧原源 key 含义，但不套旧 spawn 配对逻辑。

native projection.lineage 与对应 DCD.request.lineage/完整独立期望比较。已知数据侧 lineage
或独立选择冲突拒绝，另一 gap 不遮冲突；DCD 的 gap 仍保留，不从 body 反填。原 projection
的 issuer_source 与 lineage.business_application 及 status 原 issuer 关系由成熟 codec 检查。
whole projection payload Digest 不能借 issuer_source/status_source.payload_digest、cut 或
若干字段 hash 代替。源内容本身有 gap 时继续保留，不把 observation/verification reason
或 freshness 等 Ref 当已认证/current 的事实。

## 必须保留的语义与 Non-goals

数据侧 `projection ↔ 独立source选择 ↔ DCD.lineage` 与 reader 侧 `OAD ↔ consumer ↔ actor/
context` 分别保持。作为 target 的投影不是 reader 的能力祖先；不移植旧 spawn 的 lineage
相等规则，不从 reader 推 data owner，也不宣称不同 Principal 的读取已合法。两套 scope
之间的实际访问适用性/原 predicate/read permission 仍未证。Conversation/Memory 的跨
Principal privacy 规则不能变成商业投影的通用许可。要新增此许可含义须回 Blueprint。

两种 native body 都没有独立 data owner/subject 字段，不据 issuer、writer、Ref 或同名
identity 推出它们。原 source→数据 owner/subject 的真实映射仍 open；原 BA payload/status
bytes、source authentication/current、registry/classifier policy、native evidence/原 predicate、
合法取得/独立选择、actual ordering/atomic use/effect 均未闭。保 CT295 全十类未证，不因
补了 source bytes 移除未证项。只普通投影内容，不是 OAD 自身 Handling/A-B；不增第二 OAD。

不改 Blueprint/C1、旧32表、16旧codec与6父实现/fixture pins、CT295 classification.py/
原46测试字节；仅追加 source selection schema 定义和自身 schema pin，不重标旧通过。
不发正式 Contract/Gate/Evidence，不称 C2/C3/C4 完成、producer 已认证或允许安装执行。
SDK/VM/crypto/commissioning/protected read/effect 保持关闭。

## 所有权与 15 路径白名单

Root 写 STATUS.md、plans/README.md、本计划；contract_foundation 下 SOURCE_CONTENT_BINDING.md、
CT296_REVIEW.md、ATOMIC_TRACE.md、C2_C3_COMPLETION_PATH.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；
projection_classification_binding 下 README.md、run.py、protocol.schema.json、source_binding.json、
新增 source.py、tests/test_source.py。原 classification.py/tests/test_classification.py 不改。
私有证据限 .checks/ct296-20261107，沿用唯一恢复 checkpoint；不写外部工程或 AGENTS。
适任 A/B 未参与作者，审精确 candidate；诊断不担终审。沿用显式 default/gpt-6-astra/high
请求，独立运行元数据不可见；只读文件/Git/收据，不写/联网/refs/作者代码测试/副作用/子代理。

## 验证、资源、停止与 Rollback

每 raw 最多64KiB；仍至多32对DCD，再加最多2对source，共74帧/4736KiB。先核集合/bytes
上界，再解析；原 CT295 子入口仍核自身70帧界。current/noGit 精确57文件导出跑本组件
新增 source 测试及原46项：追加 schema/自身 pin 和同一 launcher 影响此组件验证入口，
故集中覆盖组合后的相关 suite，不运行旧 capability/CT22/Environment/SDK/领域 suite。
工具沿用 CT281 admitted-tools，完整 manifest/r34 accepted 前后准入，依赖原 pins 保持。

正常/边界/拒绝覆盖：两投影/完整双 coverage、运输换序、完整 negative/unresolved、原
issuer/status 及全部 native 字段独立选择、whole vs BA/request/cut Digest、数据 lineage
漂移（含另一coverage）、DCD/原源 gap 不填及 known冲突+gap、同原source版本Digest冲突/
合法不同rev、缺失/多余/重复 body、wrong owner/type/revision、closed/canonical/Unicode/
资源边界；dataowner/subject 与 reader 无等同推断，replay 不刷新 current或读取许可。
预期来自原规范和独立固定 fixture，不从生产映射反造。

核15路径/新增链接/UTF8LF/AST/Git diff-show、原defs/代码/fixture/pins字节、8个当前组件
文件与无Git导出、测试范围与证据、独立双审必要finding关闭；随后发布/处理PR，核本地
与实际远端。无用途自有导出/生成器按清单清理，保必要证据、工具/预览和既有大制品。

错 scope/owner/数据与reader倒灌、借未来policy洗已知源冲突、伪造旧query/Grant祖先、
把无dataowner字段的SourceContext当源事实、schema/依赖漂移、必要finding未闭或外部
副作用未收敛时停受影响写入，先更新计划。Rollback 新显式提交，不改共享历史；未知
真实源/current/适用性仍 open，不靠有限计数或本地审查关闭全域目标。

## 验证与审查结果

当前及精确57文件无Git/无旧Blueprint导出各76项相关组合测试（原46+新source30）通过，
完整工具manifest与r34accepted前后准入。当前verbose中段由工具截断，exit0/总数/OK
保留；无Git完整verbose收据与两处8runtime字节相同共同覆盖最终suite，不为日志重跑。
15路径/16新增本地链接、UTF8LF/AST/Git检查通过；原schema defs/classification.py/
原46测试与6parentpins字节保持，launcher逻辑只变自身schema pin。

两路未参与实现的reviewer从原规范推场景后核精确candidate，各P1/P2/P3=0/0/0，
无必要finding；复用上述最终测试收据，不运行作者代码测试。仅有限C3内容边交付，
十类未证、dataowner/subject真实映射/实际源current及完整C2C3C4与安装执行边界保持。
