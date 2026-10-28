# CT164 Grant time/use类型与独立预期绑定

## 状态、输入与所有权

`accepted / grant-value-expectation-baseline`。所有者在前片完成及下一片建议后授权继续有限
实现、验证、独立双审、提交推送和实际远端核对。根AGENTS/STATUS/计划索引已读，
branch/HEAD及working/staged/untracked已核，execution baseline锁于临时任务上下文。
主会话是唯一writer；既有implementation代理仅核原文，既有两名独立reviewer只读
审精确candidate，不再委派。沿用已确认同preset的运行信息观测边界，不改配置。
所有写入只在当前restored仓库，保留原checks。

唯一架构输入为[C1完整accepted r30](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)十五
成员/六十有效ADR及独立接受五元组。直接依据member04:104–117、179–187、256–284，
完整ADR-BP03-001-R2及member00的Ref/lineage边界。前片代码仅是调用/实现范围依据，
旧r29 Environment不成为本片语义权威；不修改Blueprint、C1、已接受输入和工具锁。

## 缺口、Scope与Non-goals

当前bounds只验证source-linked JSON的canonical字节和摘要；任意对象仍可占time/use
位置。既有assess没有独立的语义值预期。原owner/实际source角色及完整收缩还未选定，
不能一次扩展为通用策略引擎。选定有限静态profile：

- 增加closed TimeWindow候选（两个固定UTC整秒Gregorian时间端点，起点严格早于终点）
  和UseLimit候选（0至JCS安全整数上限的maximum_uses）。这些只是支持的有界表示，
  不定义所有合法原来源编码、实时有效性、端点实际消费规则或用量账本。
- 独立GrantValueExpectation绑定完整query Digest、exact GrantRef、time/use维度、
  原source Ref/encoding、显式owned value_codec及typed期望值。codec由调用方独立
  预期选择，不由内容中的source_encoding分派，不从body生成或默认补预期。
- assess在原拒读/noncurrent/unknown/restriction/gap前置及完整内容绑定之后，校验
  独立预期集合。缺预期或选中维度为gap仍unresolved；重复/额外/错请求/错Ref/维度/
  source/encoding/typed形状/值不等拒绝。精确相等只证明候选一致，不证明收缩。
  支持选择请求或已声明祖先中的一个或多个time/use维度，未选维度仍未证明；不把
  部分预期称为完整语义验证。全部匹配仍unverified/unresolved，无许可正面标志。
- 复用已绑定内容映射，避免重复解析同一Grant。集合最多34个、总字节256KiB；
  原17份内容/1MiB和每消息64KiB预算不变。无缓存当前判断/网络source fetch。

不实现clock/expiry检查、已用/剩余额度、一次性admission、parent/successor subset、
通用capability/target/policy规则、原source-cut codec或真实issuer/reader认证，不猜
未知source生产者/归属。不执行Grant发行/CAS、BP01创建/物理effects、旧Environment
迁移或320场景；C2/U2/C3整体及C4–C7/Application保持开放。源角色/真实closure、
creation/current及实际consumer边界另片，不以本片候选认证事实或提升成熟度。

## 方案、范围和验证

比较另建parser/通用policy库与既有jsonschema/RFC8785/严格JSON：既有准入工具足够
closed shape/canonical/equality，stdlib datetime足够静态Gregorian日期合法性；领域
请求/source绑定需局部代码，通用库不能决定原owner。无新package/SDK/设施/依赖。
原source_encoding保原标签，只比较精确值；独立codec是本候选的读取选择，不改写
原source身份、payload或声明。有限profile不支持的值拒绝，不加历史兼容wrapper。

十三白名单：STATUS.md、plans/README.md、本计划；plans/contract_foundation/下
CT164_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；spec/contract/source_inputs/
capability_grant/下README.md、grant_read.py、grant_content.py、protocol.schema.json、
tests/test_grant_content.py、新grant_values.py、新tests/test_grant_values.py。
七实质文件由主会话写入，审查接受后冻结，只六状态页收口。原runner/binding/
launcher tests、fixtures和原read tests不变；89原输入逐字保持。scratch仅当前checks
子目录，不提交。所有原Blueprint/表/C1/旧Environment/工具及历史状态块保持。

