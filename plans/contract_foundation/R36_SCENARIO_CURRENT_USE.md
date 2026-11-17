# r36 Scenario 原DHD/OAD current与actual consumer

[计划](../CT323_R36_SCENARIO_CURRENT_USE.md)以完整accepted r36 member10:51–99、
member06:69–103及member04原授权/current规则为输入。[代码](../../spec/contract/source_inputs/witness_scenario_r36/current_use.py)
实际重调CT322完整read及CT319/318 native/window assess，不接受cached Binding或verified
Boolean代替。只为两个原decision current view准备待验证消息，没有Scenario自己的current。

| 原要求 | 有限内容连接 | 未证明 |
|---|---|---|
| actual consumer与原精确Scenario/use | 完整read和双侧native都重验，same consumer/occurrence，exact phase/time sample/profile/window/time tick绑定 | 实际认证/actualboundary/时间真实性与freshness；不同reader→consumer映射不在本有限profile |
| 原DHD/OAD exact当前引用 | 从已验证actual/expected完整body生成Ref，response不能选expected；两个owner分别source/context/slot/cut/disposition/restrictions | 原服务自己的source/current语义、owner key/allocation、continuity/反回滚和真实current proof |
| 独立治理及机制 | 每role独立expected boundary/context/slot/policy/epoch/material revision/epoch/32bytekey/机制artifact，response全等 | provisioning合法性、原material来源/当前nonrevocation、机制批准/实际Ed25519验证 |
| request/use/cut完整绑定 | 固定JCS签名任务含原read payload Digest、全Use、tick、精确decision wholeRef、current view/cut/限制及域标识 | originalcut完整性、响应当前获取及view真实；64byte签名仅形状 |
| missing/known conflict | 无独立完整decision/cut/key/mechanism/signature不出完整task；缺材料仍核known owner/cut/use冲突 | 没有positive离线fallback，Task不是proof消费通过 |
| denial/unknown/history | 非current view显式blocked，expiry阻新use；历史phase不把设计过期升级为新use或改写history | 历史read仍须自己当前合法条件；原cleanup/stop/recovery控制不被替代 |

Binding authority_context/slot来自独立原治理，只是私有声明，不定义新的统一平台key或
current服务。DHD/OAD两个view互不写入，不形成global head、Scenario current或跨owner
事务；原OAD allocation由BP03既有治理决定，不能由response、payloadDigest或新空库选择。
actual/expected完全相等仍不能证明它们独立、真实或未撤销。消息key由expected固定，
response不能发现新key/算法，代码不收外部callback/代码路径或verified标志。

current任务使用CT320同类成熟JCS/固定detached Ed25519任务对象，不写crypto实现或
新增包。比较cached Boolean和泛化currenthead两路后选最小领域adapter；没有新trustroot/
公开协议/Kernel类型/Port，也不批准算法/实现。2个role map与7个完整read参数在展开前
限长，消息64KiB；预算不是OS硬界。签名和status即便全为合法形状仍是unresolved。

结果固定七flags false，任务不刷新source/current/read/use。其它DCD/registry/policy/
Grant/Environment/lifecycle/actor/source治理与material、原predicate/approval/Credential等
current关系继续；普通合法获取全部输入、完整原source信任、实际机制验证和actualboundary
排序仍未闭。CT322的空approval/Credential声明不证明N/A。本片不执行S1–20、protected
read、真实crypto/Scenario/SDK/VM或平台Gate，安装执行关闭，完整C2/C3原退出保持。

## 验证状态

首轮14项通过，随后补map展开前长度/精确字段预算及定向测试；最终current与42文件noGit各15项、10路径/5链接/AST/UTF8LF/Git及tool/accepted前后通过；
精确修正candidate双独立审查各0/0/0。CT322默认118项组合及旧未变scope证据复用，不加总当
当前全域Conformance或C2/C3完成；完整组件all仍240秒、显式suite仍90秒。

首轮双独立审查同报一个P2：跨层known-fork收集漏actual-only DCD/disclosure，以及
缺response/Task时的派生DCD/DHD/OAD wholeRefs。已用actual-only两反例及缺response的
三种wholeRef反例复现，组合17项有5个预期拒绝未发生，原日志保留。修正显式收集
全部actual/expected声明及其全部已知派生wholeRefs，不依赖Task生成；修正current及42文件noGit各17项、10路径/5链接和tool/accepted前后通过；精确修正增量
两路独立复核均0/0/0，原P2关闭，无新增finding。其余原current/信任/合法read/use准入边界保持，不以flags false免责。

有限交付accepted。两人直接读作者收据，仅静态复核，未执行或独立重跑；实际backend
metadata不可见。最终源码/断言保持17项验证状态，旧未改scope证据复用，不累计当全域。
