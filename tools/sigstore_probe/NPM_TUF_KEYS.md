# npm keys 的独立 TUF 根、目标与客户端前置

[registry后继核定](NPM_REGISTRY_VERIFIER_PREFLIGHT.md)选择复用已锁SSlibKey
公开入口并补同包源/供给关联；新用途输入/时间/隔离仍未准入。

固定候选包之外的2121-byte keys、委派与独立size/SHA，选择复用已准入
Python TUF7.0.1公开Updater。新增精确第三目标/本任务缓存边界，29项
合成测试通过；精确执行前双审后实际TUF单目标读取成功，执行后双审各0/0/0。见[独立计划](../../plans/CT257_NPM_TUF_KEYS.md)、
[审查](../../plans/contract_foundation/CT257_REVIEW.md)及[工具](../tuf_probe/README.md)。

## 候选外根与独立预期

[官方安装说明](https://docs.sigstore.dev/cosign/system_config/installation/)
继续指定root10。[原核定](../../plans/contract_foundation/TUF_ARTIFACT_KEY_VERIFICATION.md)
将此项**官方HTTPS bootstrap信任选择**与首仪式root1→10密码链区分；
后者仍未证。复用原6911 bytes、SHA256
836bff947925edfc23eb9ce17af66fb1e43bb5e2bdd240520985ae52b585eae9及seed，
不采用npm/OpenPGP包自带root15或当次下载根作独立预期。过期seed只可
逐版旧/新阈值轮换到当前有效最终根，不能回拨时间或skip。

[固定root-signing说明](https://github.com/sigstore/root-signing/blob/27393dedcebbc1ca793e62df49343f5a913a3e5e/README.md)
标明正式CDN、metadata/targets及离线/在线签署流程。keyholder名单不证明
实际签署，官方域名也不自动证明完整current；TUF根不能当npm包钥、
OpenPGP.js维护者、Node或Google的Go发行根。

新源commit27393dedcebbc1ca793e62df49343f5a913a3e5e，root
fc90acf71063e579a3354d871dbc21568f403925。九份固定原件42739 bytes、
十三tree/四选读blob原生内容关系通过，只作摘要/路径定位，不称完整Git
fsck、commit签署或TUF认证。[固定keys](https://github.com/sigstore/root-signing/blob/27393dedcebbc1ca793e62df49343f5a913a3e5e/targets/registry.npmjs.org/keys.json)：

| 项目 | 独立固定值 |
|---|---|
| target | registry.npmjs.org/keys.json |
| bytes | 2121 |
| SHA256 | 160677eb6e1c7083c89b166b20f8fe4e837fb71181506aff1991b80b89184f7d |
| 源blob | 19c1346c576836e4696a3d4f7a02d73230557da4 |
| metadata URL | https://tuf-repo-cdn.sigstore.dev/ |
| targets URL | https://tuf-repo-cdn.sigstore.dev/targets/ |

先从独立固定源建立预期，不从真实TUF下载反选size/SHA。
[顶层targets14](https://github.com/sigstore/root-signing/blob/27393dedcebbc1ca793e62df49343f5a913a3e5e/metadata/targets.json)
将registry.npmjs.org/*委派给同名角色，terminating=true、threshold=1，
delegate keyid=5e3a4021b11a425fd0a444f1670457ce5b15bbe036144f2417426f7f4b9721da。
这是TUF委派钥，区别于下述npm包签名钥。azurekms字段不是客户端联系KMS
或获取凭据的授权。[委派metadata9](https://github.com/sigstore/root-signing/blob/27393dedcebbc1ca793e62df49343f5a913a3e5e/metadata/registry.npmjs.org.json)
到期2027-03-14T01:38:58Z，列上述目标size/SHA；本次snapshot对npm角色仅列version9，未给该role的length/hash；不称snapshot
摘要绑定。本次真实更新已由成熟客户端验证版本关联、委派签名/范围和有效期；源码签名字符串/未来日期不能单独代此步骤。

## keys用途、时间与当前授权边界

四条声明是两把字节相同的公钥各列两种用途，不是四个root或两人quorum。

| keyid声明 | keyUsage | validFor | 限制 |
|---|---|---|---|
| SHA256:jl3bwswu80PjjokCgh0o2w5c2U4LhQAE57gj9cz1kzA | npm:signatures | 1999-01-01至2025-01-29 | 声明已过期，不用于当前新发行 |
| 同上 | npm:attestations | 2022-12-01至2025-01-29 | 不替signature用途 |
| SHA256:DhQ8wR5APBvFHLF/+Tc+AYvPOdTpcIDqOhxsBHRwC7U | npm:signatures | 2025-01-13开始，未给end | 区间包含观察时点，不等永久授权 |
| 同上 | npm:attestations | 同上 | 当前包没有attestation，不等producer证据 |

四项keyDetails均声明PKIX_ECDSA_P256_SHA_256；未验证实际曲线或密码。
新钥解码91 bytes、SHA256
fb190a462123443500cbcdb6519623e7179e9f38d84ad4e9362b72d2b68b62c1，
与此前独立registry keys响应的原公钥摘要相同；旧钥91 bytes摘要
1e908a55459fe6ddac1ccbc137ea8631ee837032fec2a2ccc528b38d81f17108。
只补新对应，不重读旧keys，也不假设npm keyid就是DER字节摘要。

[npm固定说明](https://github.com/npm/provenance/blob/bf300d53e3d6b24ebe03f576f49030ad6a3aff17/README.md)
区分registry接受发布的attestation、构建provenance、TUF钥分发和客户端
验证。其旧可变链接/兼容表不能代固定CLI12源码。[实际调用核定](OPENPGP_NPM_SUPPLY.md)
显示CLI把validFor.end映射expires，此映射未见start/keyUsage检查，
pacote按包发布时间而非当前时间比较expiry。未来应固定host、npm:signatures、
预期完整公钥字节、真实发布时间及当前政策，不能原样交全部重复keyId
给first-match；本片不新增这个adapter或ECDSA验证。

本次真实TUF成功也只说明选定bootstrap下观察时点有效metadata分发了
该keys及其声明，不证明所有渠道撤销知识、registry私钥当前持有、维护者/
构建合法性、域名控制、Node或Google授权。无end不是永不轮换/撤销；
合法上游变化与独立预期不符时保持拒绝，先独立核新范围。

## 成熟客户端和运行前置

| 路线 | 取舍 |
|---|---|
| 已准入Python TUF7.0.1 | 复用原六wheel/CPython供给、许可安全和有限用途，选公开Updater精确扩展 |
| npm的@sigstore/tuf5 | 仍缺Node/完整SDK/独立认证及初始化隔离，不先安装自举 |
| Go TUF/自制协议 | Go本身未认证可运行；成熟能力已存在，不自制协议/密码 |

原probe只允许两个旧目标，现仅加registry.npmjs.org/keys.json；拒任意
host/path。原两目标、六wheel、runtime/installer/seed/伴随许可字段保持；
TUF锁仅新增目标，其新整体摘要不能套用旧“未变”证据。
CHECKS/TMPDIR迁到本片独占子树，旧CT226/227 cache不可写。环境/供给
有效证据依未受影响范围复用，不重装或全量重哈希；相关漂移/失败即停。

成熟Updater处理根阈值、expiry、snapshot/targets/委派和目标摘要。
包装要求info.path等于请求名、独立size/SHA相符、实际文件留在独占targets；
SDK将斜杠URL-quote成扁平本地名，不按target路径extract。结果记录已验
registry.npmjs.org角色版本/expiry；keys仍opaque，不输出领域授权Decision。

公网仅新cache/真实UTC/默认TLS/清空环境/显式直连；-I/-B加新空
pycache_prefix防读取旧bytecode，保留120秒墙钟/10秒socket/32根轮换/
8delegations及原metadata上界。目标缺失、过期/坏签、错路径/摘要和网络/
写入/环境失败均抛错，无raw registry keys后备。
这项既有工具受控读取不开放Node/npm/OpenPGP/pacote/Go候选安装执行。

## 验证与未闭前置

共享CHECKS/allowlist及结果路径约束变动，本次运行原22加7委派目标测试，
共29项通过。新增覆盖委派成功、目标缺失不替换、独立size/SHA在下载前
拒绝、同长篡改、过期/错误签署委派、越委派路径不取role/目标。
合成钥仅fixture，不供真实来源；不等实际公网TUF或registry/OpenPGP验签。

执行前精确独立双审各0/0/0后，在新cache/明确直连/默认TLS下实际读取，
exit0、无stderr，子进程已结束。更新UTC为
2026-11-05T10:08:13.631920+00:00至2026-11-05T10:08:18.681322+00:00；
root10→11→12→13→14→15→16共七份根缓存，最终root阈值3。
实际目标与预先独立固定原件逐字节相同（2121 bytes/SHA160677…84f7d）。
不是旧缓存/旧成功复用，也不能与两个旧目标合成同一时间整树观察。

| 本次已验角色 | version | expires | 实际原字节SHA256 |
|---|---:|---|---|
| root | 16 | 2027-04-22T19:27:31Z | 27aea7e372aa7864065174f0661784fcf8b0e28b1dbfebeada31a0f1fb19167f |
| timestamp | 826 | 2026-11-12T01:20:04Z | e732bfa379c2102b33609b3e75f15371d06efe5517455ede50223d383b2c3e4b |
| snapshot | 166 | 2036-10-04T08:51:19Z | 6d61405faa993ba3d07556b79d1e319627cdc06ff879a7b5700967dc25d1d224 |
| targets | 14 | 2036-05-09T09:00:52Z | 6a697f7f8908c8ab26c11786ecb490b54acec97fa8c802e399f065f8a0cc1acd |
| registry.npmjs.org | 9 | 2027-03-14T01:38:58Z | 24841fad1149f2e08663421d699f7d4c0e07d87b3dc4ed052db48cf2bafb129e |

这些角色的有效期均以此次更新开始时的真实UTC检查，当前声明只限这个
观察时点；未来更新须重新refresh并符合独立预期，不把无end声明或本次
时间点结果当长期撤销/授权知识。TUF钥分发这一步已补，原root10信任选择/
首仪式未证限制和完整current/发行授权等独立义务保持。
十三路径/17新增本地链接、固定原源关系及29项本地测试通过；
执行前和执行后精确独立双审各P1/P2/P3=0/0/0，无未关闭必要finding。
有限accepted仅指所选bootstrap下单目标时点分发/客户端扩展，首仪式、
完整current/发行认证及候选运行未闭，安装执行与五false保持关闭。
registry后继的新用途准入仍未闭；OpenPGP.js本身仍缺Node供给/维护/隔离、
嵌入实际版本/完整许可安全、维护者/构建绑定及Google证书/current，
不把复用Python入口混成OpenPGP运行许可，不提高Contract/Gate。
