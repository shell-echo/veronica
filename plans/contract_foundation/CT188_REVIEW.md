# CT188 实际工具包与有限诊断的验证/审查

`in_progress / auth-probe-execution-preflight`。本轮原精确锁不变，以系统 curl 的
有界 IPv4/逐跳校验恢复两发行包，三制品实际大小/SHA 通过。旧初轮连接失败
原因未知，仅旧恢复 Keycloak 明确超时，未将新成功反推为旧故障根因。

[计划](../CT188_AUTH_PROBE_TOOLCHAIN.md)及[准入/局限](AUTH_PROBE_TOOLCHAIN_ADMISSION.md)
记录实际归档/许可、目录 SGID 过滤、展开 payload/权限和 wrapper 子进程 wait/
内置 exec。两包共 1,070 成员/542,811,085 展开字节，所有 964 常规文件与归档
逐一相同；无链接、越界、set-id 或组/其它人可写。报告 best-effort 和 PGP/完整
传递安全/许可证认证缺口不消失，不作服务/领域准入。

原输入核验首次因 scratch 缺两个 binding snapshot 失败，补齐后新 stage 通过：
r31/r30 当前及分别仅包无 Git accepted、原 admitted 工具前后、122/17/56 保护集、
26 CSV/source binding 均保持。旧 51 项及更早 377+377/246 仅按未变范围复用，
本轮没有重跑全量或真实认证用例。

实际执行配方及其 hash 临时提交未参与写入的两位 reviewer；六项 OS 进程配方 fixture（成功/非零/输出硬限/超时/父退子留/忽略 TERM）通过；
后两项以独立 OS PID 查询确认消失。两位执行前 reviewer 均发现父退子留清理
遗漏的 P2，已按实际成员修复、TERM/KILL 后有界确认；当前
独立执行前双审/版本诊断未完成，未调用新 Java/kc。主会话唯一 writer，子代理只读、不
递归委派；沿用已确认角色/runtime metadata 限制。集中返修累计 2 轮。两位独立 reviewer 已先依据原计划/catalog/两份 vendor
版本声明列验收场景，修复后需对照实现/断言复验，当前独立验收未完成。
新实际结果须另行精确双审，冻结三实质后状态收口再复核；提交推送并更新原
PR，人工亲自合并，核当前分支本地远端一致。没有 provider/realm/身份或秘密。
