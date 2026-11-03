# CT222 声明来源核定：验证与审查

[计划](../CT222_OPENBAO_LOCAL_REPLACEMENT_SOURCES.md)限定8路径，唯一实质为
[四个本地替换来源](OPENBAO_LOCAL_REPLACEMENT_SOURCES.md)，其余管理/导航。
原PR精确head自动代码/安全审查已结束，代码无finding，安全计数未提供；
新head另核，PR人工合并，不把Git审查当工具准入或领域授权。

逐项核原SBOM4条完整SPDXID/UNKNOWN/sourceInfo/evident-by及根require/replace/
目标module，7原源文件固定大小/SHA，5份go.mod的tag/固定源码字节一致。
核stub的原MPL声明与扫描MIT差异，按Go官方main/workspace规则区分本地源
及上游版本；构建环境、实际制品归属、全许可与漏洞可达性仍未证。

本次没有新增可执行代码、通用parser或文档镜像测试；缺源/target错绑/
require回填/子module覆盖根/误用MIT等为文档审查场景，非已执行单元测试。
旧suite只在33输入/原导出未变时复用原50+50/4，本次完整suite执行0。
Cosign/OpenBao/Go/Syft/server执行0，无归档/secret/真实来源或授权。

8路径/UTF8-LF/本地链接/Git/原文件保护与精确独立双审待完成，不预报通过。
两位未参与CT222设计实现者先按原规范列正常/边界/失败，再核精确candidate，
实质字节保持后仅管理收尾并复核最终组合。实际模型metadata不可见，沿用
已确认观测限制，不称跨模型。报告交付accepted不关闭工具或native阻断。

## 首审前实际验证

8路径/1,047本地链接/UTF8-LF/非软链/Git检查及2,543原tracked逐项哈希保护
通过，32CSV/三Schema/原代码/工具表/C1/CT215/上游保持。4个原SBOM条目对回
根require/replace/目标module/evident-by；7原源文件大小/SHA及5个tag/固定
源码go.mod字节一致通过。原33输入及原导出逐字节相同，按覆盖复用旧
50+50/4，本次完整suite/native执行0，独立双审待完成，未预报接受或外部结果。
