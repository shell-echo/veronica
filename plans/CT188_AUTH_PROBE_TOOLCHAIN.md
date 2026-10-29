# CT188 认证候选工具链与有限版本诊断

## 状态、Scope 与所有权

`accepted / auth-tool-version-diagnostic-subset`。本片锁定并实际核验 Keycloak/JDK
工具制品，只有静态审查及独立执行前复核通过后才各做一次版本诊断。沿用当前
分支/PR 完成原未闭项，不创建并行切片或 provider/Veronica 领域身份。CT187
真实原身份/治理授权/current 供给仍 blocked，C3 整体及后继成熟度不提升。

主会话唯一 writer；恢复时已核三棵树干净并在任务上下文重新锁 execution
baseline。两位未参与写入者只读精确候选/执行配方，不写文件或递归委派；沿用
已确认角色及 runtime metadata 观测限制。实际改动限下列白名单，不改 AGENTS、
权限/模型、其它 checkout 或用户工作。集中返修累计 2 轮（含原归因措辞和本轮进程组修复）。

## 适用权威输入与工程选择

唯一架构仍为完整 accepted r31/C1 既有独立接受预期；适用 member00 actor、
member01:22/26/64–70、member04:142–274、member06:104–144 与完整两 BP03 ADR。
CT187 [输入/恢复说明](contract_foundation/GOVERNANCE_BOOTSTRAP_INPUTS.md)继续适用。
外部发行、源码和系统工具仅为实现 provenance，不定义领域事实或平台准入。

原 [catalog](../tools/auth_probe/artifacts.lock.json) 保持：Keycloak 26.8.1、Temurin
21.0.13+9 HotSpot mac/aarch64 JDK、同 release 第三方报告，exact URL/size/SHA 和
源码来源不变。不用 latest。21/25 的适用比较与选择 21 的理由、许可证/公开安全
信息/未知项、升级退出见[准入说明](contract_foundation/AUTH_PROBE_TOOLCHAIN_ADMISSION.md)。
Darwin arm64 仅本机工具探测；不宣称 Keycloak macOS 生产平台支持或准入。

原 urllib 能取得元数据/报告，但二进制初轮仅记 URLError、原因未知；唯一恢复
Keycloak 明确超时后即停，JDK 未恢复。本轮复用系统 /usr/bin/curl 8.7.1 的 IPv4
连接与阶段计时，Python 只编排限额/重定向和 hash，不再自写 HTTP/TLS。GitHub
asset API 是成熟官方备选，未选用；不安装新包、SDK、GPG、容器或共享设施。
新方式成功不能反推旧失败为 IPv6 或任何未测根因。

## 获取、静态核验和执行边界

本轮自有忽略目录为 plans/contract_foundation/.checks/ct188-recovery-20261029/；
原 ct188-20261029 的零 part、完整报告和失败记录保持不动，报告重算后复用。
清空子进程环境、curl -q 禁用配置、不用代理/凭据/自动重试，保留系统 TLS 校验。
原 URL 的 HEAD 逐跳仅准 HTTPS/443、官方 GitHub/release-assets host、无 user/pass，
最多四跳；signed query 仅驻内存，不打印/保存。每 HEAD 20s、连接 8s；最终资产
串行 GET 各一次、不跟 GET 重定向。每项总 240s、低速 30s/1KiB；exact size 的
文件硬界限和 SHA 重算通过才提升为可用包，失败保留 part 与脱敏阶段原因即停。
最终三制品共 381,471,163 字节，不滚动重试、不换来源或降级锁。

归档最多 50k 成员、总展开 2GiB、单成员 256MiB；检查路径/重复/大小/特殊类型、
ZIP CRC 与全部常规文件，拒绝越界/绝对链接。实际两包无链接；ZIP 标准库展开，
TAR 用 data_filter。JDK 的 91 个 02755 目录只带目录 SGID，data_filter 丢弃 owner/
组/目录 mode，按本任务私有 umask 建目录；拒绝常规文件 set-id。新建私有 probe
中解压、保完整 LICENSE/NOTICE/legal，逐文件重算并比归档；再核无 set-id 或
组/其它人可写。不向系统 Java/PATH/keyring、原 tools/contract 写入。

仅静态内容/许可与独立执行前复核通过后，在同一精确路径执行一次 java -version
和一次 /bin/sh kc.sh --version。JAVA_HOME 固定本包；环境仅 PATH=/usr/bin:/bin、
C locale、私有 TMPDIR 与受控 JAVA_OPTS。heap 32–512MiB、metaspace 256MiB、
ActiveProcessorCount=2、禁 attach/perfdata/core/heap dump，Java user.home/tmp/error
路径均在私有 run 中，不改宿主 HOME。各命令 30s，合并输出文件硬限 64KiB、
stdin 关闭；执行配方及输入 hash 临时给独立 reviewer，运行前再次核精确提交/配方。

