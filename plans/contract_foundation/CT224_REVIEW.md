# CT224 验证器核定：验证与独立审查

[计划](../CT224_COSIGN_VERIFIER_ADMISSION.md)第一阶段限定9路径，执行前置
未闭，状态blocked。交付[版本选择/阻断报告](COSIGN_VERIFIER_ADMISSION.md)与
当前采集表，Cosign3.1.4为selected-not-admitted，不把Repository审查0当执行准入。

原发布/三份元数据实际字节、两个SBOM对比、25来源引用分类、261版本查询/
4组件5通告主源线索、系统OpenSSL对发布声明摘要的签名正/错摘要负例已核。
声明摘要签名不证明实际binary已取/hash，也不证明TUF/TLog/SCT/keyless；实际
许可闭包和窄用途适用性未证。Cosign/OpenBao/Go/Syft/native执行0，无CLI二进制
下载或用户安装/HOME变更，不写空probe或复制crypto。调查者参与本片取证，
不能担任最终独立审查。25引用由其逐项读源，root抽查关键通知/主LICENSE，
不把这些来源分类伪报全262组件/二进制权利证明。

核9路径/UTF8-LF/非软链/本地链接/Git及旧tracked保护；表仅Cosign版本/4资产/
旧观察字段移除、新核定注记及单一公钥原字节锁更正，OpenBao/其余公开根/
原处置保持。旧50+50/4仅
按33输入/原导出未变复用，本次完整suite未跑。具体计数与精确双审待完成。
两名未参与本片设计者先列正常/边界/失败，再审精确candidate；实质保持后
管理收尾再审组合，actual model metadata不可见限制沿用，不声称跨模型。
自动审查按当前head核，服务不可用明确失败/未覆盖，必要独立复核不能省略，
PR按本轮最新会话AGENTS留待人工亲自合并；推送核本地/topic远端一致。

## 首审前实际验证

9路径/1,060本地链接/UTF8-LF/非软链/Git与2,548原tracked逐项保护通过，
原32CSV/三Schema/代码/C1/CT215/上游保持。3个新元数据大小/SHA与两bundle
现代格式/声明摘要、262条目/25refs/16引用模块、261查询/4组件/5ID一致；
公开key下声明摘要签名正/错摘要负例已有实际系统OpenSSL结果，实际binary/
TUF/TLog/SCT/keyless均未验。表仅允许的Cosign部分变化，OpenBao及公开根未改。
33旧输入/原导出逐字节未变，按覆盖复用旧50+50/4，本次suite/native0。
精确独立双审待完成，不预报报告或工具准入；计划继续blocked。

## 首审发现与一轮集中修复

一位reviewer识别P2：原artifact.pub锁把本地178-byte追加LF文件当固定官方
177-byte原文件；另一位按反证复核接受，原0结论对该项失效。主会话先更新
计划，再修正单一公钥采集锁/派生说明，并用重新取得的官方原字节复验声明
摘要签名正/错摘要负例。旧证据不改写，原key预选来源及其它根保持；修复后
精确candidate仍需双审，不把PEM相同作为来源记录正确的替代证据。
