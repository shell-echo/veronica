# CT234 RFC3161 声明来源的原始许可核定

## 状态、Scope 与适用输入

`accepted / rfc3161-declared-source-license-inventory`。起始三棵树干净，
execution baseline只锁在任务上下文。主会话负责关键实施/整合/验收，独立
topic；双reviewer不参与设计实施。只管理Repository软件候选，不定义领域
事实、平台Gate或分发/执行批准。

沿[原入口与供给核定](contract_foundation/SIGSTORE_WHEEL_SUPPLY.md)、
[前一源范围](CT233_RFC3161_SOURCE_BOUNDARY.md)、
[工具边界](contract_foundation/TOOLCHAIN_ADMISSION.md)与
[r34输入范围](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)，固定实际RFC3161
1.0.9 wheel内45条SBOM组件及其原Cargo：43 registry版本/checksum、
cryptography-x509 VCS和tsp-asn1 local。一次处理同一声明集合，不改变依赖。

比较成熟cargo-about许可输出、cargo-deny声明/扫描及既有标准库静态读取：
前两者需要独立工具/Cargo供给，且自动识别不能保证找到全部归属或遗漏；
本片不安装运行。采用既有标准库TOML/TAR/ZIP/hash读取原材料，不自制SPDX
许可解释器或接受规则。保留Cargo/SBOM原声明和原文差异，空值不改写成已证。

核43精确registry crate实际SHA与原SBOM/Cargo checksum；逐项查原manifest
的license/license-file及包内命名LICENSE/NOTICE/COPYING/COPYRIGHT/AUTHORS，
保存完整原文、来源、SHA和适用范围。两qualified来源只对原固定owner/
workspace，不能改绑同名registry；重点核tsp-asn1空声明及openssl-src内
OpenSSL3.6.2的原许可、通知与例外，不能用wrapper许可覆盖vendored内容。
原文字节相同则复用现有完整通知；新原文只保留一份，明确未证义务。

实际vcpkg许可证带CRLF，原文存入按SHA去重的UTF8 JSON字符串，保留CR/LF/
末尾换行等原字节；Markdown保留来源/原文链接。该数据文件只保存原文本，
不是SPDX解释器、ProjectControl Schema或准入协议。表示范围因原字节保真
增加一数据文件，45来源范围及全部准入边界不变，不转换换行后冒称同SHA。

精确原文复用包括终止换行：旧围栏正文若显示增加一个LF，也不直接视为
原字节。self_cell的无末尾LF原文改纳无损JSON；验证不得剥离终止LF后再
声称旧正文直接同SHA。此为原字节守卫返修，来源/白名单/准入范围不变。

## Non-goals、所有权与白名单

先索引再改实质；仅以下10个tracked路径，由主会话唯一写入：

- `STATUS.md`
- `plans/README.md`
- `plans/CT234_RFC3161_NATIVE_LICENSES.md`
- `plans/contract_foundation/CT234_REVIEW.md`
- `plans/contract_foundation/SIGSTORE_WHEEL_SUPPLY.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `tools/sigstore_probe/README.md`
- `tools/sigstore_probe/RFC3161_NATIVE_LICENSES.md`
- `tools/sigstore_probe/RFC3161_NATIVE_LICENSE_TEXTS.json`

来源包/私有证据与唯一短记录仅`.checks/ct234-20261103/`，旧材料只读。
主会话负责registry/vendored OpenSSL；可委派implementation_agent只核两
qualified来源，唯一写入本片qualified子目录，不改tracked或主会话产物。
不得再委派。沿用既有配置及已接受实际模型元数据不可见限制。

复用宿主或既有CPython3.13的隔离标准库（包括tomllib）读取数据；系统curl
只读精确公开HTTPS，默认TLS、无继承凭据/curlrc/重定向、限时限长。单包
压缩上限32MiB、展开上限256MiB、最多30000成员、单成员32MiB，严格检查
唯一相对路径/所属包前缀与类型，不提取任意路径到文件系统；原包0400。
TAR普通文件/目录之外类型停止该包正向结论。原许可不能UTF8无损保存时
先记录缺口，不悄悄转码/改变原文。来源包仅隔离数据，未引入运行依赖。

禁止安装/import/运行候选/原tests/PoC、cargo/Rust/Go/pip/uv/Cosign/OpenBao/
新CLI或服务，不新建环境；不改旧wheel表/原notice、其它三个native候选/
旧安全时点、五false、上游/C1/机器/32CSV、AGENTS或凭据/配置。

## 验证、停止条件与Rollback

原预期来自原SBOM/Cargo、精确来源包/manifest及owner原许可和通知，不能
仅由本次表或SPDX标签推通过。核45行原身份/版本/来源和完整原文链接，
原包SHA/归档边界/命名文件/显式license-file、vendored范围与同字节复用；
不把文件名扫描当全部source header审计或native精确编入证明。缺项/冲突
逐项列出，不能删除声明、虚构许可、把别版本或项目根许可无条件代入。
两独立reviewer先据原输入列正常/边界/失败预期，再审精确candidate。

至少白名单、git diff/show --check、变动文档UTF8-LF/非软链/本地链接与
原文/hash复核；不新增镜像实现的产品测试。旧两树各50测试与原4反例仅按
各33输入未变复用，不重跑旧suite或全仓保护扫描。必要finding未关闭不
收口；最多两轮集中返修。输入/范围/方法变化先停受影响写入并更新计划。
归档/SHA/原来源不符、限额超出或需新工具/执行才能证明时停止相应正向
结论；可交付有界未证核定，不把部分库存当完整native许可通过。
Rollback使用新显式提交，不重写共享历史、修改旧证据或清理用户工作。

## 交付与剩余风险

交付同一45声明集合的来源/原文/通知库存及未关闭义务；验证/精确双审后
提交push与PR，核本地/实际远端一致、clean0/0。当前规则PR人工亲自合并。
有限accepted只指本片静态库存；实际native组成/linked库/源header、block-buffer
修复制品、独立发布认证、安全/SDK/隔离等仍未证。安装、执行和完整许可
准入继续false，未知不产生Veronica授权；新head自动审查按现场核，不预记通过。

## 当前有限交付与验证

同一45声明的原材料库存已提交，精确实质独立双审各P1/P2/P3=0/0/0。
两次集中返修关闭self_cell原文EOF保真P2及私有验证结果旧计数P3；当前
51份不同原材料为24份原字节正文复用/27份JSON无损存储，不剥LF冒称相同。

实质验证通过10路径/1265本地链接，43原包11497637 bytes/SHA、91命名
候选与qualified四根许可/一完整头原文对应、15原文件及两CRLF原文已核。
EOF修订补核5路径/160受影响链接与全部51材料；私有计数结果改从已核集合
导出，旧收据保留，当前结果依修订证据。原表/两notice/C1/机器/32CSV保持，
旧两树各50测试与原4反例只按各33未变输入复用，未重跑旧suite或全仓扫描。

原文以无损JSON保CRLF/无末尾LF增加了一数据路径，来源45范围与准入边界
未扩大；所有权/其它偏差已记录，实际组成/全headers/适用条件与tsp缺口
仍未闭。最终六管理页只补核受影响diff/链接/Git检查，四实质文件保持已审
字节，复用未变原材料/归档证据；最终组合与新head远端/自动审查按现场核。
