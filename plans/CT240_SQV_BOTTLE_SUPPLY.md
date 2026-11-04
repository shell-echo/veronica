# CT240 单一sqv bottle与必要原生依赖的隔离供给

## 状态、Scope 与适用输入

`accepted / sqv-bottle-quarantined-supply`。起始三棵树干净，execution
baseline只锁在任务上下文。主会话唯一tracked writer，负责关键调查/
实施/整合/验收；两位未参与者审精确candidate。本片不是运行准入Gate。

沿[根声明与verifier选择](../tools/sigstore_probe/GO_ASC_TRUST.md)、
[原SDK路线](../tools/sigstore_probe/TSP_ASN1_ALTERNATIVES.md)、
[既有reader用途](contract_foundation/TOOLCHAIN_ADMISSION.md)及
[r34范围](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。先核PR45当前head
审查与未关闭问题；复用sqv1.5.0 arm64_golden_gate/rebuild1的固定bottle
SHA256 4901e4a68f1a3041e3289605044783cf056958c4d0ec735f94dd62afb73b99e1，
不跟latest、换target/rebuild或将配方openssl@4自动视为任意4.x兼容。

选有限静态切片：实际取得这一sqv bottle为0400数据，对回字节/摘要、
原收据/配方/元数据及其链接声明。仅在版本/原来源关系能交叉核对后，
最多再取得一个必要OpenSSL bottle，不因新版本可达就替换原依赖。
ca-certificates等非原生配置/信任材料只记其未证边界，不自动安装或扩展。

成熟路线比较：现有curl/隔离CPython标准库及系统otool/codesign可做
固定对象的获取/有界读取与静态校验。brew fetch/install/verify、gh
attestation及源构建需要各自准入/认证/构建链，不为本片运行；不自制
OCI通用客户端、Mach-O/CMS/Sigstore密码验证器或安装/重定位器。
Homebrew提供的digest、收据、SBOM、ad hoc签名与独立publisher/attestation
认证分别记录，缺少后者不得反向提升前者。公开attestation最多只读核
可达性/声明与成熟原验证入口，不自行验签或把返回成功当密码验证。

可将sqv及实际声明所需的最多三个OpenSSL原生文件保存成平面0400数据，
用既有系统otool只读load commands、codesign显示/严格验证签名。预先
选择Apple generic anchor要求以区分完整性与Apple发行身份，不从候选
自报Identifier/TeamID反选预期；若原件仅ad hoc/未签名，如实保留认证
未知。可对唯一sqv数据副本翻转一个字节，仅作同严格校验的拒绝反例。
不执行目标、加载dylib、重定位、重签、spctl或修改信任。

## 所有权、白名单与Non-goals

先索引计划，再写实质；只可写九个tracked路径：

- `STATUS.md`
- `plans/README.md`
- `plans/CT240_SQV_BOTTLE_SUPPLY.md`
- `plans/contract_foundation/CT240_REVIEW.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `tools/sigstore_probe/README.md`
- `tools/sigstore_probe/GO_ASC_TRUST.md`
- `tools/sigstore_probe/SQV_BOTTLE_SUPPLY.md`

私有原对象/检查收据及唯一短记录仅`.checks/ct240-20261104/`，旧证据只读。
沿用已确认implementation_agent配置及实际模型元数据不可见限制；两位
reviewer无写入所有权，不再委派调查/实现或创建子代理。

GitHub连接器不支持binary时用系统curl默认TLS/首项-q，显式子进程env
仅PATH/LC_ALL，有限超时，不读取用户凭据/代理配置。GHCR若要求授权，
仅从原公开challenge的ghcr.io/token取得所选公开repo的匿名pull token，
只留内存，不记录值/Authorization或签名下载URL的query；授权只发
ghcr.io。重定向最多两次，逐跳限定HTTPS、ghcr.io或
pkg-containers.githubusercontent.com，跨host不转发授权；不跟任意URL。
收据只记录脱敏host/path、状态、字节/digest和实际父进程输入边界，不
冒称独立子进程环境观测或网络隔离。

每份metadata/说明/原源最多2MiB；每bottle压缩最多128MiB，两个总量
最多256MiB。实际TAR展开每份最多512MiB、50000成员、单成员128MiB。
用既有隔离CPython3.13.16标准库有界读，路径规范唯一且在该package
前缀内；普通文件/目录可读，链接只核类型及逻辑目标范围，绝不解引用
写入或任意解包。每份最多16原文本（单份8MiB）及必要native（各64MiB），
全平面0400数据，原mode只记元数据；包的脚本/配方/测试均不执行。

不运行sqv/GPG/Go（含version/解析/验签）、brew/gh/cargo/compiler/SDK/
installer/原tests/PoC，不建keyring/GOROOT或可用runtime，不加执行位，
不改PATH、系统/用户配置、遥测、信任/Keychain/凭据。不改旧29-wheel表、
许可库存/五false、安全旧时点、上游/C1/机器/32CSV或AGENTS。
原recipe/receipt不能代实际动态依赖、传递系统库、dlopen/provider/
配置初始化或重定位后字节证明；未知保持所有目标安装执行关闭。

## 验证、停止条件与Rollback

先核候选外固定目标/digest及依赖输入，后核实际数据；核bottle实际SHA/
大小、TAR边界/链接及选原文件、receipt与版本/原配方关系、实际native
load commands/签名覆盖、许可/认证/执行未证项。静态系统校验不当候选
运行、完整publisher/current或平台授权；不把源码配方当已构建事实。

至少git diff/show --check、九路径白名单、UTF8-LF/非软链/本地链接、五
保护资产/五false。旧current/export各33输入未变才复用50+50测试及四
拒绝回执；不重跑旧suite、Go/source旧TAR、旧系统校验或全仓扫描。
两位独立reviewer先按原任务/材料列正常/边界/失败预期，再审精确candidate。

源/目标/digest不符、超界/危险链接/输入漂移、反例未拒，或需要执行/
重定位/修改信任才能证明时停止受影响正向结论；可交付已核供给与未证
前置。依赖实际范围超出本片或Scope/输入/验证实质变化先更新计划。
必要finding未闭不收口，最多两轮集中返修。回滚用新显式提交，不重写
共享历史、覆盖旧原件或清理他人工作。

## 交付、偏差与剩余风险

交付单一sqv/必要native的实际供给与认证/准入边界；验证、双审后提交
推送、建PR，核本地/实际远端/上游一致clean0/0，PR按当前规则人工亲自
合并，不预报自动审查结果。当前无未记录范围偏差。

有限accepted只指隔离数据/静态核定；完整publisher/attestation、实际
依赖/许可安全闭包、重定位/初始化隔离、Go公钥/子钥/current/.asc验签
可能仍缺。所有未知保持sqv/Go/SDK安装执行关闭，五false，不产生Veronica
来源授权或提高Contract/Application/平台成熟度。

实际供给停点：原sqv bottle已取得；24成员/1native/8原文本，包内无
INSTALL_RECEIPT，原manifest超时后一次有界重试404。原配方/实际LC
仅指向openssl@4及4.0.0 dylib版本，不能确定原包补丁版本；当前4.1.0
元数据不代原依赖，本片不取得OpenSSL替代，不扩充native范围。公开
bundle仅还原JSON声明，未验签。依计划停止依赖正向结论，交付已核
sqv供给与明确未证前置，无新增范围偏差。九页1141本地链接/五保护
资产/五false及原数据定向检查已通过；旧33+33未变输入下50+50/4仅
复用。无新产品/候选运行。

首审分别0/0/1和0/0/0；唯一验证/双审时态P3经一轮集中修订关闭。
修订仅五管理页，712本地链接/UTF8-LF/Git检查通过，三实质页及原数据/
工具/输入不变；修订后两位独立审查均0/0/0，无未关闭必要finding。
收口仅六管理页，1123本地链接/UTF8-LF/Git检查通过，三实质页保持
已审字节，最终组合按实际差异增量复核。
实际远端同步与新head自动审查在Git/PR现场另核，不预报通过。
