# CT189 本机非生产 provider 生命周期

## 状态、Scope 与所有权

`blocked / provider-startup-listener-unproven`。在 CT188 的精确工具包基础上，验证一个
隔离试验实例的启动、固定公开 discovery 读取、停止和资源收敛。主会话负责实现
与整合，未参与设计/实现的两位复核者先按原需求和可信上游列验收场景，再检查
代码、断言与实际结果；子代理只读、不递归。模型/权限/AGENTS 保持。

## 权威输入与有限选择

Veronica 唯一架构仍为完整 accepted r31/C1，适用 member00 actor、member01 owner、
member04 独立信任和 member06 原 source/Handling；本片不编码领域身份或 source
trust。CT187 的[真实输入缺口](contract_foundation/GOVERNANCE_BOOTSTRAP_INPUTS.md)与
CT188 的[许可/来源/安全局限](contract_foundation/AUTH_PROBE_TOOLCHAIN_ADMISSION.md)保持。

仍用原 catalog 的 Keycloak 26.8.1、Temurin 21.0.13+9 mac/aarch64 与 notice exact
制品；catalog 只提供 bytes provenance，不自动授予服务准入。三个摘要、包内
许可/源和既有静态结果重验。PGP 未验、报告 best-effort、完整传递安全/许可认证
未闭；本次单独评估只允许可信开发机上的短时 loopback、无真实数据服务。对外
服务、真实秘密、共享环境和生产不能继承。其它本机进程可能访问该端点；不是
OS 网络/多用户隔离，不将端点作为领域权威。

比较 native CLI、Docker/Compose 和自写服务：native 复用已有精确包且无需新
daemon/image/供应链；容器隔离更强但需另锁镜像及确认共享 daemon，本片不引入；
自写认证服务器不能替代真实 provider 机制，不采用。用已准入 CPython 标准库
和系统 ps/lsof 管理生命周期、现有 curl 8.7.1 做有界固定 GET，不新增 SDK/服务/包。代码只属 Repository tooling。

可信技术预期：

