# CT239 Go旁签名的根声明与离线验证器前置

## 状态、Scope 与输入

`accepted / go-asc-trust-preflight`。起始三棵树干净，execution baseline
只锁于任务上下文。主会话唯一tracked writer，负责核心调查、选择、
整合及验收；两位未参与者审精确candidate。本片不发行平台信任根。

复用[固定Go/旁文件](../tools/sigstore_probe/GO_PUBLISHER_COVERAGE.md)、
[SDK选择](../tools/sigstore_probe/TSP_ASN1_ALTERNATIVES.md)、
[既有reader用途](contract_foundation/TOOLCHAIN_ADMISSION.md)与
[r34范围](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。固定Go1.27.3
darwin-arm64及原833-byte.asc，不换版本/重取Go归档，不从签名keyID反选根。
先核PR44当前head自动审查/未关闭问题，再核候选外官方密钥声明、Go
tar.gz签名渠道的适用范围和当前性边界，比较成熟离线verifier。

选择有限静态交付：核Google原官方页面的完整主指纹与公钥URL、原Go
发布讨论/公开签名流程；只取得公开公钥为0400数据，不导入信任库或
自制OpenPGP解析/验签。历史发布说明、当前页面Active声明、实际公钥
指纹/子钥绑定、当前撤销与本归档密码验证各自记录，不能互相替代。

比较GnuPG2.5.24中的gpgv/full gpg、Sequoia sqv1.5.0及自定义方案。
gpgv把给定keyring视为可信且不查密钥过期/撤销；full gpg带更多状态/
初始化面。sqv的显式输入/无证书存储边界较窄，选作后继单候选，须对回
精确1.5.0原源及发行元数据，不把在线手册/名称当实际准入。
不因较小或元数据可达就允许运行；自制密码验证器无必要。

可核Homebrew原公式JSON及其固定源码修订，锁sqv1.5.0源archive摘要与
目标arm64_golden_gate bottle声明，不取得/安装/运行native bottle。可取
精确源archive（最多4MiB）作数据核SHA，再用既有隔离CPython标准库有界
读TAR：展开流最多32MiB、1000成员、单成员2MiB，规范唯一相对路径，
只普通文件/目录，无任意解包；最多十二份原README/Cargo/许可/实现文本
平面保存0400，不执行Cargo/Rust/build/test或脚本。

## Non-goals、所有权与白名单

先索引独立计划，再写实质；只可写九个tracked路径：

- `STATUS.md`
- `plans/README.md`
- `plans/CT239_GO_ASC_TRUST.md`
- `plans/contract_foundation/CT239_REVIEW.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `tools/sigstore_probe/README.md`
- `tools/sigstore_probe/GO_PUBLISHER_COVERAGE.md`
- `tools/sigstore_probe/GO_ASC_TRUST.md`

私有原文本/元数据/收据及唯一短记录仅`.checks/ct239-20261104/`；旧证据
只读。沿用已确认implementation_agent配置及实际模型元数据不可见限制，
两位独立reviewer无写入所有权，不再委派调查/实现或创建子代理。

公开数据只用现有GitHub连接器或系统curl读取，单份说明/公钥/JSON最多
2MiB、精确HTTPS、默认TLS、curl首项-q、有限超时，不任意自动重定向。
curl子进程显式env仅PATH/LC_ALL，其余继承项省略；收据记录该输入边界，
不冒称独立子进程环境或网络隔离观测。GitLab原源不在GitHub连接器覆盖
内时用同一有界HTTPS读取，不更换发行或绕过TLS来取得“通过”。

不运行Go/version/env、GPG/gpgv/sqv（含version/解析/导入）、brew/cargo/
compiler/SDK、原tests/PoC、installer、重建或模块解析。不取native制品，
不建GOROOT/runtime/keyring、不加执行位、不改PATH/用户配置/遥测模式/
信任/Keychain/凭据。不改旧29-wheel表、许可库存/五false、安全旧时点、
上游/C1/机器/32CSV或AGENTS，不降低时间/算法/撤销/身份要求绕过未知。

## 验证、停止条件与Rollback

原预期从候选外Google原声明/Go原发布范围/精确原公式及源输入给出；不
从.asc、UID、keyserver或本片实现结果选择预期。核实际公开数据bytes/
SHA、源archive及选原文件、固定公式/blob关系、版本/目标/许可/依赖和
verifier实际代码的keyring、指纹输出、策略/时间条件及配置边界。
不把元数据、Armor、源代码分析或原声明当本机密码验证/当前撤销通过。

至少git diff/show --check、九路径白名单、UTF8-LF/非软链/本地链接、五
保护资产/五false。旧current/export各33输入未变才复用50+50及四拒绝
回执，不重跑旧suite、Go TAR/全仓扫描或旧codesign/otool。
独立reviewer先据原任务/必要原材料列正常、边界、失败场景，再审精确
candidate；数据检查不是新产品/候选运行测试。

本片定向检查已通过：九页UTF8-LF/非软链、1136本地链接、五保护资产/
五false。九个HTTP原对象/一个TLS失败保留；公钥两URL同字节、旧.asc
未变，原公式SHA和源archive摘要相符，78成员/9选文本有界读取成立。
旧两树各33输入未变，50+50/四拒绝回执仅复用，无新产品或候选运行。
两位独立reviewer先列原预期再审同一精确candidate，P1/P2/P3均0/0/0，
无未关闭必要finding，无集中返修。分别重算公钥/源archive/公式/选文本/
旧.asc与当前文档；TAR成员/展开边界按原收据复核，未独立重扫或重发
网络/运行候选/旧suite。收口仅改六管理页，1119本地链接通过，三份实质
文件保持同字节，最终增量按实际差异复核，未预报发行认证或运行准入。

源、版本/SHA或TAR边界不符、需要新工具/运行/信任配置才能证明时停止
受影响正向结论；可交付实际可达声明与未证前置。实质输入/范围/验证
变化先更新计划；必要finding未闭不收口，最多两轮集中返修。回滚使用
新显式提交，不重写共享历史、覆盖旧收据或清理他人工作。

## 交付、偏差与剩余风险

交付独立根声明/适用范围与一个成熟verifier的静态前置核定，验证/双审
后提交推送、建PR，核本地/实际远端/上游一致clean0/0。PR按当前规则
人工亲自合并，不预报远端或自动审查结果。

当前无未记录偏差；有限accepted只指静态交付。实际公钥指纹/子钥合法
绑定、当前撤销/适用性、.asc密码验证、native verifier供给及其完整许可/
安全/离线初始化隔离可能仍缺。未知保持Go/SDK/verifier安装执行关闭、
五false，不生成Veronica原来源/current或提高Contract/Application成熟度。
