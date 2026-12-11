# r36 Gate 必需案例原子追溯

[accepted r36 member11 第 408–418 行](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/11_ARCHITECTURE_ACCEPTANCE.md#L408-L418)
由 [M11-U0109](traceability/r36_bp05_remaining_sources.csv) 对应到
[20 个原父](traceability/bp05_obligations.csv)与[当前工作](traceability/r36_bp05_remaining_work.csv)。
行内的局部验证均按各原切片证明范围使用。所有工作仍为 `open`，案例仍为 `not_executed`。

| 原文行 | 原父 | 工作 | 必需拒绝的输入或关系 | 当前证据与待验边界 |
|---:|---|---|---|---|
| 408 | O-05-0715 | B5-W0668 | 未知主体 kind 与已知的跨分支主体分别拒绝，先辨认类型再核内容。 | CT480 核 Contract 分支，CT497 核合成依赖锁分支。完整闭合分支集合及正式 resolver 待验。 |
| 408 | O-05-0716 | B5-W0669 | 只提供 Git identity 不能替代分支的不可变主体身份及内容。 | CT480 的有界主体比较依赖独立选择和实际成员字节。专门的 Git-only 拒绝与完整分支消费待验。 |
| 408–409 | O-05-0717 | B5-W0670 | 未识别的形状及另一分支的 Digest 都不能走任意 fallback。 | CT481 核合成成员内精确角色、引用和摘要，CT497 核一项类型化锁摘要。全分支 fallback 负例待验。 |
| 409 | O-05-0718 | B5-W0671 | 同 owner 下的竞争、分叉或多个候选 current head 不产生两个当前结果。 | CT496 核一个受控流的写竞争、截断和指针。真实来源及受保护 current 读取待验。 |
| 409 | O-05-0719 | B5-W0672 | 缺失或不可验证的指定 Result Authority 不能发行或消费正向结果。 | CT495 与 CT497 比较独立选定的当前 issuer 观察。真实身份、认证、许可和签发待验。 |
| 409–410 | O-05-0720 | B5-W0673 | 证据内容、摘要和外层封装同时改动也需要独立可信来源验证。 | CT488 核封装闭合，CT489 逐证据验证独立合成帧。目标环境的 producer、信任及原证据认证待验。 |
| 410 | O-05-0721 | B5-W0674 | 前置结果的精确主体与消费组合错配时，即使其它维度有效也不得继续。 | CT497 核一个依赖锁/Contract 组合，含重算另一 Contract 的合成锁。其它 Gate 组合和正式证据待验。 |
| 410 | O-05-0722 | B5-W0675 | 信任过期与当前撤回分别拒绝，历史验证保持历史作用域。 | CT484 核独立政策和信任窗口，CT485–CT486 核本地撤回与重读。目标密钥、证明和撤回待验。 |
| 411 | O-05-0723 | B5-W0676 | Assessment Environment 声明由不正确的原发行者提供时拒绝。 | CT151 的有界未认证接口定义原 owner 约束。精确 r36 已认证原发行和独立读取待验。 |
| 411 | O-05-0724 | B5-W0677 | 环境过时、撤回和当前性未知各独立阻止正向使用。 | 既有 Environment 接口有未认证 cut 与 gap。真实当前性、读权限和消费边界待验。 |
| 411–412 | O-05-0725 | B5-W0678 | 执行受限测试时重验 test admission 的同一精确 EnvironmentRevision。拒绝错配及用未来执行充当当前准入。 | 已有 Environment 输入接口区分两个阶段。匹配原 admission、实际测试执行环境及合法消费待验。 |
| 411–412 | O-05-0726 | B5-W0679 | DeploymentRevision 与其 qualification result、EvaluationProfile、EvaluationSubject 和 execution 都绑定同一精确部署 EnvironmentRevision。Evaluation 三者同时匹配正式激活集合。 | CT478 给出部署资格与 Evaluation 的追溯。独立环境观察、正式激活及实际 Evaluation 待验。 |
| 412–413 | O-05-0727 | B5-W0680 | 拒绝将测试执行或准入证据改标签作为部署证明。 | CT478 分开正式部署与就绪边界。真实环境、证据类别/producer、正式准入及部署负例待验。 |
| 413 | O-05-0728 | B5-W0681 | 任一该组合必需的分支缺席，都不能视为已证明不适用。 | CT493 核一个 Gate 的完整六类义务区域，适用范围更窄。完整必需分支和实际结果组合待验。 |
| 413–414 | O-05-0729 | B5-W0682 | 空扩展目标不豁免 Kernel。仍需精确有效空声明与 ExtensionFreezeGate 的普通结果。 | CT477 与 CT492 追溯前置和适用性。目标环境实际零成员结果及所有其它 Kernel 前置待验。 |
| 414–415 | O-05-0730 | B5-W0683 | 实现自选 not-applicable 无效，只接受独立 authority 在版本化规则下给出的正向排除。 | CT493 验一个必需 Gate 的适用性选择并阻断排除或未知时的正向路径。真实适用性主体、发布和正向排除验证待验。 |
| 415 | O-05-0731 | B5-W0684 | 删节表示不能把原必需失败变为 passed 或隐去需要消费的失败证明。 | CT491 复核一个投影保留的原处置及精确证明。真实合法保留、可读性和同版 Gate 消费待验。 |
| 415–416 | O-05-0732 | B5-W0685 | 删除的证明不能当作当前证明。按规则另行保留的最小证明须可验证并覆盖全部所需证据。 | CT491 核合成删除标记后的精确保留内容。真实删除、按政策允许的最小保留输出与消费待验。 |
| 416 | O-05-0733 | B5-W0686 | 正式激活集合过时或已撤销时，阻断消费当前正式组合所需的操作。 | CT477–CT478 追溯失效、正式激活与部署。真实激活版本、撤销和各实际消费者待验。 |
| 416 | O-05-0734 | B5-W0687 | 仅由 Contract、实现或仓库脚本定义的新增 Gate 不属于封闭 catalog。 | CT492 核来源权威，CT493 的合成定义只识别一个分支。正式 catalog 消费及扩展拒绝待验。 |

正向案例要求精确、完整、已认证且当前的证据链。只有同一绑定 subject 组合的全部必需义务和 typed 前置
都通过且证据有效时，本 Gate 才可取得 `passed`。确证违反为 `failed`，缺失、无效或含混证据为 `unresolved`。
其它 Gate、生命周期决定和批准分别由对应权威验收。上表 20 条拒绝和原文的正向边界依同一最终版本及实际证据验收。

[CT480–CT497 对应入口](R36_CONTRACT_ARTIFACT_GATE_TRACE.md) ·
[Environment 来源接口](SOURCE_INPUTS.md#已接受的接口基础) ·
[冻结和生产追溯](R36_KERNEL_FREEZE_TRACE.md)

[CT500](../CT500_R36_RESTRICTED_TEST_ENVIRONMENT.md) 核受限测试的环境版本、准入和授权观察。
本片覆盖合成执行前置，原案例继续按其正式验收要求执行。

[CT501](../CT501_R36_RESTRICTED_TEST_ENVIRONMENT_SOURCE.md) 在该执行入口继续核一组环境声明
的原 Contract 包来源切点及当次观察。范围映射至 B5-W0437 与 B5-W0442，原义务与案例状态以工作表为准。

[CT502](../CT502_R36_RESTRICTED_TEST_ADMISSION_ENVIRONMENT.md) 核精确 BP02 候选的签发前环境和来源输入。
合成执行同时要求同一准入的历史前置和当次观察，两阶段各自核绑定与时点。原案例待正式同版验收。
