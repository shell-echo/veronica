# CT217 Lineage 初始 seed 的 typed 内容与 mandate 绑定

## 状态、前置与权威输入

`accepted / lineage-initial-seed-content-subset`。已核 branch／HEAD／暂存、未暂存
与未跟踪内容，干净 execution baseline 仅锁在执行上下文。沿用 owner 的后续
阶段提交推送和 PR 处理授权；本安全边界采用独立 topic，不沿用仅 PR #25 的
临时 merge 例外，PR 最终人工合并。

唯一架构输入是 [C1 完整 accepted r34](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
及[独立接受预期](contract_foundation/R34_BLUEPRINT_ACCEPTANCE.md)，15 成员／60
有效 ADR 不改。重点 member00 身份／actor、member01:138–148 原 writer／局部
提交、member04:190–255 外部委任／精确内容／claim／Lineage 第一步和完整
BP03-001-R6；member11:244–260 的场景和成熟度边界仍约束本片。
[CT215 追溯](contract_foundation/R34_INITIAL_INSTALLATION_TRACE.md)和
[CT216 输入核定](contract_foundation/COMMISSIONING_MANDATE_INPUT.md)仅作导航。

## 剩余缺口、Scope 与方案

CT216 已比较实际 seed 字节 Digest，但两份 payload 内部不透明；当前原
producer／合法认证／current／custody／实际 seed writer 仍无可消费入口。只
对 Lineage 的拟建立内容作 typed 校验和原 mandate 关系检查可达，真实 writer
admission 不可据此开启。核查限仓库声明入口，项目外材料保持 unknown，不
探测未知后台／私人凭据，不凭工程委托造外部 delegation。

新增闭合 LineageSeed 私有 Schema／编解码与比较，复用 mandate 内容比较器，
验证 operation 固定为拟建立初始 service actor、Lineage writer 边界、mandate
identity、installation/allocation/environment/Blueprint、原 claim/custody/
idempotency/Lineage 子步、initial_actor 及其 namespace/authentication source。
所需两个角色的 source/material 声明必须从 mandate.sources 选取完整闭包，
按其声明次序精确一致；不能遗漏其绑定、附带无关 source 或以 BP03 子步借权。
这只是本有限私有内容 profile，不定义实际 claim key、认证机制或全域依赖图。

单向绑定避免自引用：mandate 绑定 seed 的实际 bytes Digest；seed 只引用原
mandate identity/revision 与共享精确声明，不嵌含完整 mandate Digest 或自身
Digest。仍显式提供每 writer 独立 expectation，由 CT216 比较完整 mandate 和
两实际 payload bytes，不能用 seed 自选预期、未来 BP03 policy/OAD 或内容相等
替当前合法原输入。来源/current未知时所有结果继续固定未证，不产生授权／
claim receipt／可用身份。只检查拟 Lineage 内容，不证明 BP03 payload 语义。

| 候选方式 | 本片决定 |
|---|---|
| 原已锁 jsonschema/JCS/CT01 有界 parser 与 CT216 ContentComparison | 复用其解析、闭字段、canonical bytes、独立预期／Digest／窗口、未证结果和工具检查；新 Schema 用 registry 引用原 defs，不复制字段模型 |
| 新 Pydantic model 或独立 parser/授权引擎 | 需新依赖或重复通用能力，仍不补原来源；已有机制满足，不采用 |
| 原型 claim/store/provider 或先做完整双 owner 初始化 | 缺真实原材料／current／合法准入且扩大范围，不采用；本片不模拟来源成功 |

无新增包／服务／协议／crypto／拓扑选型；沿用 CT216 已核成熟方案比较与原锁。
源域含义取 r34，框架和 fixture 私有对象不成为平台事实。共用引用一致性检查
提取为组件内部 helper，保原23项业务／工具校验，不为历史格式添兼容分支。

## Non-goals、所有权与白名单

不修改 Blueprint／record、C1、原32 CSV、CT215 或旧域模型；原 mandate Schema
保持。新 seed 不是已发行身份／fact result，不提交 current、不消费 claim、不
写 owner store/Outbox/Audit，不处理实际 closure/handoff，不校验真实签名／
registry/current/合法披露。没有授权成功分支、provider 启动或真实初始化；
C2/U2/C3–C7／Gate/Application 均不退出。原226领域要求不据本 suite升为执行。

主会话唯一 writer，负责原文、设计、关键实现和整合验收。两名未参与设计
写入者先据原目标／原文列正常、边界、失败，再只读审精确 candidate Commit；
沿用已确认配置及元数据观测限制，不递归、不改AGENTS／模型／权限。
九实质（说明和八组件资产）审过后保持字节，六管理／导航收尾后再审组合。
只写以下15路径，scratch 仅 `.checks/ct217-20261102/`，只使用合成 fixtures：

- `STATUS.md`
- `plans/README.md`
- `plans/CT217_LINEAGE_INITIAL_SEED_CONTENT.md`
- `plans/contract_foundation/CT217_REVIEW.md`
- `plans/contract_foundation/LINEAGE_INITIAL_SEED_INPUT.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `spec/contract/source_inputs/commissioning_mandate/README.md`
- `spec/contract/source_inputs/commissioning_mandate/run.py`
- `spec/contract/source_inputs/commissioning_mandate/source_binding.json`
- `spec/contract/source_inputs/commissioning_mandate/mandate.py`
- `spec/contract/source_inputs/commissioning_mandate/lineage_seed.py`
- `spec/contract/source_inputs/commissioning_mandate/lineage_seed.schema.json`
- `spec/contract/source_inputs/commissioning_mandate/tests/test_mandate.py`
- `spec/contract/source_inputs/commissioning_mandate/tests/test_lineage_seed.py`

## 验证、停止与 Rollback

核15实际路径、编码／无软链／本地链接／git diff/show --check、所有其它
tracked 字节保护，特别原32CSV/C1/CT215/全部上游及旧模块。当前及独立仅
r34新包／组件／必要generic与lock的无Git/旧包源导出运行相关全部suite；
原工具另按已准入 bytes 供给，前后核其与完整r34接受输入，记录受测字节。

先验证完整 typed seed→实际 bytes Digest→独立 mandate expectation→Lineage
字段／source/material 闭包这一关键链，再做逐字段缺／错类型、跨安装/owner/
actor/claim/子步/来源/材料/范围、缺／多／错序闭包、假定原委任合法仍有语义串用、
改变seed并重算Digest仍被语义比较拒绝，以及自引用Digest／BP03 policy/OAD/
授权旗标未知字段拒绝。原23测试保持等价或更强，新增Schema漂移要在launcher
检查中拒绝。声明 namespace/来源/同名子步不证明真实合法权或一用；匹配和
重放都保未证，结果不可 truthy admission。异常／过期及共享generic回归都核。

期待来自原文／独立fixture，不从实现输出来反推。测试不运行实际producer、
服务或原226领域case，不重跑无影响旧suite/native。必要 finding关闭、实质
和最终双审后提交推送／建更新PR，核HEAD/upstream/实际远端/PR head一致、
0/0 clean及自有命令结束；PR人工合并，自动审查状态另核，不提前报告通过。

上游／工具锁漂移、规范不足却需新owner/类型/作用、输入循环、来源或current
unknown被放权、白名单／scope扩大、必要审查未闭或副作用不明即停受影响
动作；实变Scope/输入/验证先改计划。首次交付后最多两轮集中返修，不以
新身份重置。Rollback用新明确提交／独立切片，不改不可变包或共享历史，不
清用户工作。当前无偏差；真实原输入、合法准入、claim连续性仍是后继前置。

## 首审前验证范围

当前树与独立30文件源导出（仅r34包17、新组件9、generic源码3与原工具lock）
各35组件测试通过，原23保留并加强两Schema pin，新增12项含字段子场景、
重算外层Digest仍内部串用、直接声明闭包与已知环、消费方/子步借用、所有
未证事项保持。30受测输入前后不变，工具与完整r34接受消费前后通过；无Git/
旧包/旧领域语义，工具制品按原准入只读供给。

三份真实输入破坏（错误接受预期、缺接受记录、新seed Schema漂移）均在
组件suite前拒绝。15实际路径/1,017本地文件链接/编码/Git/2,515旧tracked
字节保护通过，原32CSV/C1/CT215/上游与旧域保持；原mandate Schema未变。
这不是来源/当前性/claim或实际Lineage写入证明，也不执行原226领域要求。
当前精确实质双审待完成，不预报accepted、推送或PR结果。

## 实质独立审查与当前交付

两位未参与设计写入者先据完整r34列正常/边界/失败，再审精确candidate；
P1/P2/P3及blocker/major/minor各0/0/0，无必要finding或集中返修。权威路
独立核原文/边界/九实质/受测哈希，另只读复现正常仍6未证、错子步和缺
source不匹配。语义路亲自执行34项无写入定向测试及完整r34接受/两Schema
pin/原工具锁核验，通过；会建临时目录的第35项和无Git套件未由其重跑，
只按主会话已有35+35/3证据记录。两路命令均已结束，无共享/外部写入；
实际调用型号/档位metadata不可见，不冒称跨模型，未见有效配置反证。

九实质保持已审字节，其余六页仅收尾管理状态/验证/导航，最终组合再精确
复核。受测30输入与2515保护/原32CSV/C1/CT215/上游/其它旧模块保持；mandate
仅等价提取引用一致性helper，原23验证保留并加强metadata pin。35+35及3输入
破坏证据按未变输入复用，不重跑无关suite/native。accepted仅有限内容交付，
来源/current/合法披露/claim/Lineage admission/提交/identity issuance均未证，
BP03内部payload及C2/U2/C3–C7/Gate/Application不退出。实际Git/PR状态另核，
人工合并，不用内容比较结果改标真实trusted或平台成熟度。
