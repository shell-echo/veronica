# CT318 r36 Scenario 条件有效期与逐次使用内容关系

## 状态、目标和输入

`accepted / r36-scenario-window-content`。Root 唯一 writer；开始前从干净
CT317 已发布交付锁定 execution baseline 于会话。此片显式依赖 CT317，不声称
main 已消费它；PR 以该前片分支为 base，最终合并仍由人工执行。

权威为 [完整 accepted r36 member10](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/10_KERNEL_WITNESS_AND_EVALUATION.md)
25–99、S8–12/S15–20 和同包有效 BP05-001-R2；完整输入选择和独立接受预期
沿用 [C1](contract_foundation/BLUEPRINT_INPUT_SCOPE.md) 与
[包外预期](contract_foundation/R36_BLUEPRINT_ACCEPTANCE.md)。已有完整包/60 ADR
strict accepted 证据没有输入变化，直接复用，不以之建立 Scenario 或时钟信任。

## Scope、候选比较和 Non-goals

原优先项是完整 r36 native Scenario/branch/coverage。旧 CT281/282 codec 锁 r34，
其 jsonschema/JCS 成熟工具和准入 runtime 当前不存在，不能换 pin 冒通过，
也不自写通用标准验证器或安装未知工具。保留该停止点与恢复要求，先编码可独立
验证的条件 window/time/phase 子关系；这是明确的调序，不宣称 native 闭包已完成。

比较现有 datetime/时间框架、旧 Scenario codec 与私有有限整数坐标关系：此片不
解析日历/JSON、定义时钟协议或选择真实时间源，无需新增通用时间框架。选择标准库
冻结 dataclass 和整数精确比较，复用 CT317 的完整 bytes/Ref/key/claim 校验。
整数仅是同一显式时间域内的私有合成坐标，不把 host wall clock 当 governed time。

编码独立完整预期与实际声明的精确 Scenario、profile 名称/摘要、时间域、是否要求
窗口和所声明窗口；窗口只约束自身 Scenario，不覆盖别的原 owner。每次使用独立绑定
consumer、occurrence、phase 和 time sample 身份；不从旧结果刷新或自行读取时钟。
新 assessment/execution/repetition/proof-consumption 与 historical-comparison、
in-flight observation/stop/cleanup/recovery 分开。过期或尚未开始阻止新正面使用，
required window/time 缺失保 unknown。端点包含性原规范未给，端点相等保 unresolved，
不捏造全局闭/开区间。optional 无窗口不强制附加时间前置；有窗口仍必须比较。
已知声明/时间绑定冲突不因其它输入缺失而隐藏。

所有成功比较始终 unresolved、无 source/read/use/runtime/Witness/Gate 准入。
不证明窗口从 native bytes 解析、profile 要求受权、时间真实/新鲜/独立、原 inputs
current 或实际历史读取许可。不给历史重写、自动取消/恢复、Kernel 豁免或别的 owner
override；无注册/store/current/revocation 事实。旧 schema/codec/fixtures/32CSV/C1/
Blueprint 不改，不标 S1–S20 或49架构 case 已执行，不形成正式 Contract 发行。

## 所有权与白名单

9 tracked 路径：STATUS.md、plans/README.md、本计划；contract_foundation 下
R36_SCENARIO_WINDOW.md、CT318_REVIEW.md、C2_C3_COMPLETION_PATH.md；
spec/contract/source_inputs/scenario_exact_selection/ 下 README.md、window.py、
tests/test_window.py。私有证据只在 .checks/ct318-20261117/。其它路径不写。

## 验证与独立审查

既有 host /usr/bin/python3 -I -S -B 仅运行 repository 标准库结构模型合成测试，
不用于 CT01、真实 Scenario、SDK/VM/服务/密码执行准入，不装包或下载。
从原规范推导新使用四阶段、历史/在途各阶段、内/外/端点/零宽、required/optional
与缺失输入、完整选择/每维 scope/use/time 替换、重放不刷新、未知与已知冲突并存、
不可变和严格类型/整数/文本预算。实际调用 CT317 关系，补跨组件调用拒绝覆盖；
未变 CT317 原29项测试和 strict accepted 证据复用，不重跑旧全 suite。
当前与精确五文件 no-Git 导出执行同一新 suite；核实际路径/链接、UTF8LF/AST/
白名单及 git diff --check。五文件为 selection.py、window.py、README.md 和两 test。

两名未参与实现者按原文推正常/边界/失败，再审精确 candidate Commit：分别语义与
边界双审；default/gpt-6-astra/high/fork_turns=none。只读，不写/联网/改 refs/
运行作者代码/再委派。请求值不证明后端，独立运行元数据不可见时如实说明。

## 停止、Rollback、偏差与剩余风险

输入/范围实质改变、并发 writer、必要 finding 未闭、新架构决定、真实依赖执行或
来源/运行准入误提升即停受影响写入。native 恢复需要独立核当前可复用的精确工具
供给及适用运行准入，再迁完整 r36 原生闭包，不能以本片私有声明当 native 证明。
只在验证/双审完成后提交、推送、建 PR，并核本地与实际远端一致；不代理合并。
Rollback 用新显式提交，不重写共享历史。清理自有无用途可再生产物，保必要证据。
完整 C2/C3、CT309/传递核查、source/current/合法读/独立信任、物理事务、OS/kernel/
资源硬界和运行/Gate 仍未闭；真实安装和执行关闭。调序原因已述，无隐式缩减目标。

## 当前检查结果

当前与五文件 no-Git 各28项新标准库合成测试通过；9路径/10本地链接目标、
UTF8LF/AST/白名单/Git 检查通过。未变原29项与完整 accepted 输入证据复用。
精确实质 candidate 独立语义/边界双审各 blocker/major/minor 与 P1/P2/P3=0/0/0，
无必要 finding。两人均直接读取作者 VALIDATION 和 noGit 运行收据，但只做独立
静态复核，没有运行代码或独立重现测试；未重新认证原 accepted/CT317 证据。
独立后端运行元数据不可见，不能以请求值证明型号。没有下载/安装或真实运行。
最终登记只同步已返回结论的 Markdown，不改已测代码；作者定向检查，复用实质
测试/审查，不因提交/推送再跑旧 suite。暂无交付后返修。
