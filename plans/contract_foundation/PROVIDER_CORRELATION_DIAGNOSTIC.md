# 一次有界关联诊断：范围与当前证据

[CT192](../CT192_BOUNDED_CORRELATION_DIAGNOSTIC.md)在所有者明确授权下，只对一次
新的本机私有实例核预选端口与可见监听归属。当前 `accepted / bounded-correlation-diagnostic-subset`，
唯一实际诊断已完成关联；CT189 仍 blocked，未证明正常生命周期。

## 前置与风险决定

复用原 catalog 的 Keycloak 26.8.1、Temurin 21.0.13+9 Darwin arm64 及原 notice，
新实例独立展开，旧缓存/实例/结果只读。原组与清理未知标记先核，平台/空间/
权限、原包大小/SHA、原工具、旧记录和保护输入重验后，再以精确提交独立复核。
不因目录或旧版本输出给予服务/身份权限；不借本次重置旧运行额度。

当前前置实查通过：Darwin arm64、空间超过 2GiB，原组为空、无清理未知 marker，
已知旧端口查询有效无匹配；未访问或停止外部进程。原三包大小/SHA、原工具
payload/mode、旧 JDK、旧两次结果/日志、125/17/56 保护集及 26 CSV/binding 保持。
owned 根切换的三项定向验证通过，观察/HTTP/清理源码保持；独立执行前审查
已通过，已审配方/脚本在调用前核字节，关键门槛用显式失败，不依赖 assert。
普通和优化模式的六项漂移反例均在消耗调用前拒绝。

原 PGP 未验、完整传递许可/安全认证未闭及 best-effort notice 的局限保持。
本片接受风险只限开发工作站、短时 loopback、无真实数据和操作员凭据；其它
本机进程可能访问端点，不称多用户/网络隔离。新增环境不继承本片结论。

沿用原启动与资源边界：固定 IPv4、dev-mem/local cache、关闭 health/metrics，
唯一允许 listener 为预选 `127.0.0.1:P`，固定 master discovery 匿名读取；120s
共用预算、1s/64KiB HTTP、严格响应/归属复核，禁 attach/perfdata/dump，私有
home/tmp/error、512MiB heap/256MiB metaspace/2 CPU、8MiB 日志。实际自有组
TERM/必要 KILL 并核组/端口，未知留现场，结束后不重试。JFR/agent/DTrace、
真实身份/治理、登录、发证/introspection 和远端 IdP/DB 均不在范围。

## 可接受结论的边界

新实例在 Popen 前独占写 expected；同次 typed owned/global P 行、ps 成员和
真实时间窗可比较 P 与被拒地址，但不证明创建调用栈或因果。有效拒绝行也须
先有界保存全机 P 观察，随后零 GET、停止。任一查询失效仅保留已取得部分。

只有 expected/独立 argv 摘要、实际非空监听与全机 P、完整窗口及原包/JDK/
组/端口后验均可证，才接受有限关联诊断。安全拒绝可以满足该有限目标；
passed=false、必要 KILL、未就绪不能改标为正常停机或生命周期通过。观察不全
或清理未知则关联仍 blocked，不以再次运行补证。

## 当前结果与后继

唯一一次实际结果如下；旧两次实例缺失字段不回填。

| 观察或后验 | 实际值及意义 |
| --- | --- |
| 启动前目标 | P=55206，origin 固定为 http://127.0.0.1:55206；expected 文件与 result 一致，固定 argv 摘要独立重算匹配 |
| owned 监听 | 32 个 startup 样本中仅最后一项非空：PID=PGID=29392（自有组）、FD=183、127.0.0.1:55240；同次成员和端口核对成员均仅该 PID |
| 窗口与 P 查询 | 启动后 19.381790–19.482509s，ps/owned lsof/全机可见 P 查询顺序完整，P 行为空；不是原子快照 |
| 严格判定 | Q=55240 不等于 P，拒绝，零 discovery GET，ready=false、passed=false；未放宽允许集 |
| 停止 | TERM 后必要 KILL，exit=-9；控制器含清理 22.641s，整体调用 26.098s，不是正常停机通过 |
| 独立资源/完整性后验 | 组空，P/Q 均无可见 listener 且可重绑；新 JDK 459 文件/550 条目与原归档字节/过滤后模式匹配，原包/旧记录/工具/保护集保持 |

按先验场景的实际结果双审均为 P1/P2/P3 与 blocker/major/minor 各 0/0/0，无
必要 finding。有限关联完成，服务生命周期仍未通过；[验证](CT192_REVIEW.md)
区分复用、定向新测和真实结果。这里的 PID/FD 只是采样归属，不是领域身份，
端口差异不证明 Java 创建点、原因或无害性。本片已用完唯一调用，不再启动。

后继应单独定位该额外监听的创建来源，核新的观察/运行前置后才决定配置或
工具变化。当前 r31/C1、旧机器锁/26 CSV、真实身份/治理/current、合法 A/B
与 C3 整体均不因本片提升。
