# OpenBao 候选采集表

[Cosign有限安全适用性](../../plans/contract_foundation/COSIGN_BLOB_SECURITY_APPLICABILITY.md)
只把四组件/五通告线索推进到原谓词/源分支与未证的实际条件，不提供执行器。
采集表新增范围注记，实际排除0，security_approved和全部执行准入仍false。

[trusted_root目标核定](../../plans/contract_foundation/TRUSTED_ROOT_TUF_VERIFICATION.md)
复用同一独立工具已实际核第二目标；22本地测试通过，新cache原文件与
独立6787-byte预期一致，CT227精确双审已通过。两目标不同时间点不构成联合观察。
不改公开根原字节预期、原八资产或未准入字段，不提升内含CA/日志信任。

[独立TUF工具](../tuf_probe/README.md)已完成单一artifact.pub的时间点核验，
仅显式root10→16下该目标与独立177-byte预期一致；见[结果](../../plans/contract_foundation/TUF_ARTIFACT_KEY_VERIFICATION.md)。
表中两目标分别记录bootstrap/UTC/角色有效期；不由目标字节通过推内含信任，
也不由单一全局TUF布尔冒称完整发布信任。此表仍不是该工具依赖锁或执行入口，
Cosign/OpenBao及KV原生诊断与Veronica原来源准入保持关闭。

本目录提供[静态采集表](artifacts.lock.json)，没有已准入Cosign/OpenBao执行器
或该采集表的运行消费者。
它固定OpenBao v2.7.2、Cosign v3.1.4及公开根/签名/SBOM引用，便于核查已下载
元数据和候选字节；不等于执行准入、Application lock或平台Gate。

[准入审计](../../plans/contract_foundation/OPENBAO_TOOLING_ADMISSION.md)为blocked：
实际制品/许可闭包、安全候选和完整发布信任链未关闭。
[KV诊断](../../plans/contract_foundation/OPENBAO_KV_DIAGNOSTIC.md)未执行。
`quarantined_metadata`只表示本次已隔离取得该元数据；已有Cosign实体不是下载
元数据，OpenBao归档也未取得。所有`executable_admitted`均为false，不能靠
手改字段获得准入。软件公开根不是Veronica原组织的身份/治理根。

系统OpenSSL的局部检查不等于完整发布信任或验证器准入；Cosign/OpenBao未
执行。恢复/版本/升级/退出前置见最新核定；新计划完成前不提供运行命令，
也不复制旧工具的通用认证/下载/存储实现。

[本地replacement声明核定](../../plans/contract_foundation/OPENBAO_LOCAL_REPLACEMENT_SOURCES.md)
定位四个UNKNOWN的原source目标，不回填require版本，不改采集表或原SBOM；
实际制品归属/完整许可证与安全仍未证，不能按该映射执行工具。

[当前精确版本许可处置](../../plans/contract_foundation/OPENBAO_LICENSE_DISPOSITION.md)
保留OpenBao原制品继续准入核查：原10文件与作者新增MIT的固定快照内容相同，
许可来源可追溯；原tag未增LICENSE，actual binary/原引用与notice闭包仍未证。
表中处置注记不开放执行，原assets/SHA/未准入字段和SBOM均保持。

[当前验证器核定](../../plans/contract_foundation/COSIGN_VERIFIER_ADMISSION.md)选择v3.1.4
代替原候选3.1.3，状态selected-not-admitted：3元数据已核，25引用来源已分类。
[实际候选核查](../../plans/contract_foundation/COSIGN_BINARY_BINDING.md)另补隔离
取得3.1.4二进制/hash及既选key下实际文件签名正/篡改负例；候选0400、未运行，
`quarantined_metadata=false`不表示二进制未取得。实际许可/安全/完整发布信任
仍未闭；原3.1.3实体不改且不能当3.1.4字节证据。
公开artifact.pub锁已纠正为同一固定官方源的177-byte原文件；旧178-byte
记录属于本地追加LF派生，不是官方原字节。原字节下摘要正负例已复验，
其余公开根字节保持；单目标TUF时间点补证另列，不增加工具执行准入结论。
