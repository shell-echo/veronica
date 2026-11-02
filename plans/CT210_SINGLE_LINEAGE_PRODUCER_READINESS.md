# CT210 单一 Lineage service-principal producer 输入核定

## 状态与实际前置

`accepted / single-lineage-input-assessment`。owner授权选单个原producer、核
真实输入/合法认证/治理授权/current供给、独立有限计划、验证双审和提交推送；
PR由人工合并。主会话已核分支/HEAD/三棵树，工作区干净，execution baseline
仅在任务上下文临时锁定。继续当前topic和PR，不改外部服务或凭据。

选定原producer责任边界为Lineage Authority：单一ClientApplication上下文中，
一个既有ClientApplicationServicePrincipal的canonical identity/parent/namespace/
mapping及current来源。只选择这个既有分支和事实边界，具体原source实例、
主体/服务及材料尚未提供，不编造identity或把本地数据库选作真实原issuer。
已询问可读资料位置，owner委托自行处理，未补充领域原材料。

## Scope、输入与有限交付

架构只取[C1完整accepted r33](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)及
[既有独立接受预期](contract_foundation/R33_BLUEPRINT_ACCEPTANCE.md)。核member00
canonical tuple/既有actor分支、member01 Lineage唯一writer、member04原producer/
四前置/五步/有限A/B及member11验收，完整有效BP03-001-R5；
[CT209追溯](contract_foundation/R33_ORIGINAL_PROVISIONING_TRACE.md)只作可反查导航。

交付一份producer专属核定：原事实/实际实例/credential verifier/Lineage原发行
合法路径/下游BP03 target供给授权/current/合法原读取各自分开，列实际可读
位置、缺口、CT209叶和恢复判据；给出已知入口到原供给的明确断点及下一次
可执行接入所需最小材料。旧[映射组件评估](contract_foundation/SERVICE_ACCOUNT_MAPPING.md)
和[原输入前置](contract_foundation/ROOT_SOURCE_PREREQUISITES.md)仅供现有能力反查，
旧r31不是新架构输入。核selected组件源码/私有编码/launcher及旧临时provider
探针，不加载旧组件作为r33当前实现。

实际检查发现MappingStorage构造只在其测试，read_current无外部consumer；
launcher仅离线suite。仓库配置文件名/相关环境键名检查未找到该producer的
可依赖原配置，发现项是旧metadata/fixture；不读秘密值，不探测未知后台。
这一“未找到”仅限本片明确范围，项目外资料/部署保持unknown。

因此本片选择**单producer输入与合法获取路径核定**；实际producer接入因原
身份/来源/治理/current/合法读取缺失而blocked。核定可以完成，不将其称为
真实认证/治理/producer实现通过。先存根发行在本profile外：现有r33已分配此
producer，不需为本次核查创建新Blueprint/actor；若未来目标要求从零建根，
须另立架构路径，不从工程委托补领域权。

## Non-goals、方案与所有权

不写Blueprint/接受记录/C1/CT209四实质或29CSV、不迁旧r31组件锁，不写任何
spec/contract/tools或新增runtime/Schema/包装器/服务/证书/密钥。不运行native/
provider/Lineage服务，不发送凭据、发现新issuer或初始化所谓真实根。

复用现有MappingStore的局部SQL/JCS/current语义和已验证provider认证机制作
能力边界对照；它们不能补原source实例/权威。比较直接填fixture/自签材料、
新增reported admission helper和取得原合法输入：前两者仍无独立来源/当前性，
后者才使真实接入可验证。复用既有受治理认证/传输框架方向，不新选版本或
自写安全框架；任何后继具体选型/依赖/Adapter按独立计划治理。

主会话唯一writer，直接负责选择、原权威核对、实际入口与最终验收；两位未
参与本片设计/写入者先据原目标/完整accepted r33列正常/边界/失败预期，再
独立只读审精确Commit，不递归。沿用已确认配置/观测限制，不改模型/权限/
AGENTS。一份实质核定双审通过后冻结，最终仅收尾其余九份状态/导航再审。

## 十条逐文件白名单

scratch仅`plans/contract_foundation/.checks/ct210-20261102/`，只写：

- `STATUS.md`
- `plans/README.md`
- `plans/CT210_SINGLE_LINEAGE_PRODUCER_READINESS.md`
- `plans/contract_foundation/CT210_REVIEW.md`
- `plans/contract_foundation/LINEAGE_PRODUCER_INPUT_READINESS.md`
- `plans/contract_foundation/ROOT_SOURCE_PREREQUISITES.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `plans/contract_foundation/OAD_SOURCE_AUTHORITY_GAPS.md`
- `plans/contract_foundation/SERVICE_ACCOUNT_MAPPING.md`

## 验证与验收

核十路径、UTF-8/LF/无symlink、本地链接及git diff/show --check；七份既有导航
除本片新增段外与起始内容逐字同。反查原producer/分支/原输入来源及CT209叶，
静态核constructor/read caller、launcher离线执行、私有返回值和真实供给断点；
缺源结论按已查范围表述，不从文件缺失推全局不存在。

对专属核定的实际文档行做缺失/错owner、provider/fixture替身份、root替原事实、
混合Lineage原发行与BP03 target授权、旧cut/回执替current、循环目标授权、
N/A/成熟度提升等内存变异拒绝；这是核定内容验证，不是真实治理/认证case。
当前及仅r33新包/必要核定内容的无Git/旧包树，按C1独立预期实际accepted消费
与同等内容检查通过；静态源码读取不运行仍锁r31的旧组件/launcher。

119保护输入、1,159 tracked Blueprint/Contract/tools、12受测、C1与CT209实质/
29CSV保持。原52+52局部组件、CT209的61+61/accepted及CT207/208证据仅按
未变范围复用，不重跑无关suite、native或真实服务。必要finding关闭后提交
推送，核HEAD/upstream/实际远端/PR head相同、0/0 clean，自有命令/传输关闭。

## 停止、Rollback、偏差与后继

真实输入缺失已停止受影响接入；本片核定/恢复要求继续。真实材料或运行范围
变更、原owner/治理路径不明、要求新根/新身份、输入循环、accepted输入漂移、
必要finding未关闭或越界即停止相应写入，先更新计划。首次交付后最多两轮
集中返修，不借新身份重置；超限保留现场等待决定。Rollback用新明确提交或
独立索引切片，不改共享历史、不清理用户工作。

当前无新增偏差；所有missing/unknown保留。后继先取得该producer可独立验证
的原输入，明确具体实例/合法reader/原治理/current和清理边界后再立有限C3
实施片；不重复全域追溯或仅增加reported层。核定完成不关闭C2/U2/C3–C7、
Contract Gate或Application，也不替代原根/真实服务/产品验收。

## 当前核验

专属核定形成13个输入维度；实际入口以AST/源码/私有schema/原锁及caller检查
反查。当前与独立仅r33新包/必要核定和静态组件副本的无Git/旧包树，各26个
实际文档行变异被拒绝，两树C1独立预期accepted消费通过。没有执行旧组件/
provider或领域case，旧52+52/CT209等只复用未变范围。十路径/1,063本地链接/
编码/Git、119保护/1,159 tracked Blueprint/Contract/tools/12受测和29CSV保持
均核对通过；七既有导航除CT210新增段外与起始内容逐字相同。两路精确独立
审查P1/P2/P3及blocker/major/minor均0/0/0，集中返修0轮。实质核定冻结，有限
输入核定交付accepted，真实接入仍blocked；最终九份状态/导航组合精确复核
与实际Git同步分别核对，不提前移用本次结论。
