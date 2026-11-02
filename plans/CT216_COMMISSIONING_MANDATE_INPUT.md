# CT216 单一 commissioning mandate 的 typed 输入与精确绑定

## 状态、权威输入与 Scope

`accepted / commissioning-mandate-content-subset`。主会话已核当前 branch／HEAD
及暂存／未暂存／未跟踪内容，execution baseline 仅临时锁在执行上下文。
owner 授权核真实供给与认证边界、独立计划、实现／验证／独立双审、提交推送
及 PR 处理。该安全边界切片使用独立 topic，最终合并依现行人工规则；上次
仅 PR #24 的临时合并例外不扩展到本片。

唯一架构输入是 [C1 选定的完整 accepted r34](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
和 [独立接受预期](contract_foundation/R34_BLUEPRINT_ACCEPTANCE.md)，15 成员／60
有效 ADR 同包消费。重点 member00 canonical identity／既有 actor 分支、member01
原 writer、member04:179–327 完整首次安装节、member11:244–260 和完整有效
BP03-001-R6；[CT215 三表](contract_foundation/R34_INITIAL_INSTALLATION_TRACE.md)仅作反查。

实现未发行的 adapter-private mandate／独立 expectation 闭合 Schema、有界
canonical JSON 编解码、实际 seed 字节 Digest 比较、显式观察时间的声明窗口
检查、每 writer 精确绑定及双 writer 同一 mandate 比较。绑定覆盖 installation、
state allocation、environment、两 owner 边界、Blueprint meaning、commissioning
authority／identity／verifier、初始 governed Veronica service actor、原 source／
material ownership/scope、policy/actions、recipients/representations、validity／
revocation、claim/idempotency/payload。缺维度不作 wildcard，不接受认证/current
成功旗标、自动补值或自推 namespace／actor 权限。

内容匹配只返回局部比较与固定未证事项，不构成授权 Decision、claim／seed
admission 或可消费 root。来源或当前性未知时没有授权成功分支；真实内容即使
将来经认证，也不能用本纯内容模块替代当界 source/current／治理／原披露。
expected 必须显式供给且不从 mandate 自建；测试合成 expectation 不证明独立供给。

## 实际可达范围、方案比较与 Non-goals

当前已核 r31 mapping 只消费预选原映射；r31 OAD local 只登记处置；临时
loopback provider 只验证机制，原运行已结束。未见真实 commissioning producer、
designation/delegation/material／合法获取或独立 current/custody 服务；核查仅限
仓库声明入口，不探测未知后台／凭据，不断言项目外不存在。本片可验证内容
mechanics，真实认证／初始化仍 blocked，不能以已验签或 token-active 自举权限。

| 方案 | 适用性与本片决定 |
|---|---|
| 已锁 jsonschema 4.26.0／rfc8785 0.1.4／CT01 有界 JSON 工具 | 复用 required、additionalProperties=false、无远端解析 Registry、重复键／资源／数值域及 JCS；只新增本片字段和关系校验，不重写 parser |
| Pydantic strict model | 可作严格模型，但需另增依赖／准入，仍要规范字节与独立来源校验；现有已锁工具覆盖本片，不引入 |
| JWT／签名 provider／新 custody 服务 | 验签机制不能供原 delegation/current，当前也无合法材料／服务选择；不为内容实现选 crypto／协议／拓扑 |
| 手写 JSON／canonicalizer／通用授权引擎 | 重复通用机制或扩大权威，不采用；仅写原文要求的有限精确关系 |

[JSON Schema](https://json-schema.org/understanding-json-schema/reference/object)、
[Pydantic strict mode](https://docs.pydantic.dev/latest/concepts/strict_mode/) 和
[RFC8785](https://www.rfc-editor.org/rfc/rfc8785)只作非权威技术比较；Veronica 意义
仍取完整 r34。复用原 CPython 3.13.16、已准入 wheels／lock、CT01 generic codec
与原 bootstrap 的字节检查，不引入 package／服务，不消费旧 r26/r31 领域语义。

不实现签名／凭据验证、真实 source/current、namespace admission、输入合法披露、
policy/seed 语义执行、durable claim/one-use、owner store/commit/closure/handoff/Audit
或生产服务。不新增 Kernel 类型/public Port，不迁旧机器锁，不修改 Blueprint、
接受记录、C1 四实质、CT215 既有追溯资产或原32 CSV。内容比较不执行226领域要求，
不关闭 C2/U2/C3–C7／Contract Gate／Application。未来 provider 必须另核原材料
及成熟机制，不能给本比较结果加一个 trusted Boolean 当作真实来源。

## 所有权与白名单

主会话唯一 writer，亲自负责设计、关键实现、整合及验收。两位未参与本片
设计写入者先据原目标／完整原文列正常、边界、失败预期，再只读复核精确
candidate Commit。沿用已核配置／既有可见性限制，不递归、不改 AGENTS／模型／
权限。七实质（输入说明与新组件六文件）审过后保持字节，其余六页只收尾
管理／导航，最后精确复核组合。只写以下13路径：

- `STATUS.md`
- `plans/README.md`
- `plans/CT216_COMMISSIONING_MANDATE_INPUT.md`
- `plans/contract_foundation/CT216_REVIEW.md`
- `plans/contract_foundation/COMMISSIONING_MANDATE_INPUT.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `spec/contract/source_inputs/commissioning_mandate/README.md`
- `spec/contract/source_inputs/commissioning_mandate/run.py`
- `spec/contract/source_inputs/commissioning_mandate/mandate.py`
- `spec/contract/source_inputs/commissioning_mandate/mandate.schema.json`
- `spec/contract/source_inputs/commissioning_mandate/source_binding.json`
- `spec/contract/source_inputs/commissioning_mandate/tests/test_mandate.py`

scratch 仅 `plans/contract_foundation/.checks/ct216-20261102/`；fixtures 全合成，
不写外部状态、开端口或启动服务。组件运行只读输入，不接收 locator 路径／
动态代码／URL 抓取，也无真实原 writer 调用链可在此接入。

## 验证、停止、Rollback 与剩余风险

核13实际路径、UTF-8/LF／无软链／本地链接／git diff/show --check；其余所有
tracked 字节保持，特别原32 CSV、C1／CT215、全部旧源码／锁／Blueprint。新
launcher 按独立固定五项预期验证同包 r34，前后验证原工具字节；独立无Git／
旧包源树只带新包17文件、新组件及必要 generic source/lock，工具制品另按原
准入字节供给，不借旧 Blueprint／Git／scratch 补架构。

测试实际编解码／比较：每必需字段缺失或错类型、未知字段／成功旗标、重复
键／非法Unicode／非canonical字节／资源预算；逐维与嵌套绑定串用、同identity
不同Digest、时间窗口错误／过期、seed字节变化、两writer不同mandate或只借
另一writer expectation。每个正常匹配仍保来源／当前性／治理等未证事项，
不得有授权成功或真实副作用；局部结果不能被误用为 truthy admission。比较
不存 mutable caller 字典，不因 caller 修改或同一payload重放恢复权限。

原文关键预期由原 requirements 和独立 expected fixture 推导，不从实现输出
反推；先核关键完整编解码／单故障链路再扩大测试。来源 proof、实际 clock、
claim/current 与业务 predicate 未验证必须明示，不用 schema pass 代替。
相关 component suite 在当前与独立导出执行；不重跑未影响的全部旧 suite/native。
双审必要 finding 关闭后提交推送，核 HEAD／upstream／实际远端／PR head 一致、
0/0 clean，结束自有命令／传输；PR 创建/更新及自动审查状态另核，人工合并。

上游 accepted/tuple／工具漂移、缺语义却需新权威、原输入循环、来源unknown
被提升授权、scope/白名单扩大、必要finding未闭或外部副作用不明即停受影响
写入；Scope／输入／验证实变先改计划。首次交付后最多两轮集中返修，不换
身份重置。Rollback 用新明确提交/独立切片，不改不可变包或共享历史，不清
用户工作。当前无偏差；真实独立供给仍缺，后继须另核来源认证、当前撤销和
claim 连续性后才谈实际初始化，不将本片 code 交付提升为真实平台能力。

## 首审前验证范围

当前树与独立27文件源导出（仅r34的17文件、新组件6文件、generic源码3文件
及原工具lock）各23项组件测试通过，含逐必需属性/错类型、每维双consumer
串用、实际seed、窗口、双writer、source/current旗标、命名空间未准入与非
truthy授权结果等子场景。每树27受测输入前后哈希同，原工具/完整r34接受
消费前后通过。独立原工具制品只读供给，无Git/旧Blueprint或旧domain语义。

错误source selection及缺实际AcceptanceRecord两份独立输入破坏均在运行
组件测试前拒绝，非只改内存期望值。13路径、1,010本地文件链接、编码/Git
及2,511其它tracked保护通过，原32CSV/C1/CT215/旧代码/Blueprint保持。
这是内容比较及工具/输入一致性证据，不是source认证、226领域要求或真实
初始化执行。当前精确实质双审待完成，不预报accepted、推送或PR结果。

## 实质独立审查与当前交付边界

两名未参与设计写入的审查者先据完整r34列正常/边界/失败预期，再审精确
candidate。P1/P2/P3与blocker/major/minor各0/0/0，无必要finding和集中返修。
权威路独立核原文/20维/真实供给边界/七实质/测试输入哈希，另复现同名子步
可作内容声明但不证明一用语义；后继custody原key/准入仍缺，不由此模块定义。
语义路亲自执行22项无写入定向测试及r34接受/原工具锁核验，通过；会创建
临时目录的第23项及无Git suite未独立重跑，只按主会话23+23的已有结果记录。
两路均结束命令，无tracked写入或外部操作；实际调用模型元数据不可见，不
声称跨模型复核。有效角色配置/实际只读活动已核，未见型号/档位反证。

七实质保持已审字节，其余六页只收尾状态/验证/导航，最终组合再只读复核。
原受测27输入、2511保护、原32CSV/C1/CT215/全部旧源码与Blueprint保持；
23+23及2输入破坏证据按未变输入复用，不重跑旧未影响suite/native。accepted
只指有限Repository/C3内容交付，无来源认证/独立current/合法披露/claim/种子
准入或真实安装证明，C2/U2/C3–C7/Gate/Application保持开放。后继先取得合法
原供给与独立current路径，再接明确owner边界，不能把比较结果改标trusted。
实际Git/PR同步另核、人工合并，不提前报告推送或平台成熟度。
