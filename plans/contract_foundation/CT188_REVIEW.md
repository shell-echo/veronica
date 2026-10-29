# CT188 认证工具候选锁定与获取阻塞的验证/审查

`blocked / auth-probe-artifacts-unavailable`。本片只处理 Repository 工具候选，不是
真实 provider、Lineage/BP03 治理、服务部署或平台 Gate。CT187 原输入接入仍 blocked。

[计划](../CT188_AUTH_PROBE_TOOLCHAIN.md) 与[核验/未准入范围](AUTH_PROBE_TOOLCHAIN_ADMISSION.md)
固定 Keycloak/JDK/第三方报告，按 exact URL/size/SHA、源码来源、许可证/已知安全
信息/升级退出处理。三项官方元数据与 JDK publisher checksum 和锁一致；实际报告
摘要通过，83 项公开 advisory 无分页。未验 PGP、未独立扫描完整传递漏洞，range
冲突不猜成无风险。报告不是实际二进制完整 license/依赖闭包。

两二进制初轮连接失败且零字节；只有恢复 Keycloak 明确超时，随即停止、JDK 未恢复。
初轮具体原因未保存，不推定两者均超时；五个零字节 part 保留，
获取进程已结束。没有解压、执行 Java/kc 或服务/realm/client/用户/secret。原定
执行前复核与版本诊断未执行，独立双审只审锁定/实际核验与停止记录，不给未具备
的运行前提准入。工具状态继续 blocked，不能称工具或真实认证通过。

实际报告文本解析与 exact 锁/元数据核对已完成；11 路径、962 个本地链接/锚点、
UTF8/LF 及 git diff --check 通过。122 保护输入/17 r31 包/56 受测机器文件、
26 CSV/原 source binding 保持；r31/r30 当前与分别仅包无 Git accepted 消费、
原 admitted 工具前后核验通过。初轮两路独立双审均仅 1 项 P3/minor：初轮
URLError 没有具体 reason，不应概称两包超时。第 1 轮统一收紧为两包初轮连接
失败、仅恢复 Keycloak 明确超时且 JDK 未恢复；当前 scratch reason 同步更正并
保留原副本。修复后的精确双审各 P1/P2/P3 与 blocker/major/minor 均 0/0/0，
无必要 finding，集中返修 1 轮；被审的是锁定与停止记录，不是未具备的执行准入。

旧 51 项 current/no-Git 与 377+377/246 只按未变 Contract/
测试/原工具依赖复用，本轮不重跑或新增真实认证/合法读取正例。

主会话唯一 writer；未参与写入者分别做来源/权威/生命周期和技术/资源/证据的
精确双审，沿用已确认角色及 runtime metadata 限制，不递归委派。必要 finding
未闭停止后继，最多两轮集中返修。三实质已冻结，只在八状态白名单内收口并最终精确复核；
已授权提交推送/建 PR，留待人工亲自合并，核当前分支本地远端一致。
