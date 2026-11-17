# CT321 r36 Scenario 原子注册与恢复关系

## 状态、目标与输入

`accepted / r36-scenario-registration`。主会话唯一writer，从干净已推送CT320锁定
execution baseline于会话；依赖CT320/319/318/317，非main消费。前两片PR受浏览器控制
阻塞，body/推送证据已保存，不预称已建。完整C2/C3原退出条件继续。

权威为完整 [accepted r36](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/README.md)
member10:25–48、89–99/S1–7及member01:35/39/93–122、有效BP05-001-R2。
CT319完整native/独立选择为实际内容入口；CT320不是source authentication通过输入。

## Scope、比较与 Non-goals

编码一个逻辑Scenario authority key下的immutable完整内容、永久version claim、独立
request namespace、历史幂等结果、durable publication及expected-audit义务的同一事务，
restart/recovery校验与独立checkpoint比较。不同opaque版本共存，不产生Scenario head/
replacement/revoke/current；不同request重复版本本有限profile拒绝，原幂等精确retry只
恢复历史收据，不刷新权限。changed payload或永久claim冲突拒绝，未知不作为新authority。

比较纯内存tuple模型、现有OAD owner-local SQLite适配和新数据库框架：复用当前精确
准入runtime已有SQLite及CT184/185受限事务模式，真实测试本片独占合成数据库中的commit/
rollback/reopen。小领域适配器承载Scenario语义，SQLite connection/SQL/table不进公共Contract。
不复制OAD restrict/supersede/current含义，不引入installer/新包/真实服务。既有成熟JCS/schema
及native闭包复用，不自写通用框架；重复小事务护栏是维护成本，C4仍未选唯一实现。

调用方必须先独立提供exact logical key和expected checkpoint；新空数据库不能满足非空
checkpoint。显式create仅用于已分配私有合成storage，不能从空store/新process/自算checkpoint
推新权威；checkpoint真实性、唯一实际writer和防外部回滚属原source服务前置，未闭。
不做source/read/authentication、授权签发、密码、实际Scenario注册服务、publication发送/
AuditRecord写入、Inbox/跨owner事务、Applicability/运行/Gate。SQLite合成验证不证明真实
物理durability/OS资源/生产。全部准入flags false，不标S1–20/49case已执行，不升全域。

## 所有权、白名单与验证

主会话唯一writer。白名单：本计划、STATUS.md、plans/README.md；contract_foundation/
{R36_SCENARIO_REGISTRATION.md,CT321_REVIEW.md,C2_C3_COMPLETION_PATH.md}；
spec/contract/source_inputs/witness_scenario_r36/{registration.py,tests/test_registration.py,run.py,README.md}。
私有证据仅.checks/ct321-20261117/；复用CT319精确工具，不改外部、工具或既有codec。

只运行新registration suite，旧未变证据复用。原规范推正常/失败/边界：完整native注册、
两版本同key共存、key替换、同version异content/不同request、request不由payload选namespace、
精确retry/响应丢失/changed payload、commit各成员故障回滚、publication/audit pending、
reopen/缺失或损坏历史/独立checkpoint漂移、新空store不能代非空、资源预算/严格类型、
unsafe SQLite isolation/journal/synchronous与临时表遮蔽。私有合成DB连接全部关闭再清理。
current/noGit同suite、工具/完整accepted输入pre/post、-I/-S/-B/minimalenv、路径/链接/
UTF8LF/AST/Git检查。高风险双独立只读审精确candidate，按CT319相同显式配置及限制；
必要finding关闭，结果/局限如实登记，不把SQLite测试提升为真实服务或S1–20运行。

## 停止、Rollback、偏差和风险

输入/范围/验证实变先停更新计划；并发writer、工具/恢复漂移、必要finding、未知source
被当有效checkpoint/authority、注册或运行误提升即停受影响动作。Rollback新显式Commit。
提交/push/PR授权沿用，人工最终合并。保必要工具/收据，只清本任务明确可再生且无用途产物。
真实source/independent trust/合法读、原current/actualconsumer、外部checkpoint锚定/唯一writer/
物理事务/OS/kernel资源/运行Gate及全域C2/C3仍未闭，真实安装执行关闭。

## 当前验证

current与38文件noGit各19项registration合成测试通过，10路径/6链接目标、UTF8LF/AST/
白名单/Git及工具/accepted输入pre/post通过；原初轮断言类型错误已修，保留失败收据。
旧suite按未变scope复用，精确修正candidate双独立只读审查各0/0/0；本地合成关系不提升真实服务。

首轮双独立审查报告同一P2：非STRICT SQLite的TEXT/NUL及遗漏metadata字段可绕过
物化前预算。新增反例已复现；首次反例suite另含ordinal更新违反唯一约束的测试设置
错误，已限定ordinal=0，原失败日志保留。修正对所有实际读取字段先验storage class，
TEXT/BLOB按CAST AS BLOB字节长度限额，INTEGER按精确类型及有界非负值检查；200字符
text保留最多800 UTF8 bytes，不把字节限额错误缩成200。修正current与38文件noGit各22项通过，10路径/6链接及工具/accepted pre/post通过；
两位原独立审查者增量复核各blocker/major/minor及P1/P2/P3=0/0/0，原P2关闭。
两人仅静态核精确修正与直接读收据，未执行代码/独立重跑；实际后端metadata不可见。
最终六Markdown仅登记已返回结论，代码/断言不变，定向检查复用最终22项证据。
