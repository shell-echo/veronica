# CT162 两级Grant精确引用与原owner读取候选

## 状态、输入和所有权

`accepted / grant-source-read-baseline`。所有者在CT161完成、下一片进入Grant原生
内容/来源读取候选的建议后明确继续，授权有限实现、验证、独立双审、提交推送和
实际远端一致性核对。已按根AGENTS、STATUS、plans索引及CT161后继读取，branch/HEAD/
working/index/untracked核定，执行baseline仅锁在当前任务上下文。主会话唯一writer，
一名既有implementation代理只读核通用工具/导出闭包，两名未参与本片实施的既有
reviewer独立复核精确candidate，不再委派；沿用已确认的同preset观测边界。

唯一架构输入为C1完整accepted r30十五成员/六十有效ADR及其包外独立接受五元组，
见[完整选择](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。直接来源是同包member00
product lineage/FactVersionRef/actor规则，member01 Grant唯一owner/key行和writer排斥，
member04:154–187、191–200、226–284，完整ADR-BP03-001-R2及member11十二Grant边界要求。
CT161三表/说明和C1 A/B路由只作追溯/派发，不替原规范。原Environment代码/绑定及
工具只作可复用实现证据，旧r29语义不成为新接口输入，也不改标旧178通过。

## 已核缺口、范围和Non-goals

现有Environment loader硬锁r29，两Grant仍只保未解析source。r30已分配BP03唯一
issuer/history/current及Grant key，但尚无原生exact Ref/current-read协议。直接升级
Environment会同时涉及真实Grant内容、商业/actor/creation来源、原Handling/OAD及跨域
依赖，超出本片。先实现独立B03内部候选接口，保原Environment和旧表原字节。

本片只编码精确versioned Grant Ref和原owner current-read请求/观察候选：

- 两Grant type/authority/namespace、不可回收logical identity/revision/Digest分别校验；
  namespace采用本有限编码的BP03 logical-owner标签，不等于真实registry认证。
- Grant-domain key含完整BusinessApplication→ClientApplication→Tenant→Principal身份和
  exact WO identity，区别BP01 execution key。请求显式给目标slot/已存在Grant Ref、
  已知预期ancestor序列、独立tenant-principal reader/目的/correlation与消费请求Digest。
  WO无ancestor；Run至少列同WO Grant，后续Run ancestors按调用方原序保留、不得重排/
  重复/混target或冒root/parent真实性。只支持完整principal lineage的有限分支。
- 响应绑定完整独立请求Digest、exact key/原BP03 owner及请求的全部slot/Ref/顺序，
  分列自身typed committed-cut候选、逐Grant head知识、restrictions/gaps与read-access。
  不从响应生成预期；新head只在同logical Grant identity内比较，revision/Digest冲突
  不隐选winner。damaged/multiple/unknown缺head显式null，不以空值假造current。
- 创建前受保护source-read仍需自身合法权限/认证，不要求future BP01实例、committed
  binding或第二create OAD。本片只校验未认证报告与已声明请求/祖先，全部匹配仍
  unresolved并保真实来源/内容/完整祖先闭包/current/权限/跨owner时态等未证项。

有限结果由encode/decode/assess公开函数及离线runner实际消费，不增加真实service或
新的候选资产目录。完整immutable Grant内容与字段/收缩编码尚不在本片；Ref只引用
已有候选，不能mint、证明其内容、source闭包或发行/注册/不回收事实。typed cut标签
和token不是已验证proof、global snapshot、lease、one-use或fence。观察不能接管商业
issuer-current/BP01树/BP02 lifecycle/原policy；完整Grant body、source认证与consumer
验证须独立后继。case只运行本片绑定/拒绝/unknown接口，不运行CT161的320原用例、
真实Grant issuance/current事务、create/spawn、撤销竞态、Grant业务use或平台Gate。

不改Blueprint、C1/CT161三表、Environment、110旧候选、工具/依赖、AGENTS/模型/权限；
不做旧格式兼容wrapper/自动升级。Approval-use/Credential/Memory/Provider与C2/U2/C3
整体、C4–C7/Application均保持开放。新B03接口不假接旧r29 Environment；实际接入需
完整上游就绪后独立迁移，不能用本片匹配结果当业务许可。

## 方案、路径和验证

比较复用已准入jsonschema/RFC8785/严格JSON解析与自定义parser/crypto/current服务：
成熟库满足closed shape、canonical bytes与资源约束，直接复用identity_v1通用API和
lineage_v1 admitted bootstrap；仅补领域绑定判断。IAM/数据库/工作流/签名工具不能
分配原source authority，本片不选择其实现。无新包/SDK/服务/许可证或供应链变化；
原锁含CPython3.13.16、jsonschema4.26.0和RFC8785等，启动前后校验已准入字节。

十四白名单：STATUS.md、plans/README.md、本计划、plans/contract_foundation/下
CT162_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；spec/contract/source_inputs/
capability_grant/下README.md、run.py、source_binding.json、grant_read.py、protocol.schema.json、
tests/fixtures.py、tests/test_grant_read.py、tests/test_launcher.py。八新实质文件唯一
writer为主会话，六状态Markdown收口；scratch仅既有checks下ct162-20261027/。

验证：完整r30包按独立五元组接受消费；工具/通用代码sha前后核；标准路径/UTF-8/LF/
链接/无symlink、Git diff/show --check；精确Ref逐字段、key/lineage/reader/request/
ancestor/slot/head/cut/negative/unknown绑定、单故障、重复/错序/extra/同version异Digest、
非canonical/Unicode/资源边界、无future实例与无positive权限断言。实际测试runner在
当前及独立无Git/无旧包副本执行，最小闭包逐字核定；无新安装/网络或真实读源。
旧机器不受影响，不重跑其178测试/CT161320case；原r30接受反例仅在包字节不变范围
复用。受影响的接口/测试组合发生变化时按实际差异复验，不为状态文字全量重跑。

独立权威/架构及语义/测试双审精确实质candidate，必要finding零后冻结八实质文件，
只六状态页收口及最终精确双审。再非force推当前origin分支，核HEAD/tracking/
FETCH_HEAD/实际remote相等及0/0，关闭本片自有命令与SSH，不清理用户checks。

## 停止、Rollback、偏差与后继

必要字段/owner/key含义无原r30依据、把已声明祖先误当真实完整闭包、self proof/默认
许可/future execution循环、旧锁/工具漂移、外部副作用或必要finding未闭即停受影响
写入。输入/Scope/验证实变先更新计划；初次交付后最多两轮集中返修，仍阻塞保现场
等待所有者，不绕过review或静默缩验。回滚用新显式提交/独立计划，不重写共享历史。

初始无偏差。下一片再核完整Grant原生内容/来源cut与实际required祖先/外源关系，
然后显式r30消费接入；真实producer/reader/商业issuer-current/actor/proposal及BP01
创建认证、独立Handling/OAD/current/ordering/物理服务仍待完整Contract及Application。
本片接受仅有限未发行接口，不关闭C2/U2/C3、Conformance/Gate或生产成熟度。

## 实质候选前验证

交付前先修两个单故障夹具的Python引用别名，保原拒绝断言后38项通过。随后主会话
边界复核复现Digest/token正则尾换行被接受，新增两负例各失败；收紧Digest精确71
字符和token控制字符排除后，当前40/40、独立无Git/无旧包及Environment的28文件
副本40/40通过。此为交付前调试，不记初次失败为通过。两runner均实际验证完整
accepted r30/六十ADR与工具前后字节；全部自有命令结束。

当前40通过后只状态文字变化，未变code/schema/fixtures/README复用其结果；文档
路径/链接/措辞另核。84保留输入含两接受包、原Environment/工具/通用代码、原
二十份r29及CT161三份r30 CSV、C1/CT161来源页均保持，历史两块与独立信任保持。原31接受反例仅按
未变17包复用，旧178及CT161320原case未新跑。无Git导出逐字核28文件、无额外
文件/旧包/旧Environment。实质审查和交付边界见下节。

## 交付接受、偏差和后继

精确实质权威/架构与语义/实现/测试双审均0/0/0、接受，无必要finding；双方全程
只读且自有命令已结束。本片有限未发行接口已提交，八份实质文件按40/40当前及
无Git受测快照冻结，仅六份状态Markdown收口及最终精确双审，之后按授权非force
推送并核四ref相等/0:0。状态文字变化只补路径/链接/措辞和Git检查，未变运行输入
与测试结果按实际范围复用，不重跑旧178或CT161320场景。原31接受反例仅按未变
17包复用；84保留输入、28受测文件/完整r30与admitted工具前后检查保持。

偏差：交付前修复夹具共享引用及尾换行编码缺陷，并新增两反例，原拒绝断言未
弱化。实质候选首轮双审即接受，未用集中返修轮次；Scope/权威输入未变。只接受
Ref/current-read候选，完整immutable Grant内容/字段与收缩、真实required祖先/源闭包、
原owner issuer/reader/actor认证、商业issuer-current及BP01 proposal/创建、BP02/policy、
Handling/OAD和实际边界ordering仍未证。既有Environment未迁移，C2/U2/C3整体、
Approval-use/Credential/Memory/Provider、C4–C7及Application仍开放。下一有限片先核
完整Grant原生内容和原来源/祖先/creation-lineage绑定，再按完整精确r30独立接consumer；
不能因本candidate一致而省略真实权限/认证或将own-cut当跨owner提交证明。
