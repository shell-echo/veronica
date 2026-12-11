# CT320 r36 Scenario 来源角色与验证载荷

## 状态、目标、输入

`accepted / r36-scenario-source-verification-content`。主会话唯一writer，干净CT319
已推送交付为execution baseline（精确值只在会话/私有收据）。依赖CT319/318/317，
非main已消费声明。CT319 PR尚受浏览器控制阻塞，材料保留；本片不把它说成已建。

权威为完整 [accepted r36](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/README.md)
member10:25–99/S1–20、有效BP05-001-R2；尤其64–72的独立可信输入/approved机制及
74–87的普通合法读取/无自认证。member01原owner/身份边界及member04既有独立信任
规则保各自scope，不把OAD A/B专属规则复制为Scenario读豁免。C1/包外接受选择沿CT319。

## Scope、方案比较与 Non-goals

目标是可送交独立验证机制的完整绑定载荷，实际连接CT319两侧完整native closure。
编码独立预选的Scenario owning role/逻辑identity、source边界、actor/lineage、query/
consumer/occurrence/representation、原source cut、governance/trust-policy/material epochs、
精确验证material及机制制品选择，拒绝从response/header/self-signature/Blueprint tuple选根。
输出固定私有JCS消息的detached Ed25519验证任务，含精确签名/公钥/机制制品/完整消息，
不接受caller callback或verified Boolean。真实来源服务、approved机制和治理根仍须原owner实现。

比较既有Sigstore/TUF供应链验证、DSSE/JWS envelope和直接native bytes：前两者不分配
Scenario的独立信任/合法读且其当前执行未准入，直接native bytes缺query/cut/consumer/
epoch绑定。选择复用已准入严格JSON/JCS，补有限领域消息与Ed25519任务类型；不自写密码
验证器或通用签名框架，不安装新包。此片只规范待验证输入，不宣称密码机制已批准/执行。
成熟密码实现应在后继独立准入后消费该任务，不由源码执行不可信机制制品。

不新增Scenario trust root、current/head/revocation fact，不把cut/ref/epoch labels当真实
治理事实。不签名或验证真实密码，不产生source/current/read/use/Witness/Gate准入；
不提供ordinary Handling/finalOAD/disclosure实现、注册事务或真实读取服务。本片不能替
完整C2/C3或S1–20/49架构case；服务未部署不免后继规范关系。

## 所有权、白名单与验证

主会话唯一writer。白名单：本计划、plans/README.md、STATUS.md；contract_foundation/
{R36_SCENARIO_SOURCE_VERIFICATION.md,CT320_REVIEW.md,C2_C3_COMPLETION_PATH.md}；
spec/contract/source_inputs/witness_scenario_r36/{source.py,run.py,README.md,tests/test_source.py}。
私有证据在.checks/ct320-20261117/，复用CT319已核精确工具，不复制/修改工具或旧源码。

测试只运行新source suite；既有native/selection/window未变证据复用，实际调用新组合边。
独立fixture固定正常/完整native、角色/key/material/机制/actor/lineage/source/cut/query/
consumer/occurrence/representation/epoch替换、missing与known冲突、重放/签名改写、长度/
类型/Unicode预算；固定独立JCS签名消息预期，不从生产输出构造expected。
不执行Ed25519、签名服务、SDK或真实Scenario。按既有离线工具准入用-I/-S/-B、minimalenv、
完整工具及accepted输入pre/post；current/必要文件noGit、路径/链接/UTF8LF/AST/Git检查。
实质candidate双独立只读语义/边界审精确Commit，配置及限制同CT319；必要finding先关闭。

## 停止、Rollback、偏差与风险

输入/范围变化先停并更新计划；来源真实性/密码执行误提升、治理角色无依据、工具漂移、
并发writer或必要finding即停受影响动作。Rollback新显式Commit，不重写历史。提交/push/PR
授权沿用，人工最终合并。只清自有无用途生成物，保工具/必要证据。
验证任务本身不是验证结果：独立provisioning、material真实性/当前撤销、机制批准与执行、
合法获得/披露、original current/actualboundary、完整注册事务和全域C2/C3均继续，安装执行关闭。

## 最终验证与审查

current与36文件noGit各13项新source合成测试通过，10路径/6本地链接目标、UTF8LF/
AST/白名单/Git及工具/完整accepted输入pre/post通过。未变CT319/317/318证据按原scope
复用，不重跑无关suite，不累加为全域。两名未参与设计实现者从原文独立推导场景后
审精确candidate，语义/边界各blocker/major/minor与P1/P2/P3=0/0/0，无finding。
两人直接读作者收据，未执行代码或独立重现测试；独立后端运行型号元数据不可见。
最终六Markdown仅登记返回结论，已测代码/断言不变，作者定向核查。暂无交付后返修。
此有限交付accepted不批准密码profile或真实source/read/current，完整C2/C3继续。
