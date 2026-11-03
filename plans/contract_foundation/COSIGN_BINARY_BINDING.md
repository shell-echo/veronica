# Cosign 3.1.4 实际候选字节绑定

[CT225](../CT225_COSIGN_BINARY_BINDING.md)仅完成隔离数据采集与实际文件的有限
签名核查。当前仍为**selected-not-admitted**，不是工具执行、完整发布信任、
许可或安全通过。Cosign/OpenBao/Go/Syft/server及原生诊断均未运行。

## 独立预期与实际采集

预期先从[固定官方v3.1.4发布](https://github.com/sigstore/cosign/releases/tag/v3.1.4)
与[现采集表](../../tools/bao_probe/artifacts.lock.json)选定，四项原发布声明在
采集前再次对回；没有由收到的文件或bundle反选hash/key/identity。

| 对象 | 实际字节与核对结果 |
|---|---|
| [Darwin arm64候选](https://github.com/sigstore/cosign/releases/download/v3.1.4/cosign-darwin-arm64) | 99,023,586 bytes；SHA-256 `9f9b8cd557cf2e5b3df3373a00baa005a86b02391e3e06dd0ce37b3a1533d3a4`，与预期相符 |
| [KMS bundle](https://github.com/sigstore/cosign/releases/download/v3.1.4/cosign-darwin-arm64-kms.sigstore.json) | 复用原实际3,889 bytes，SHA-256 `9d3eb91d2cb1b3d08ea6f7c18a4c7e16dfbf71860f50030b6cee1136da797fbe`；现代v0.3/SHA2_256声明与实际文件摘要同值 |
| [原独立公开key](https://raw.githubusercontent.com/sigstore/root-signing/2a6060ba53ac854c8ef4062486a1c1d3ff9e3718/targets/artifact.pub) | 原177 bytes；SHA-256 `59ebf97a9850aecec4bc39c1f5c1dc46e6490a6b5fd2a6cacdcac0c3a6fc4cbf`；按锁核实际引用字节，无追加换行派生 |

采集仅在自有被忽略隔离目录，限定大小/时间，目录0700、候选0400；未写入
安装路径、用户HOME/缓存或Git。成功采集约16秒，无失败部分下载。候选是
数据文件，`quarantined_metadata=false`不表示未取得；实际取得/hash记录在
verifier_assessment，所有资产executable_admitted仍为false。

## 实际文件正例与篡改负例

使用现有系统OpenSSL的SHA-256文件摘要/公钥验签原语，与[官方安装说明](https://docs.sigstore.dev/cosign/system_config/installation/)
的artifact-key核实际文件步骤同类；未实现密码算法，也没有执行Cosign。
同一独立key、同一KMS签名下：

- 实际99,023,586-byte候选验签exit0，输出Verified OK。
- 仅将副本最后一个字节XOR 1，大小仍相同，SHA-256变为
  `f9292c54cef7d41fc5083547b05d2f4a77cd94e0b945ee369567da20a8099b21`，
  与预期不符；系统验签exit1拒绝。不是把缺文件、错误参数或无法读key当负例。
- 自有篡改副本已删除，实际候选与公开引用保留供审查，候选权限仍为0400。

本片比原[声明摘要核查](COSIGN_VERIFIER_ADMISSION.md)多证明了**实际取得文件**
与该摘要、该签名及既选key的关系，不只是32字节声明。它不证明key的TUF链、
阈值/新鲜度/撤销或当前信任；官方完整引导仍另有前置，不能称全部安装流程
已通过。TLog/SCT/keyless与身份认证均未执行。

## 静态观察与可推导边界

现有系统file识别为Mach-O 64-bit executable arm64，这里的executable是
对象格式，不是执行准入。strings可见`go1.27.3`，但本次输出没有可提取的
path/mod/dep/build行；不猜测原因，不自制Go/Mach-O解析器，也不运行Go补洞。

可见版本字串与原SBOM构建版本同值，不等同标准buildinfo解码、完整模块
组成、实际源码/构建过程认证或漏洞调用可达性。原25引用分类、261查询/
四组件五通告只保[CT224快照](COSIGN_VERIFIER_ADMISSION.md)范围，本片没有
重新扫描或宣称相关通告已排除。实际文件hash/签名不能替代许可与NOTICE
适用、完整权利闭包或窄用途安全判断。

## 当前剩余工作

实际候选字节/hash及既选key下文件签名正负例已补；执行仍blocked。后继须
分别核实际组成/原版权通知与许可条件、五通告的窄用途适用性，以及成熟
发布根引导/当前信任和TLog/SCT/keyless；需要新工具时先核其版本、供应链
与独立执行计划。不得通过ignore/skip或候选自证明绕过前置。

本片没有软件安装、运行或Veronica领域授权成功分支。原机器/三Schema/
32CSV/C1/CT215/r34与真实commissioning来源/current边界保持。
