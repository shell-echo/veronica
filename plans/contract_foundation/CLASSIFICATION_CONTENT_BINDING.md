# 完整 DCD、独立期望与普通 Handling 的声明内容边

[CT295](../CT295_CLASSIFICATION_CONTENT_BINDING.md) 在 [完整 accepted r34](BLUEPRINT_INPUT_SCOPE.md)
下推进 [OA-G23–30/31–36/53](R34_OAD_DISPOSITION.md) 的有限 C3 内容边。
[独立组件](../../spec/contract/source_inputs/projection_classification_binding/README.md)
保留完整 DCD 数据侧字段、原 DCA identity/version、证据每项 issuer/authority/identity/
revision/Digest/subject/source/representation、coverage、outputs、reason、幂等和原
predecessor/显式 first absence。whole DCD Ref 散列完整 body payload，独立 selection
覆盖完整 request/outcome/outputs/reason，不能由收到 body 生成。

既有 CT294 只有 DCD Ref+outputs。本片解析全部原 DHD 与完整独立期望中的已知 DCD，
逐一比较 source/representation/outputs；双 coverage 的另一投影也保留。证据 authority+
logical identity、class outputs 等唯一，顺序/漏项/跨帧同版本冲突/已知不符加 gap 拒绝。
同 exact evidence Ref 跨所有实际 DCD/独立期望的 issuer/subject/source/representation
联合比较；首条 gap 不遮盖后续两个 known 冲突，不混同不同 revision 的独立记录。
classified 非空、unresolved 空，first absence 明确且不推 DHD first。transport 对集合不是
governing 序列，不能通过排序或裁剪修复原请求。

首轮验证揭示旧 r30 ProjectionHandlingClassification.outputs 的 minItems=1，不能承载
unresolved DCD 的精确空输出。先停止并更新计划，再新增显式 unissued DHD v2/selection
v2：字段及成熟关系不改，只允许精确空 outputs。新入口拒旧 v1 tag，不用 gap 替身；
CT293/294 旧字节/schema/code/pins 与原 49 项证据保持。本片是有限编码选择，不等
producer 已迁移、全域 C4 或正式 Contract 通过。allowed DHD 绑定 known unresolved DCD
拒绝；negative DHD 与 unresolved/空 DCD 仅核内容，不形成准入。

数据侧 subject/lineage/owner 保独立声明和独立期望，不从 reader 填充或推 owner=reader。
当前 source Ref 不能提供真实 projection 的 data owner/subject/lineage，数据侧声明→
原 source 的真实映射仍未闭。evidence metadata 也不等原 source 内容、registry/policy
producer/current/accepted total order/completeness；不能从 DCA/DHA 名字自造其 issuer。
十类固定未证项包括此数据侧映射，原认证/current/原 predicate/适用性/actual use 等不删。

当前及55文件无Git导出各46项新测试通过，含完整 32 DCD 边界、各 16 项序列、完整负面空输出、v2
迁移和 data owner/reader 分离；[修正独立双审](CT295_REVIEW.md)各0/0/0，原P2关闭，不预称远端同步。首轮失败
保留，原 suite 未重跑。每帧 64KiB、至多 32 对/70 帧/4480KiB；完整工具/r34 accepted
前后准入通过。不发源事实或 Gate，不替 OAD 自身 Handling/A-B，安装执行继续关闭。
