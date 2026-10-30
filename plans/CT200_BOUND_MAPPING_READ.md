# CT200 单映射当前读取的完整预期绑定

## 状态、剩余缺口与可达范围

`accepted / bound-mapping-read-subset`。CT199已验证合成来源下的owner本地
record/restrict/current cut，但真实身份/parent/namespace发行、原存储分配、
source认证/current信任及治理供给仍缺，不能靠provider active或一个Digest补齐。

当前唯一实际调用方是该候选的离线测试；没有Application或合法A/B reader。
原read_current只收外部selector，内部以所选store.context作为expected_context。
这符合CT199固定owner上下文的有限范围，但没有表达后继consumer自身的完整
canonical预期；同一外部selector可出现在两个不同ClientApplication的本地源。
本片补这个内部消费边界，不将其描述为已发生的生产越权或真实认证缺陷。

## Scope 与 Non-goals

- 收紧现有私有read_current入口：必须显式提供现有Binding schema的完整
  `{context, selector}`，不保留selector-only接口、默认context或兼容分支。
- 冻结并校验完整预期后，在任何SQLite事务/状态读取前比对store的固定context；
  BusinessApplication/ClientApplication/service-principal任一漂移均拒绝。
- 同一事务读取实际当前cut，并把调用方明确选择的context/selector交给已有
  verify_cut；旧cut/限制/幂等/四selector检查及私有LocalMatch结果保持。
- 对两个具有相同外部selector、不同canonical上下文的真实SQLite源测试正确
  配对与串用；覆盖一源受限/另一源局部匹配时不能把另一源冒充原预期。
- 不从响应/store元数据推导调用方预期，不自动路由/发现数据库，不创建额外
  consumer wrapper、身份/Binding类型、auth服务、namespace或原治理事实。
- 不改record/restrict/原子事务、序列化schema、source_binding或上游锁；不启动
  provider/JVM/网络，不实现真实reader认证/存储分配、治理写或A/B披露。
  外部Binding的真实来源/独立性仍须由原owner和后继consumer供给，API不能自证。

## 适用权威输入与方案比较

唯一架构为[完整accepted r31](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/README.md)，
独立选择在[C1输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)：member00 canonical
identity/lineage与actor非授权、member01 Lineage sole writer及owner分离、member04
独立trust/current/精确reader上下文、member08当前比较及动作边界要求；完整相关
ADR保留，不以本页摘要补义。
[CT199计划](CT199_SERVICE_ACCOUNT_MAPPING.md)及
[当前映射核查](contract_foundation/SERVICE_ACCOUNT_MAPPING.md)提供组件事实与缺口。

继续使用已有JSON Schema/JCS冻结完整Binding和SQLite实际快照；已有verify_cut
已支持独立context/selector，直接复用其比较语义。相比另加selector兼容wrapper/
新路由表/自定义身份机制，收紧一个未发行私有入口更小且不复制逻辑。项目未
上线且无公共兼容承诺，调用方仅本候选测试，因此移除旧简化调用并更新全部
实际调用；encoded Cut/Command/Binding字节格式不变，不发新Contract版本。
不增加依赖或选择新基础设施；CPython/SQLite、原工具与完整r31锁保持。

## 所有权、白名单与验证

主会话唯一writer，直接负责核实/实现/验收；两名未参与设计实现的独立reviewer
先按原源/用户目标列正常、边界和失败场景，再审精确candidate与断言/结果，
不递归。临时execution baseline只在会话中锁定。

白名单共9路径：本计划、STATUS.md、plans/README.md；plans/contract_foundation/
BOUND_MAPPING_READ.md、CT200_REVIEW.md、SERVICE_ACCOUNT_MAPPING.md；
spec/contract/source_inputs/service_account_mapping/README.md、local.py、tests/test_mapping.py。
scratch仅plans/contract_foundation/.checks/ct200-20261030/和测试原先自有临时目录。
不改AGENTS、accepted包/旧plan/源锁/schema、其它候选或原生现场。

验证至少git diff --check、路径/UTF8/LF/链接；旧selector-only入口反例、完整
Binding正常读、三canonical维度漂移/缺字段/多余字段/跨源/两源相同selector、
受限源不能改路由恢复、冻结输入别名，以及原23测试的等价或更强断言。验证
错误context在SQLite观察前拒绝，不把此内部检查当外部防泄漏认证。
当前及无Git/缓存源树运行相关候选；launcher前后核r31/已准入工具，schema/
source绑定/机械helpers及旧CT198原raw保持。无关旧证据按未变范围复用，不
重跑provider或无关全量。必要双审完成后提交推送/创建并按本次用户明确授权
合并PR，核精确合并树、本地远端一致，清理本片已合并临时分支。

## 停止、Rollback、偏差与剩余风险

发现其它真实调用方/公共兼容、需要真实身份/新事实类型/原存储分配或其它
上游变更，来源/锁漂移、必要finding未闭或scope实质改变即停止受影响路径，
先更新计划。Rollback用新显式提交/独立后继，不改共享历史。初次交付后最多
两轮集中返修。这里只补显式预期下的owner内部局部读取；原供给、真实namespace/
parent合法性、认证/非撤销/期限/current信任、完整发布审计/治理及C3整体仍开放。

## 实际验证与有限接受

旧接口上的新selector-only拒绝反例先出现24项中1失败，保留其原结果；它只说明
旧简化入口不满足新consumer要求，不反向改写CT199固定owner的有限结论。
收紧后当前及无Git/旧缓存的28文件源树各28项通过，原23断言保留或加强为全
Binding调用，新增5项覆盖旧入口、三canonical维度/SQLite trace空、部分/额外
字段tripwire、双源相同selector/一方受限和完整输入冻结。原磁盘重开/竞争/WAL/
只读/回滚/损坏/旧cut/幂等/严格字符测试仍通过。

完整r31和原工具在两环境前后核验，schema/源绑定/launcher不改，39保护输入
含CT198十四份raw保持。代码/测试独立双审各P1/P2/P3及blocker/major/minor均
0/0/0，无必要finding、集中返修0轮；后续仅结果文档，未重跑Keycloak/JVM或
无关旧候选。编码字节不变，移除私有selector-only调用，不增兼容/重复wrapper。

只接受合成输入下显式预期的内部当前读取；同context指向另一个DB仍无法识别，
API也不认证预期来源或存储分配。下一片需围绕原owner稳定供给和真实来源链
选定有限输入，不能把这项结构比较当成身份/治理或C3完成。