验证使用原隔离runner实际执行受影响组合，当前与32文件无Git/无旧包/Environment
副本分别跑；完整r30与admitted工具前后核对。覆盖typed roundtrip/错误日期/次序/
UTC形态、负数/浮点/bool/越界use、闭形/canonical/NFC/大小、独立请求和每Ref/source
字段/encoding/维度/value、祖先/顺序/重复/集合边界、缺失/gap及负面前置不解析；
匹配仍无认证/当前/授权。保留既有81行为测试，必要结果理由变化显式调整，不删
断言掩盖错误。路径/链接/编码/无symlink、Git diff/check与原输入字节另核。
旧31接受负例仅按未变17包复用，旧178和320需求不新执行，不混计为本片通过。

精确实质candidate经权威/架构、语义/实现/测试两名独立审查，finding清零再接受；
冻结七文件后只六状态Markdown收口并最终双审。最后非force推当前origin分支，
核HEAD/跟踪/FETCH_HEAD/实际remote及ahead-behind0/0，结束所有自有进程/SSH。

## 停止、Rollback、偏差与剩余

无r30依据的域含义、选body标签当认证/codec选择、把部分值匹配当完整收缩或真实
权限、实际输入/范围漂移、必要finding未闭即停受影响工作并先更新计划。初次交付
后最多两轮集中返修，未关闭保diff等待所有者，不绕过审查。Rollback用新显式提交
或独立切片，不改共享历史。当前无偏差，验证/审查结果完成后补录。

后继优先核原source role/codec与可信内容读取或creation-lineage/current的独立输入，
结合真实可达consumer再选单片；本片未实现的真实来源、全维收缩、当前有效性和
实际边界证明继续开放，字节/hash/fixture不替代它们。

## 当前候选验证

当前与32文件无Git/无旧包/Environment副本各111/111通过，含受影响原81及新增30
方法。首轮一处新测试夹具误用read gap对象，按原字符串形态修正并完整重跑，不
放宽Schema或弱化断言；正常调试未发生实质交付返修。完整r30/原admitted工具前后
核验、89保留输入/23CSV/C1/旧Env/runner/fixtures/read tests及十三路径/链接/编码/
无symlink/Git检查通过。旧31接受反例仅按未变17包复用，旧178/320不新跑。

该组合已测七实质文件/32输入快照保持，随后只改状态Markdown，原测试证据仍有效；
精确实质双审已按下节接受。实际source/全维收缩/实时time/use、角色
认证/creation/current与C2/U2/C3整体仍开放。无范围/权威偏差，无新依赖或兼容支路。

## 交付接受与当前剩余

精确权威/架构和语义/实现/测试双审均接受、P1/P2/P3各0/0/0，两者未参与写入，
全程只读且自有命令已结束。主会话亲核全部改动/实际链/原目标及关键断言，最大
链补充probe确认17份内容恰好17次decode、34预期仍unresolved，自有命令均结束。
无实质交付后返修，无权威/范围偏差。本有限交付已提交，七实质/32受测文件逐字
冻结，只六状态Markdown收口；文档变化只补路径/编码/Git检查并复用未变测试证据。
最终精确状态双审与非force推送/实际四ref相等及ahead-behind0/0另行核对。

当前已证明有限静态候选和值绑定；未选维度、原source owner/内容/typed cut及
真实required闭包、全部上游收缩、实时到期/额度耗尽、认证/合法读取、BP01 proposal/
creation-lineage/current和实际effect排序仍未证明。C2/U2/C3整体及C4–C7/Application
仍开放。后继优先核独立原来源或BP01 proposal/creation绑定的真实输入与可达范围，
再选单个有限片；无须等待该后继才能读懂本片当前含义，Git不是唯一内容输入。
