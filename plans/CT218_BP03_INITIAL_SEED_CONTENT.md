# CT218 BP03 初始 policy seed 与双 owner 内容绑定

## 状态、输入与现场

`accepted / bp03-initial-seed-content-subset`。开始前已核当前 branch/HEAD、
暂存/未暂存/未跟踪内容和权限，干净 execution baseline 仅锁在执行上下文。
沿用后续切片实现、双审、提交推送和 PR 处理授权；在现有初始 seed topic 上
增量交付并更新同一 PR，不复制上游提交或增加待合并分支，最终人工合并。
前 head 自动代码审查完成无 finding，安全仍运行，不把空计数当通过；若出现
适用 finding，先停受影响写入。最终自动审查状态和实际同步另外核对。

唯一架构输入是 [C1 完整 accepted r34](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
及[独立接受预期](contract_foundation/R34_BLUEPRINT_ACCEPTANCE.md)，15成员/60有效
ADR保持。按完整 member04:190–321、member01:138–148、member00既有actor分支、
member11:244–260及完整 ADR-BP03-001-R6 约束；[CT215追溯](contract_foundation/R34_INITIAL_INSTALLATION_TRACE.md)
只导航。[CT216](contract_foundation/COMMISSIONING_MANDATE_INPUT.md)与
[CT217](contract_foundation/LINEAGE_INITIAL_SEED_INPUT.md)说明已有内容边界，不供真实来源权威。

## 剩余缺口、Scope 与方案

Lineage 拟内容已 typed，BP03 payload仍仅作 bytes Digest；原producer、合法
认证/current、独立custody、真实Lineage提交结果及BP03 writer仍无可消费入口。
本片只补拟BP03内容及联合内容比较，不把拟Lineage payload当已提交结果。
核查限仓库已声明入口，不探测未知后台或私人凭据，不以工程授权制造委任。

BP03Seed私有封闭Schema复用原mandate定义，绑定 operation、mandate identity、
installation/state allocation/environment/Blueprint、BP03 writer边界、自身
claim/custody/idempotency/substep、initial_actor、exact initial_policy、全部
原sources/material/scope、原disclosures及实际Lineage payload Digest。来源列表
按原mandate顺序完整一致，两actor来源角色均须覆盖；已知未来policy或未发行
actor作为原source/material的直接循环拒绝，未知隐含关系仍不声明已证明。
政策action/scope为精确声明比较，不解释字符串为可执行权限或自动放宽。

单向关系为Lineage payload→BP03 payload→mandate；前者是bytes依赖方向，不是
授权或事实提交顺序。seed不含自身或完整mandate Digest；mandate另绑定两份
实际bytes。两个consumer各自提供完整独立expectation，联合比较同一原mandate
和两typed payload，保留每路mismatch与固定六项未证，结果不可truthy准入。
真实步骤仍须先有已提交current Lineage结果，不能由seed Digest填充。

| 可用方式 | 本片取舍 |
|---|---|
| 已锁jsonschema/JCS/有界parser及原ContentComparison/WriterComparison | 沿用原解析、闭字段、canonical、独立预期与未证结果；新Schema引用原defs |
| 另造Pydantic模型、parser或权限引擎 | 新依赖/重复能力且不补来源，不采用 |
| 复制Lineage编解码和shared字段比较 | 提取小型内部helper并让原35测试回归，owner专属语义各自保留 |
| 接入实际claim/store/provider或完整初始化 | 真实独立输入/准入仍缺，不在本有限片内模拟成功 |

无新增包、服务、协议、crypto或拓扑选择。只复用现有已锁实现；外部参考和
fixture不成为领域事实。不为历史格式保留冗余兼容分支，不改原两份Schema。

## Non-goals、所有权与白名单

不改Blueprint/接受record/C1/原32CSV/CT215/其它旧域；不发行新Kernel类型、
公开Port、业务grant/OAD、可用actor或平台Gate。没有来源/当前性认证、合法
披露准入、claim消费/恢复、local store/current/immutable result/Outbox/Audit
写入、closure/handoff或真实初始化。C2/U2/C3–C7/Application保持开放，原226
领域要求不因组件测试改标已执行。BP03 policy声明并非普通可执行read policy。

主会话唯一writer，亲自负责原文、架构、关键实现和整合；两名未参与本片
设计写入者按原文先列正常/边界/失败再只读审精确candidate，沿用已确认
配置及模型metadata观测限制，不递归、不改AGENTS/模型/权限。十份实质
（输入说明及九组件资产）双审后保持字节，六管理页收尾后再审最终组合。
仅写16路径，scratch只`.checks/ct218-20261102/`，fixture全为合成输入：

- `STATUS.md`
- `plans/README.md`
- `plans/CT218_BP03_INITIAL_SEED_CONTENT.md`
- `plans/contract_foundation/CT218_REVIEW.md`
- `plans/contract_foundation/BP03_INITIAL_SEED_INPUT.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `spec/contract/source_inputs/commissioning_mandate/README.md`
- `spec/contract/source_inputs/commissioning_mandate/run.py`
- `spec/contract/source_inputs/commissioning_mandate/source_binding.json`
- `spec/contract/source_inputs/commissioning_mandate/mandate.py`
- `spec/contract/source_inputs/commissioning_mandate/lineage_seed.py`
- `spec/contract/source_inputs/commissioning_mandate/tests/test_mandate.py`
- `spec/contract/source_inputs/commissioning_mandate/bp03_seed.py`
- `spec/contract/source_inputs/commissioning_mandate/bp03_seed.schema.json`
- `spec/contract/source_inputs/commissioning_mandate/tests/test_bp03_seed.py`

## 验证、停止、Rollback 与风险

先测双typed payload→两实际Digest→同mandate→两独立expectation关键链；再
覆盖逐字段缺项/错类型/未知权力旗标、重算外层Digest后的policy/actor/writer/
claim/substep/Lineage bytes串用，全部来源材料与disclosure缺/多/错序、已知
直接循环、跨consumer预期借用、过期/重放固定未证、parser预算及两路保留
mismatch。原35测试断言保留，三Schema在launcher前检查；预期据原文及独立
fixture，不从本次实现输出反推。实际source/current/claim/owner步骤不执行。

当前和仅r34包/组件/必要generic及lock的独立33文件无Git源导出运行完整相关
suite；原工具另按准入bytes只读供给，前后核工具、完整r34接受与受测输入。
实际破坏source selection、缺record及Lineage/BP03 Schema，均须在suite前拒绝。
核16实际路径、编码/链接/无软链、git diff/show --check、2520保护文件及32CSV；
旧两Schema/C1/上游/CT215/其它旧域保持。最终仅管理页变化时按影响复用证据，
不重跑无关suite/native，不把本地双审等同自动审查或平台验收。

实质及最终独立双审必要finding关闭后提交推送/更新PR；HEAD/upstream/实际
远端/PR head一致、0/0 clean且自有命令结束再交付，自动审查结果如实另报。
上游或工具漂移、需新增领域含义、未知输入被放权、范围扩大、必要finding
未闭或副作用不明即停受影响动作；实变Scope/输入/验证先更新计划。首次
交付后最多两轮集中返修，不换身份重置。Rollback用新明确提交/独立切片，
不重写共享历史或清用户工作。当前无偏差，真实供给/current与初始化仍缺。

## 首审前实际验证

当前及独立33文件无Git源树各50项通过（原35保留并增强第三Schema metadata
检查，新15含逐字段/重算Digest/全source-material-disclosure/直接环/两路独立
预期及Lineage错误不能被BP03匹配掩盖）。工具和完整r34接受在前后验证通过，
33受测输入字节前后相同；工具制品由原准入位置只读供给，没有旧Blueprint或
旧领域语义参与。四份实际输入破坏：错选择记录Digest、缺AcceptanceRecord、
Lineage Schema与BP03 Schema漂移，均在suite前拒绝。

16路径/1,030本地文件链接/编码/Git及2520旧tracked保护通过，原32CSV/两Schema/
C1/CT215/上游与其它旧域保持。实质精确独立双审待完成，不预报accepted或
实际推送。原head自动代码/安全审查均已结束，代码无finding，安全计数未提供；
本次新candidate的自动审查另核。原输入/current/claim/owner写入均未证。

## 实质独立审查与当前交付

两位未参与本片设计写入者先据完整r34列正常/边界/失败，再审精确candidate；
P1/P2/P3及blocker/major/minor各0/0/0，无必要finding或集中返修。权威路独立
核原文/边界/测试证据及33受测哈希，另只读重现重算Digest后的错policy仍
mismatch、BP03匹配不能掩盖Lineage错绑。语义路亲自执行49项无写入定向测试，
另核完整r34接受/三Schema pin/原工具锁，通过；第50项临时目录测试及无Git
完整suite未由其重跑，只按主会话50+50/4证据记录。所有本次命令均已结束，
无共享/外部写入；实际调用型号metadata不可见，不冒称跨模型，无配置反证。

十实质保持已审字节，其余六页仅收尾状态/证据/导航，最终组合再精确双审。
受测33输入及2520保护/原32CSV/两Schema/C1/CT215/上游/其它旧域保持；共享
helper下原35断言保留，仅第三Schema metadata增强。50+50与4输入反例证据
按未变输入复用，不重跑无关suite/native。accepted仅有限声明内容交付，真实
source/current/合法披露/claim/owner admission/committed Lineage及policy/closure/
handoff均未证，C2/U2/C3–C7/Gate/Application及原226要求不退出。Git/PR状态
另核，人工合并，不把拟payload Digest或字节相同提升为授权或事实。
