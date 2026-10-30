# CT205 原可信根供给与跨进程来源认证前置

## 状态、缺口与实际可达范围

`blocked / original-root-provisioning`。本片核查与前置记录可交付，真实来源认证
实现未就绪。CT204已证明组件API进程守卫；MappingStorage实例化仍仅在测试，
没有原Lineage owner服务/可信根配置、独立治理供给、合法reader与跨进程来源
读取通道。工程推进授权已明确，不能因此产生缺失的领域原事实或原授权记录。

本片选定有限Repository切片：把已核真实入口、缺失输入、owner职责、恢复条件
和未实现状态写成当前自包含记录并独立双审；停止受影响的认证/读取正面实现，
不再以局部句柄守卫或合成材料宣称补齐原供给。不是新Blueprint/Contract定义。

## Scope 与 Non-goals

- 明确原owner的稳定根分配/来源、独立trust与当前撤销/期限、Lineage reader身份
  和原owner披露/BP03 read policy分别缺什么、由谁供给、何时可恢复。
- 以当前实际代码及完整r31核对owner-local API、原loopback Keycloak探针、工具
  下载/验证和旧r29/r30来源候选；不把这些改称真实Lineage认证服务。
- 给出先原供给producer/权威边界、再typed消费、再标准跨进程认证机制的顺序；
  若r31对bootstrap不足，回到独立Blueprint决策，不能由Contract增加原授权。
- 只维护当前计划/状态/前置和候选README；runtime、tests、schema/源锁、工具与
  Blueprint包不改。保留原已证明组件结果，并明确本片只复用未变字节的旧证据。
- 不生成真实canonical主体/namespace、原根证书/凭据、治理授权、签名/源协议，
  不运行TLS/Keycloak/网络服务，不新增依赖或拒绝式stub。合成fixture只能证明
  机制，不能成为原owner可信供给或跨进程合法认证；不提升C3或其它成熟度。

## 权威输入与成熟方案核查

唯一架构仍是[完整accepted r31](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/README.md)
及独立[C1输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。member00身份/存储
分离、平台事实非框架/本地标记；member01 Lineage sole writer与唯一/lineage/
current/publication原子义务；member04独立trust首次供给、既有独立认证actor、
Lineage reader及当前policy/原owner披露；member08可靠发布/当前比较保留。
完整15成员/60有效ADR仍适用，不能用下游本地API消除原始权威前置。
[CT204](CT204_PROCESS_OWNED_MAPPING_ROOT.md)、[来源评估](contract_foundation/SERVICE_ACCOUNT_MAPPING.md)、
[原认证探针](contract_foundation/SERVICE_ACCOUNT_AUTHENTICATION.md)、
[工具准入](contract_foundation/TOOLCHAIN_ADMISSION.md)为范围/实证入口，不是新的领域authority。

成熟候选比较限于当前可复用程度：已有SQLite/JCS机制供本地状态；原Keycloak
loopback探针只证短时认证机制、无TLS/真实Lineage映射/治理；已准入Python/OpenSSL
可以作为后继标准TLS的工具基础，但不能供给原owner/reader的合法绑定、当前
独立信任或policy。自行HMAC/签名、PEM/路径/PID/root ID、通用crypto封装也不能
替代这些缺失输入。故当前不引入实现/服务/依赖；待原供给边界可消费后，再
按角色/协议/SDK/实现Revision独立锁定并验证适用成熟机制。

## 所有权、白名单与验证

主会话唯一writer，负责根因判断、当前记录与整合；只读取证者不参加最后双审。
两名未参与写入/设计的reviewer先按原用户目标/完整r31列来源正常、边界、失败
预期，再核精确candidate、代码入口与每项阻塞依据，不递归。baseline仅临时
会话锁定，不写tracked记录。

白名单7路径：本计划、STATUS.md、plans/README.md；plans/contract_foundation/
ROOT_SOURCE_PREREQUISITES.md、CT205_REVIEW.md、SERVICE_ACCOUNT_MAPPING.md；
spec/contract/source_inputs/service_account_mapping/README.md。
scratch仅plans/contract_foundation/.checks/ct205-20261030/；不改代码/tests/其它计划、
AGENTS/Blueprint/锁/schema/原生现场，不写外部资料或凭据。

验证git diff --check、路径/UTF8/本地链接与范围；逐项核原代码/权威输入，检查
无runtime/test/依赖变更，12项受测字节与39保护输入不变。只读核原工具/完整r31
后复用CT204当前/28文件源树52+52及原双审的既有效力，不重新跑suite/native，
不宣称本片执行过新52项或完成来源认证。精确candidate两路独立审查后提交推送/
PR合并，核合并树和本地/实际远端一致，清理已合并本片分支。

## 停止、恢复、Rollback、偏差与剩余风险

阻塞原因是可消费原输入缺失，不是测试失败或复核者不可用。恢复需选定一个
实际原供给producer及其owner/适用边界，取得独立于所读响应的根分配、合法
主体/reader、trust/current与披露/read-policy输入，并能核对其合法认证/当前性。
材料可为明确授权的非生产来源；合成测试记录须单独标注，不能冒充原事实。
若缺口在r31的原始bootstrap授权语义，先建立独立Blueprint候选/接受路径，
Contract不补写该语义。条件满足后更新/另立独立有限实施片，验证一条实际来源
闭包；未满足前只保留blocked，不复制相同局部守卫或生成正面认证结果。

输入/范围漂移、未闭finding或未知副作用停受影响操作；Rollback用新显式提交/
独立后继，不重写共享历史；初次交付后最多两轮集中返修。根原始供给、真实
Lineage身份/parent/namespace/mapping、独立认证/current/期限非撤销、跨进程来源
协议、完整发布审计、治理与C3整体仍开放。文档交付不使实现状态转为accepted。

## 当前记录验收结果

前置/阻塞记录完成，实施状态继续blocked，不转为accepted。7路径编码/本地
链接/diff-check通过，原工具闭包/完整r31独立预期只读核验通过，12受测字节与
39保护输入不变。CT204的52+52仅按未变范围复用；本片未执行suite/native/
TLS/provider，没有新实现或来源认证通过结论。两路独立代码入口/权威职责/
前置记录审查各P1/P2/P3和blocker/major/minor均0/0/0，无必要finding，集中返修
0轮。文档交付只证明当前阻塞与恢复条件可追溯，原输入和C3缺口保持。
