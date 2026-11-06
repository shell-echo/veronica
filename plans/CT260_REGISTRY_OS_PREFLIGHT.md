# CT260 registry 验证的 OS 隔离与资源前置

## Scope、状态、输入与所有权

accepted / registry-os-preflight。主会话唯一writer；两位未参与实施者
只读审精确候选。临时execution baseline已锁定于可见任务上下文，Git只作
Repository追溯，不作架构/领域来源。当前内容自包含。

输入为[固定Adapter及已知停点](../tools/sigstore_probe/NPM_REGISTRY_ADAPTER.md)、
[原计划](CT259_NPM_REGISTRY_ADAPTER.md)、
[成熟入口与初始化](../tools/sigstore_probe/NPM_REGISTRY_VERIFIER_PREFLIGHT.md)、
[六包供给](contract_foundation/TUF_ARTIFACT_KEY_VERIFICATION.md)。
复用38项policy、5项未执行crypto实现、三次SIGABRT收据及未影响的原供给/
源/许可/runtime证据；不因新切片重跑旧测试/全量RECORD/runtime摘要。

优先核可验证的隔离路径与启动失败原因，区分事实/假设/未知；以Apple/
Python/相关成熟方案官方文档或源和本机定向只读观察为依据。只比较本机
Seatbelt CLI、官方App Sandbox与VM/container隔离的必要供给/运行边界，
不自制隔离框架，不把最小env/-I/audit/RSS采样当OS或硬内存界。

## 白名单与 Non-goals

仅十路径：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/{CT260_REVIEW.md,SOURCE_INPUTS.md,CONTRACT_CLOSEOUT.md}、
tools/sigstore_probe/{README.md,NPM_REGISTRY_ADAPTER.md,NPM_REGISTRY_OS_PREFLIGHT.md}、
tools/registry_probe/README.md。源码/旧输入锁/六包环境与38测试均不改。
私有命令/观察/失败/审查/恢复证据限本片自有.checks目录，权限0700。
外部系统/公开源只读，不写或清理用户/共享/系统资产，不输出原始隐私日志。

不改AGENTS、系统代理/TLS/Keychain/权限、模型配置或共享缓存；不安装或
下载新runtime/镜像/工具、不连接未知容器/虚拟机/远端服务，不sudo、不建
新venv。不开真实registry/PGP/Node/npm/Go/候选安装执行，不刷新TUF；
五false、Blueprint/Contract/C1/机器/CSV均保持。PR最终人工合并。

## 阶段、验证与停止条件

1. 复用旧三次失败与源码，核当前OS/架构、选定可执行工具是否可用；
只列进程名sandbox-exec/echo/python相关本机崩溃记录，限定对应时段与
最少字段，脱敏后保留。仅在记录指明原因时归因；无记录/权限不足保持未知。
读取本地相关manual与公开原厂源，核CPU/文件/墙钟/输出/总内存/进程清理
的控制层、可执行限制和未证明项。不可把弃用/启动失败直接等同系统无此能力。
2. 对有新诊断依据的明确假设，最多两次新的自有原生/stdlib最小对照；
先记录精确假设、命令/源、预期及资源界。限定deny-default、单一系统
原生程序/原已审stdlib，墙钟<=15秒、输出各<=16KiB、CPU<=5秒、core0、
文件64KiB；父进程自有组清理。无网络/SDK，不放宽成allow-default或无
sandbox去跑SDK，失败不等负例通过。没有新依据则不启动，不刷新旧尝试预算。
3. 只有可解释且可复验的OS允许/拒绝、完整初始化所需精确读闭包、CPU/
墙钟/输出/总内存和自有进程回收均可证明，才考虑SDK合成执行。到达该点
先更新本计划白名单/源与执行条件并完成精确执行前双审；随后才可在同一
受控边界运行原五项合成crypto和完整public signer初始化。未达则共享SDK
关闭守卫不改，阶段blocked，不用模拟/spy或一般可运行性代验收。
4. Git diff --check、实际十路径/新增链接/UTF8-LF、诊断证据与权威来源的
定向文档核、独立双审。文档只记录本Repository前置，不定义平台Gate。

停止条件：来源/current/闭包/OS/资源硬界不明、实际权限不符、无新诊断
依据、两次有限对照耗尽、审查未闭或外部副作用不明，停止受影响执行。
本片可有限accepted为可审前置核定及准确停点，SDK仍blocked；不能据此
宣称隔离/密码/运行/Contract或生产成熟度通过。

## Rollback、偏差、剩余风险与清理

回滚用新显式提交，不重写共享历史。范围/输入/验证变化先更新计划再写。
目前无偏差。尚未证明失败根因、可用OS边界、硬内存限额及完整初始化；
旧历史TUF时间不等current，候选安装执行和五false关闭。
收尾确认所有本任务命令/组/代理停用，仅清理明确自有可再生且无后续用途
的临时物；保留必要脱敏诊断、引用、失败/审查及恢复证据。

## 有限交付结果

十文档/16新增本地链接、UTF8-LF、精确白名单与Git diff --check通过；
代码/原锁/runtime环境无改，38项旧policy证据按未影响范围复用，未重跑。
一次有新依据的原生对照仍SIGABRT/约0.012秒，精确PID报告定位loader/
ignition阶段，但混杂/具体资源/code2与本机源码绑定缺口保留；两次定向
日志无匹配不等没有deny。没有新依据，不用剩余对照预算盲试。
两位独立实质复审各P1/P2/P3=0/0/0，必要finding已闭；官方页JS占位
导致的留存缺口已补官方Markdown/正文并核对，不据此提高运行成熟度。
有限accepted仅前置核定/准确停点；OS六检查、512MiB总内存、完整SDK
初始化与5合成crypto仍未证明/未执行，共享关闭守卫与五false保持。
