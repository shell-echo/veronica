# CT191 同次监听归属观察与恢复前置

## 状态与 Scope

`accepted / listener-observation-subset`。CT190 已保存未来启动的预选目标，但
原控制器仍丢弃 lsof 的 PID/PGID/FD，读取后的复核及全机选定端口查询也未完整进入
结果。本片保留这些同次可见归属记录和阶段/相对时间，并核对取得创建栈的
成熟工具是否符合现有保护边界；不把观察字段当创建来源证明。

## Non-goals 与适用输入

本片不启动 Keycloak/JVM/JAR，不启用 attach、JFR、Java agent、DTrace 或新依赖，
不增加权限/更改 JVM 参数，不放宽唯一 IPv4 loopback listener、固定 discovery/
issuer/token、120s 总预算、1s HTTP 或 TERM/KILL 收敛要求。不重试旧实例或补造
它们的预选端口/PID/FD，不修改 Blueprint、Contract、Application、catalog、
机器锁、26 CSV 或原治理供给。旧原生返修边界保持，不以新计划重置。

输入为 [CT190](CT190_LISTENER_PROVENANCE.md)、[静态来源](contract_foundation/PROVIDER_LISTENER_PROVENANCE.md)、
[CT189](CT189_PROVIDER_LIFECYCLE.md)及[运行边界](contract_foundation/PROVIDER_LIFECYCLE.md)。
Veronica 唯一架构保持完整 accepted r31/C1；新字段只属 Repository 诊断。
原 catalog 及工具准入局限保持，官方工具文档只作技术参考，不成为领域权威。

## 选择和实际可达范围

复用原系统 lsof 的机器字段和已有 ps，标准库只做最小结构解析；不自写 socket
拦截器或以厂商日志猜创建栈。已有 `-F` 支持 PID、PGID、FD、Internet 地址；保留它们
无需新包或目标进程权限变化。对 JFR、attach/jcmd 和系统 tracing 的比较及仍缺
前置单列说明，本片不执行这些工具的目标诊断。

owned 与全机选定端口两类查询共用解析；地址、PID/PGID 和 FD 关系缺失、字段歧义、
错误退出/告警或状态与输出矛盾时失败，不把坏证据当空集。每个 owned 查询在
判断前保留原行关系，owned 行 PGID 也须属于自有组；启动采样与 discovery 后
复核分阶段记录；每个成功取得 owned 结果的样本均补全有界的全机预选端口
查询及成员，包括 owned 为空或待拒的情况，再判断。任一观察失败则保存已取
部分并失败，不继续 GET。空成员明确记作跳过 owned 查询，不生成未执行的
lsof 时间窗。时间界来自同次 monotonic 相对值，不声称原子快照
或整个生命周期。保持严格一行/精确地址/owned PID 检查，不 dedup 或新增豁免。
未知/额外地址与端口共同占用仍零 GET 或使最终结果失败，并按原策略清理。

## 所有权和路径

主会话唯一 writer，直接负责设计、实现和整体验收。有限工具可达性子问题只读
取证，不评审自己的材料。两位未参与设计/实现者先按原边界列验收场景，再独立
审查精确提交；不递归委派，不改模型/代理/权限配置。

9 个 writer 路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/
PROVIDER_RECOVERY_PREFLIGHT.md、CT191_REVIEW.md、PROVIDER_LIFECYCLE.md；tools/auth_probe/
README.md、provider_lifecycle.py、test_provider_lifecycle.py。新 scratch 只在
plans/contract_foundation/.checks/ct191-20261029/；测试使用该处独占子目录。
旧 native 记录、原包和 CT190 来源说明只读。Git 执行基线仅留任务上下文。

## 验证、停止与 Rollback

依据 lsof 原字段说明及 CT189 的先验精确监听/归属要求，验证多 PID/FD 正常
解析，缺字段/错归属/重复歧义/退出与输出矛盾拒绝；拒绝前保存真实行和成员，
startup/readiness 阶段有序，GET 后换 listener 或端口共同占用均失败且证据保留。
控制器观察贯穿正常/失败路径，因此重跑受影响控制器测试文件，含 CT190 前置
记录；OS fixture 仅为 CPython/系统命令，不作 Keycloak 或创建栈证明。

检查路径、UTF8/LF/本地链接、git diff --check、125/17/56 保护输入、26 CSV/binding、
旧原生记录与原三包摘要；原工具前后核验。原架构/Contract 代码未变，复用原
r31/r30 当前及分别仅包无 Git 消费证据，不新跑旧业务全量。

输入/摘要漂移、必要审查未闭、需新依赖/权限/运行边界，或清理未知，即停止
受影响操作，保留现场并先更新计划。原生服务本片始终不启动。Rollback 使用
显式新提交；不重写共享历史，不覆盖用户工作。

## 偏差与剩余风险

暂无范围偏差。PID/FD 会复用，ps/lsof 查询也不原子；这些只说明各次有限可见
观察，不认证归属持续性或解释 Java 创建点。CT189 readiness/正常停机、真实
身份/治理/current、合法 A/B 及 C3 整体仍开放；本片不能直接授予下一次启动。

## 当前交付

同次 PID/PGID/FD、真实查询窗口、拒绝前全机选定端口和读取后复核已实现；
空组跳过显式标记，观察失败保留部分，重复 PID 关系拒绝。受影响控制器测试
文件 45 项通过（原 31 项及新增 14 项），保护输入/旧记录/原包和工具保持。
两位独立复核者按先验场景核对，P1/P2/P3 与 blocker/major/minor 各 0/0/0，
无必要 finding，详见[验证](contract_foundation/CT191_REVIEW.md)。

[恢复前置](contract_foundation/PROVIDER_RECOVERY_PREFLIGHT.md)区分当前可见归属
与尚未证明的创建栈；本片未执行原生或 tracing。下一目标和运行边界须独立
规划，不以此次观察交付解除 CT189 或更高层成熟度阻塞。
