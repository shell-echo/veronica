# OpenBao 候选采集表

当前仅有[静态元数据表](artifacts.lock.json)，**没有可执行工具/探针或消费者**。
它固定OpenBao v2.7.2、Cosign v3.1.3及公开根/签名/SBOM引用，便于核查已下载
元数据和候选字节；不等于执行准入、Application lock或平台Gate。

[准入审计](../../plans/contract_foundation/OPENBAO_TOOLING_ADMISSION.md)为blocked：
实际制品/许可闭包、安全候选和完整发布信任链未关闭。
[KV诊断](../../plans/contract_foundation/OPENBAO_KV_DIAGNOSTIC.md)未执行。
`quarantined_metadata`只表示本次已隔离取得该元数据；已有Cosign实体不是下载
元数据，OpenBao归档也未取得。所有`executable_admitted`均为false，不能靠
手改字段获得准入。软件公开根不是Veronica原组织的身份/治理根。

本次保留系统OpenSSL在所选公开key下的正/篡改负例结论，未执行Cosign或
OpenBao。恢复/版本/升级/退出前置见审计；新计划完成前不提供运行命令，
也不复制旧工具的通用认证/下载/存储实现。

[本地replacement声明核定](../../plans/contract_foundation/OPENBAO_LOCAL_REPLACEMENT_SOURCES.md)
定位四个UNKNOWN的原source目标，不回填require版本，不改采集表或原SBOM；
实际制品归属/完整许可证与安全仍未证，不能按该映射执行工具。

[当前精确版本许可处置](../../plans/contract_foundation/OPENBAO_LICENSE_DISPOSITION.md)
保留OpenBao原制品继续准入核查：原10文件与作者新增MIT的固定快照内容相同，
许可来源可追溯；原tag未增LICENSE，actual binary/原引用与notice闭包仍未证。
表中处置注记不开放执行，原assets/SHA/未准入字段和SBOM均保持。
