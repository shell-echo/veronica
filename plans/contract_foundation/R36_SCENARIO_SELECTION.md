# r36 Scenario 精确选择内容关系

[CT317](../CT317_R36_SCENARIO_SELECTION.md)在完整 accepted r36 下新增独立有限 C3
组件 [scenario_exact_selection](../../spec/contract/source_inputs/scenario_exact_selection/README.md)。
不依赖未合并的其它切片，不改旧 r34 native Scenario/branch 或任何原表/锁。
当前有限交付已完成定向测试与精确独立双审各0/0/0；不是正式 Contract 发行或完整 Scenario source/use 实现。

## 权威、关系与可验证范围

权威为完整 [r36 member10](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/10_KERNEL_WITNESS_AND_EVALUATION.md)
25–48、64–99，及 [member01](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md)
39、216–223、同包有效 ADR-BP05-001-R2。完整 C1 与独立接受预期见
[输入选择](BLUEPRINT_INPUT_SCOPE.md)和[包外 tuple](R36_BLUEPRINT_ACCEPTANCE.md)。

| 原规范 / case 的有限子关系 | 编码与断言 | 未证明部分 |
|---|---|---|
| member10:25–33；S2/S3/S18 | 完整版本 Ref、whole bytes/Digest 与独立 expected 精确相同；没有排序或 latest resolver；两个版本可分别匹配 | actual native 内容闭包、真正可使用性和原 inputs/current |
| member10:35–38；S4/S5 | logical key 含 owning authority 与完整 space/namespace-owner/local-identity；不含 revision/Digest；已知 full version 的 Digest 冲突拒绝 | 真实唯一 writer、永久 store/claim 完整性和恢复 |
| member10:39–48；S6/S7（仅保留边界） | 无写库/注册/幂等或 fresh-authority 输出；缺 selected claim 保 unknown | 完整事务、request namespace/retry/publication/expected-audit 与耐久恢复，全部待编码 |
| member10:64–72；S15 | fixed role/type/header 只结构相等；任何成功结果仍 unresolved，source_authenticated/current/read/use 全 false | 独立 trust 输入、成熟验证机制与 native source、合法获得/独立 expected |
| member10:74–99；S8–14/S16–17/S19–20（仅保留边界） | 无 read/use/runtime/Witness/Gate 授权输出；replay 不刷新，unknown 不掩盖已知内容冲突 | window/time、ordinary Handling/final OAD、披露、原 current、actual/历史/在途/late/cleanup 等规范关系，全部待编码 |

这些是 case 的局部内容子关系测试，**不把 S1–S20 或原49架构 case 改标已执行**。
body 在此为有界完整 bytes 比较对象；即使 `abc` 这种非 Scenario 内容也可能和独立
预期相等，因此始终保 complete native closure 未证明，不能作为 Scenario 合法内容。
旧 CT281/282 的 r34 closure 不能直接接上并声称 r36 native closure 已闭。

## 私有输入、失败与信任边界

冻结 typed Identity/AuthorityKey/Ref/Content/Claim 没有外部 parser/resolver/源码 URI。
它们是 adapter-private 值，并非新的平台 fact 或 wire。Ref 的结构角色不是 issuer
认证。实际与独立预期都须重算整个字节串 Digest，再精确比对完整 Ref/bytes/key；
独立预期须先由调用方固定，不能从实际收到的数据自行复制获得信任。

claim 集合仅是当前给定的 claimed knowledge，最多128项，不是权威 store。检查所有
给定记录，包括非所选版本之间的已知冲突。选中版本没有记录时保 unknown；有记录
也不证明其原源/完整性/永久性。不见不等无，空集合不等新 authority。不产生新 claim、
current head、注册结果、历史恢复或幂等结果；不同空间/identity 不因相同 revision 冲突。

每个匹配结果固定 unresolved，八类未证及七项 false flags 不可在初始化中改为成功。
重复比较不推进原 source/current/时间/permission。本地 Rejection 只是内容关系不满足，
不是平台 Witness 或 Gate failure。无任何字段可配置 source 机制、policy 或算法。

## 后继与当前状态

后继先接 r36 完整 native Scenario/branch/coverage 与独立完整选择，再接原 source 的
可信角色/认证机制及普通合法读取/当前输入、条件 window/time 与 phase-specific consumer，
注册的 claim/idempotency/publication/recovery 是另一受控事务边。必须实际编码并测试
正常/拒绝/unknown/replay；不能用 unproven 清单或服务未部署永远替代这些必需 C3。

本片允许已有 host Python 仅执行 repository 标准库合成内容关系测试；不使用缺失的
旧 CT01 runtime、不装包/下载/执行 SDK/VM/密码验证器/真实 Scenario。当前/no-Git各29项合成内容测试通过，精确独立双审各0/0/0；结果见[审查记录](CT317_REVIEW.md)。完整 C2/C3、所有原父/传递和
CT309仍未闭，真实安装与执行前置保持关闭。
