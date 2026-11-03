# trusted_root.json 的单目标 TUF 核定

当前22项本地测试及一次实际公开TUF读取通过，执行前精确双审各0/0/0，
执行后双审各0/0/0，有限交付已提交。仅所选bootstrap下单目标时间点字节核验，Cosign/OpenBao未准入。

## 剩余缺口、范围与独立输入

[原单目标结果](TUF_ARTIFACT_KEY_VERIFICATION.md)只验证artifact.pub。切片起点，
trusted_root.json仅有官方HTTPS字节快照；本片补它的完整TUF目标核验，
不扩为内含CA/Rekor/CT key合法用途/撤销、完整发布或原组织来源认证。

独立预期保持原[采集表](../../tools/bao_probe/artifacts.lock.json)：6787 bytes，
SHA256 `6494e21ea73fa7ee769f85f57d5a3e6a08725eae1e38c755fc3517c9e6bc0b66`，
[固定官方来源](https://raw.githubusercontent.com/sigstore/root-signing/2a6060ba53ac854c8ef4062486a1c1d3ff9e3718/targets/trusted_root.json)。
本次通过官方GitHub固定内容读取原文本、保原编码后与原大小/SHA匹配，未从
新TUF下载值选预期。直接raw读取遇TLS超时，不把超时记字节证据；改用连接
器读取同一固定官方内容且摘要匹配。CT226已验targets v14也列该同值，仅
为可达线索；实际新读取必须重新refresh/download，不复用旧缓存冒称当前。

选择延续[Python TUF 7.0.1](https://theupdateframework.readthedocs.io/en/stable/)
公开Updater；对比新增Go工具链或自制机制，无已明确功能缺口支持新增实现。
按[TUF 1.0.37 §5.2–5.7](https://theupdateframework.github.io/specification/latest/)
和[Sigstore原流程](https://docs.sigstore.dev/cosign/system_config/installation/)核
根/metadata/目标，不将这些外部协议升为Veronica架构或Contract事实。

## 实现与执行边界

仅一条公共验证路径，CLI必须显式选artifact.pub/trusted_root.json之一，
不接受任意路径；锁将原单目标预期移至按精确名称索引的两目标映射，未加
历史兼容层。bootstrap与六wheel/运行时/installer/原许可保持；复核275个
安装payload与各原wheel一致、1646个运行时文件与原归档一致，静态完整
RECORD检查通过，伴随许可与venv副本同字节。复用此前同用途许可/安全
核查与限制，不称完整供应链/安全通过。没有重新安装/新依赖或改原环境。

成熟Updater承担逐版旧/新根阈值、最终root及timestamp/snapshot/targets
有效期、版本及可选hash关系；包装只约束名称/独立size/SHA、返回实际名称/
UTC和受控本地路径。仍是显式官方HTTPS root10选择，首次仪式root1→10链
未证；过期seed须按规范更新到未过期最终根，不回拨时钟或skip/fallback。

新cache/TMPDIR仅在CT227专属子树；清空环境、当前UID的CF编码限制、固定
无凭据代理或显式直连、默认TLS验证、120秒墙钟/10秒socket/根/委派/长度
上界保持。CT226现场只读，两目标不同时间的结果不能合成联合当前观察。
原八资产/两个公开根size/SHA/source及预期signer均不改；[工具说明](../../tools/tuf_probe/README.md)
与[执行计划](../CT227_TRUSTED_ROOT_TUF_VERIFICATION.md)界定可运行范围。

## 当前验证、未执行项与剩余风险

22项本地测试通过：保留原14项，新增trusted_root正常下载/实际名称与字节、
CLI缺目标/错名称、非法路径fetch前拒绝、另一允许目标不能替代、独立大小/
摘要不符、同大小篡改及有效签名下过期targets拒绝。首轮过期targets已被
SDK正确拒绝，但测试的错误文案与锁定源码不符；按原源码修正文案后22项
通过，拒绝条件未放宽，首次失败保留。合成密钥/签名仅fixture，不供真实来源。

公网执行前精确双审各0/0/0后，以清空环境/显式直连/默认TLS验证，在新
CT227缓存执行一次公开读取，exit0。更新开始为2026-11-03T09:01:46.862654Z，
结束为2026-11-03T09:01:50.843581Z；root10→11→12→13→14→15→16的7份
根缓存连续，最终阈值3。目标6787-byte原文件与此前独立来源逐字节相同，
SHA为上列6494…0b66；本次实际下载而非复用CT226目标/时间。四角色如下：

| 已验角色 | version | expires | 本次实际缓存SHA-256 |
|---|---:|---|---|
| root | 16 | 2027-04-22T19:27:31Z | `27aea7e372aa7864065174f0661784fcf8b0e28b1dbfebeada31a0f1fb19167f` |
| timestamp | 824 | 2026-11-09T13:20:52Z | `bcb34c77feda99f0867a0829a9f0e4e0af7abaada1385dec3cde7108176f7f0c` |
| snapshot | 166 | 2036-10-04T08:51:19Z | `6d61405faa993ba3d07556b79d1e319627cdc06ff879a7b5700967dc25d1d224` |
| targets | 14 | 2036-05-09T09:00:52Z | `6a697f7f8908c8ab26c11786ecb490b54acec97fa8c802e399f065f8a0cc1acd` |

执行后精确独立双审各0/0/0。此成功不认证内含CA/日志/平台授权；不是永久current，
与CT226的artifact.pub不同时间点结果不能合成整树联合当前观察。旧50+50/4仅按当前及原无
Git导出各33输入未变复用，未重跑。源码/seed/许可升级需新核定；合法上游
更新导致独立预期不符时保持拒绝，不照抄新值。后继仍缺Cosign许可/安全
适用性与完整TLog/SCT/keyless，OpenBao诊断及原组织合法source/current未证。
