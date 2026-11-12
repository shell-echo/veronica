# CT302 BP05 当前来源静态核定

## 范围与结论边界

两张表只交付 source/current 静态定位和经原父项的工作关联。原 `bp05_sources.csv` 的
240 行十列逐行保持（含 reason），原 `bp05_obligations.csv`、四组 disposition/gaps、
Blueprint、C1 与 CT301 文件均不改。所有 source 的 C3=open、case=not_executed，
真实 issuer/认证/current/phase 与全域 C2/C3 仍未闭。Repository 核查和独立审查不构成
领域 case、Conformance、Gate、安装/执行或生产准入。

`r34_bp05_source_reconciliation.csv` 的前十列为原表字段，新增字段为仓库追溯信息。
`r34_bp05_source_work_edges.csv` 按 `(unit_id, relation_kind, disposition_file,
work_file, work_id)` 唯一；edge_id/source_id 仅为本表反查键，不是领域事实身份。
source 的 direct/context_edge_ids 可反查 edge；edge 的 via_parent_ids 可反查原 obligation
与 disposition 对应字段，再反查同文件限定 work 的 legacy_parent_ids/context_parent_ids。
同名 WD-Gxx 在不同 work 文件中保持独立；不按裸 ID 合并。
每条 edge 的 work_scope、applicability、phase_error 保留该 scoped work 的实际边界；
实际父项阶段在同一 disposition 的 generation_consumption_phase，不能将整项工作全部
条件、case 或未来结果前置给每个 source，也不能据关联推 source 是 work governing source。

## 当前定位的依据

原 BP05 表来自 CT150 的完整 accepted r29，不能用 r27 作比较基线。240/240 原 span
均位于 r29→r34 全文 monotonic diff 的单一等值块，逐行字节文本相同；生成后另按已审计
结构插入的独立位移预期、非 ADR 最近标题和 canonical ADR identity/边界检查。
重复文本不以最近位置或相似度配对；34 个在全文多处出现的原片段按版本 diff 与章节/
ADR identity 消歧，不能因为某段字节相同就推定原 owner、当前性或适用 phase 已证明。

- member10：36 source / 155 行全文相同；member12：43 source / 141 行全文相同。
- member11：109 source；原 1–218 行不动，219–314 行 +61，315–327 行 +91。
  M11-U0081 219→280；M11-U0083 233–246→294–307；M11-U0109 317–327→408–418。
- DECISIONS：52 source；四份有效 BP05 R1 ADR 的完整 canonical block 文本相同，均 +241。
  001 的 3119–3148→3360–3389；002 的 3149–3178→3390–3419；
  003 的 3179–3208→3420–3449；004 的 3209–3238→3450–3479。
  MD-U1398 3238→3479。

共 81 个 current 行段与原 span 不同：member11 后段 29 + ADR 52。
这次校正不修改既有处置表的已审查范围，也不重新发行 accepted Blueprint。

## 静态检查证据

本次用 Python 标准 csv、io、re 和 pathlib 内联检查（不新增校验框架或运行领域代码）：

- 240 行 source、1381 行 edge；列宽、唯一 ID、复合键唯一、全部原十字段逐行相同。
- 每条 legacy/current 路径、合法 span、逐行文本、member section 和完整 canonical ADR
  边界均核对；生成的 diff 定位另用上述独立结构位移预期核验，81 个位移符合。
- 原 source↔860 obligation 反查无差异；四组 53/272/428/107 父不漏。
  从 work→parent 反边独立重建 expected，再与生成时的 parent→work 集合比较：
  3746 direct / 1640 context 父-work；975 direct / 406 context source-via-parent-work，
  正反集合完全相同。161 source 有 direct，其中 119 同时有 context、42 仅 direct。
- source→edge 引用与 edge→source 逐项相等；work 的实际 scope、phase_error、状态与
  原文件字段逐行相同，全部 gap open / case not_executed。UTF-8、纯 LF 与标准 CSV
  解析/重写逐字往返通过。实际变更白名单及 git diff --check 在交付前核对。

## 79 个无原父来源的有界负向依据

