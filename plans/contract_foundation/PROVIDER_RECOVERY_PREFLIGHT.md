# Provider 恢复前置与监听观察能力

[CT191](../CT191_LISTENER_OBSERVATION.md)只交付同次观察及工具可达性评估。实际
provider 仍 [blocked](CT189_REVIEW.md)，本片不启动 JVM/JAR/Keycloak，不修改
原生参数、权限、依赖或监听允许集。原[静态来源](PROVIDER_LISTENER_PROVENANCE.md)
中的条件候选和未知因果保持。

## 当前可取得的证据

原 ps 查询给出某一时刻属于自有组的 PID；原 lsof 已有 PID/FD 等机器字段，但
控制器仅留下地址。依据 [lsof process/file sets](https://lsof.readthedocs.io/en/stable/manpage/)
及本机 `-F` 字段帮助，现用 `p/g/f/n` 保留 PID/PGID/FD/地址关系。owned 与全机
选定端口查询复用同一结构解析；缺关系、歧义、告警、非预期退出或状态/输出
矛盾均失败，包括同一 PID 重复 process set 产生的冲突关系。有效查询无匹配
记空数组；若 ps 成员为空则明确 listeners_skipped=empty-members，空 owned 行
由该成员集推导，不执行 lsof，也不生成其查询窗口。观察失败不补空数组。

结果的 expected 仍来自启动前独占记录；samples 中每次 startup/readiness 都
先追加阶段，再保存 ps 成员与 lsof 行，补全有界全机预选端口查询后才判定，
包括 owned 行为空或将被拒绝的情况。观察失败保留已取得部分、停止后继。
每个样本保留相对 monotonic
时间界：started→members_observed 是 ps 窗口，listeners_started→listeners_observed
是实际执行的 owned lsof 窗口，跳过时这两字段不存在；port_started→port_observed
是全机选中端口查询窗口。
读取后的额外成员复核另有 port_members_started→port_members_observed；首次
端口核对复用同样本成员，不冒称额外执行了一次 ps。

每条 owned 行仍须是唯一预选 `127.0.0.1:port`、PID 属于该次成员且 PGID 是
自有组；全机该端口也只允许一条符合归属的行。多 FD 同地址不去重、不豁免。
全机行及核对时成员在判断前保存，discovery 之后再次采样和判断；额外监听、
消失、错误归属或共同占用使结果失败。格式/观察异常只保留已取得的部分字段，
不把未取得的部分写成“已无监听”。所有失败仍沿原清理路径。

这些是有限采样，不是原子快照或创建事件；PID/FD 可以复用，不能据此认证
持续性。当前同组的合法 PID/FD 变化本身不证明失效，仍按每次当前唯一归属
核对。旧运行未保存的预选端口、FD 与窗口不能补回，也不能推导 Java 创建栈。

## 创建栈的成熟候选与边界

| 候选 | 当前已核能力及未闭前置 |
| --- | --- |
| 原 ps/lsof | 无需新包/权限即可取得选定行的可见归属和查询窗口；不能给出 Java bind/listen 调用栈。保留这些字段只修复丢失观察，不是自写网络 tracing。 |
| JDK 21 启动式 JFR | [官方配置说明](https://docs.oracle.com/en/java/javase/21/jfapi/flight-recorder-configurations.html)及原包 default/profile 配置有 SocketRead/SocketWrite；这些不是 bind/listen 创建事件。启动参数可开启录制而不依赖 attach，但需新的参数、录制文件/资源边界与能力验证；本片未录制，也未证明标准配置能定位创建点。 |
| jcmd / attach | 原配置含 DisableAttachMechanism 与禁 perfdata。[JDK 21 java 说明](https://docs.oracle.com/en/java/javase/21/docs/specs/man/java.html#advanced-serviceability-options-for-java)明确 attach 禁用影响 jcmd 等工具；[jcmd 使用要求](https://docs.oracle.com/en/java/javase/21/docs/specs/man/jcmd.html)不能代替目标可连接验证。当前边界内不选择该路径，不启用 attach。 |
| macOS DTrace/dtruss | 本机工具文件存在，但未执行目标诊断，探针权限、覆盖和 Java 栈能力均未验证。[Apple SIP 说明](https://developer.apple.com/library/archive/documentation/Security/Conceptual/System_Integrity_Protection_Guide/RuntimeProtections/RuntimeProtections.html)对受保护进程的限制，不能直接推成所有自有 Java 都可用或都不可用。需另核权限和实际栈语义，不能仅凭文件存在准入。 |

不引入新 Java agent/第三方 profiler，也不自写 socket 拦截器。以上机制均是
技术候选，不改变 Veronica 身份、信任或当前读取权威；没有在现有边界内已证
可提供 Java TCP 创建栈的方案。

## 后继有限恢复条件

若后继目标只是补同次预选目标与实际监听的关联，应另立一次有界诊断计划，
明确与旧停止边界的关系，核原包/原副作用/运行风险、记录及清理前置，再独立
复核后决定是否执行。必须保留首个异常即停和严格允许集，结果仍只能是关联
观察；未取得创建证据不能写成根因已明或直接准入服务。

若目标包括创建调用栈，先选能证明所需事件/权限/开销的成熟机制，单独评估
新增参数、产物、权限、版本/许可/来源和失败清理，再建独立有限实施计划。
本片不授予任一路径的新启动、自动恢复或忽略额外 loopback 的例外。
PGP、完整传递许可/安全认证、真实身份/治理/current、合法 A/B 与 C3 整体仍开放。
