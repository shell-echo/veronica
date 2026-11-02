# BP03 初始 policy seed 的拟内容与双 owner 比较边界

[CT218计划](../CT218_BP03_INITIAL_SEED_CONTENT.md)限定本片。唯一架构输入是
[C1完整accepted r34](BLUEPRINT_INPUT_SCOPE.md)及[独立接受预期](R34_BLUEPRINT_ACCEPTANCE.md)，
15成员/60有效ADR保持。[CT215追溯](R34_INITIAL_INSTALLATION_TRACE.md)只是导航。

## 实际可达范围与原责任

[原mandate输入](COMMISSIONING_MANDATE_INPUT.md)及[Lineage内容](LINEAGE_INITIAL_SEED_INPUT.md)
已可比较拟声明；BP03 seed原只比较opaque bytes Digest。原独立委任、合法
source/material/current、claim连续性、真实Lineage已提交结果和BP03准入/写入
仍缺可消费入口，真实初始化仍blocked。核查仅仓库已声明边界，未读取私人
凭据或探测未知后台，项目外是否已有材料未知。这里不创建替代根或认证成功。

[BP03私有codec](../../spec/contract/source_inputs/commissioning_mandate/bp03_seed.py)
和[Schema](../../spec/contract/source_inputs/commissioning_mandate/bp03_seed.schema.json)
只描述拟内容，与Lineage typed payload联合比较，不生成已提交policy/fact。

| r34原源 | 原owner及有限检查 | 仍未证明 |
|---|---|---|
| member04:199–216；BP03-001-R6 bounded profile | 外部原委任绑定同installation/allocation/environment/Blueprint及exact actor/policy/actions；完整独立mandate expectation保持 | 原issuer/designation/verifier来源及当前委任 |
| member01:138–148；member04:249–255 | BP03独占自身writer boundary、initial_policy target/actions及本claim子步，不能借Lineage子步或business grant | BP03实际admission/局部原子提交/current/发布义务 |
| member04:217–228、249–255 | 原source/material/scope与全部disclosures按mandate顺序精确一致；两个actor来源角色须有声明 | 原owner实际适用、Handling、合法披露及独立认证 |
| member04:241–255、289–295 | BP03拟内容绑定实际Lineage payload Digest；联合比较同时检查其Lineage内部字段与独立预期 | 真正committed/current Lineage result及实际先后关系 |
| member04:231–245、299–321 | 同claim/custody/idempotency，BP03仅自身named substep；重放/过期不变权 | 独立一用custody、状态连续性、恢复与不可重开 |
| member04:256–295；member11:244–260 | 每路固定保留六项未证，staged内容不成为普通eligibility或Gate | 两原owner写入/closure/handoff/Audit收敛及真实平台验收 |

## 私有内容与单向依赖

封闭BP03Seed以`veronica-initial-bp03-seed-content-jcs-v1`编码，operation固定
`establish_initial_management_policy`；绑定mandate identity/revision、installation、
state_allocation、environment、Blueprint、BP03 writer、claim custody/reference/
idempotency/自身substep、完整initial_actor/initial_policy、source_inputs、disclosures、
lineage_payload_digest。不嵌完整mandate或自身Digest，不含committed/current/
authorized/closure/OAD/Grant字段。全部缺项、额外字段和类型漂移拒绝。

mandate选择实际两seed bytes Digest；BP03 payload另绑定Lineage实际bytes，
Lineage payload不反向包含BP03或mandate Digest，避免内容hash固定点。policy
planned Ref是原mandate里的拟领域target声明，不被解释成seed传输bytes本身
的Digest或已发行结果。对象namespace、Ref/Digest一致和相同字节不证明原
owner曾合法发行，也不证明identity不可回收。不得仅凭seed跳过完整mandate。

BP03 source_inputs须等于**全部已声明**mandate.sources，顺序/material/scope
均保留，而非只选Lineage两个角色；disclosures同样完整精确一致。两个actor
来源角色须在source条目覆盖。已知未来policy Ref或未发行actor identity作为
直接source/material时报告循环。相同来源可列多个材料，不遗漏其中绑定；
这不是所有实际隐含来源、适用谓词、披露和current路径的完整闭包证明。

操作/action/scope、representation及声明角色只是精确typed声明，不是可执行
权限语言；任意标签内容匹配不产生业务或管理权限，也不使旧policy可current。
真实owner必须另按原r34证明所有当前来源、适用性及不扩大动作范围。

## 入口、复用与独立预期

`bp03_seed.compare`只核BP03拟payload；它的Lineage参数仍是bytes输入，不能
据此认定已提交或已做Lineage语义检查。`bp03_seed.compare_writers`才联合调用
Lineage与BP03内容入口，接收**同一**mandate和两份显式、各consumer独立选择的
完整expectation，保留两路mismatch。不从请求合成预期，不以BP03匹配掩盖
Lineage不匹配；借用另一consumer预期会mismatch。联合结果复用WriterComparison。

共享有界parser/JCS/Unicode/引用一致性、封闭Schema和字段/claim比较helper，
owner专属字段各自保留。原mandate与Lineage Schema字节不变；BP03 Schema只
引用已pin原defs及Lineage的无owner权限含义共享结构。registry仅三个本地
Schema，禁止检索网络；launcher及source binding检查三个Schema和完整r34接受。
无新依赖/服务/协议；不重复构造授权引擎或旧域兼容层。

## 后继与未证风险

结果保留原六项未证，冻结且bool转换报错。即使测试显式选择一致声明、重算
外层Digest、重复调用或内容全匹配，也没有真实来源、时序、合法读取、claim
消费、owner admission、可用actor/policy或seed写入。真正BP03 writer仍必须
先独立合法读到精确已提交current Lineage结果，不能由拟payload Digest替代。

当前有限链补齐两seed的声明关系，后继优先核对单个真实source/原owner的
合法输入、当前性与admission，再谈claim/提交/closure/handoff；缺独立原材料
时保持blocked，不制造默认根或无证明的成功分支。原32CSV/C1/CT215/上游及
其它旧域保持，C2/U2/C3–C7/Gate/Application及原226要求不据此关闭。
