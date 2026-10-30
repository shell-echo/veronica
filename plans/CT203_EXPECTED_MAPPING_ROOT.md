# CT203 当前读取的独立预期根约束

## 状态、缺口与可达范围

`accepted / expected-mapping-root-subset`。前片已在同一预选SQLite根内按完整
context唯一分配。当前实际调用方仍只有本候选测试，无真实Lineage服务、原
owner根分配配置、认证producer或真实consumer；MappingStorage直接接收连接。
不同根仍可各自持有同context自洽历史，Binding/context/cut不能认证其根。

本片实施前read_current只接收完整Binding，不能表达consumer独立选定的根。
A根已restriction、B根同context只record时，如果把B的source对象交给原本要
观察A的调用，缺少与source分开的根预期会报告B的局部match。此为合成来源下
可达的内部误选，不是已证生产授权绕过，也不反向改写前片有限接受结论。

选定有限入口收紧：read_current必需显式keyword expected_storage，类型为已有
MappingStorage；source所持根必须与consumer预先选定的本进程根引用相同，且
完整Binding/context仍须精确。在任何SQLite观察前拒绝未给/错误根，禁止从
source、响应、连接或库内字节推导fallback。这是独立预期的接口责任，不是
真实来源认证；调用者可同时选错source与expected root，原始供给仍未解决。

## Scope 与 Non-goals

- 仅当前读取增加必需独立预期根，不造新的Root ID、认证tuple、schema、wrapper、
  registry、路径/UUID规则或读写权限；保留原allocate/open和writer原子行为。
- 完整Binding冻结和canonical context/selector比较保持；根不匹配先于事务/
  _snapshot，错误源的正面/受限cut都不能被触碰。LocalMatch仍无actor/权限。
- 本进程内另一个MappingStorage实例即使连接同一物理库也不自动等价；每个
  合法owner会话应明确使用自己的独立预选根。多连接/重开后各自显式选定新根
  的原业务仍可运行，不把Python对象引用升为持久或全局身份。
- 移除未给根的旧调用，全部实际测试caller迁移显式已声明owner根，无兼容默认、
  helper自动取source私有根或回填预期。调用方仍对根选择和生命周期负责。
- 不证明原owner可信根供给、跨根物理库识别/认证/全局唯一、跨进程handoff，
  不防任意私有Python/SQL整根改写、文件替换/恢复、source与expected同时换错。
  不改根分配/SQL布局/JSON字节/锁，不运行provider/JVM，不提升真实认证或C3。

## 权威输入与成熟机制

唯一架构仍是[完整accepted r31](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/README.md)
及独立[C1输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。member00身份与存储
分离、同外部身份不跨产品合并；member01 Lineage唯一逻辑writer/原子成员而非
物理拓扑；member04独立trust/current/reader及原owner准入不能由同次响应自证；
member08历史限制和当前比较不因自洽替代源恢复。完整包与ADR仍适用；这些约束
不提供物理根的原发行/可信配置，不能从对象引用推导新领域authority。
前片[CT202](CT202_OWNER_MAPPING_ALLOCATION.md)、[来源核查](contract_foundation/SERVICE_ACCOUNT_MAPPING.md)
和[候选说明](../spec/contract/source_inputs/service_account_mapping/README.md)限定范围。

已有Python必需keyword/显式引用比较及SQLite事务足够表达局部预期；用context/
Digest或库内UUID无法认证根。追加持久catalog/证书/文件身份会需要尚缺的原供给、
撤销轮换和生命周期；不自行造认证协议或引入依赖。选择收紧已有read入口，
不新增抽象层/通用身份机制。已准入原工具与完整r31/source/schema保持。

## 所有权、白名单与验证

主会话唯一writer，负责架构判断、实现整合及验收；只读取证者不参与最后双审。
两位未参与设计实现reviewer先据原目标/权威职责列正常/边界/失败先验，再审
精确candidate和真实断言/证据，不递归。execution baseline仅临时任务上下文。

白名单9路径：本计划、STATUS.md、plans/README.md；plans/contract_foundation/
EXPECTED_MAPPING_ROOT.md、CT203_REVIEW.md、SERVICE_ACCOUNT_MAPPING.md；
spec/contract/source_inputs/service_account_mapping/README.md、local.py、tests/test_mapping.py。
scratch仅plans/contract_foundation/.checks/ct203-20261030/及测试自有临时目录。
不改AGENTS/accepted包、旧计划、SQL/JSONschema/source锁/launcher、其它候选或原生现场。

先用A restricted/B同context局部match复现旧未绑定读入口，再测显式expected根
正确/缺失/错误类型/错误根/相同物理库不同wrapper、响应别名不能替换预期，
trace为空及_snapshot tripwire证明错误源在观察前拒绝。保留原41项，逐caller
明确root而不自动infer；原跨context/alias、分配竞争/重开、WAL/readonly/回滚
覆盖保持。当前与无Git/缓存独立28文件源树运行相关suite；launcher前后核原
工具/完整r31，39保护输入保持。路径/编码/链接/git diff --check及精确候选
独立双审后提交推送/PR合并；核合并树及本地/实际远端一致并清理本片分支。
未受影响证据按范围复用，不做无关全量/原生运行。

## 停止、Rollback、偏差与剩余风险

如要求真正root发行/来源认证、跨实例物理根等价、跨进程可移交证明或新真实
consumer契约才能接受，停止相应正面声明，先补原owner输入并更新计划；不得
用对象引用/路径/Digest绕过。来源/锁漂移、未闭finding、未知副作用和范围变化
停止受影响后继；Rollback用新显式提交/独立后继，不重写共享历史。初次交付后
最多两轮集中返修。真实Lineage身份/parent/namespace、合法mapping发行、原根
分配/独立认证/current/期限非撤销、完整发布审计、治理与C3整体保持开放。

## 验收结果

所选有限入口实现及验收完成：旧未绑定读的新要求反例42项中1失败，原41项
通过；修后当前及无Git/缓存28文件独立源树各46项通过，无跳过。原41业务
断言保留并显式供给预声明owner根，新5项覆盖跨根/类型/缺根/同库不同wrapper/
重开及零SQL边界。39保护输入与原SQL/JSON schema/源锁/工具保持，9路径/
编码/本地链接/diff-check通过。两路独立代码/断言/证据审查各P1/P2/P3与
blocker/major/minor均0/0/0，无未关闭必要finding。最终文档一项P3调用点计数
口径已校正，集中返修1轮（仅文档）。结果文档不改受测
代码，按范围复用已有测试；未重跑native或无关全量。只接受本进程显式预期根
绑定，不关闭原可信供给、物理根等价、跨进程来源认证或C3整体。
