# r36 Scenario 来源角色与待验证消息

[计划](../CT320_R36_SCENARIO_SOURCE_VERIFICATION.md)继承完整accepted r36 member10
64–99、有效BP05-001-R2及独立接受预期，不选择新的Scenario trust root或read豁免。
[代码](../../spec/contract/source_inputs/witness_scenario_r36/source.py)实际调用CT319
完整native两侧closure，再构造独立预选source上下文的固定JCS消息与Ed25519任务。

| 原要求 | 实际绑定 | 未证明边界 |
|---|---|---|
| owning Scenario authority/exact immutable content | CT319/317完整native/Ref/key/wholebytes/已知claim，source boundary owner固定原Scenario角色 | 真实issuer/namespace、永久store完整性/注册事务 |
| independently selected trusted inputs/approved mechanism | 独立expected Binding含policy/epoch/material revision+epoch/完整32byte公钥/精确机制制品；actual/response全等 | 独立provisioning、真实性/当前nonrevocation、机制批准与执行；不能由caller相等建立 |
| response绑定query/consumer/representation/cut | exact actor/四lineage声明、query/consumer/occurrence/action/purpose/representation/destination/environment、source cut、restrictions/gaps | actor真实认证、lineage图、cut完整性/actual boundary；不是Scenario currentfact |
| complete native content and closure | 签名消息绑定root及有序branch/row Digest，原生全bytes先经成熟JSON/schema/JCS验证 | 实际required coverage/独立实现，不是只签header或opaque bytes |
| missing/unknown/conflict/replay | unknown cut/key/mechanism/signature无完整task；known冲突先拒绝，重放不刷新七flags | 无current/time/合法读/use认证结果，历史不变 |

固定私有消息profile为scenario-source-ed25519-jcs-v1；签名验证对象是完整JCS消息，
含协议域标识和全部精确上下文。这里只构造任务，不实施密码算法，不把64byte合法形状
当有效签名；无callback、外部代码路径、verified Boolean或response选key。实际准入后
应由成熟密码实现按受治理算法/制品/原material消费精确任务。本片没有批准或执行该机制。

对比复用：Sigstore/TUF用于原供给候选，不能成为Scenario治理根或普通读权限；其本身
仍有独立运行准入停止点。DSSE/JWS envelope不足以分配领域语义/原owner和独立root；
直接native root签名缺少请求/cut/epoch。选择已有成熟JCS加最小领域消息，避免新增通用
签名框架/解析器或包；可维护的领域绑定与未来成熟密码实现分开。外部DSSE文档单次
只读请求网络超时，未形成新的协议来源或任何执行证据，也未重试下载工具。

Binding/Request/Response/Anchor全部是冻结私有声明，不是正式Kernel类型、公钥治理
事实、public协议或可消费证明。任意64byte签名仍只生成待验证任务，结果unresolved/
七准入false。已知response cut只被签名绑定，不证明cut含全部注册或无后续限制；
expected cut须独立原源取得，相等也不能证明current。governance/material新epoch不自
授权rotation、恢复撤销或产生真实信任。原普通合法读取/披露、原current/actualconsumer、
注册atomicclaim/idempotency/publication/audit/recovery与完整C2/C3后继仍须继续编码。
OAD A/B只披露其有限对象，不能披露Scenario或提供它自身的Handling/finalOAD。

## 验证状态

current/noGit各13项新source合成测试、36文件/10路径6链接目标及工具/完整accepted输入
pre/post通过；精确candidate语义/边界双独立审查各blocker/major/minor及P1/P2/P3=0/0/0。
两人直接读作者收据，仅静态审查，未执行或独立重现测试；后端型号元数据不可见。
有限待验证内容交付accepted，真实密码/source/读/use不提升。旧native/selection/window
源码未改，已覆盖最终内容的原证据复用；launcher只增加显式source suite，默认仍all。
无密码验证/签名、真实来源读取/Scenario/SDK/VM/平台执行，真实安装执行关闭。
