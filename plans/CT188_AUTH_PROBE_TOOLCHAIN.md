# CT188 认证候选工具链的精确制品与隔离版本探测

## 状态、Scope 与所有权

`blocked / auth-probe-artifacts-unavailable`。本片将 CT187 的 Keycloak/OAuth2 方向收敛为
精确制品、许可/来源/已知安全信息/升级退出审查及自有目录内的无服务版本探测。
所有者已委托自行决定技术方向并继续实施；无需既有 provider，也不据此创建
Veronica 身份、治理授权或真实 A/B 权限。CT187 的实际治理接入仍 blocked。

已核干净 branch/HEAD 及暂存/未暂存/未跟踪；execution baseline 仅临时固定在任务
上下文。主会话唯一 writer；只读取证和未参与写入者的精确双审不写文件、不递归
委派。沿用已确认角色和 runtime metadata 观测限制，不改 AGENTS/权限/模型或其它
checkout。所有缓存、解压、进程工作目录仅在本片自有忽略 scratch 内。

## 适用输入与工程选择

Veronica 唯一架构输入仍为完整 accepted r31/C1 既有独立接受预期，重点 member00
actor、member01:22/26/64–70、member04:142–274、member06:104–144 与完整两 BP03
ADR。CT187 输入/恢复要求继续适用；外部制品/源码只是工具实现来源，不是架构
或领域权威。外部源码 revision 为依赖 provenance，不是 Git 定义 Veronica 输入。

选 Keycloak 26.8.1 官方 ZIP、Temurin 21.0.13+9 HotSpot macOS aarch64 JDK TAR.GZ
及相同 Keycloak release 的 third-party notice HTML。精确 URL/字节数/SHA-256/源码
来源锁在 tools/auth_probe/artifacts.lock.json，不用 latest 下载/更新。21 与 25
均在 Keycloak 支持列表；优先 21 以保持既有官方容器所用大版本，25 不引入。
Darwin arm64 仅为本机工具探测，不声明 Keycloak macOS 生产平台通过。

复用官方发行和已准入 CPython 标准库的 HTTPS、hashlib、zipfile/tarfile/data filter、
subprocess，不用 Docker/共享 JDK、包管理器或自写认证/密码框架；不新增 SDK。
协议只保留 RFC 6749/7662 后继方向，本片无 OAuth/HTTP 服务协议实测。

## 有限获取、审查与执行边界

先锁定 publisher 元数据及来源/许可/安全审查，再仅为静态核验获取 exact archives。
获取只到 plans/contract_foundation/.checks/ct188-20261029/acquisition/，不覆盖已有
文件；HTTPS 只用官方 GitHub/raw/API/Adoptium 和 GitHub release-assets 重定向，
不带账号/cookie/Authorization，不记录签名重定向 query。可用已知无凭据本机
127.0.0.1:7890 代理，否则直连；不继承任意代理。三份最终制品 exact size+SHA-256、总量
不足 400MiB；失败 part 另计且每项最多保留一次重试前的失败 part；每次 socket 30s、单项总 deadline 240s，最多一次显式瞬时失败重试。
失败保留本片 part/记录并停受影响步骤，不导入/执行未核制品。

静态核归档前缀/路径、重复/大小/特殊成员与仅目录内链接，保留全部 LICENSE/
NOTICE/legal 文件；最多 50,000 成员、2GiB 展开、单成员 256MiB。ZIP 拒绝 symlink，
TAR 内部相对链接须留在自有包内，复用 tarfile data filter。只解压到新建 probe/
目录，不改系统 Java、PATH、全局 keyring 或旧 tools/contract。逐项记录主/第三方
许可与 jar/来源报告的覆盖边界；不把 Apache 主许可当成全部传递依赖许可。

公开 upstream release/advisory 与 October JDK 安全信息需核对；版本修复说明不是
全量漏洞扫描或生产安全保证。PGP/GPG 未具备已准入 verifier 时，不临时引入
新 crypto 工具；明确只依赖 publisher HTTPS/锁定摘要，不称已验签/独立构建认证。
任何 advisory range 与 patched 文字冲突按 unknown 记录，不猜成无风险。

仅在锁值、实际 hash/归档/notice 和独立执行前复核通过后，准许本片各一次
`java -version` 与 `kc.sh --version`；仅工具诊断，不是服务运行准入。两者 timeout
各 30s、输出各 64KiB；只执行自有精确路径，JVM heap 上限 512MiB。清空继承的
JAVA/KC/CLASSPATH/loader/代理/凭据设置；仅给固定 PATH/语言、子进程 JAVA_HOME、
受控 JAVA_OPTS/TMPDIR，使用 -Duser.home/-Djava.io.tmpdir 指向自有目录，不重设
宿主 HOME。禁用 attach/perfdata，核 wrapper 最终 exec java；超时停本任务确切
进程并 wait，不能确认停写就保留现场、停止后继，不杀无关进程或绕过系统保护。
核命令退出、相关进程/监听与受测发行字节前后；不声称操作系统级网络隔离。

