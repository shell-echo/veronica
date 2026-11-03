# 单一 artifact key 的 TUF 核定

当前已完成专用环境恢复、14项定向测试及一次真实公开TUF读取，执行后独立
双审各0/0/0，有限交付已提交；结果仅为所选bootstrap下的单目标时间点核验。
Cosign v3.1.4 仍为 selected-not-admitted；本工具不产生 Veronica 授权。

## 已有缺口、选择与边界

实际 Cosign 候选已按独立177-byte公钥验证文件签名，但该公钥原先只固定
官方HTTPS快照，尚未走TUF。仅选择`artifact.pub`补这一步，不并入
`trusted_root.json`、完整keyless/TLog/SCT、Cosign许可/安全或原组织来源。

[Sigstore原安装流程](https://docs.sigstore.dev/cosign/system_config/installation/)
将bootstrap、目标key、文件验签及日志/bundle步骤分开；本片只补中间单目标。
[规范1.0.37 §5.2–5.7](https://theupdateframework.github.io/specification/latest/)
允许起始根过期，但要求每次N→N+1满足旧/新阈值且最终根及后续metadata
在更新开始时未过期。合成测试预期来自这些规范，不从本包装的输出反推。

比较成熟Go TUF v2.4.2与Python TUF 7.0.1：前者增加Go SDK/构建工具准入，
后者可复用已审CPython/installer且直接提供Updater公开接口，选择后者。
自制签名/轮换/canonical JSON/通用缓存没有明确功能缺口，不采用。

## 精确依赖与供给检查

完整来源URL、每个wheel大小/SHA、Python约束、Requires-Dist原文及wheel tags
见[独立工具锁](../../tools/tuf_probe/requirements.lock)，不由resolver选择版本。

| wheel | 版本 | 原许可 | 本用途依赖 |
|---|---|---|---|
| tuf | 7.0.1 | Apache-2.0 OR MIT | securesystemslib~=1.0、urllib3~=2.0 |
| securesystemslib | 1.6.0 | MIT；vendored ed25519另为CC0-1.0 | 只选crypto extra的cryptography>=48 |
| urllib3 | 2.8.0 | MIT | 无所选运行依赖 |
| cryptography | 50.0.2 | Apache-2.0 OR BSD-3-Clause | CPython下cffi>=2；其余extra不选 |
| cffi | 2.1.1 | MIT-0，保留文件/目录例外 | CPython下pycparser |
| pycparser | 3.12 | BSD-3-Clause | 无所选运行依赖 |

六个wheel非yanked，固定PyPI HTTPS来源，原大小/SHA与完整RECORD逐项通过；
安全路径、解压界限、所有非RECORD文件摘要、metadata名字/版本/Python约束及
Requires-Dist均由原bootstrap检查。cryptography的PyPI与wheel Python约束
只差合取项顺序/空格，逐项规范化后集合相同；锁分别保留原文，未弱化旧检查。
Darwin arm64、CPython3.13.16传统GIL符合所选abi3/cp313标签。六包为此工具
闭包，既有Contract工具环境不改。原CPython归档、installer1.0.1与原setup/
lock摘要复核后才复用；无pip resolver、构建/安装hook或可执行.pth。

根/CC0等10个实际许可文件与对应固定版本官方源blob逐字节相同；这只证明
这些文本同源，不证明整个wheel重现构建或签名provenance。伴随许可文档
保留原文、版权/通知及声明native superset，不用MIT/Apache根文本抹除例外。
32个原版本crate归档各自name/version与SBOM相符且原许可文本已读；7个
本地PyCA workspace组件继承50.0.2根声明，不误用同名公开crate。

cryptography wheel声明39 Rust组件及OpenSSL4.0.3，全部保守纳入审查；
build标签不用于剔除。self_cell选择Apache分支，unicode-ident须附Unicode
AND许可，target-lexicon保留LLVM exception；pyo3含nested runtime文本。
声明清单不等精确编入或完整二进制权利证明。系统otool只读显示Rust扩展依赖
系统libiconv/libSystem，cffi扩展依赖系统libffi/libSystem；静态核查阶段未执行
扩展，未另引入libffi包。静态字符串与OpenSSL SBOM同为4.0.3，PyCA原安装说明记述
macOS wheel静态链接OpenSSL；不能据此称每个源码文件已对实际机器码认证。

六个PyPI精确版本与32个registry crate分别查询OSV，当前均无返回ID；7个
本地workspace不伪称已做registry版本查询，随PyCA审查。无命中不等无漏洞。
OpenSSL另核[原4.0通告](https://openssl-library.org/news/vulnerabilities-4.0/index.html)，
该页43条4.0受影响区间均终止于before 4.0.1/4.0.2/4.0.3，不包含4.0.3；
这只是本次公开通告快照，不担保无未知漏洞或未来安全。系统组件与已审Python
运行时沿用原边界。
执行前两名未参与设计/实施者已完成精确双审，必要finding闭合后才使用SDK；
这些核查只支持本片有界工具使用，不构成所有功能/供应链的全面安全担保。

## Bootstrap与实际运行约束

[seed原字节](../../tools/tuf_probe/sigstore-seed-root.json)取官方安装页指定root10，
从固定root-signing来源取得；6911 bytes，SHA256
`836bff947925edfc23eb9ce17af66fb1e43bb5e2bdd240520985ae52b585eae9`。
直接raw HTTPS与Contents API解码原字节一致，不追加换行。
root10为3-of-5 offline root/targets及单online timestamp/snapshot角色，
已于2025-02-19T08:04:32Z过期。它是**显式官方HTTPS bootstrap信任选择**，
未证明首次仪式root1到10的密码学连续性，亦非Veronica治理根。

固定metadata HTTPS `https://tuf-repo-cdn.sigstore.dev/`和targets子目录，
后者按[Sigstore原实现](https://github.com/sigstore/sigstore-python/blob/main/sigstore/_internal/tuf.py)
的公开布局独立选定，不从待验内容反选URL。成熟Updater验证逐版根、签名/
阈值、expiry/版本/关联与目标摘要；不读私有信任状态来决定成功。目标仍须
与独立177-byte/SHA预期相同：
`59ebf97a9850aecec4bc39c1f5c1dc46e6490a6b5fd2a6cacdcac0c3a6fc4cbf`。

[运行说明](../../tools/tuf_probe/README.md)限定专用venv、清空环境与-I/-B；
拒绝未知环境变量（macOS自动加入的CF编码仅接受当前UID/三段十六进制），
只显式选择固定无凭据localhost代理或no_proxy=*直连，
不改TLS/CA信任。新cache与TMPDIR仅在ct226-20261103自有checks子树下，创建0700且拒绝覆盖；120秒墙钟/
10秒socket/32根轮换/8delegations/各元数据字节界限。失败抛错保留自有
现场，无旧key fallback、忽略expiry、回拨时钟或领域授权输出。

## 当前验证与剩余风险

执行前双审各0/0/0后恢复专用CPython3.13.16及锁定六包；伴随许可复制与
原文件完全相同。最终14项测试全部通过，覆盖正常旧/新根轮换、过期seed
可更新、错seed在fetch前拒绝、缺旧/新阈值和不足旧quorum拒绝、过期最终根/
timestamp拒绝、同大小目标篡改、独立目标预期不符、凭据/外部目录及CF编码
限制。首轮最终根用例额外要求零timestamp请求而失败；经原源码/规范复核，
改为精确根过期异常且不得读取snapshot/目标，并未弱化过期根拒绝规则。
首次CLI被macOS自动CF环境键在联网前拒绝；计划先纳入事实后补有限适配，
经精确双审才重测/实读，未跳过凭据或TLS守卫。

真实公开读取的固定更新起始为**2026-11-03T08:05:15.674517Z**，结束为
**2026-11-03T08:05:37.093753Z**；清空环境、显式直连、默认TLS验证，exit0。
SDK逐版验证root10→11→12→13→14→15→16（7份根均保存在自有缓存），最终
根阈值3。目标原字节与原独立文件完全相同，177 bytes/SHA59eb…6fc4cbf。
不是永久current声明；后续读取须重新执行，不以本次日期代替当时有效期。

| 已验角色 | version | expires | 实际缓存原字节SHA-256 |
|---|---:|---|---|
| root | 16 | 2027-04-22T19:27:31Z | `27aea7e372aa7864065174f0661784fcf8b0e28b1dbfebeada31a0f1fb19167f` |
| timestamp | 824 | 2026-11-09T13:20:52Z | `bcb34c77feda99f0867a0829a9f0e4e0af7abaada1385dec3cde7108176f7f0c` |
| snapshot | 166 | 2036-10-04T08:51:19Z | `6d61405faa993ba3d07556b79d1e319627cdc06ff879a7b5700967dc25d1d224` |
| targets | 14 | 2036-05-09T09:00:52Z | `6a697f7f8908c8ab26c11786ecb490b54acec97fa8c802e399f065f8a0cc1acd` |

升级任何wheel、原bootstrap/runtime或seed需重新核定；退出仅清理此工具
自有忽略目录。保留锁、seed、伴随许可、报告及无关用户工作。后继仍需
Cosign实际许可/安全适用性、trusted_root.json/TLog/SCT/keyless；真实原组织
身份/治理/合法供给/current均未知，保持blocked，不由软件TUF核验授权。
