# CT186 已知来源获取图的验证与审查

`accepted / oad-source-acquisition-structure-subset`。按[独立计划](../CT186_OAD_SOURCE_ACQUISITION_PLAN.md)
只验收内部获取 worklist 的已知结构守卫；不是完整 C3、来源证明、Contract 发行或 Gate。

## 实际缺口与有限实现

完整 accepted r31 仍是唯一架构输入。原 BP03 的内部当前 reader 不具备独立治理
provisioning、真实 Lineage 认证/current trust/read policy、原 mapping/disclosure
或 Handling 完整原源；A/B 跨边界正面读取仍不可达。旧直接声明来源清单、reported
read 对齐及 Grant 父链循环检查未实现来源获取的传递依赖结构检查。

[source_plan](../../spec/contract/source_inputs/oad_local_disposition/source_plan.py)复用已准入
CPython 标准库 graphlib，薄层拒绝缺失节点、直接/间接循环、已知 blocked 输出
依赖、重复/多余数据和预算超限，返回确定性 tuple。没有 callback/fetch、数据库
访问或数据释放。输入只含有限 plain dict/tuple 和私有 ASCII 调度标签，不是
Kernel Ref、fact owner、source identity 或 policy epoch，没有新 Schema/协议/crypto。

调用方仍必须从未来可信 composition 独立提供一个查询的完整记录、required 与
blocked；该 producer 本片未实现。省略真实边/节点、错误别名、虚假 terminal 或
查询/scope/owner 不适用，均不能由无环结果发现或排除。返回 worklist 不证明
依赖完整、独立性、合法取得、认证、当前性或初始准入，不能作为 positive source
proof 或 read permission。结构正例不是 r31 的真实来源正例。

不改 CT185 reader/事务，不给 A 增加 DHD/OAD、不要求 B 第二 OAD 或必须先调 A，
不扩大 A 闭集或把 Privacy/Lifecycle/Export 原源归 DHA/DCA。原七项 UNPROVEN、
Grant/r30、Environment/r29 与 C2/U2/C3 整体及后继成熟度全部保持开放。

## 当前验证与边界

测试先确认新模块缺失：原 37 项通过，新测试模块以导入缺失失败，现场保留。
实现后当前 51 项通过（原 37 + 新 14）；覆盖循环/传递 blocked 输出、缺项、
graphlib 隐式根拒绝、重复/无关节点、输入与输出隔离、确定性/共享依赖、严格
类型/标签、有限节点边预算及不暗加递归前置。部分真实边未声明时仍可生成
worklist 的测试明确揭示结构限制，不将无环写成认证或准入。

仅 r31/本片/必要机械依赖的 30 文件无 Git 导出亦 51 项通过；r31/r30 当前/各单包
无 Git accepted 与工具前后通过，118 保护输入/17 包/56 旧受测机器/原 26 CSV 保持，
11 路径/UTF8/LF/940 本地链接锚点/Git 检查通过，集中返修 0 轮。旧 37 项文件
未改；旧 377+377/246 只在未变范围复用，未新跑 623 全量、真实来源获取/治理/
认证、合法披露或外部效果。graphlib 检查不代替原 owner current 或合法路径证明。

## 审查与 Git 交付

主会话唯一 writer，两名未参与实现者分别核权威/原源边界与语义/失败/资源边界，
只读精确候选，不递归委派；沿用已确认角色及 runtime 型号 metadata 观测限制。
最多两轮集中返修；必要 finding 未闭即停止后继。两路精确实质审查各 P1/P2/P3 与
blocker/major/minor 均 0/0/0，无必要 finding；语义 reviewer 独立新跑 51 项通过，
权威 reviewer 复用未变测试。四实质已冻结，只七状态/计划页收口并最终精确复核，
再推送/建 PR、核检查及实际 head/base/合并树，按所有者授权合入 main，核本地
远端一致和自有命令结束，不绕过保护。最终精确复核与实际 Git 同步分别核对。