Non-goals：不启动 Keycloak server/start-dev、监听端口、建 realm/client/用户/secret、
接数据库/外部 IdP、装扩展或运行容器；不测 provider 认证/introspection、映射/
治理授权/current/A/B，也不把版本输出当这些证明。无全局安装、二进制入 Git、
再分发、生产或付费/共享设施。C2/U2/C3、Gate/Application 等仍开放。

## 路径、验证和交付

11 条 writer 白名单：STATUS.md、plans/README.md、本计划；
plans/contract_foundation/CT188_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md、
OAD_SOURCE_AUTHORITY_GAPS.md、GOVERNANCE_BOOTSTRAP_INPUTS.md；
plans/contract_foundation/AUTH_PROBE_TOOLCHAIN_ADMISSION.md；tools/auth_probe/ 下
artifacts.lock.json、README.md。前八项是状态/导航，后三项是本片实质。scratch 仅
上述忽略目录，无其它 writer。旧 Contract/Blueprint、tools/contract 与机器锁保持。

核三份 exact 制品与 metadata、实际许可证/归档、有限探测、失败/未执行状态及
自有进程结束；锁和说明在无 Git 情况下仍足够重建选择和当前边界。至少 git
diff/show --check、11 路径、UTF8/LF/链接、122 保护输入/17 r31 包/56 旧受测机器/
26 CSV、原 source binding 保持；r31/r30 accepted 及原 admitted 工具前后核验。
旧 51 项和 377+377/246 仅在未变代码/测试/依赖范围复用，不因独立工具元数据重跑。

先独立复核精确锁与执行边界，再执行有限诊断，最后两路独立审查精确候选与
真实结果；必要 finding 关闭后冻结三实质，只八状态页收口并最终精确复核。
提交推送/建 PR/核实际 head/base/检查后，由人工亲自合并；Agent 不触发合并或
自动合并。核本地与当前远端分支 0/0、干净和自有进程结束。Git 交付不是平台或服务准入，不绕过保护。

## 当前结果与恢复条件

已核三项官方 release 元数据/精确锁和 JDK publisher checksum；独立原 source tag
来源及公开安全信息已核。许可 HTML 实际 7,523,238 字节/SHA 与锁一致，只用文本
解析、不运行 HTML/取链接；14 类许可条目包含 GPL/LGPL 等，并非全 Apache。
报告自称自动生成的 best-effort，不能替两个未取得发行包的实际 notice/依赖闭包。

两发行包初轮均未取得字节；串行恢复在首个 Keycloak 连接超时后即停，JDK
不再重试。保留五个零字节 part，获取
进程已结束。未解压、未调用新 Java/kc、未启动服务，完整供应链/执行前复核和
版本诊断均未通过。工具准入仍 blocked，不能将候选锁或 Repository 审查接受
改写为运行通过。恢复须先有原 exact 官方制品的有界可核获取方案，核实际字节/
归档/许可后重新确认执行前条件；不以新增依赖/身份/全局安装绕过。

本片仅继续完成既有工具/原输入保持、文档检查与独立双审、已授权提交推送/PR。
11 路径/962 本地链接与 UTF8/LF、Git diff/show 检查通过；122/17/56 保护集、
26 CSV/原 source binding 保持，r31/r30 当前/分别仅包无 Git accepted 及原工具
前后核验通过。第 1 轮统一纠正初轮失败原因过强的 P3；精确双审各 P1/P2/P3
与 blocker/major/minor 均 0/0/0，无必要 finding。三实质已冻结，只在八状态
白名单内收口并最终精确复核，Git 推送/PR/同步另核；本片执行仍 blocked。
下一执行切片应恢复实际获取与诊断，真实 provider/领域治理输入仍单独未闭。

## 停止、Rollback、偏差与剩余风险

锁/输入漂移、hash/来源/许可不符、危险归档、必要安全条件不清、执行前复核
未过、超时或未知外部副作用、必要 finding 未闭即停受影响步骤；实质 scope 变化
先改计划。初次交付后最多两轮集中返修；满足验收就收口。Rollback 用显式新
提交/独立后继，不改共享历史；只在确认本任务进程停写后处理本片自有物，不
覆盖用户工作。

获取偏差：公开 advisory transport 曾失败，恢复后直连取得全部 83 项、无分页。
两个二进制首轮直连及已知本机代理均失败、四个 part 都为 0 字节；报告成功。
进程已结束，官方原 URL 的只读 HEAD 恢复为 200 后，明确只允许各一次串行
直连恢复，仍用原 exact 锁/240s/30s/大小界限与新独占 part，失败即停，不继续
滚动重试。保留原失败文件，不重取已核报告、不引入新代理或来源。

即使诊断通过，也只证明本机 exact 包的有限工具行为。真实原身份/治理授权/
current 供给仍缺；服务器部署、完整漏洞/协议/认证/撤销/升级兼容和合法 A/B
须独立后继。缓存和完整 notices 留在本片忽略目录供追溯/复用，不是秘密或领域
事实；不把自身测试钥匙或 realm 当原 BP03/Lineage 已治理来源。
