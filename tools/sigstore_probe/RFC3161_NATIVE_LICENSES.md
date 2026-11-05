# RFC3161 native 声明来源的原始许可与通知

本页只核RFC3161 1.0.9目标wheel内45条SBOM声明来源：43 registry原包与
两个VCS/local来源。没有证明这些声明等于native实际编入集合；没有安装、
执行或分发准入，`full_license_closure`等五项准入保持false。

## 方法、来源与适用范围

固定原wheel为`rfc3161_client-1.0.9-cp39-abi3-macosx_11_0_arm64.whl`，
2439706 bytes，SHA256 `a7004edfbf1bb7ec7801978a39fa7a7fe385ca59673df90d7578079b6eba3b24`；
其SBOM45项已与[原Cargo锁](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/Cargo.lock)对应。
43个下列原包的实际SHA均等于该SBOM及Cargo checksum。checksum/HTTPS只证明
原字节关系，不替代独立发布认证、实际编入、使用范围或完整权利结论。

[Cargo原说明](https://doc.rust-lang.org/cargo/reference/manifest.html#the-license-and-license-file-fields)
区分license声明与license-file；这里保留规范化/原始manifest中的许可字段，
不以SBOM标签覆盖原文。[cargo-about](https://embarkstudios.github.io/cargo-about/)可生成依赖图许可材料，
[cargo-deny](https://embarkstudios.github.io/cargo-deny/checks/licenses/index.html)也明确自动识别有遗漏/归属限制。
新工具/Cargo未准入，本片只用既有标准库读取归档/manifest，未运行这些工具。

原包全成员检查路径/类型/大小边界，不在文件系统提取任意路径；本页涵盖
命名LICENSE/LICENCE/UNLICENSE/NOTICE/COPYING/COPYRIGHT/AUTHORS等候选及
显式license-file。该方法不是所有source header/第三方复制代码审计。
文件名含copyright的Perl helper只作为命名候选源材料，不作为独立许可grant。
本次43包均有原许可材料且无显式license-file指向缺项；不能据此认定全闭包通过。

同字节正文只在一处保存：既有正文须能直接重算原SHA才复用，显示缩进/
换行变体不静默归一化。新增原文在[无损文本数据](RFC3161_NATIVE_LICENSE_TEXTS.json)
中按SHA保存UTF8字符串；CRLF、LF、末尾无换行等通过JSON转义原样恢复，
字节数/摘要针对`text.encode("utf-8")`，不是JSON文件本身。原表达式的
`MIT/Apache-2.0`等历史拼写保持，未运行SPDX解释器或作许可分支选择。

## 43 registry 声明

“SBOM / Cargo”保留各自原字符串；下列原包SHA是实际归档摘要。成员路径相对
该`name-version/`包前缀；链接指向完整原材料，具体原SHA/长度见末尾索引。

| 组件 / 原声明 | 精确原包与实际SHA256 | 原许可/通知候选 |
|---|---|---|
| `asn1@0.24.1`<br>SBOM: `BSD-3-Clause`<br>Cargo: `BSD-3-Clause` | [原包](https://static.crates.io/crates/asn1/asn1-0.24.1.crate)<br>`c9795210620c0cb3f9a7ce4f882808c38e1ef7b347c90591dceae0886e031fb1` | `LICENSE` [L011](../tuf_probe/THIRD_PARTY_LICENSES.md#l011) |
| `asn1_derive@0.24.1`<br>SBOM: `BSD-3-Clause`<br>Cargo: `BSD-3-Clause` | [原包](https://static.crates.io/crates/asn1_derive/asn1_derive-0.24.1.crate)<br>`909e307f1cc32bb8bccbd98f446e6d1bf03fa30f7b53a4337da7181ad30fa11a` | `LICENSE` [L011](../tuf_probe/THIRD_PARTY_LICENSES.md#l011) |
| `bitflags@2.11.1`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/bitflags/bitflags-2.11.1.crate)<br>`c4512299f36f043ab09a583e57bceb5a5aab7a73db1805848e8fef3c9e8c78b3` | `LICENSE-APACHE` [L012](../tuf_probe/THIRD_PARTY_LICENSES.md#l012)<br>`LICENSE-MIT` [L014](../tuf_probe/THIRD_PARTY_LICENSES.md#l014) |
| `block-buffer@0.12.0`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/block-buffer/block-buffer-0.12.0.crate)<br>`cdd35008169921d80bc60d3d0ab416eecb028c4cd653352907921d95084790be` | `LICENSE-APACHE` [N019](RFC3161_NATIVE_LICENSE_TEXTS.json#L148)<br>`LICENSE-MIT` [N016](RFC3161_NATIVE_LICENSE_TEXTS.json#L124) |
| `cc@1.2.60`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/cc/cc-1.2.60.crate)<br>`43c5703da9466b66a946814e1adf53ea2c90f10063b86290cc9eb67ce3478a20` | `LICENSE-APACHE` [L012](../tuf_probe/THIRD_PARTY_LICENSES.md#l012)<br>`LICENSE-MIT` [L015](../tuf_probe/THIRD_PARTY_LICENSES.md#l015) |
| `cfg-if@1.0.4`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/cfg-if/cfg-if-1.0.4.crate)<br>`9330f8b2ff13f34540b44e946ef35111825727b38d33286ef986142615121801` | `LICENSE-APACHE` [L012](../tuf_probe/THIRD_PARTY_LICENSES.md#l012)<br>`LICENSE-MIT` [L015](../tuf_probe/THIRD_PARTY_LICENSES.md#l015) |
| `chacha20@0.10.0`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/chacha20/chacha20-0.10.0.crate)<br>`6f8d983286843e49675a4b7a2d174efe136dc93a18d69130dd18198a6c167601` | `LICENSE-APACHE` [N019](RFC3161_NATIVE_LICENSE_TEXTS.json#L148)<br>`LICENSE-MIT` [N023](RFC3161_NATIVE_LICENSE_TEXTS.json#L180) |
| `const-oid@0.10.2`<br>SBOM: `Apache-2.0 OR MIT`<br>Cargo: `Apache-2.0 OR MIT` | [原包](https://static.crates.io/crates/const-oid/const-oid-0.10.2.crate)<br>`a6ef517f0926dd24a1582492c791b6a4818a4d94e789a334894aa15b0d12f55c` | `LICENSE-APACHE` [N019](RFC3161_NATIVE_LICENSE_TEXTS.json#L148)<br>`LICENSE-MIT` [N011](RFC3161_NATIVE_LICENSE_TEXTS.json#L84) |
| `cpufeatures@0.3.0`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/cpufeatures/cpufeatures-0.3.0.crate)<br>`8b2a41393f66f16b0823bb79094d54ac5fbd34ab292ddafb9a0456ac9f87d201` | `LICENSE-APACHE` [N019](RFC3161_NATIVE_LICENSE_TEXTS.json#L148)<br>`LICENSE-MIT` [N021](RFC3161_NATIVE_LICENSE_TEXTS.json#L164) |
| `crypto-common@0.2.1`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/crypto-common/crypto-common-0.2.1.crate)<br>`77727bb15fa921304124b128af125e7e3b968275d1b108b379190264f4423710` | `LICENSE-APACHE` [N019](RFC3161_NATIVE_LICENSE_TEXTS.json#L148)<br>`LICENSE-MIT` [N024](RFC3161_NATIVE_LICENSE_TEXTS.json#L188) |
| `digest@0.11.2`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/digest/digest-0.11.2.crate)<br>`4850db49bf08e663084f7fb5c87d202ef91a3907271aff24a94eb97ff039153c` | `LICENSE-APACHE` [N019](RFC3161_NATIVE_LICENSE_TEXTS.json#L148)<br>`LICENSE-MIT` [N022](RFC3161_NATIVE_LICENSE_TEXTS.json#L172) |
| `find-msvc-tools@0.1.9`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/find-msvc-tools/find-msvc-tools-0.1.9.crate)<br>`5baebc0774151f905a1a2cc41989300b1e6fbb29aff0ceffa1064fdd3088d582` | `LICENSE-APACHE` [L012](../tuf_probe/THIRD_PARTY_LICENSES.md#l012)<br>`LICENSE-MIT` [L015](../tuf_probe/THIRD_PARTY_LICENSES.md#l015) |
| `foreign-types@0.3.2`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT/Apache-2.0` | [原包](https://static.crates.io/crates/foreign-types/foreign-types-0.3.2.crate)<br>`f6f339eb8adc052cd2ca78910fda869aefa38d22d5cb648e6485e4d3fc06f3b1` | `LICENSE-APACHE` [L016](../tuf_probe/THIRD_PARTY_LICENSES.md#l016)<br>`LICENSE-MIT` [L017](../tuf_probe/THIRD_PARTY_LICENSES.md#l017) |
| `foreign-types-shared@0.1.1`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT/Apache-2.0` | [原包](https://static.crates.io/crates/foreign-types-shared/foreign-types-shared-0.1.1.crate)<br>`00b0228411908ca8685dba7fc2cdd70ec9990a6e753e89b6ac91a84c40fbaf4b` | `LICENSE-APACHE` [L016](../tuf_probe/THIRD_PARTY_LICENSES.md#l016)<br>`LICENSE-MIT` [L017](../tuf_probe/THIRD_PARTY_LICENSES.md#l017) |
| `getrandom@0.4.2`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/getrandom/getrandom-0.4.2.crate)<br>`0de51e6874e94e7bf76d726fc5d13ba782deca734ff60d5bb2fb2607c7406555` | `LICENSE-APACHE` [N020](RFC3161_NATIVE_LICENSE_TEXTS.json#L156)<br>`LICENSE-MIT` [N007](RFC3161_NATIVE_LICENSE_TEXTS.json#L52) |
| `heck@0.5.0`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/heck/heck-0.5.0.crate)<br>`2304e00983f87ffb38b55b444b5e3b60a884b5d30c0fca7d82fe33449bbe55ea` | `LICENSE-APACHE` [L012](../tuf_probe/THIRD_PARTY_LICENSES.md#l012)<br>`LICENSE-MIT` [L018](../tuf_probe/THIRD_PARTY_LICENSES.md#l018) |
| `hex@0.4.3`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/hex/hex-0.4.3.crate)<br>`7f24254aa9a54b5c858eaee2f5bccdb46aaf0e486a595ed5fd8f86ba55232a70` | `LICENSE-APACHE` [L016](../tuf_probe/THIRD_PARTY_LICENSES.md#l016)<br>`LICENSE-MIT` [N026](RFC3161_NATIVE_LICENSE_TEXTS.json#L204) |
| `hybrid-array@0.4.10`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/hybrid-array/hybrid-array-0.4.10.crate)<br>`3944cf8cf766b40e2a1a333ee5e9b563f854d5fa49d6a8ca2764e97c6eddb214` | `LICENSE-APACHE` [N019](RFC3161_NATIVE_LICENSE_TEXTS.json#L148)<br>`LICENSE-MIT` [N010](RFC3161_NATIVE_LICENSE_TEXTS.json#L76) |
| `itoa@1.0.18`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/itoa/itoa-1.0.18.crate)<br>`8f42a60cbdf9a97f5d2305f08a87dc4e09308d1276d28c869c684d7777685682` | `LICENSE-APACHE` [L019](../tuf_probe/THIRD_PARTY_LICENSES.md#l019)<br>`LICENSE-MIT` [L020](../tuf_probe/THIRD_PARTY_LICENSES.md#l020) |
| `libc@0.2.185`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/libc/libc-0.2.185.crate)<br>`52ff2c0fe9bc6cb6b14a0592c2ff4fa9ceb83eea9db979b0487cd054946a2b8f` | `LICENSE-APACHE` [L019](../tuf_probe/THIRD_PARTY_LICENSES.md#l019)<br>`LICENSE-MIT` [L021](../tuf_probe/THIRD_PARTY_LICENSES.md#l021) |
| `once_cell@1.21.4`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/once_cell/once_cell-1.21.4.crate)<br>`9f7c3e4beb33f85d45ae3e3a1792185706c8e16d043238c593331cc7cd313b50` | `LICENSE-APACHE` [L012](../tuf_probe/THIRD_PARTY_LICENSES.md#l012)<br>`LICENSE-MIT` [L020](../tuf_probe/THIRD_PARTY_LICENSES.md#l020) |
| `openssl@0.10.81`<br>SBOM: `Apache-2.0`<br>Cargo: `Apache-2.0` | [原包](https://static.crates.io/crates/openssl/openssl-0.10.81.crate)<br>`77823a27f0babb03091cb9ed9ef80af3b39dbc82f97e8fa530374b7dafd87a45` | `LICENSE` [L023](../tuf_probe/THIRD_PARTY_LICENSES.md#l023)<br>`LICENSE-APACHE` [L016](../tuf_probe/THIRD_PARTY_LICENSES.md#l016) |
| `openssl-macros@0.1.1`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT/Apache-2.0` | [原包](https://static.crates.io/crates/openssl-macros/openssl-macros-0.1.1.crate)<br>`a948666b637a0f465e8564c73e89d4dde00d72d4d473cc972f390fc3dcee7d9c` | `LICENSE-APACHE` [L016](../tuf_probe/THIRD_PARTY_LICENSES.md#l016)<br>`LICENSE-MIT` [L022](../tuf_probe/THIRD_PARTY_LICENSES.md#l022) |
| `openssl-src@300.6.0+3.6.2`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT/Apache-2.0` | [原包](https://static.crates.io/crates/openssl-src/openssl-src-300.6.0%2B3.6.2.crate)<br>`a8e8cbfd3a4a8c8f089147fd7aaa33cf8c7450c4d09f8f80698a0cf093abeff4` | `LICENSE-APACHE` [L012](../tuf_probe/THIRD_PARTY_LICENSES.md#l012)<br>`LICENSE-MIT` [L015](../tuf_probe/THIRD_PARTY_LICENSES.md#l015)<br>`openssl/LICENSE.txt` [L036](../tuf_probe/THIRD_PARTY_LICENSES.md#l036)<br>`openssl/external/perl/Text-Template-1.56/LICENSE` [N017](RFC3161_NATIVE_LICENSE_TEXTS.json#L132)<br>`openssl/util/perl/OpenSSL/copyright.pm` [N002](RFC3161_NATIVE_LICENSE_TEXTS.json#L12)（helper源候选，非grant） |
| `openssl-sys@0.9.117`<br>SBOM: `MIT`<br>Cargo: `MIT` | [原包](https://static.crates.io/crates/openssl-sys/openssl-sys-0.9.117.crate)<br>`b47e7e6bb2c38cd930d25a23b40fa52e068c10e85f3e03a7f5ba5aaca5713695` | `LICENSE-MIT` [L015](../tuf_probe/THIRD_PARTY_LICENSES.md#l015) |
| `pkg-config@0.3.33`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/pkg-config/pkg-config-0.3.33.crate)<br>`19f132c84eca552bf34cab8ec81f1c1dcc229b811638f9d283dceabe58c5569e` | `LICENSE-APACHE` [L012](../tuf_probe/THIRD_PARTY_LICENSES.md#l012)<br>`LICENSE-MIT` [L015](../tuf_probe/THIRD_PARTY_LICENSES.md#l015) |
| `proc-macro2@1.0.106`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/proc-macro2/proc-macro2-1.0.106.crate)<br>`8fd00f0bb2e90d81d1044c2b32617f68fcb9fa3bb7640c23e9c748e53fb30934` | `LICENSE-APACHE` [L019](../tuf_probe/THIRD_PARTY_LICENSES.md#l019)<br>`LICENSE-MIT` [L020](../tuf_probe/THIRD_PARTY_LICENSES.md#l020) |
| `pyo3@0.29.2`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/pyo3/pyo3-0.29.2.crate)<br>`4688ddedf473e32662b9b067670129a8afb8c18e351482c70d62ba4a88171e8b` | `LICENSE-APACHE` [L026](../tuf_probe/THIRD_PARTY_LICENSES.md#l026)<br>`LICENSE-MIT` [L027](../tuf_probe/THIRD_PARTY_LICENSES.md#l027)<br>`pyo3-runtime/LICENSE-APACHE` [L026](../tuf_probe/THIRD_PARTY_LICENSES.md#l026)<br>`pyo3-runtime/LICENSE-MIT` [L027](../tuf_probe/THIRD_PARTY_LICENSES.md#l027) |
| `pyo3-build-config@0.29.2`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/pyo3-build-config/pyo3-build-config-0.29.2.crate)<br>`f41027e41b4bd03f6e60f9f417fe24a6341a6bb744edd62b6f709f2a52ea30e9` | `LICENSE-APACHE` [L026](../tuf_probe/THIRD_PARTY_LICENSES.md#l026)<br>`LICENSE-MIT` [L027](../tuf_probe/THIRD_PARTY_LICENSES.md#l027) |
| `pyo3-ffi@0.29.2`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/pyo3-ffi/pyo3-ffi-0.29.2.crate)<br>`e591a95526fead067432c3b3a33fc74770b87b1e04e73671090d9c2055a2b327` | `LICENSE-APACHE` [L026](../tuf_probe/THIRD_PARTY_LICENSES.md#l026)<br>`LICENSE-MIT` [L027](../tuf_probe/THIRD_PARTY_LICENSES.md#l027) |
| `pyo3-macros@0.29.2`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/pyo3-macros/pyo3-macros-0.29.2.crate)<br>`73225868fc1cd84eef2c3c230ddb91273bf1de46aeb8a4248da76d32a0924a1c` | `LICENSE-APACHE` [L026](../tuf_probe/THIRD_PARTY_LICENSES.md#l026)<br>`LICENSE-MIT` [L027](../tuf_probe/THIRD_PARTY_LICENSES.md#l027) |
| `pyo3-macros-backend@0.29.2`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/pyo3-macros-backend/pyo3-macros-backend-0.29.2.crate)<br>`571575aa3749fa6216757dd47d2a3e7ef360f329a40f0666a9fbd14889024952` | `LICENSE-APACHE` [L026](../tuf_probe/THIRD_PARTY_LICENSES.md#l026)<br>`LICENSE-MIT` [L027](../tuf_probe/THIRD_PARTY_LICENSES.md#l027) |
| `quote@1.0.45`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/quote/quote-1.0.45.crate)<br>`41f2619966050689382d2b44f664f4bc593e129785a36d6ee376ddf37259b924` | `LICENSE-APACHE` [L019](../tuf_probe/THIRD_PARTY_LICENSES.md#l019)<br>`LICENSE-MIT` [L020](../tuf_probe/THIRD_PARTY_LICENSES.md#l020) |
| `rand@0.10.2`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/rand/rand-0.10.2.crate)<br>`c7f5fa3a058cd35567ef9bfa5e75732bee0f9e4c55fa90477bef2dfcdbc4be80` | `COPYRIGHT` [N014](RFC3161_NATIVE_LICENSE_TEXTS.json#L108)<br>`LICENSE-APACHE` [N005](RFC3161_NATIVE_LICENSE_TEXTS.json#L36)<br>`LICENSE-MIT` [N004](RFC3161_NATIVE_LICENSE_TEXTS.json#L28) |
| `rand_core@0.10.1`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/rand_core/rand_core-0.10.1.crate)<br>`63b8176103e19a2643978565ca18b50549f6101881c443590420e4dc998a3c69` | `COPYRIGHT` [N015](RFC3161_NATIVE_LICENSE_TEXTS.json#L116)<br>`LICENSE-APACHE` [N009](RFC3161_NATIVE_LICENSE_TEXTS.json#L68)<br>`LICENSE-MIT` [N013](RFC3161_NATIVE_LICENSE_TEXTS.json#L100) |
| `self_cell@1.3.0`<br>SBOM: `Apache-2.0 OR GPL-2.0-only`<br>Cargo: `Apache-2.0 OR GPL-2.0-only` | [原包](https://static.crates.io/crates/self_cell/self_cell-1.3.0.crate)<br>`2ab42ca02749e120097e328d91d415325bdf43b1c72c4c8badf37375fe40a813` | `LICENSE-APACHE` [L028](../tuf_probe/THIRD_PARTY_LICENSES.md#l028)<br>`LICENSE-GPLv2` [N027](RFC3161_NATIVE_LICENSE_TEXTS.json#L212) |
| `sha2@0.11.0`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/sha2/sha2-0.11.0.crate)<br>`446ba717509524cb3f22f17ecc096f10f4822d76ab5c0b9822c5f9c284e825f4` | `LICENSE-APACHE` [N019](RFC3161_NATIVE_LICENSE_TEXTS.json#L148)<br>`LICENSE-MIT` [N012](RFC3161_NATIVE_LICENSE_TEXTS.json#L92) |
| `shlex@1.3.0`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/shlex/shlex-1.3.0.crate)<br>`0fda2ff0d084019ba4d7c6f371c95d8fd75ce3524c3cb8fb653a3023f6323e64` | `LICENSE-APACHE` [L030](../tuf_probe/THIRD_PARTY_LICENSES.md#l030)<br>`LICENSE-MIT` [L031](../tuf_probe/THIRD_PARTY_LICENSES.md#l031) |
| `syn@2.0.117`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/syn/syn-2.0.117.crate)<br>`e665b8803e7b1d2a727f4023456bbbbe74da67099c585258af0ad9c5013b9b99` | `LICENSE-APACHE` [L019](../tuf_probe/THIRD_PARTY_LICENSES.md#l019)<br>`LICENSE-MIT` [L020](../tuf_probe/THIRD_PARTY_LICENSES.md#l020) |
| `target-lexicon@0.13.5`<br>SBOM: `Apache-2.0 WITH LLVM-exception`<br>Cargo: `Apache-2.0 WITH LLVM-exception` | [原包](https://static.crates.io/crates/target-lexicon/target-lexicon-0.13.5.crate)<br>`adb6935a6f5c20170eeceb1a3835a49e12e19d792f6dd344ccc76a985ca5a6ca` | `LICENSE` [L032](../tuf_probe/THIRD_PARTY_LICENSES.md#l032) |
| `typenum@1.19.0`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT OR Apache-2.0` | [原包](https://static.crates.io/crates/typenum/typenum-1.19.0.crate)<br>`562d481066bde0658276a35467c4af00bdc6ee726305698a55b86e61d7ad82bb` | `LICENSE` [N025](RFC3161_NATIVE_LICENSE_TEXTS.json#L196)<br>`LICENSE-APACHE` [N006](RFC3161_NATIVE_LICENSE_TEXTS.json#L44)<br>`LICENSE-MIT` [N018](RFC3161_NATIVE_LICENSE_TEXTS.json#L140) |
| `unicode-ident@1.0.24`<br>SBOM: `(MIT OR Apache-2.0) AND Unicode-3.0`<br>Cargo: `(MIT OR Apache-2.0) AND Unicode-3.0` | [原包](https://static.crates.io/crates/unicode-ident/unicode-ident-1.0.24.crate)<br>`e6e4313cd5fcd3dad5cafa179702e2b244f760991f45397d14d4ebf38247da75` | `LICENSE-APACHE` [L019](../tuf_probe/THIRD_PARTY_LICENSES.md#l019)<br>`LICENSE-MIT` [L020](../tuf_probe/THIRD_PARTY_LICENSES.md#l020)<br>`LICENSE-UNICODE` [L033](../tuf_probe/THIRD_PARTY_LICENSES.md#l033) |
| `vcpkg@0.2.15`<br>SBOM: `MIT OR Apache-2.0`<br>Cargo: `MIT/Apache-2.0` | [原包](https://static.crates.io/crates/vcpkg/vcpkg-0.2.15.crate)<br>`accd4ea62f7bb7a82fe23066fb0957d48ef677f6eeb8215f372f52e48bb32426` | `LICENSE-APACHE` [N008](RFC3161_NATIVE_LICENSE_TEXTS.json#L60)<br>`LICENSE-MIT` [N001](RFC3161_NATIVE_LICENSE_TEXTS.json#L4) |

## 两个 qualified 原来源

| 原身份 | 原声明与来源绑定 | 原许可及适用性 |
|---|---|---|
| `cryptography-x509@0.50.1` VCS | [crate manifest](https://github.com/pyca/cryptography/blob/ffde75a2b594822c740a2e4748b56c00548302bf/src/rust/cryptography-x509/Cargo.toml)的`version.workspace=true`/`license.workspace=true`；[workspace](https://github.com/pyca/cryptography/blob/ffde75a2b594822c740a2e4748b56c00548302bf/Cargo.toml)为`0.50.1`、`Apache-2.0 OR BSD-3-Clause`。保持原VCS revision，不改绑registry | `LICENSE` [L006](../tuf_probe/THIRD_PARTY_LICENSES.md#l006)<br>`LICENSE.APACHE` [L007](../tuf_probe/THIRD_PARTY_LICENSES.md#l007)<br>`LICENSE.BSD` [L008](../tuf_probe/THIRD_PARTY_LICENSES.md#l008)<br>原根声明可在Apache/BSD中选择；该crate14个.rs原header均指向根双许可。固定crate子树无另名许可/NOTICE；不推断其所有依赖或实际编入 |
| `tsp-asn1@0.0.1` local | [crate manifest](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/rust/tsp-asn1/Cargo.toml)与SBOM均无许可字段，[workspace](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/Cargo.toml)只给版本等。保持`rust/tsp-asn1`原local身份/原空值 | 根`LICENSE` [L025](../tuf_probe/THIRD_PARTY_LICENSES.md#l025)及[README](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/README.md)是Apache项目级支持材料；[certificate.rs](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/rust/tsp-asn1/src/certificate.rs)完整头声明 [N003](RFC3161_NATIVE_LICENSE_TEXTS.json#L20)另称Apache/BSD双许可，固定RFC树无BSD正文。具体来源/归属/适用原文义务仍未关闭；不改写整个crate为单一Apache，不自行推断AND/OR |

PyCA根双许可文本与RFC根Apache文本分别保留本来的owner/适用范围；它们
不因存在于同一库存而自动互相补齐。两qualified的原manifest、root许可/
README及header关系基于15份固定原文件核对，没有发行/治理或原生认证结论。

## Vendored OpenSSL 与额外原材料

`openssl-src@300.6.0+3.6.2`原wrapper Cargo声明`MIT/Apache-2.0`，与SBOM的
`MIT OR Apache-2.0`分别保存。归档内`openssl/VERSION.dat`自报3.6.2，源码
仍是该crate内实际字节；没有另取相近OpenSSL版本来代替。其`openssl/LICENSE.txt`
是OpenSSL原材料，适用范围与wrapper不同。归档另含
`openssl/external/perl/Text-Template-1.56/LICENSE`，完整保留Perl同条款表述、
GPL版本1或更高/Artistic的选项与正文，不能由wrapper的MIT/Apache标签消去。
`openssl/util/perl/OpenSSL/copyright.pm`是带版权头的Perl helper源候选，
不是另一个license文件或grant；未执行它，也不据build-tool身份推实际编入/排除。
上述原材料均在openssl-src行和完整文本索引中，未将其伪造成新增SBOM组件。

vcpkg的两份原许可带CRLF，正文JSON保留原CR字节；不拿LF变体冒充相同原文。
unicode-ident的Unicode-3.0、target-lexicon的LLVM exception、self_cell的GPL
选项等均保留原声明/材料，没有借较宽松标签删除条件或替用户作分支选择。

## 未关闭义务与使用边界

- [tsp-asn1单文件核定](TSP_ASN1_PROVENANCE.md)已对回创建/改依赖/迁移及原
  PyCA同字节块/许可时点；现存本地类型与修改的来源/双许可适用上下文仍缺，
  原空Cargo/SBOM不补写，不以PyCA正文自动消除该缺口。
- 命名/manifest导向材料不能证明所有文件header、复制代码与vendored通知已穷尽；
  完整归属/使用/分发条件及实际采用的许可分支仍须核定。
- 实际native精确编入/linked库与平台依赖、其它三个native候选的许可不由本页关闭。
- block-buffer修复制品、安全、独立发布认证、SDK/初始化/隔离仍未证；原风险匹配/
  候选清单/五项准入保持，不借本页产生Veronica source/current或执行授权。

## 完整原材料索引

“原SHA”与bytes描述原UTF8字节；source header/helper的kind独立标识，存在
不等于授予整组件权利。链接到既有正文或本片JSON中的完整`text`值。

| 原材料 | 原SHA256 | bytes | 类型 |
|---|---|---|---|
| [N001](RFC3161_NATIVE_LICENSE_TEXTS.json#L4) | `016d20f335060a70e79d9fcf8dfaa6201114d65d592211f4bdfb8ae9ca2bc1dc` | 1082 | original named license/notice/attribution material |
| [N002](RFC3161_NATIVE_LICENSE_TEXTS.json#L12) | `04213b69dbebc8ba0dd8a6216af1d9422f9b63619c1cf2f1d8aa107b83bbb608` | 1145 | copyright helper source; named candidate, not a license grant |
| [L025](../tuf_probe/THIRD_PARTY_LICENSES.md#l025) | `0d542e0c8804e39aa7f37eb00da5a762149dc682d7829451287e11b938e94594` | 10174 | fixed original project license; applicability described separately |
| [N003](RFC3161_NATIVE_LICENSE_TEXTS.json#L20) | `10da4902418d9e0f72434cbd47eef633e74b5ea9e28e0ad8bc8ea0ef3d57a0bf` | 183 | complete source license header; not a resolved whole-crate grant |
| [L021](../tuf_probe/THIRD_PARTY_LICENSES.md#l021) | `123a331b5dbf04c30097fa43b8f858bc85df671fe776de498d01f3d6b7c1f69e` | 1066 | original named license/notice/attribution material |
| [N004](RFC3161_NATIVE_LICENSE_TEXTS.json#L28) | `209fbbe0ad52d9235e37badf9cadfe4dbdc87203179c0899e738b39ade42177b` | 1117 | original named license/notice/attribution material |
| [L020](../tuf_probe/THIRD_PARTY_LICENSES.md#l020) | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` | 1023 | original named license/notice/attribution material |
| [L032](../tuf_probe/THIRD_PARTY_LICENSES.md#l032) | `268872b9816f90fd8e85db5a28d33f8150ebb8dd016653fb39ef1f94f2686bc5` | 12243 | original named license/notice/attribution material |
| [L026](../tuf_probe/THIRD_PARTY_LICENSES.md#l026) | `32c76dbe0e73d79100d5ece77c158399f2e2541bc5c78548a4ba45c1cb53c5c9` | 9807 | original named license/notice/attribution material |
| [L017](../tuf_probe/THIRD_PARTY_LICENSES.md#l017) | `333ea3aaa3cadb819f4acd9f9153f9feee060a995ca8710f32bc5bd9a4b91734` | 1072 | original named license/notice/attribution material |
| [N005](RFC3161_NATIVE_LICENSE_TEXTS.json#L36) | `35242e7a83f69875e6edeff02291e688c97caafe2f8902e4e19b49d3e78b4cab` | 9724 | original named license/notice/attribution material |
| [L015](../tuf_probe/THIRD_PARTY_LICENSES.md#l015) | `378f5840b258e2779c39418f3f2d7b2ba96f1c7917dd6be0713f88305dbda397` | 1057 | original named license/notice/attribution material |
| [L006](../tuf_probe/THIRD_PARTY_LICENSES.md#l006) | `3e0c7c091a948b82533ba98fd7cbb40432d6f1a9acbf85f5922d2f99a93ae6bb` | 197 | fixed original project license; applicability described separately |
| [L031](../tuf_probe/THIRD_PARTY_LICENSES.md#l031) | `4455bf75a91154108304cb283e0fea9948c14f13e20d60887cf2552449dea3b1` | 1092 | original named license/notice/attribution material |
| [N006](RFC3161_NATIVE_LICENSE_TEXTS.json#L44) | `516b24e051bf5630880ebbd55c40a25ce9552ebaf8970a53e8976eb70e522406` | 10835 | original named license/notice/attribution material |
| [N007](RFC3161_NATIVE_LICENSE_TEXTS.json#L52) | `523a42c25d245dde9c015f882cec7f4555aad883382a6cf19b4b7d9b2cd5419b` | 1130 | original named license/notice/attribution material |
| [L030](../tuf_probe/THIRD_PARTY_LICENSES.md#l030) | `553fffcd9b1cb158bc3e9edc35da85ca5c3b3d7d2e61c883ebcfa8a65814b583` | 566 | original named license/notice/attribution material |
| [L008](../tuf_probe/THIRD_PARTY_LICENSES.md#l008) | `602c4c7482de6479dd2e9793cda275e5e63d773dacd1eca689232ab7008fb4fb` | 1532 | fixed original project license; applicability described separately |
| [N008](RFC3161_NATIVE_LICENSE_TEXTS.json#L60) | `60c93a31f490375aadf64098b75f10715010379541021e00261045d7800611d3` | 11050 | original named license/notice/attribution material |
| [L019](../tuf_probe/THIRD_PARTY_LICENSES.md#l019) | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` | 9723 | original named license/notice/attribution material |
| [L014](../tuf_probe/THIRD_PARTY_LICENSES.md#l014) | `6485b8ed310d3f0340bf1ad1f47645069ce4069dcc6bb46c7d5c6faf41de1fdb` | 1071 | original named license/notice/attribution material |
| [N009](RFC3161_NATIVE_LICENSE_TEXTS.json#L68) | `6df43f6f4b5d4587f3d8d71e45532c688fd168afa5fe89d571cb32fa09c4ef51` | 10282 | original named license/notice/attribution material |
| [N010](RFC3161_NATIVE_LICENSE_TEXTS.json#L76) | `70c9d40f1f9545c3f133b8a67206e89da850f6468eed072281bb3701514114a9` | 1082 | original named license/notice/attribution material |
| [N011](RFC3161_NATIVE_LICENSE_TEXTS.json#L84) | `73b9dc2e79c7308998dd30296e073aefaefb944a68fb89aa412c23c0edcabcaa` | 1082 | original named license/notice/attribution material |
| [L018](../tuf_probe/THIRD_PARTY_LICENSES.md#l018) | `7b63ecd5f1902af1b63729947373683c32745c16a10e8e6292e2e2dcd7e90ae0` | 1071 | original named license/notice/attribution material |
| [L036](../tuf_probe/THIRD_PARTY_LICENSES.md#l036) | `7d5450cb2d142651b8afa315b5f238efc805dad827d91ba367d8516bc9d49e7a` | 10175 | original named license/notice/attribution material |
| [N012](RFC3161_NATIVE_LICENSE_TEXTS.json#L92) | `831e0f43ad0bf014c1c4fec5767aae470434c1d66d6e671be2d823e729063e25` | 1196 | original named license/notice/attribution material |
| [N013](RFC3161_NATIVE_LICENSE_TEXTS.json#L100) | `8b6e9feec03e7c9a5facb26855cecd31662bf989b636bcfe79521bdf8ac863f0` | 1076 | original named license/notice/attribution material |
| [N014](RFC3161_NATIVE_LICENSE_TEXTS.json#L108) | `90eb64f0279b0d9432accfa6023ff803bc4965212383697eee27a0f426d5f8d5` | 569 | original named license/notice/attribution material |
| [N015](RFC3161_NATIVE_LICENSE_TEXTS.json#L116) | `92b81db30f7ab6d693e0af5661a40d273ca1947e891123ed823924192c10cbc7` | 478 | original named license/notice/attribution material |
| [N016](RFC3161_NATIVE_LICENSE_TEXTS.json#L124) | `98181e7249d0c01737645ec982499ce99a0f07eb8f7d625b8840d799d10dbc01` | 1082 | original named license/notice/attribution material |
| [N017](RFC3161_NATIVE_LICENSE_TEXTS.json#L132) | `9837f05336ef3cbacb6a96e1672a0426d81ad01191f214b8d48e22ca62338181` | 18412 | original named license/notice/attribution material |
| [L012](../tuf_probe/THIRD_PARTY_LICENSES.md#l012) | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` | 10847 | original named license/notice/attribution material |
| [N018](RFC3161_NATIVE_LICENSE_TEXTS.json#L140) | `a825bd853ab71619a4923d7b4311221427848070ff44d990da39b0b274c1683f` | 1083 | original named license/notice/attribution material |
| [N019](RFC3161_NATIVE_LICENSE_TEXTS.json#L148) | `a9040321c3712d8fd0b09cf52b17445de04a23a10165049ae187cd39e5c86be5` | 10849 | original named license/notice/attribution material |
| [L007](../tuf_probe/THIRD_PARTY_LICENSES.md#l007) | `aac73b3148f6d1d7111dbca32099f68d26c644c6813ae1e4f05f6579aa2663fe` | 11360 | fixed original project license; applicability described separately |
| [N020](RFC3161_NATIVE_LICENSE_TEXTS.json#L156) | `aaff376532ea30a0cd5330b9502ad4a4c8bf769c539c87ffe78819d188a18ebf` | 10849 | original named license/notice/attribution material |
| [N021](RFC3161_NATIVE_LICENSE_TEXTS.json#L164) | `ae9baa7beea910273c2f384c2a6b721fb7bd02bda3436074a1072e4ee689f985` | 1082 | original named license/notice/attribution material |
| [N022](RFC3161_NATIVE_LICENSE_TEXTS.json#L172) | `af59cea35d7f5e2777a713b8d155d65efa2c339eb43f3c14e868c6ac8506edad` | 1103 | original named license/notice/attribution material |
| [L027](../tuf_probe/THIRD_PARTY_LICENSES.md#l027) | `afcbe3b2e6b37172b5a9ca869ee4c0b8cdc09316e5d4384864154482c33e5af6` | 1107 | original named license/notice/attribution material |
| [N023](RFC3161_NATIVE_LICENSE_TEXTS.json#L180) | `b8c6939380a400f53e11923d50fcc4dd2fa1ba8339fd9d04cda38a0251b6c9b0` | 1082 | original named license/notice/attribution material |
| [L016](../tuf_probe/THIRD_PARTY_LICENSES.md#l016) | `c6596eb7be8581c18be736c846fb9173b69eccf6ef94c5135893ec56bd92ba08` | 11358 | original named license/notice/attribution material |
| [L011](../tuf_probe/THIRD_PARTY_LICENSES.md#l011) | `c6deb2d156619439e147f8b62e1b3928598c8e3652ec8b56cc039490696b3985` | 1540 | original named license/notice/attribution material |
| [L028](../tuf_probe/THIRD_PARTY_LICENSES.md#l028) | `c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4` | 11357 | original named license/notice/attribution material |
| [N024](RFC3161_NATIVE_LICENSE_TEXTS.json#L188) | `d2e7ec5355c96eeade56b09187ceb48a6a30299da3ce7531a66d3d11405ab963` | 1070 | original named license/notice/attribution material |
| [N025](RFC3161_NATIVE_LICENSE_TEXTS.json#L196) | `db11fec9946737df39ca3898d9cd8c10ec6f6c3a884a6802b0ad0b81b4e8f23a` | 17 | original named license/notice/attribution material |
| [L022](../tuf_probe/THIRD_PARTY_LICENSES.md#l022) | `ea5ab440900ab271811d5c2dc02a9de6e03a6956ac5727e85c11d76df5883d30` | 1058 | original named license/notice/attribution material |
| [L023](../tuf_probe/THIRD_PARTY_LICENSES.md#l023) | `f3d4287b4a21c5176fea2f9bd4ae800696004e2fb8e05cbc818be513f188a941` | 618 | original named license/notice/attribution material |
| [N026](RFC3161_NATIVE_LICENSE_TEXTS.json#L204) | `f7bdb3426d045cd50efd4953026e3eb5a83d0199f458a075602611b9344da5b9` | 1125 | original named license/notice/attribution material |
| [L033](../tuf_probe/THIRD_PARTY_LICENSES.md#l033) | `f7db81051789b729fea528a63ec4c938fdcb93d9d61d97dc8cc2e9df6d47f2a1` | 1995 | original named license/notice/attribution material |
| [N027](RFC3161_NATIVE_LICENSE_TEXTS.json#L212) | `f9c375a1be4a41f7b70301dd83c91cb89e41567478859b77eef375a52d782505` | 18091 | original named license/notice/attribution material |
