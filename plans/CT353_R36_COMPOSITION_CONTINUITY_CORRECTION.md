# CT353 r36 composition continuity correction

`accepted有限修正`。本片处理对 CT349–352 合并候选的独立复核反例，保留原 Blueprint、
其他局部证据和全域 C2/C3 退出条件，不将此前局部通过当本次缺口已关闭。

## Scope and ownership

主会话唯一 writer。白名单：本计划、plans/README.md、STATUS.md、
plans/contract_foundation/C2_C3_COMPLETION_PATH.md、CT352 计划；
spec/contract/source_inputs/{credential_r36,dispatch_r36,provider_convergence_r36,capacity_r36}/
中的实现、README 和相应 tests。其他路径只读；独立 reviewer 只读精确 candidate Commit。

- Credential 的永久 allocation/grant claim 已存在但本实例无历史时 unresolved，
  不从空的局部 use state 重新初始化 active/1。
- Dispatch late evidence 保留历史，撤销旧 retry grant；显式后继必须消费完整 operation cut。
- Convergence 的后继必须消费所有已接受 observation/control，旧 cut 不可变成有利结果。
- Capacity lifecycle 要求显式 current authorization；所有 denied admission 保持历史结果。
  missing/unknown/policy drift 不产生 positive，后续评估须明确而不覆盖已发行 denial。
- late evidence 阻断重叠 bucket 的 attach/renew；cleanup/release 保持受保护收敛路径。
  reservation identity 与 predecessor Digest 不因 request ref 中的路径片段发生碰撞。

## Authoritative inputs and implementation choice

唯一领域权威为完整 accepted r36，见 BLUEPRINT_INPUT_SCOPE.md / R36_BLUEPRINT_ACCEPTANCE.md。
重点 member04 Credential finite use、member08 immutable append/versioned current、Dispatch
knowledge/reconciliation、Provider convergence、Capacity authority。CT349–352 计划定义局部范围。
本片复用标准库 dataclass/json/hashlib 与既有串行有限模型；不引入服务/依赖，不自建
分布式共识或真实 credential resolver。状态连续性不可证明就拒绝，不模拟恢复出的许可。

## Non-goals and stop conditions

不认证真实 source/current、合法 ordinary read、物理事务/容量/secret release，不连接网络、
外部 Provider 或 runtime/Gate。真实服务、持久/分布式 CAS 和全域 C2/C3 仍 unresolved。
输入/范围/验证改变先更新计划；发现跨 owner grant、history loss 获新额度、incomplete cut
获 positive、重复 effect 或未关闭 finding 时停止受影响后继写入/推送，保可审查 diff。

## Verification and acceptance

从 reviewer 反例构造定向 regression：两个 Registry 共享 claims 后不可双消费；late success
在 retry begin 前阻新 attempt；late observation/control 后旧 cut 拒绝、完整 cut 可受显式
后继消费且历史不变；denied 重放不可变 allowed；省略 auth 的五类 lifecycle 不写 successor；
release/新 admission/late evidence 后禁止 attach/renew；恶意 request ref 不碰撞。
运行四模块 launcher、内存 compile、git diff --check 与实际路径检查；复用未受影响
Memory102/Provider93 当前证据。两位未参与修改 reviewer 审精确 candidate Commit，非零
finding 全闭才接受/推送。Repository review 不构成全域完成或平台 Gate。

## Rollback, deviations and remaining risk

以新显式 Commit 修正，不重写已提交历史；必要时另行索引回滚。当前无偏差。
共享字典、status/ref/clearance 仍是合成前提，不证明权威存储、认证、物理收敛或生产状态。

## Current validation

Credential20、Dispatch23、Convergence14、Capacity26 定向测试通过；四模块内存编译、
实际 changed path 与 git diff --check 通过。
精确修正 candidate 独立 boundary/semantic review 各 P1/P2/P3=0/0/0；全部本片反例闭合。
不据测试数或 Repository review 关闭全域或未受测服务证明。
