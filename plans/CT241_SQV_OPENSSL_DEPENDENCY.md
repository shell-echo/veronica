# CT241 sqv 所需 OpenSSL 精确依赖与原供给

## 状态、Scope、适用输入与所有权

`accepted / sqv-openssl-original-dependency`。主会话为唯一writer，起始
三棵树干净，execution baseline仅锁在任务上下文。独立双审者不参与
设计/实施、不写入、不再委派。提交/推送已获本任务授权；PR按当前
协作规则留人工亲自合并。本片不是平台或目标执行准入Gate。

适用输入为[单bottle当前核定](../tools/sigstore_probe/SQV_BOTTLE_SUPPLY.md)、
[原根与verifier边界](../tools/sigstore_probe/GO_ASC_TRUST.md)、
[既有reader用途](contract_foundation/TOOLCHAIN_ADMISSION.md)和
[r34/C1范围](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。先核PR46精确
head自动审查与未关闭问题，复用固定sqv1.5.0/revision0/rebuild1/
arm64_golden_gate blob SHA256
4901e4a68f1a3041e3289605044783cf056958c4d0ec735f94dd62afb73b99e1。
不重取/重扫此bottle，不从LC 4.0.0推OpenSSL包版本，不跟latest。

有限范围先恢复原receipt/manifest的目标绑定。成熟Homebrew原bottle.rb
显式Accept OCI index；先以此头重读同一1.5.0-1 index，按固定目标/
blob摘要选唯一descriptor，只可读取其精确digest child/config等必要
JSON，核层摘要/大小及sh.brew.tab原runtime_dependencies。不能只看tag/
annotation名或同ABI号；index/child的digest完整性与独立发行认证分离。
至多再只读该明确版本的原公式/来源及单一依赖manifest，不猜tag/
轮询全版本；如需替换候选或原供给关系无法关闭，停止受影响正向结论。

若可唯一确定原OpenSSL版本/修订/rebuild/同目标原bottle的来源关系与
预期SHA，最多取得该一个bottle为0400数据，有界核原文本及sqv两条
链接所需最多三个native，另做系统otool/codesign只读静态校验。选定
Apple generic anchor作预设拒绝约束，ad hoc完整性不升publisher。
不取得ca-certificates等新非native依赖，只记其配置/信任边界；不安装/
加载/执行、重定位、重签或自制密码验证器。

比较：系统curl/既有隔离CPython标准库可有限读取原OCI JSON与TAR，
系统otool/codesign可读实际native。brew/gh/skopeo/oras与源构建均需
另外的准入/认证/运行链；不用它们完成自举自证，不新增通用OCI/
Mach-O/CMS/OpenPGP/Sigstore实现。公开attestation最多读取匹配subject
及原声明，未有成熟已准入verifier时不宣称签名/根/工作流/current已验。

## 白名单、限额与Non-goals

只允许九个tracked路径，先索引本计划再写实质：

- `STATUS.md`
- `plans/README.md`
- `plans/CT241_SQV_OPENSSL_DEPENDENCY.md`
- `plans/contract_foundation/CT241_REVIEW.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `tools/sigstore_probe/README.md`
- `tools/sigstore_probe/SQV_BOTTLE_SUPPLY.md`
- `tools/sigstore_probe/SQV_OPENSSL_DEPENDENCY.md`

私有原料/回执/唯一短记录位于`.checks/ct241-20261104/`；旧材料只读。
metadata/原源码每对象最多2MiB，共最多16个成功对象；不下载工作流日志/
完整repo、全tag清单或无关制品。HTTP失败保留，一次同policy有界重试
只用于暂时传输失败，不循环重试404/认证失败或改根绕过TLS。
GitHub连接器无所需registry/binary能力时用系统curl首项-q、默认TLS，
显式env仅PATH/LC_ALL，有限超时，按原challenge取公开repo匿名pull
临时token只留内存。授权只发ghcr.io，最多两跳HTTPS且host限定ghcr.io/
pkg-containers.githubusercontent.com，跨host不转发；不保存token/
Authorization或签名URL query，收据脱敏。父进程env输入不是独立子环境/
网络隔离证明。不读取用户凭据、修改配置/信任或使用新付费服务。

单OpenSSL bottle压缩最多128MiB、展开流最多512MiB、50000成员、单
成员128MiB；隔离CPython3.13.16标准库逐成员有界读、读完gzip尾，
规范唯一相对路径在该package前缀内。文件/目录可读；链接仅核逻辑
in-root目标，不解引用/物化链接或任意解包；至多16原文本各8MiB，
native最多3个各64MiB，原字节平面0400、原mode仅记元数据。

不执行sqv/Go/SDK/GPG/OpenSSL/brew/gh/skopeo/oras/cargo/compiler/
installer或原test/PoC（含version探针），不导入候选/加载dylib、不建
runtime/Cellar/keyring，不加执行位/改PATH/Keychain/系统或用户配置。
不改旧29-wheel表/许可库存、五false、C1/Blueprint/Contract机器/CSV或
AGENTS。原receipt、SBOM及配方不能代实际运行/许可安全/来源认证闭包。

## 验证、停止条件、Rollback

核原index有固定sqv blob的唯一target descriptor、原bytes/digest/child/
layer一致性及runtime_dependencies；缺失/冲突/多义不选原依赖。若取得
原OpenSSL，核其原版本/修订/目标/SHA、实际大小、归档/选原件、必要
native LC及静态签名覆盖，不把4.x或系统名当ABI/运行通过。来源/current
未知保持安装和执行关闭。只能交付已核有限关系与明确未证项。

至少git diff/show --check、九路径白名单、UTF8-LF/非软链/本地链接、五
保护资产/五false。旧current/export各33输入实际未变才复用50+50和四
拒绝回执；不重跑旧suite/归档/系统签名或全仓扫描。若只改管理页面，
仅核受影响增量并比较三实质页摘要，复用仍有效原数据证据。
两位未参与者先按原任务/原材料列正常/边界/失败预期，再审精确candidate；
不把作者收据当独立重跑。必要finding未闭不收口，最多两轮集中返修。

目标/字节/摘要/归档边界不符、不可唯一映射、输入漂移/认证未知、需要
执行/安装/信任修改才能证明时，停止受影响正向核定及后继授权，可
保留有限静态交付。Scope/输入/验证实质变化先更新计划再继续。回滚
用新显式提交/独立计划，不重写历史、回滚用户工作或清理旧证据。

## 交付、偏差和剩余风险

交付原依赖声明/实际供给及未证边界；九页1146本地链接/五保护资产/
五false、原数据与九静态关联反例检查已过，实质独立双审均0/0/0。旧50+50/4
只按两树33+33实际未变输入复用，无新产品/候选运行测试。
提交推送后核实际远端/上游/本地同head、clean0/0，建PR并查新head
自动审查，不预报结果，不代为合并。沿用已确认implementation_agent
配置与实际模型元数据不可见限制，无额外调查/实施代理。

有限accepted只指本片明确证明的隔离数据/依赖声明绑定，不等完整发行
认证、许可安全、ABI/重定位、provider/配置初始化或最小离线调用已过；
Go公钥/子钥/current/.asc验签也不因此通过。未知保持全部安装执行
关闭，不产生Veronica领域source/current/授权或提高平台成熟度。

## 已核输入细化

同一sqv index按原Accept头实际200，其唯一arm64_golden_gate/rebuild1
child SHA256 2bf17ddc748d582792889936c86c036c844983a4cedd20f8cc376c108b4ad89e，
层摘要/大小对回旧原件。tab明确openssl@4=4.0.2/revision0/rebuild0，
supplement与4.0.2原manifest/固定原公式共同指向单一bottle SHA256
b5aecb6ee8b8fcac159d78f928979b6b2a648cf039f799148913757c88b31d69，
声明11,004,627 bytes。后续仅此bottle，不改选4.1.0；这只是精确原
声明映射，独立publisher/current仍未证，不据此准入。版本细化在原
条件范围内，无新增Scope；后续核原recipe与实际必要native/许可证。

实际取得一份OpenSSL原bottle，有界读取7758成员/1987普通文件/30目录/
5741符号链接，37411680文件字节/41891840展开流；平面13原文本/3native。
三native均adhoc严格静态verify0、预选Apple根拒绝3，minos27.0；没有
加载/运行。OpenSSL child所报source有rebuild2/无golden_gate及test
条件差异，原writer/构建独立认证解释仍未证。原bundle只JSON声明，
有限交付不包括这些认证、完整许可安全或运行准入，无新增范围偏差。

实质两位独立审查均P1/P2/P3=0/0/0，无未关闭必要finding或集中返修。
两位独立核原JSON/固定bottle/16平面原件/原配方与bundle声明；TAR展开
及系统静态结果按作者原收据复核，未冒称独立重跑。收口仅六管理页，
1127本地链接/UTF8-LF/Git检查通过，三实质页同已审字节，最终组合按实际差异增量复核。实际远端同步与
新head自动审查在Git/PR现场另核，不预报通过。
