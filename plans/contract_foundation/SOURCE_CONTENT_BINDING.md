# 原投影完整 payload、独立选择与 DCD 数据 lineage

[CT296](../CT296_PROJECTION_SOURCE_CONTENT.md) 按 [完整accepted r34](BLUEPRINT_INPUT_SCOPE.md)
补 [OA-G23–30/31–36/53](R34_OAD_DISPOSITION.md) 的有限 C3 内容边；
[当前组件](../../spec/contract/source_inputs/projection_classification_binding/README.md) 已有
完整 DCD/独立期望/DHD v2/OAD/consumer，新 source Adapter 消费真正完整的 native
projection bytes，不再只比较 source Ref。

复用固定 CommercialGrantContent/CommercialGrantStatusContent 的 schema/check/decode/
whole Ref；新增独立 ProjectionContentSelection，完整 expected_content 与 expected_ref
自洽且实际 body 必须同内容。字面完整选择不是局部 gap 模板，不从收到 body 生成期望。
原 BA Grant/status payload Digest、query/cut/部分字段 hash 都不替代 whole projection Ref。
所有已知 target、完整双coverage与DCD actual/expected source 都须解析，缺/多/重复body、
跨帧同版本冲突、同原 issuer+immutable source版本不同payload Digest 均拒绝。

native projection.lineage 仅连接 DCD 数据侧 lineage 和独立期望；另一 gap 不遮 known
冲突，body 不反填 DCD gap。reader 授权链继续由原 OAD/consumer/actor/context 保证；
target 投影不是 reader 的能力祖先，不套旧 spawn 的 lineage/Grant-status配对关系。
两个目标可独立、可同 native profile；不同 data Principal 的内容比较不证明合法读取。
实际访问适用性和原 predicate 仍未证，不能用 Conversation/Memory 的跨 Principal 规则
推商业投影许可。已知 source/独立选择 lineage 冲突仍拒绝，不能以未来 policy 洗掉。

源 body 无独立dataowner/subject字段，真实映射不因同名identity、writer或issuer而成立。
原BA payload/status、认证/current、registry/classifier-policy/evidence-native/原predicate、
合法取得/选择provenance/actualordering/atomicuse/effect保持未证，原十项不删。source自有
status/applicability gap也保留；observation/verification reason和Ref不能证明原事实。

当前/57文件noGit各76测试（原46+新source30）通过，含32DCD+2source、同nativeprofile双目标、
完整negative空输出与换序；[实质独立双审](CT296_REVIEW.md)各0/0/0，无必要finding。不重跑旧suite，不预称远端
同步。schema只追加selection定义及自身pin，原defs/代码/原46测试与依赖pins保持。
每帧64KiB、最多2source对+32DCD对/74帧/4736KiB，父70帧界保持；工具/r34accepted
前后准入通过。本片不发Gate或关全域C2C3C4/真实source/current，安装执行关闭。
