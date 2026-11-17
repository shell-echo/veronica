# r36 Scenario 普通读取内容链

[计划](../CT322_R36_SCENARIO_READ_BINDING.md)以完整accepted r36 member10:64–99、
member06:36–103、member04:104–140及有效ADR为输入。[代码](../../spec/contract/source_inputs/witness_scenario_r36/read_binding.py)
实际先调CT319双侧完整native比较，再核独立完整read/DCD/Handling/finalOAD/原source披露
声明。它是私有有限内容关系，不是合法source read实现、正式wire或规范发行。

| 原要求 | 本片内容连接 | 未证明 |
|---|---|---|
| exact普通read范围 | 原Scenario Ref、全部native闭包的有序Digest manifest、actor/四reader-lineage/query/consumer/occurrence/action/purpose/representation/destination/environment/cut组成完整payload | 真实OperationActorRef分支/认证/lineage及合法获取输入；只支持native-content representation |
| 完整DCD | data自己的subject/source/cut/四lineage/owner/provenance/representation/classifierpolicy/registry/evidence/coverage、idempotency/expected absence或current predecessor、outcome/output/reason全部编码；request payload Digest显式绑定 | registry membership/适用性、classifier实际语义/当前性与policy固定total order；不能从reader推dataowner |
| 完整classification序列 | 每个DCD的whole JCS Digest/Ref及outputs按原有完整顺序绑定，duplicate证据owner+identity/输出/decision identity拒绝；证据subject/source/representation须一致 | 完整独立政策真正要求多少DCD/evidence及合法canonical顺序，不由本代码排序决定 |
| 四predicate→Handling | 原privacy/lifecycle/export/content-safety各rule/source/applicability/outcome都绑定同一完整coverage；allowed不能伴unknown/denied predicate | applicability/rule/source/outcome全是声明；无已认证accepted豁免或实际predicate proof |
| Handling→final OAD | DHD全body Ref与OAD context绑定，OAD request完整read及原payloadDigest，workorder/run/grants/policy/boundary/sources/bounds/capability Port/Profile/lifecycle/approval/credential/idempotency/predecessor保独立；authorized与exact非allowedDHD冲突拒绝 | 原完整grants/approval-use/Credential和policy current/事务/actual boundary；空approval/credential列表不证明N/A |
| 原owner disclosure | Scenario owner/policy/restrictions/outcome独立绑定同read；denied/unresolved显式blocked_by，OADauthorized不能消除 | source mapping真实性/原当前披露约束及真实响应输出限制，OAD A/B未在本片执行 |
| missing/conflict/replay | 任一actual/expected缺项列missing；所有可知跨侧DCD→DHD→OAD边继续核，known fork即拒绝；retry相同结果 | replay不刷新current/权限，missing不作为positive |

Read/DCD/DHD/OAD/Disclosure是冻结私有完整声明。DCD/DHD内容Ref散列包含全部请求、结果、
理由和显式request payload Digest的固定JCS envelope；OAD散列完整body，request.payload_digest
另散列原read payload，不能改为inspection摘要。declared DataClassRef使用私有Anchor声明，
不能凭shape证明registry已知适用；actor/lineage也同样不凭Anchor证明Kernel身份。

完整native比较逐frame沿既有64KiB/depth预算验证；closure_digest只散列已校验root/有序branch/
row的Digest manifest，不把整个多frame合成大JSON绕过成熟parser预算。每私有声明frame亦受
既有64KiB JSON预算与16项tuple/四predicate上限约束；预算不是OS资源硬界。

结果固定unresolved/七准入false，没有合法读或semantic use接口。blocked_by保已知classification/
Handling/OAD/disclosure非positive结果，不把原ownerdeny强改另owner历史决策。ordinary历史
读取也须其当前条件；CT318的新use/window、original current及CT320真实机制批准/验证都保持。
OAD A/B限原OAD/control对象，不给Scenario、metadata或service actor豁免。ref/metadata另需
完整原规则，当前有限profile不支持并不等免除。Application须合法取得、认证且逐actual
boundary重验所有真实输入；不能借无限循环lookup建立初始信任/permission。

## 验证和剩余

新suite current与40文件noGit各19项通过，10路径/5链接、AST/UTF8LF/Git和工具/accepted
输入pre/post通过。精确修正candidate双独立审查各0/0/0，旧未变suite按scope复用。首轮错误是
把整个native多frame closure送入64KiB JCS而被成熟预算拒绝，已改为完整验证后Digest
manifest；原失败收据保留，不放宽旧parser。未执行任何真实read/crypto/Scenario/Witness。
完整C2/C3、C4–C7及安装执行停止点保持。

## 首轮独立审查修正

语义审查0/1/0、边界审查0/2/0，共两项P2：finalOAD缺显式capability Port/Profile及
current lifecycle引用；两侧完整DCD皆缺时，空outputs与allowed predicate/Handling的
已知矛盾被当普通missing。两项均以反例复现，原失败收据保留。补Port/Profile及非空
lifecycle引用，参与完整JCS/独立比较/known fork；补缺失/漂移/重复/冲突。DHD/predicate
本地先拒allowed引用空outputs，不等完整DCD存在；denied/unresolved空输出仍可表达。
修正current及40文件noGit各24项通过，10路径/5链接及工具/accepted pre/post通过；
精确修正candidate两位原审查者增量复核各0/0/0，两项P2关闭，无新增finding。引用真实性/current及所有准入边界仍未提升。

默认all入口的组合检查通过：118项、95.439秒，实际超过原90秒，因此all上限单独设为
240秒、显式单suite仍90秒。新read24的noGit证据及未改旧组件证据按scope复用，不重跑
无关项目。运行预算小增量的精确candidate双独立复核均0/0/0；真实执行/OS资源边界不提升。

有限内容链交付accepted，最终两个P2及小运行增量均由原独立审查者关闭。仅静态审查和
直接读作者收据，未独立执行；实际backend metadata不可见。源码/断言保持最后验证状态。