75 metadata + 4 context 的原 obligation_ids 为空，原 obligation 的 source_units 反查
也为空。四个 context 为 MD-U1352、MD-U1365、MD-U1378、MD-U1391。
每行保留原 reason，association_status 明确 unresolved，不写 N/A 或覆盖完成。
当前 14 个 r34 work/gaps 表的以下 source-named 字段中，没有这些原 unit 的独立 token。
此结论仅是显式 unit 引用查询，不排除 alias 或待定语义适用，不能据此证明全域无关联。

| 文件（traceability/ 下） | 字段 |
| --- | --- |
| r34_authorization_core_work.csv | direct_source_ids, context_source_ids, external_context_sources |
| r34_authorization_transaction_work.csv | governing_current_sources |
| r34_content_security_work.csv | direct_source_ids, context_source_ids, external_context_sources |
| r34_data_governance_work.csv | direct_source_ids, context_source_ids |
| r34_freeze_support_gaps.csv | governing_current_sources, additional_current_sources, source_scope_note |
| r34_gate_input_gaps.csv | governing_current_sources, source_scope_note |
| r34_grant_gaps.csv | governing_current_sources |
| r34_oad_gaps.csv | governing_current_sources, additional_current_sources |
| r34_package_work.csv | governing_current_sources, additional_current_sources |
| r34_provisioning_gaps.csv | governing_current_sources |
| r34_reliability_work.csv | direct_source_ids, context_source_ids, external_context_sources |
| r34_technical_accounting_work.csv | direct_source_ids, context_source_ids, external_context_sources |
| r34_witness_coverage_gaps.csv | governing_current_sources |
| r34_witness_design_gaps.csv | current_source_units, additional_current_sources, governing_current_sources |

## 语义定向抽查（架构预期，不是执行结果）

- witness_design_gaps / WD-G01：positive 仍要求原 issuer 与独立选定完整内容同一；
  single fault 错 issuer/type/namespace 不能由同 Digest 挽救；未知 trust 保 unresolved；
  旧 receipt 不刷新信任/许可；设计 header 不能自签初始输入。新表只连原父，不给认证结果。
- witness_design_gaps / WD-G09：完整原子义务和 owner 可核才有覆盖输入；漏项/重复/
  错 owner 或只有 15 key 不构成 total，未知 universe 不推 N/A，旧映射不自动迁入
  新 Contract/目标，未来 verdict 不能反造其前置。240 source 定位不替代全域 atomization。
- gate_input_gaps / GI-G01：各父实际 type/phase 只得有限 native/域结果；review/Hash/Git
  不能补上游含义或冒 Gate，未知保持原 owner，旧 review 不刷新接受，未来 Gate
  不能作 Blueprint 接受前置。新表不增加 runtime RepositoryReview writer。
- freeze_support_gaps / FS-G01：三角色分开，current frozen 才能发指定 binding；
  qualification/Gate pass 不等 active；缺 KF current 仍 unresolved，旧 receipt 不发新 binding，
  freeze 不反补 qualification。context 关联不把后继 activation 变成原字段前置。

## 集成依赖

CT302 当前分支堆叠在 CT301 上，不是从当前 main 直接分支；当前 main 尚未含 CT301。
CT301 进入 main 前，本候选只按依赖候选发布，PR 如创建则以 CT301 分支为 base。
保留原提交历史与待集成依赖，不代为合并 CT301，也不把仓库 PR 状态当领域证据。

## 独立审查与剩余风险

精确候选的两路未参与作者只读审查均 P1/P2/P3=0/0/0，无必要 finding。
一路侧重 r29/r34 定位与重复文本消歧，一路侧重文件限定关系、反边与 scope/phase；
两路均从原始需求推导正常、边界和失败场景，独立核对原材料，不只核对作者结论。
两路均确认有限静态候选适用、无写入/联网/领域代码或遗留进程。此处 accepted 仅指
有限静态交付，实际集成依赖和下列领域风险继续保持。Scenario/owner 的未决语义、79 个无原父来源的后续
语义核定、C3 typed source/current/phase、真实 source/effect、独立信任/隔离和安装执行
前置继续开放。CT301 的有限静态证据只按原范围复用；不重跑其 suite 或旧领域 case。
