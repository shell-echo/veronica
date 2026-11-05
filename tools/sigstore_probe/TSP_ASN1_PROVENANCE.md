# tsp-asn1：certificate.rs 来源与适用许可边界

本页核定单个原文件的可见来源关系、许可支持和源码引用。**完整许可、安装
及执行准入仍关闭**；第三方源码、Cargo/SBOM声明及既有原文库存保持。
对应[独立计划](../../plans/CT235_TSP_ASN1_PROVENANCE.md)。

## 固定对象与方法

固定`rfc3161_client-1.0.9-cp39-abi3-macosx_11_0_arm64.whl`，2439706 bytes，
SHA256 `a7004edfbf1bb7ec7801978a39fa7a7fe385ca59673df90d7578079b6eba3b24`。
其原SBOM的local `tsp-asn1@0.0.1`对回
[RFC原树](https://github.com/trailofbits/rfc3161-client/tree/0b64b07260532624957e1dce2186a128c97de8aa/rust/tsp-asn1)；
原manifest和SBOM许可字段缺失，原值保持。wheel与源码绑定的已核范围见
[声明库存](RFC3161_NATIVE_LICENSES.md)，不等于可重复制品证明。

使用GitHub原commit/rename/固定文件及既有标准库原字节比较；cargo-about/
cargo-deny的识别结果不能补出缺失的原作者授权，本次未安装或运行它们。
路径/创建记录支持仓库内来源链；同字节块只支持内容关系，不自动证明
实际复制者、所有贡献的权属或该制品完整权利。

## 单文件来源链

以下修订均是第三方软件的来源定位，不是Veronica架构输入或本仓库提交链。

| RFC原节点 | 原path／bytes／Git blob | 可证明的内容变化 |
|---|---|---|
| [创建](https://github.com/trailofbits/rfc3161-client/commit/5c2161837b7e177f93791c7ce8af9363d35349a4) | `rust/src/certificate.rs`／3230／`83e3607deab536789deef9c761cce862e1fea487` | 初始已有双许可头、PyCA同字节内容与本地类型块；创建消息没有给该类型块独立归属/授权说明 |
| [格式调整](https://github.com/trailofbits/rfc3161-client/commit/e63c81a46e784c05b2ca6e6959ebd5e1ea4f81af) | 同path／3227／`016376c55f2dd267963d50eb867b45eaefb8615a` | 三处注释前双空格各减一，不改许可头 |
| [改用依赖](https://github.com/trailofbits/rfc3161-client/commit/98086f39fdb5d380f82a529643dff800530b65b9) | 同path／1329／`054d9783f9666352be0bf0cfc051ce72982722f9` | 移除本地Certificate/TbsCertificate/Validity及相关imports，改引用cryptography_x509；末尾无LF |
| [迁入crate](https://github.com/trailofbits/rfc3161-client/commit/8d463116d1c036f0b7e20d18f379cbf45d25ea4f) | `rust/tsp-asn1/src/certificate.rs`／1329／同上 | 原记录为rename，内容逐字节相同 |
| [补末尾LF](https://github.com/trailofbits/rfc3161-client/commit/254229c3abd91ecb0ac8dc840fde2094c1c57d6f)及[当前固定文件](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/rust/tsp-asn1/src/certificate.rs) | 新path／1330／`d3c32775ed581d9465e35c11614fdb7e8a9c7de5` | 仅在1329原字节后增加一个LF；当前内容与该原blob相同 |

当前1330-byte文件SHA256为
`7929ea63f7661cff47dcea10f62448514e61d0d050cbf55497e1f157b60b6be7`。
它保留AttributeCertificateV2、ExtendedCertificate、ExtendedCertificateInfo、
CertificateChoices四种本地定义及183-byte双许可头；没有保留上述被移除的
三个PyCA同字节类型体。完整许可头见[N003](RFC3161_NATIVE_LICENSE_TEXTS.json#L20)。

### PyCA 内容关系与时间点

[原改依赖时Cargo.lock](https://github.com/trailofbits/rfc3161-client/blob/98086f39fdb5d380f82a529643dff800530b65b9/rust/Cargo.lock)
锁`cryptography-x509@0.1.0`至PyCA `cb5ad845146af67ddeda1ce8fdf00e1755f86a82`。
该[certificate.rs](https://github.com/pyca/cryptography/blob/cb5ad845146af67ddeda1ce8fdf00e1755f86a82/src/rust/cryptography-x509/src/certificate.rs)
为2181 bytes、blob `6db6eade076636ecdb0296d9c4cb912cf6d5dcf6`，SHA256
`b2c855ba985a0150beba5db20f8c170dce486d8da878ad7921aee6336127f4d9`。
它与[更早的同一原文件](https://github.com/pyca/cryptography/blob/201851abf2896a6d9568998ca02bd7c92ee56679/src/rust/cryptography-x509/src/certificate.rs)
逐字节相同；后者在RFC创建之前已存在，避免用后来的相似性反推先后。

对RFC初始3230字节：前359字节（11行header/imports）及后1822字节（57行
Certificate/TbsCertificate/Validity）按原顺序拼接，**恰为完整PyCA2181字节**。
RFC在两块之间另有1049字节/31行本地类型块；没有忽略缩进、换行或注释后
冒称相同。这支持具体内容来源关系；尚无依据为中间块或现存修改补出独立
来源声明，也不声称查遍所有可能上游或证明其原创。

原依赖0.1.0与当前SBOM中的PyCA0.50.1不是同一版本。前者
[crate Cargo](https://github.com/pyca/cryptography/blob/cb5ad845146af67ddeda1ce8fdf00e1755f86a82/src/rust/cryptography-x509/Cargo.toml)
也无license/license-file字段；许可支持来自当时原根声明。不能把后者的
`license.workspace=true`及workspace值回填到旧manifest或tsp-asn1。

## 原条款、owner 与适用范围

| 材料 | 已核支持及义务 | 仍未证的范围 |
|---|---|---|
| RFC当前[README](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/README.md)及[根LICENSE](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/LICENSE) | Trail of Bits的Apache项目级声明；原文复用[L025](../tuf_probe/THIRD_PARTY_LICENSES.md#l025) | 不据此覆盖另行双许可头、全部第三方归属或整个crate权利 |
| PyCA原依赖时[根LICENSE](https://github.com/pyca/cryptography/blob/cb5ad845146af67ddeda1ce8fdf00e1755f86a82/LICENSE) | 软件可选Apache/BSD之一，向PyCA的贡献按两者；不是所有使用者同时选两者 | 不无条件移给RFC新增/修改部分，不替整个tsp-asn1写AND/OR |
| 同时点[LICENSE.APACHE](https://github.com/pyca/cryptography/blob/cb5ad845146af67ddeda1ce8fdf00e1755f86a82/LICENSE.APACHE) | 若采用其Apache条款，分发需提供许可、标记修改、保留适用原通知，并在原作有NOTICE时携带相关内容；原文为[L007](../tuf_probe/THIRD_PARTY_LICENSES.md#l007) | 具体采用、义务履行或完整NOTICE闭包未证 |
| 同时点[LICENSE.BSD](https://github.com/pyca/cryptography/blob/cb5ad845146af67ddeda1ce8fdf00e1755f86a82/LICENSE.BSD) | 原版权主体为Individual contributors；源分发保留版权/条件/免责，二进制分发在材料中重现，不借PyCA/贡献者名称背书；原文为[L008](../tuf_probe/THIRD_PARTY_LICENSES.md#l008) | 不伪称RFC树内自带BSD或现存本地类型已有独立授权 |
| RFC双许可头[N003](RFC3161_NATIVE_LICENSE_TEXTS.json#L20) | 与初始/PyCA头同183字节；指向所属仓库根LICENSE，但固定RFC树仅有Apache正文 | 引用缺口仍在；内容关系不能补成所有贡献者授权或完整适用条款 |

本次PyCA三份原许可与已存正文逐字节相同：197／11360／1532 bytes，SHA256
分别为`3e0c7c091a948b82533ba98fd7cbb40432d6f1a9acbf85f5922d2f99a93ae6bb`、
`aac73b3148f6d1d7111dbca32099f68d26c644c6813ae1e4f05f6579aa2663fe`、
`602c4c7482de6479dd2e9793cda275e5e63d773dacd1eca689232ab7008fb4fb`。
仅补原时点与适用范围，不新增重复许可正文；51份库存及24/27表示保持。

## 当前源码可达范围

固定RFC树的[rust/Cargo.toml](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/rust/Cargo.toml#L14)
声明本地依赖；[crate lib](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/rust/tsp-asn1/src/lib.rs)
公开certificate/cms/tsp三个模块。
[cms.rs:67](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/rust/tsp-asn1/src/cms.rs#L67)
的SignedData可选证书集合引用本地CertificateChoices；
[tsp.rs:178](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/rust/tsp-asn1/src/tsp.rs#L178)
的Content引用该SignedData。导出侧
[SignedData.certificates getter](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/rust/src/lib.rs#L360)
直接匹配本地枚举的Certificate分支；其他类型返回错误，不能据此断定相关
解析/类型未进入native。它不是仅出现在SBOM、已被无引用证明排除的材料。

以上为固定源码的声明/引用关系。未构建、加载.so或运行getter，未证明实际
机器码包含/排除了哪些字节或SDK行为；已移除类型体与仍独立依赖的
cryptography-x509权利义务分别保留。

## 当前结论与后继恢复条件

已核定仓库内来源链、早期PyCA同字节块与其原许可支持，补全了“只有相似
header”的证据缺口。**现存本地类型/修改的完整来源和双许可适用上下文仍
未关闭**；不改原Cargo/SBOM空值，不作整个crate的单一许可结论。

若继续该候选，仍需取得能绑定现存类型/修改及原作者权利的来源/适用条款
材料，并关闭所有适用通知、实际native组成及其它安装前置；若无法取得，
现已在[剩余类型与替换核定](TSP_ASN1_ALTERNATIVES.md)比较成熟路线，选定
sigstore-go库API作后续单候选；原权利缺口保持，不能靠补一份PyCA BSD正文
绕过未知。此页没有
新安装/import/候选执行，五项准入继续false；完整许可、安全、发布认证、
SDK/隔离以及Veronica真实来源/current均不由本片授权。