实际 wrapper 首先后台起 Java 并 wait，退出 10 才 exec；均继承独立 session/
process group，源码无 setsid/disown。wrapper 原样保留，其内置 exec 仍受相同
总时限/参数/组和文件核验约束，不手动重试或调用 build/start。超时先停本任务
确切组并 wait，清理按实际成员判定，与父进程是否退出解耦；TERM 后有界等待，必要时 KILL
并再次确认组为空，均仅操作仍属本任务的组；不能确认停写就保留现场、停后继。
检查退出、版本、进程组为空及发行文件/模式/新增项前后相同。只做有限 owned
TCP listener 观察，记录采样限制；不是 OS 网络沙箱或“从未有 socket”的证明。

Non-goals：不启动服务/监听端点、建 realm/client/用户/secret、接数据库/外部 IdP、
装扩展/运行容器；不测 OAuth/introspection、治理授权/current/合法 A/B，不宣称
全量独立漏洞/许可证认证、验 PGP 或可复现构建，不把版本输出当服务准入。
RFC 6749/7662 只为后继协议参考；本片无 SDK、公共 Contract 或生产/付费设施。

## 白名单、验证与交付

11 条允许路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/ 下
CT188_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md、OAD_SOURCE_AUTHORITY_GAPS.md、
GOVERNANCE_BOOTSTRAP_INPUTS.md、AUTH_PROBE_TOOLCHAIN_ADMISSION.md；tools/auth_probe/ 下
artifacts.lock.json、README.md。后三实质为准入说明/catalog/工具 README，其余状态
与导航；catalog 保持不变。scratch 仅上述两目录。旧 Blueprint/Contract/机器锁、
原工具/代码/测试和 26 CSV 均不变，当前含义脱离 Git 仍可理解。

验证实际包/许可/脚本、解压后内容/权限和受限版本命令；git diff/show --check、
实际路径、UTF8/LF/本地链接，122 保护输入/17 r31 包/56 旧受测机器及 source binding
保持，r31/r30 当前/仅包无 Git accepted 与原工具前后核验。旧 51 项和更早
377+377/246 仅按未变依赖复用，不把原通过改标本轮全量通过。

先独立双审精确执行前候选及配方，再运行；两路独立审查真实结果的精确候选，
必要 finding 关闭后冻结三实质，仅状态白名单收口再精确复核。已授权本地提交、
非强制推送及更新原 PR；核本地/当前远端分支 0/0、干净和自有进程结束。PR 由
人工亲自合并，不触发合并或自动合并，不将 Git 交付称平台或运行验收。

## 当前结果、停止、Rollback 与剩余风险

本轮两包及报告大小/SHA 均匹配。Keycloak 520 成员/192,352,845 展开字节；JDK
550 成员/350,458,240 字节，均通过静态界限。486 JAR 中 445 按 POM/文件名与
publisher 报告映射、38 为原 product、3 为发行生成包；只是有限核对，不认证
所有嵌入内容或独立完整 SBOM。JDK 242 legal 文件保留，release 的版本/平台/source
与原锁一致。964 个展开文件与归档逐一相同，权限核验通过。六项 OS 配方 fixture 覆盖成功/非零/输出硬限/超时/父退子留/忽略 TERM；
后两项另以 OS PID 查询确认消失，不仅依配方自身成员返回值。
执行前两路按独立先验场景对照配方/断言复核均 0/0/0。实际 java 输出
Temurin 21.0.13+9-LTS，kc 输出 Keycloak 26.8.1/JVM 21.0.13+9-LTS；各一次、
退出 0，耗时 0.770s/0.338s。两次各核内容/模式不变、组为空，run 无新增文件。
每条仅一个有限 listener 样本，Keycloak 样本只含当时 shell；不推导 Java 全程
无 socket。原工具/r31/r30 和保护输入后验通过；两路按先验场景做真实结果独立验收，
P1/P2/P3 与 blocker/major/minor 均 0/0/0，无必要 finding。10 路径/969 本地
链接和 UTF8/LF/Git 检查通过；三实质冻结、只八状态页收口再精确复核，实际
推送/PR 更新/本地远端一致另核。accepted 只接受本机有限工具诊断，不是服务
或领域准入；后继应另建隔离非生产 provider 生命周期/认证流程计划和自身前置。

锁/来源/hash/许可或权限不符、危险归档、输入漂移、必要审查未闭、超时、未知
副作用或进程未收敛，停受影响后继。scope/验证实质改变先改计划。最多两轮集中
返修（累计已 2 轮），普通开发/调试失败不冒称交付通过。Rollback 为显式新提交/
独立后继，不改共享历史；仅确认本任务进程停写后处理本片自有文件。

偏差：首次原输入核验因 scratch 少复制两个 binding snapshot 失败，补齐后独立
stage 全部通过；初始归档守卫遇目录 SGID 后先检查类型/过滤行为并补计划再继续。
执行前双审发现父退子留清理遗漏，已在第 2 轮按实际组成员修复并补独立 PID
反例；修复后执行前精确复验各 0/0/0，原 P2 已关闭。验收场景由未参与设计/实现者先按原计划、
原 catalog 和 vendor version.txt/JDK release 可信声明独立列出，再对照实现与
断言，不只由作者解释或新运行输出推导。无发行 payload 修改，未放松执行文件权限、路径/链接或领域前置。PGP 未验、报告
best-effort、完整传递安全/许可证认证、服务器平台/运行、真实身份/治理/current/
披露/撤销/升级仍未闭；后继服务切片须重新核自己的完整前置。
