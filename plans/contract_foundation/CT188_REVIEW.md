# CT188 实际工具包与有限诊断的验证/审查

`accepted / auth-tool-version-diagnostic-subset`。本轮原精确锁不变，以系统 curl 的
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

两位未参与相关设计/实现者先按原计划、原 catalog 与 vendor version.txt/JDK
release 列独立正常/边界/失败场景，再对精确配方和断言复核。原父退子留 P2 在
第 2 轮修复后两路执行前审查均 0/0/0，累计集中返修 2 轮。六项 OS fixture
通过，含父退子留与忽略 TERM；独立 PID 查询另证相关目标已消失。未单独执行
父先退且子忽略 TERM 的组合 fixture，成员循环由只读代码复核覆盖。

实际自有 java -version 与 /bin/sh kc.sh --version 各一次，分别输出 Temurin
21.0.13+9-LTS、Keycloak 26.8.1/JVM 21.0.13+9-LTS，退出 0、0.770s/0.338s；每次
发行文件/模式不变、组为空，私有 run 无文件。TCP 每条一个采样、均未见监听；
Keycloak 只采到当时 shell，不覆盖 Java 全生命周期，不证从未 socket/网络隔离。
实际结果已由两位未参与设计/实现者按先验场景独立验收，P1/P2/P3 与
blocker/major/minor 各 0/0/0，无必要 finding；OS fixture/自查未代替真实诊断
或独立验收。两位另行只读重算 964 payload/modes 均与 before 相同，输出文件
与记录一致、原进程 PID 已不存在。10 路径/969 链接及 UTF8/LF/Git 检查通过。

主会话唯一 writer；只读双审、不递归，沿用已确认角色/runtime metadata 限制。
三实质已冻结、仅八状态页收口后最终精确复核，提交推送/更新原 PR；
人工亲自合并，核当前分支本地远端一致。真实身份/治理/current 仍未具备，服务/
合法 A/B 及 C3 整体保持开放；未配置 realm/client/用户/秘密或运行真实认证协议。
