# CT143 BP00 基础与包 metadata 原子追溯

## 状态、授权与实际范围

`accepted / bp00-atomic-baseline`。所有者授权继续有限切片、独立双审、提交并推送。
执行baseline在主会话上下文临时锁定，tracked内容不复制Git链。主会话直接负责
逐源判断、关键分解、整合和验收；两名未参与写入者先只读取证，后审精确candidate。
有效角色配置与此前一致，实际运行型号元数据不可见的观测限制沿用已接受边界。

C2源待办2,813单位中，BP01的248单位已接受；本片选择完整BP00／包metadata的796
单位：member00的151、member01的162、README的44、DECISIONS的439。后者包括9项
BP00有效ADR及全60项本地声明metadata，不包含其他domain的ADR payload。本片只接受
该分区，完成后BP02/BP03的1,187及BP04/BP05的582单位仍pending；C2／U2不关闭。
源单位与追溯／case行数不能作为功能数、实现率或规范总义务数。

## Scope 与适用权威输入

先读根AGENTS、STATUS、plans索引、本计划、C1的CONTRACT_DECLARATION、
CANDIDATE_DISPOSITION、BLUEPRINT_INPUT_SCOPE及CONTRACT_CLOSEOUT。唯一架构输入是
完整accepted r29的15规范成员／60有效ADR，精确信任见BLUEPRINT_INPUT_SCOPE；不加载
旧revision补齐内容。当前CT142 BP01原子表是已接受Repository成果，关联其consumer而
不反向修改其原源意义。README当前Candidate文字与后来独立AcceptanceRecord分开。

1. 逐源分解member00/01基础：唯一fact writer、原子边界、失败收敛、信息层、身份／
   lineage／scope／actor、eligibility／applicability、概念审计、六Tier与四Kernel类的
   正交、Witness／TF00边界。多名概念分别处置；一个独立条件／字段／禁止一行。
2. 分解9项有效BP00 ADR及本地metadata：区分仍生效不变量、仅旧revision打包示例、
   r29现行008-R4 grammar、全成员／本地60payload、接受record与包外trust。旧打包
   文字不等于旧包输入，也不能整篇丢弃仍有效ADR。历史不适用标清依据与当前替代。
3. 增加bp00_sources／bp00_obligations，保留已有unit identity；每项source、owner、
   consumer、适用性、现有参考或明确gap、正／负／unknown故障case意图及C3–C7后继。
   input guard／参数／record／新输出／post-commit分别建模，不要求未来输出预存。
4. 更新source_backlog与29面surface_review的BP00双向关联，保留BP01关联；后两分区
   明确pending。已有实现路径仅素材入口，不能宣称对应r29谓词已实现或case已跑。
5. 明确BP01交接：BP03只发行admission，BP01一次消费并在自己的本地事务创建WO/root；
   不复制第二writer或把BP03/BP04隐藏加入事务。具体Memory writer阻塞保持原范围。

采用现有标准CSV／纯文本和隔离Python检查即可组织本片，不需要新需求管理服务、
第三方依赖或ProjectControl schema。表的ID是Repository定位，不形成平台事实。

## Non-goals

不改Blueprint、Contract候选、Application、tools、依赖／锁、AGENTS或C1三声明；
不补运行实现，不发行规范Contract或平台Gate/Evidence，不启动TF00／真实执行，不重跑
组件Conformance，不保留旧私有格式兼容分支。BP00未决定的union／具体schema／writer
不得由追溯表补造。六Tier支持政策保持C1，不暗示已有发行API。

## 唯一writer与白名单

主会话唯一writer：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/CONTRACT_CLOSEOUT.md、ATOMIC_TRACE.md、CT143_REVIEW.md及
traceability/source_backlog.csv、surface_review.csv、bp00_sources.csv、bp00_obligations.csv
（后四项均在plans/contract_foundation/下）。其余tracked路径不写。BP01两表及C1
三声明字节保持。source表沿用10列；obligation表沿用16列含binding_role；surface表
新增bp00_obligation_ids／bp00_source_units，保留BP01列。多值分隔符为`|`，UTF-8/LF。
临时生成／核验／传输日志仅在plans/contract_foundation/.checks/ct143-20261025/；旧
checks不清理。两名reviewer只读、无网络／组件／子委派，所有权不交叉。

## 验证与接受

主会话核对原始目标、全部组合和关键断言。标准git diff/show --check、白名单／路径
symlink／UTF-8/LF／链接、源span覆盖、15成员／60ADR有序本地声明、每unit具体处置、
source↔atom↔surface无悬空，适用性／输出方向／原owner／case可区分。逐表／ADR人工
检查不以计数替代语义。校验当前r29接受及独立17文件无Git导出消费；工具元数据检查。
只改文档／表，不重跑约53分钟组件套件；case为待执行设计，不能称实际通过。
精确candidate独立双审，必要finding关闭；最终状态收口保持已审实质CSV，再审精确
最终提交。按授权非强推送，核HEAD／tracking／FETCH_HEAD／真实远端与ahead/behind，
保留用户改动，清点自有进程、关闭自有SSH传输。

## 停止、Rollback、偏差与剩余风险

baseline／输入漂移、越界或共享写入、无源扩义、混同writer、原子遗漏、未知适用性
当豁免、旧示例当当前协议、必要review未关闭时停止受影响部分。范围／输入／验证
实质变化先更新计划；架构意义缺口返上游owner。Rollback使用新的显式提交／索引
切片，不改共享历史、不清理scratch。首轮独立双审发现来源图与细分粒度偏差，已先集中重核再修；范围／权威输入不变，详细反证和修正见CT143_REVIEW。
C2仍开放，C3规范编码、C4迁移、C5成员发行／consumer、C6完整Conformance、C7合法
Gate与Application仍未通过；BP01六项Memory具体writer阻塞保留。

主会话文档／CSV／来源图结构检查、当前与17文件无Git精确r29接受消费及工具元数据
检查已通过；未运行case／组件套件。修正后的精确candidate独立双审均接受，各P1/P2/P3=0/0/0，必要finding剩余0。

本片只接受BP00分区；C2／U2仍开放。主会话亲自核对原始目标、全部diff、原源／
关键owner与carrier、case断言和证据。最终状态收口只改六份说明文档，四CSV保持
受审字节；独立复核最终精确提交后按授权非强推送并实核远端，清点自有命令／传输。