- [官方 ZIP 启动](https://www.keycloak.org/getting-started/getting-started-zip)与 [26.8.1 StartDev 源码](https://raw.githubusercontent.com/keycloak/keycloak/26.8.1/quarkus/runtime/src/main/java/org/keycloak/quarkus/runtime/cli/command/StartDev.java)定义 start-dev 为非生产服务；内置 master realm/clients/签名材料由厂商在临时内存库自动初始化，不是原 Lineage/BP03 事实。
- [配置](https://www.keycloak.org/server/all-config)允许 dev-mem/local cache/固定 host/port；[管理接口](https://www.keycloak.org/server/management-interface)在 health/metrics 均关闭时不启用。
- [OIDC 端点说明](https://www.keycloak.org/securing-apps/oidc-layers)给出固定 discovery 路径；期望 issuer/token_endpoint 由预选本机 origin 拼出，不从响应选择信任根或跟随端点。

## 执行和资源边界

只从重算 exact size/SHA 的归档展开到新的私有 scratch，检查成员/路径/重复/特殊
类型、2GiB 总展开/256MiB 单成员/50k 成员界限，保留所有通知。TAR data_filter
丢弃目录 SGID/owner 信息，拒绝文件 set-id；原 CT188 缓存/展开目录只读。

每个受审实例仅 start-dev 一次，固定 HTTP 127.0.0.1、动态空闲端口、hostname 同该 origin，
cache=local、db=dev-mem、health/metrics=false、management host=127.0.0.1；不设
bootstrap admin，不导入 realm，不创建 operator 凭据/客户端或获取 token。厂商
内存初始化允许发生，但不导出其内部密钥。JDK heap 最多 512MiB、metaspace
256MiB、2 CPU、禁 attach/perfdata/dump；最小环境，私有 home/tmp/error，关闭
stdin。日志有 8MiB 文件上限，不打印服务日志或凭据。原包与新展开实例分离；
允许本次实例内生成 augmentation/runtime 状态，不写系统或原工具。

启动/固定 GET 总预算 120s，观察与 HTTP 共用该 deadline，到期后不发 GET；
HTTP 单次 1s、64KiB，无代理、无重定向，不跟响应
中的 URL。只在 lsof 证实该端口由本任务进程组监听，且该端口的可见监听者只有本组后 GET；owned TCP listener
必须恰为选定 127.0.0.1:port，出现其它地址/端口立即失败并清理。临时空闲端口
关闭到 Java 绑定存在竞态；端口竞争时失败，不重试、不访问或终止竞争者。
监听检查是采样，不证明整个生命周期无短暂 socket 或阻断 outbound。

所有退出路径按实际 owned process-group 成员 TERM/有界等待，必要 KILL，再核
正常通过须确实发出 TERM 且不需 KILL；核组为空、进程已回收和端口可重新绑定（不 connect 或 GET 竞争者）；不能确认停止则保留现场、停止后继。
不杀无关进程、不自动重启。保留自有实例/日志供审查；停止后才可处理自有文件，
不作安全擦除承诺。只有 readiness 与清理均通过，才可接受有限生命周期结论。

Non-goals：不进行登录、client credentials/introspection、真实 reader/治理授权、
canonical identity/current 映射、合法 A/B 读取；不选 SDK 或修改 Blueprint/
Contract/Application，不开放公网、部署共享环境、改变系统 Java/凭据或权限。

## 路径、验证、停止与 Rollback

9 个 writer 路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/
PROVIDER_LIFECYCLE.md、CT189_REVIEW.md、GOVERNANCE_BOOTSTRAP_INPUTS.md；tools/auth_probe/
README.md、provider_lifecycle.py、test_provider_lifecycle.py。新 scratch 仅
plans/contract_foundation/.checks/ct189-20261029/ 及测试独占子目录。旧 catalog、
CT188 准入/审查/配方、机器锁及原 26 CSV 保持；Git 基线仅留任务上下文。

验证正常就绪与停机、外部监听/错误 issuer/重定向/过大响应/失败启动/超时、父退
子留/忽略 TERM 和端口竞争；断言依据上述原边界及官方样例，不只复述实现。
先测试控制器再独立执行前复核，最后实际启动一次并对结果独立双审。至少路径、
UTF8/LF/链接、git diff --check、受影响测试和原保护输入 hash；旧原工具/Contract
测试仅按未变依赖复用，原 admitted 工具前后核验。模拟服务不能代真实 Keycloak。

hash/来源/前置/必要审查不符、scope 漂移、异常监听、进程/端口未收敛或未知副作用
即停后继；实质变更先改计划。初次交付后默认最多两轮集中返修，超出按所有者
决定。Rollback 用显式新提交/后继，不改共享历史；旧输入与原副作用边界不变。
本机按本次授权的开发工作站处理，不假定不存在其它本机进程；临时实例不装入
真实数据，既有系统凭据不传给子进程。可见监听证据不等于跨用户安全隔离。
当前实际就绪未通过，不能证明服务认证、生产支持或领域成熟度。

## 当前未关闭运行反例

实际试验因不符合选定监听而失败，具体拒绝地址未进入结果记录，根因仍未知；
不能推测为 IPv6 或已排除危险监听。自有组/端口已回收、JDK 不变，未证就绪。
修复后所有采样先记录再判定，保留拒绝证据；监听允许集仍只有原 IPv4 loopback。
按 [JDK 网络属性](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/net/doc-files/net-properties.html)
显式 preferIPv4Stack=true 以限定本片 IPv4 socket 行为；这是明确执行配置，不是
原失败根因结论。执行前独立复验通过后，只允许一个新私有实例做受控恢复；
观察命令单次最多 5s 且受总剩余 deadline 限制，轮询间隔 0.5s 减少全机观察开销；
同样 120s/固定 GET/清理与原包保护，失败则保留实际地址并停止，不循环重启。

若清理返回权限错误或观察失效，不伪造组/端口已关闭，记录 unknown 并保留实例；
测试也采用 fail-fast 和显式自有目录清理，未知清理状态不删除其文件。一次复测
出现观察超时和信号权限错误，所报进程组随后检查为空，原因未知；不能把该次
复测写作通过。模拟端点正常路径给 10s 环境预算，专门的过期反例仍用更小预算，
native 总预算和严格监听规则不改变。

## 当前实际结论

控制器 23 项全测通过后，未知清理返回 elapsed 的末次改动仅补 1 项定向通过；
未受影响测试证据复用。执行前两路独立复核通过；初始实例与受控恢复均在就绪
前被监听规则拒绝，恢复记录已包含被拒的 IPv4 loopback 动态监听。尚未建立
它的来源及与预选 HTTP listener 的绑定关系，不推定为危险公网暴露或可忽略的
内部 socket。两次均 TERM 后必要 KILL，组空/端口可重绑定/JDK 不变；这些只证
失败清理，不是正常生命周期通过。原三包、125/17/56 保护集与旧工具后验通过。

当前不再启动实例。后继先对固定版本及其启动依赖做静态来源定位，补充分离的
预期端口/实际拒绝证据，再以独立有限计划决定是否准入或收窄运行配置；不能
直接允许任意 loopback 端口或把日志邻近记录当因果证明。实际失败/阻塞结论已由两位未参与实现者按先验场景独立确认，
P1/P2/P3 与 blocker/major/minor 各 0/0/0，无必要 finding；原领域身份/治理/current 和真实认证保持开放。
