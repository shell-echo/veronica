# CT242 单一 OpenSSL bottle 原构建／发布来源

## 状态、Scope、适用输入与所有权

`accepted / openssl-bottle-build-provenance`。主会话唯一tracked writer，
起始三棵树干净，execution baseline仅锁在任务上下文。独立双审者不
参与本片设计/实施、不写入/不再委派。提交推送已获本任务授权；PR
依当前协作规则由人工亲自合并。本片不是安装/执行或平台准入Gate。

输入为[精确原依赖与供给](../tools/sigstore_probe/SQV_OPENSSL_DEPENDENCY.md)、
[单sqv边界](../tools/sigstore_probe/SQV_BOTTLE_SUPPLY.md)、
[既有reader用途](contract_foundation/TOOLCHAIN_ADMISSION.md)、
[r34/C1范围](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。先核PR47
精确head自动审查及未关闭问题；固定唯一OpenSSL4.0.2/revision0/
rebuild0 arm64_golden_gate bottle SHA256
b5aecb6ee8b8fcac159d78f928979b6b2a648cf039f799148913757c88b31d69，
实际11,004,627 bytes。旧bottle、TAR、16原件及系统收据只读复用，不
重取/重扫/重跑；不换版本、target、rebuild或扩展其它制品。

有限切片：从原未验bundle的唯一subject/原invocation线索，核单次原
构建尝试的run/head/workflow与直接生产/发布代码，区分bundle签名者、
workflow源码、实际checkout与artifact/manifest source含义。以原材料
解释或保留source配方rebuild2/无golden_gate及包内make test guard差异；
不删除身份字段宣称完整配方相同，不拿当前main替代历史运行来源。

原repo/路径预期沿既有候选外Homebrew原公式/原说明固定，不从待信任
bundle自选issuer/根。可以读取原run/job/artifact的公开元数据与精确
source snapshot；不读取日志、事件环境或下载artifact归档，不自动
执行原workflow/脚本。直接依赖ref若浮动且没有原记录，只记未锁定，
不能用如今HEAD补成当时执行来源。原API/源码可支持关联或机制说明，
不代密码认证/current。必要来源不可得可交付已核关系与精确停点。

比较成熟入口：Homebrew原producer与公开GitHub run/API能解释自身
元数据；既有隔离CPython标准库只读JSON/摘要/有限原文本。Homebrew
brew verify/gh attestation及Sigstore成熟库可作后继认证候选，但工具/
独立身份/根/适用策略和初始化准入需先闭合；本片不安装或运行新工具
自证来源，不自制CMS/OpenPGP/Sigstore/OCI通用验证器或签发信任根。
只核已有声明与原实现，不能把API成功、同repo或自报builder当认证。

## 白名单、限额与Non-goals

先索引本计划再写实质，只允许九个tracked路径：

- `STATUS.md`
- `plans/README.md`
- `plans/CT242_OPENSSL_BUILD_PROVENANCE.md`
- `plans/contract_foundation/CT242_REVIEW.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `tools/sigstore_probe/README.md`
- `tools/sigstore_probe/SQV_OPENSSL_DEPENDENCY.md`
- `tools/sigstore_probe/OPENSSL_BOTTLE_PROVENANCE.md`

原文本/JSON/回执和唯一短记录限仓库相对路径
`plans/contract_foundation/.checks/ct242-20261104/`，旧证据只读。
成功的必要原source/JSON最多20对象，各2MiB，总20MiB；至多一次目标
run尝试、其job/artifact元数据最多各两页/每页100条，仅跟直接生产链。
不列全仓/全tag/全workflow或全部历史run，不下载原日志/ZIP、完整repo/
新binary/source archive或读取用户凭据。不可达/超界保留失败，不为
补齐结果反复重试；一次同policy有界重试仅处理临时传输失败。

优先GitHub连接器的受支持只读能力；其传输环境未知，不冒称已独立
观测或隔离。若必要公开原文无法通过连接器读取，可用系统curl首项-q、
默认TLS/有限超时、显式env仅PATH/LC_ALL，无用户认证、无自动跳转；
需跳转/认证或其它host时停止相应获取，不绕过TLS或跟任意来源URL。
所有新原件按原字节保存0400数据，不执行其中代码。派生JSON/摘要不
冒充原响应。新的输入/Scope/验证实质变化先更新计划再继续。

不运行OpenSSL/sqv/Go/GPG/SDK/brew/gh/skopeo/oras/cargo/compiler/
installer或原workflow/test/PoC（含version探针），不导入候选/加载
native，不重定位/重签/建runtime/Cellar/keyring，不改执行位、PATH/
系统用户配置/信任/Keychain/凭据。不改29-wheel表/许可库存/五false、
C1/Blueprint/Contract机器/CSV或AGENTS，不产生Veronica领域授权。

## 验证、停止条件与Rollback

先按原任务/原输入列正常/边界/失败场景，核旧subject精确bottle与原
invocation/head/attempt/repo/工作流、直接producer输入和产物身份。
源码机制解释与这一次真实运行关联分别记录；浮动ref、缺job/artifact
原内容、source或配方冲突、签名根/身份/current未知均不能正向认证。
若原元数据矛盾，保留差异并停止受影响的原来源结论，不自动替换制品。

至少git diff/show --check、九路径白名单、UTF8-LF/非软链/本地链接、
五保护资产/五false、所取原对象size/SHA/精确引用与语义断言。旧
current/export各33输入实际未变才复用50+50与四拒绝回执；不重跑旧
suite/TAR/native系统校验或全仓检查。本片没有产品/候选运行测试。
六管理页收口只核实际受影响增量，三实质页同字节时复用有效原证据。
两位未参与者独立先列原预期，再审精确candidate；不冒称独立密码验签
或重跑作者系统/归档收据。必要finding未闭不收口，最多两轮集中返修。

需执行/安装/修改信任、新付费设施或缺少权威前置才能证明时停止受
影响后继，可保留有限静态交付。回滚用新显式提交/独立计划，不重写
历史、覆盖用户工作或清理原证据；范围偏差与恢复条件如实记录。

## 交付、偏差与剩余风险

交付单bottle原构建/发布来源关系、配方差异解释范围和认证前置；九页
1151本地链接/五保护资产/五false、16原对象350967字节及静态关联
核验已通过，实质独立双审均P1/P2/P3=0/0/0，无未关闭必要finding或
集中返修。旧33+33输入实际未变，50+50/4仅复用，
无新产品/候选运行测试。提交推送后核实际远端/上游/本地同head、
clean0/0，建PR并核新head自动审查，不预报通过、不触发合并。沿用
已确认implementation_agent配置及真实模型元数据不可见限制；不增加
调查/实施代理，reviewer只读。

有限accepted仅指所选可证明的静态来源关联/机制核定，不等bundle签名/
独立root/身份/透明日志/时间/current、完整许可安全、minos27整组兼容、
系统/provider/策略初始化、重定位或离线最小调用已过；Go.asc仍未验。
未知继续关闭所有目标安装/执行、保持五false，不提高Contract/
Application/平台成熟度。当前无未记录Scope偏差。

实际范围细化：只读一个原run attempt/4job/2artifact元数据和原workflow/
直接producer，未下载artifact或日志。run head非bottle配方与包内同字节；
keep-old原源码继承旧index source可解释观察到的指向，但该次实际上传
工具版本/原JSON与artifact内容未证，不能当认证事实。16对象均在原
限额内，无Scope偏差。已在相关命令/审查结束后，仅清理本任务归属
明确且重复五原件的transfer.json中转109908字节；16原对象及用于
验证/后继的脚本、收据与恢复记录保留。

两位独立审查原JSON/源码/配方/固定原件与文档，按原任务正常/边界/
失败预期核对，实质双审均0/0/0；未重跑workflow/候选/密码验签/旧
TAR或系统。收口六管理页1131本地链接/格式/Git检查通过，三实质页
保持已审字节，最终组合按实际差异增量复核。实际远端同步/新head自动审查在Git/PR现场另核。
