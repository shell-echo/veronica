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

8路径/UTF8-LF/本地链接/Git/原文件保护与精确实质独立双审已完成，具体见下。
两位未参与CT222设计实现者先按原规范列正常/边界/失败，再核精确candidate，
实质字节保持后仅管理收尾并复核最终组合。实际模型metadata不可见，沿用
已确认观测限制，不称跨模型。报告交付accepted不关闭工具或native阻断。

## 首审前实际验证

8路径/1,047本地链接/UTF8-LF/非软链/Git检查及2,543原tracked逐项哈希保护
通过，32CSV/三Schema/原代码/工具表/C1/CT215/上游保持。4个原SBOM条目对回
根require/replace/目标module/evident-by；7原源文件大小/SHA及5个tag/固定
源码go.mod字节一致通过。原33输入及原导出逐字节相同，按覆盖复用旧
50+50/4，本次完整suite/native执行0；首审时双审尚未完成，未预报接受或外部结果。

## 精确实质双审与当前边界

两位未参与本片设计实现者先据原规范列正常/边界/失败，再审同一精确提交；
实质首审两路P1/P2/P3各0/0/0，实质无返修。权威路独立解析SBOM4条/关系/许可字段，
核7份本地源大小/SHA、根require/replace及4目标module，重算2,543保护项与
1,047链接，并读Go规范；未重跑旧suite或独立比较原导出。语义路另逐字节
核7源与官方固定快照、tag ref/根目录，核4条SBOM相关字段/关系、SBOM摘要及Go语义；独立核2,543
保护/1,047链接、旧两树33输入对原记录未变，未重跑suite或重新核漏洞可达性。
两路均未执行Cosign/OpenBao/Go/Syft/native；actual model metadata不可见，
不称跨模型审查。所有自有命令已结束、未写入，外部只读来源不供领域授权。

实质报告字节保持；六管理页仅补收尾，再审最终组合。root核8路径/1,047
链接/2,543保护、原32CSV/三Schema/代码/原工具表/C1/CT215保持；33输入/原导出
逐字节未变，按覆盖复用旧50+50/4，本次完整suite/native0。工具/native仍
blocked，报告accepted不清原许可、安全、实际artifact-source或发布信任链。
提交推送/PR新head自动审查与远端同步另核，PR人工亲自合并。

## 最终管理措辞修正

最终组合语义复核发现1项P3：审查记录把4个UNKNOWN条目的相关字段/关系与
SBOM摘要核对写成“完整核SBOM”，超出审查者实际覆盖；本轮收窄该句，未改
实质报告或扩大证据范围。管理措辞集中修正1轮，修正后精确组合复核另核，
不将前轮管理复核的P3隐藏或计为当时0；不重跑未受影响的源/旧suite。
