# r36 Scenario 条件有效期与逐次使用内容关系

[CT318](../CT318_R36_SCENARIO_WINDOW.md)在 CT317 的精确内容比较之后，新增
[window.py](../../spec/contract/source_inputs/scenario_exact_selection/window.py)。
它是有限、私有、未发行的 C3 内容子关系，不是可信时间、完整 Scenario/use 或准入。
显式依赖 CT317 交付；前片未并入 main 不等于 main 已消费，PR 保独立依赖关系。

## 原规范到编码

完整 [r36 member10](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/10_KERNEL_WITNESS_AND_EVALUATION.md)
51–61、64–99 与同包有效 BP05-001-R2 为含义来源；C1 与独立接受预期不变。

| 原规范的有限子关系 | 编码与预期 | 仍未证明 |
|---|---|---|
| :25–38、51–53，S3/S5/S8 | 先实际调用 CT317 检查 whole bytes/full Ref/key/给定 claim；再精确比较独立 design 的 Scenario/profile 名称与摘要/time-domain/window-required/窗口 | native profile 及窗口是否真的属于这些 bytes、原源、真实发行/持久 claim |
| :51–57，S8–10 | 新 assessment/execution/repetition/proof-consumption 各自绑定 consumer/occurrence/phase/sample；同域坐标严格内区间仅得 claimed inside；外区间阻止新正面使用；缺必需窗口/已声明窗口的时间保持 unknown | governed time 原源/真实性/新鲜性及 actual-boundary 的所有独立 current inputs |
| :51–61 | optional 无窗口不造额外时间条件；有窗口即使 optional 仍比较；端点包含性未知，等于端点保持 unresolved；零宽不假造有效点 | 后继所选受权 Contract profile 的精确端点/时间语义 |
| :58–61，S9/S17/S19 | 实际窗口/是否要求/所属版本或 profile 不同于独立预期即拒绝；Kernel obligation 不豁免、其它 owner 限制不覆盖 | 可信 profile 需求、原 native window 不可变和其它 owner 的实际 predicate |
| :89–99，S12/S16 | historical comparison、在途观察/stop/cleanup/recovery 不套新使用的窗口 block；输出仍需 original domain controls；无历史改写/自动取消/恢复 | 它们各自真正的当前合法读取/停止/清理/恢复关系，不由本片授权 |
| :64–99，S10/S15/S20 | 不读取时钟或借旧结果刷新；sample 只为计划身份，不要求未来 execution/result；相同输入重放无新权限，未知不掩盖已知绑定冲突 | 独立获取和验证、合法读、实际时间与全部执行/Gate 前置 |

以上仅为局部合成内容测试；S1–S20 与49架构 case 均未由此标 executed。
输出的 `new_use_window_block` 只报告当前选定新使用的声明窗口阻断：非新使用为
`None`，不适用该判断；`False` 从不代表可以使用。所有输出固定 unresolved，
七项 source/current/read/use/execution/Witness/Gate flags 仍 false。

## 私有输入与可信边界

`Scope` 绑定完整 Scenario Ref、私有 profile 名称/摘要和时间域；不是新 canonical
profile Ref 或公共 wire。`Design` 声明窗口是否需要以及可选 `Window`；`Window`
只绑定设计 scope，不使发行阶段等待未来 consumer 或 execution 结果。
`Use` 独立绑定设计 scope、consumer、occurrence、phase、sample，都是计划/选择
身份，不是假造已发生事实。`TimeClaim` 绑定完整该 Use 及有限 signed-64 整数。
整数仅为选定同一域内的合成坐标，不是 Unix 时间或真实时钟；无隐含转换、取整、
时区、系统时间、网络获取或可信 Boolean 参数。所有值严格检查类型/文本/摘要，
不可变；非所属窗口、倒序窗口、不同消费者/阶段/样本、别的版本皆拒绝。

完整 bytes 可仍是 `abc`；窗口和 profile 是另外提供并匹配的声明，此片没有解析它们
来自 native bytes，也不能证明独立预期真独立。profile 的要求不是 caller Boolean
即可建立的权威；时间比较不是 tick 自证可信。结果明确保留这三条未证关系以及
CT317 的所有未证，不隐藏缺 claim。freshness 不能从 sample 名称或精确相等推导；
即使同一 occurrence 再次传相同时间，也仍 unresolved，没有新正面使用准入。

真实输入必须由后继成熟验证入口绑定 source/role/profile/time 与 native closure；
运行和 OS 隔离前置未闭时不得调用真实受保护服务。原 owner/current/Handling/
final OAD/披露/actual consumer 同样需要真实规范编码，不能只因本片 flags false
就永远停留在未证清单。本片不创造 Scenario current/revocation/time authority。

## 验证和后继

当前和五文件无 Git 导出各28项新标准库合成测试通过；9路径/10本地链接目标、
UTF8LF/AST/Git 检查与精确实质独立双审各0/0/0通过，
最终结果登记于 [审查记录](CT318_REVIEW.md)。未变的 CT317 原29项和完整 accepted
r36/60 ADR/固定独立 tuple 验证证据复用；没有重跑旧 suite 或使用缺失 CT01 工具。

完整 r36 native Scenario/branch/coverage 仍为首要恢复项；需要当前可复用的精确
jsonschema/JCS 工具闭包、runtime 与适用执行准入，不能把旧 r34 pin 更换冒通过。
之后要接实际 source/可信角色/验证机制、普通合法读/原 current/actual-use，及
注册原子 claim/idempotency/publication/audit/recovery。全域 C2/C3、CT309 与传递
核查仍按原退出条件，安装和真实执行继续关闭。
