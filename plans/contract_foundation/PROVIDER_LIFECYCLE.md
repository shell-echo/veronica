# 本机非生产 provider 的有限生命周期边界

[CT189 计划](../CT189_PROVIDER_LIFECYCLE.md)单独处理原 exact Keycloak/JDK 的临时
loopback 实例。版本诊断不自动授予服务准入，catalog 仍只是制品 provenance；
真实 source trust/治理/认证/current 供给和 C3 整体均未因此具备。

## 来源、安全和运行选择

复用 CT188 锁定并实际校验的 Keycloak 26.8.1、Temurin 21.0.13+9 mac/aarch64、
同 release notice。所有三包 exact 大小/SHA 在新实例展开前重算；保全部原通知、
拒绝危险成员，TAR 使用标准 data_filter 丢弃 owner/目录 SGID，拒绝文件 set-id。
新实例与原包/展开工具分离，允许厂商在新实例内生成 augmentation 状态，JDK
字节和模式须保持。既有来源/许可证/公开安全审查和局限见[工具说明](AUTH_PROBE_TOOLCHAIN_ADMISSION.md)。

PGP 未验、best-effort 报告及完整传递安全/许可证独立认证仍未闭。本次单独的
风险判断仅适用于本次授权的开发工作站、短时 loopback、无真实数据或 operator
凭据；不是对外服务/共享环境/生产准入。其它本机进程能够访问端点，初始化
页面也可能被本机进程访问；不把 loopback 当多用户隔离，发现竞争或其它异常
即停止。本机已有系统凭据不传给子进程，未声明主机不存在其它秘密或进程。

native 厂商 CLI 可直接复用精确包；Docker/Compose 需额外镜像/daemon 准入，本片
不引入。自写认证服务器不能替代真实 provider，不采用。工具仅用既有 CPython
标准库、系统 ps/lsof 和 curl 8.7.1；无新 SDK/package。Darwin/aarch64 为本机实验
范围，不声明 Keycloak macOS 生产支持。

## 可接受的行为

仅 start-dev 一次，db=dev-mem、cache=local、127.0.0.1 动态端口、hostname 固定，
关闭 health/metrics，management host 也限制 loopback。厂商自动初始化 master
realm、内置客户端及内存签名材料是试验内容，不能被当作 Veronica 身份或权限。
显式 java.net.preferIPv4Stack=true 限定本片 IPv4 socket 行为；不设置 bootstrap admin、不导入 realm、不配置 operator client/secret、不登录、
发证或 introspection。内存材料不导出，无安全擦除承诺。

仅在监听证据确认本组拥有选中端口且可见该端口无其它共同监听者后，对预先
固定的 `/realms/master/.well-known/openid-configuration` 发匿名 GET。issuer 和
token_endpoint 与原先选定 origin/路径精确比较；不从响应选择信任根、不跟随
Location 或 body URL。拒绝歧义 JSON、错误字段或超过 64KiB 的响应。curl 总请求
1s，启动/读取共 120s；观察是采样，不证明无短暂 socket 或禁止 outbound。

最小环境、私有 home/tmp/error，heap 512MiB/metaspace 256MiB/2 CPU，禁 attach/
perfdata/dump；服务日志文件硬限 8MiB，不将日志或凭据打印到摘要。所有返回路径
均清理本任务实际进程组，TERM 后有界等待、必要 KILL、确认组为空。正常就绪若
需 KILL 停止不记为正常生命周期。端口以重新 bind 核释放，不 connect/GET 或终止
竞争者；端口竞争/观察失效/不能收敛时停止后继并保留现场。

## 验证状态与后继

控制器 OS fixture 与真实 Keycloak 结果分别验收；前者不证明后者。实际结果应
覆盖固定响应、监听归属、退出/端口/组与原工具完整性，由未参与设计实现者依据
原需求和厂商可信样例先列场景再对照证据。实际试验尚未证明就绪：控制器拒绝不符监听并收敛资源，但拒绝地址未保存，
根因未知。现增加拒绝采样保留且监听规则不放宽，受控恢复执行前复核已通过；
其实际结果仍被拒，失败不循环重启，结果独立验收确认 blocked，各 0/0/0；就绪仍未通过。

后继认证流程须另行确定临时测试 realm/client 凭据生命周期、发证/introspection
及失败/撤销边界；机制验证仍不能补真实 canonical identity、原治理授权/current
或 A/B 来源合法性。Blueprint/Contract/Application、机器锁与 26 CSV 保持不变。

当前实际生命周期结论为 blocked：恢复亦被严格监听允许集拒绝，已保存 IPv4
loopback 动态 listener 样本，但来源及其与预选 HTTP listener 的关系未闭。两个
实例均组/端口收敛、JDK 不变，均未取得 discovery readiness；失败路径需 KILL，
不能记作正常停机通过。当前停止更多启动，先静态定位并建立独立恢复前置。

静态追溯及未来启动前预期记录由 [CT190](../CT190_LISTENER_PROVENANCE.md)独立处理；
其交付不授予新实例启动，不补写旧实例端口，也不解除上述阻塞。

[CT191 恢复前置与观察能力](PROVIDER_RECOVERY_PREFLIGHT.md)进一步保留同次 PID/PGID/
FD、查询窗口和读取后复核；有限 OS 归属不是 Java 创建栈，仍不授予新原生启动。

[CT192](../CT192_BOUNDED_CORRELATION_DIAGNOSTIC.md)按所有者新的明确授权，独立核
前置后只执行一次新私有实例的有限关联诊断；旧实例不重试、不补写。其实际
关联与就绪/清理结果另见[诊断](PROVIDER_CORRELATION_DIAGNOSTIC.md)，不由旧版本
诊断或观察子集自动授予服务准入。

CT192 实际已完成有限关联：预选 P=55206，所见自有组监听为 127.0.0.1:55240，
P 可见查询为空；严格拒绝、零 GET，TERM 后需 KILL，资源/完整性后验通过。
这不解除就绪/正常停机阻塞，不解释创建来源；本片不再执行实例。
