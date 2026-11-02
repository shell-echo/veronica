# CT220 非生产 commissioning 原供给实施提案

## 状态、现场与上游

`accepted / nonproduction-supply-proposal`。原部署组织/designation/material/
合法read/current资料仍未提供，真实source接入保持blocked。本次推进授权
由主会话决定有限实施方案，不把工程委托转写为部署组织的原委任。已核main、
HEAD、三棵树及权限，干净execution baseline仅锁在执行上下文；原PR已合并、
本地/远端main一致。新topic独立交付，不在main扩大本安全边界。

唯一架构输入是[C1完整accepted r34](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
及[独立接受预期](contract_foundation/R34_BLUEPRINT_ACCEPTANCE.md)，15成员/60有效
ADR保持。原文为member04:181–208、217–245、256–321、完整BP03-001-R6、member00
actor/member01:138–148/member11:244–260。原[单来源核定](contract_foundation/COMMISSIONING_DESIGNATION_SOURCE_READINESS.md)
和[双seed边界](contract_foundation/BP03_INITIAL_SEED_INPUT.md)仅导航，不供原事实。

## Scope、可达范围与机制比较

在缺真实原资料的当前状态，选可达交付为[非生产供给实施提案](contract_foundation/NONPRODUCTION_COMMISSIONING_SUPPLY_PROPOSAL.md)：
提出明确材料交付候选、原角色/边界、前置材料、受控读取次序、失败/恢复要求、
后续机制诊断与真实接入的分别恢复条件。不是再造来源核查表或报告材料已落实。

优先评估OpenBao KVv2作交付候选；若原组织已有合法治理的Vault/其它适用源，
先核该源，不能由此提案迁移原authority。比较OpenBao/Vault版本化KV、已锁
Keycloak token/introspection、JWS/SPIFFE认证和自制provider。复用成熟材料
存储/访问控制能力；KV版本/CAS/metadata/read权限不能供designation真实性、
领域current或当界顺序。未知原current不由一个自报status字段补齐。

候选只固定OpenBao v2.7.2、KVv2接口及本机未来诊断darwin/arm64归档的发布
元数据（版本/大小/Digest/来源/MPL主许可证/签名与SBOM入口），没有下载/导入
或准入包、SDK、镜像、新服务。技术资料仅非权威参考；独立组织事实来自原
owner。后继机制诊断须另完成实际归档、签名来源/identity、许可证/SBOM/依赖
安全与工具隔离准入。原材料仍缺不妨碍规划合成机制诊断，但不能据其认证源。

## Non-goals、所有权和白名单

不改Blueprint/record/C1/Contract/代码/原32CSV/CT215或旧域；不定义新Kernel
类型、公共Port、source wire/内容格式、平台Gate或域事实。无实际org/authority/
reader/key/path分配、designation/mandate发行、token/realm生成、配置后台/凭据/
共享设施修改、provider启动、网络source认证、current查询、claim/store/owner
写入/closure/handoff/Audit执行。版本候选不形成Application或生产选型。

主会话唯一writer，亲核原文/机制/方案与最终结果；两位未参与设计写入者先
据原文列正常/边界/失败，再只读审精确candidate，沿用已确认角色/实际model
metadata不可见限制，不递归/改AGENTS或模型权限。实质提案先审后保持字节，
六管理/导航页收尾再审最终组合。仅写7路径，scratch只`.checks/ct220-20261102/`：

- `STATUS.md`
- `plans/README.md`
- `plans/CT220_NONPRODUCTION_COMMISSIONING_SUPPLY_PROPOSAL.md`
- `plans/contract_foundation/CT220_REVIEW.md`
- `plans/contract_foundation/NONPRODUCTION_COMMISSIONING_SUPPLY_PROPOSAL.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`

沿用本次提交推送/创建PR授权，最终人工合并；不沿用仅前PR的直接merge指令。

## 验证、停止、Rollback与风险

核7实际路径/UTF8-LF/本地链接/无软链/git diff/show --check/2535旧tracked保护，
特别原32CSV/机器/三Schema/工具锁/C1/CT215/上游/其它旧域。对照原r34、固定
release API/主license/同tag KV client源码和官方机制说明，区分发布元数据
声明与实际下载/签名/依赖安全验收。文件内容应自包含，不依赖Git/scratch。

逐步检查角色、原输入、精确读序、权限/缺数据/soft-delete/destroy/restore/
重新创建/过期/撤销/读间漂移和后续诊断与真实准入边界；这是方案场景审查，
不是已执行server实验。原两树各50项/4输入反例只按33受测输入未变条件复用，
本片不重跑未受影响suite或新增文档镜像测试。读核工具及完整r34接受，不
启动provider/native或执行真实source、原226领域要求。

实质/最终双审finding关闭后提交推送/建PR，核HEAD/upstream/实际远端/PR head
一致、0/0clean，自有命令结束，自动审查如实另报。缺原材料仅阻真实接入；
实施提案可独立验收，accepted不等于依赖准入或source admitted。若需新增
架构含义/真实外部写入/软件导入或Scope/输入/验证实变，停止受影响动作，
先改计划；未知被放权、输入/工具漂移或finding未闭也停止。首次交付后最多
两轮集中返修，不换身份重置。Rollback用新明确提交/独立切片，不改共享
历史/清用户工作。当前无偏差；原身份/委任/current/当界与供给可用性仍未证。

## 首审前实际验证

7实际路径/1,029本地链接/UTF8-LF/Git与2535旧tracked保护通过，机器/三Schema/
工具锁/32CSV/C1/CT215/上游和其它旧域不变。原两树各50项及4输入反例的33
受测输入与当前及原导出逐字节匹配，按覆盖复用；本次完整suite执行0。原
工具/完整r34接受读核通过。8类后续失败场景只作方案审查，server场景执行0。

固定官方release API的版本/大小/Digest/签名和SBOM入口，与同tag主许可证/
client源码、KV官方机制说明核对；发布元数据不是实际下载、签名或依赖安全
准入。不可读的一处API网页/旧路径改用同tagclient源码核对，不据网页标题
补接口事实。未下载/执行候选或启动provider，不生成原委任/source/授权。
精确独立双审待完成，不预报accepted、source admitted、推送或PR结果。

## 实质独立审查与当前交付

两名未参与本片设计写入者先按完整r34列正常/边界/失败，再核精确candidate；
P1/P2/P3及blocker/major/minor各0/0/0，无必要finding或实质集中返修。两路
独立核官方release API、同tag主license/KV client和原文，均确认候选范围、
大小/Digest/机制及current不替代边界。权威路实际读保护/实质映射并逐项核
2535/1哈希；33输入/旧50+50/4仅按root记录采信，未独立逐项比较或重跑。
语义路独立核7页编码/非软链和1031本地链接，无缺失；其工具视图看不到本轮
scratch，故保护/33输入/旧suite数字仅采信root/当前文档，不声称读取私有JSON。

root首审口径1029只计单行label，语义路计跨行label。已定位原STATUS两处
跨行标签并扩充本地检查，最终1031目标均存在；这是验证口径调整，实质提案
不变。root核原33输入/原导出字节、2535保护及工具/完整r34接受；本片完整
suite/server执行0，原50+50/4按覆盖复用，8类场景只作方案审查。审查者自有
命令均结束，全程只读；实际调用model metadata不可见，不声称跨模型。

实质提案保持已审字节，六管理页只收尾证据/状态/导航，再审最终组合。7页/
1031链接/编码/Git/2535保护/原32CSV通过，源码/三Schema/工具锁/C1/CT215/上游/
其它旧域保持。accepted仅方案交付，不表示归档下载/验签/依赖准入、provider
启动/机制诊断或真实原供给；材料/current未提供仍blocked，不授权或关闭
claim/owner/初始化/Gate。实际Git/PR及自动审查另核，PR人工合并。
