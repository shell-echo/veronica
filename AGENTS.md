# Veronica 项目协作规则

## 适用范围

本文件适用于整个仓库。子目录可以通过自己的 `AGENTS.md` 增加更严格的规则，但不能降低根规则。

所有修改只发生在当前 Veronica 仓库。外部项目和既有资料只能作为非权威、只读的设计参考，不得成为 Veronica 的架构来源、契约事实或成熟度依据。

## Repository ProjectControl 权威域

`AGENTS.md` 是独立于 Veronica Blueprint、Contract 和 Application 的仓库协作规则。仓库所有者负责授权本地提交与外部操作；Git Commit 负责保存不可变历史。Repository ProjectControl 只管理计划、修改范围、验证记录、审查结论和当前状态，不定义 Veronica 领域事实。

仓库不要求仓库专用校验脚本、全量内容 Manifest、ProjectControl Gate/Evidence Schema 或多段控制 Revision。每个实施切片使用标准 Git 命令、与变更相关的测试或文档检查，并在计划中记录实际结果、偏差和剩余风险。跨领域、共享契约、安全、可靠性或不可逆变更需要独立审查；低风险文档维护可以由提交者自检。

PC00 和 ReadinessRevision `35f243fab01fb25120e62d08102987ee16398290` 是历史 Bootstrap 记录，不是当前流程模板。PC01 之后的仓库验证记录不能转换成平台 Gate 结果、Blueprint 冻结、Contract 通过或生产成熟度。任何平台 Gate、Evidence、Decision、Profile、生命周期或资格语义只属于未来 accepted Blueprint 与 Contract 的权威域；根 `AGENTS.md` 不定义或补全这些领域语义。

## 必读顺序

1. `AGENTS.md`
2. `README.md`
3. `docs/README.md`
4. `docs/TERMINOLOGY.md`
5. `docs/ROADMAP.md`
6. `STATUS.md`
7. `docs/REFERENCES.md`
8. `plans/README.md` 及当前切片计划
9. 对应层的 `AGENTS.md`、权威文档、ContractManifest、ModuleManifest、EvidenceManifest、适用 Gate 和 EvidenceBundle

## 文档职责

- `AGENTS.md`：仓库协作规则，独立于 Veronica Blueprint、Contract 和 Application。
- `README.md`：长期稳定的项目介绍、总体架构和边界。
- `STATUS.md`：当前已证明状态，不替代 GateResult 或 EvidenceBundle。
- `docs/README.md`：文档索引与权威等级说明，不定义领域事实或成熟度。
- `docs/TERMINOLOGY.md`：项目级规范命名与最低语义边界，不替代 Blueprint 或 Contract。
- `docs/ROADMAP.md`：阶段顺序与阶段边界，不可直接作为实施任务。
- `docs/REFERENCES.md`：候选依赖、参考项目和协议入口，不形成选型或兼容承诺。
- `plans/`：唯一可派发的实施切片计划索引与执行记录。
- `spec/blueprint/`：未来架构、领域边界、决策和验收标准的 canonical 根路径。
- `spec/contract/`：未来机器可执行契约、Fixture、ContractManifest 和 ConformanceSuite 的 canonical 根路径；目录位置本身不形成 Contract authority 或 GateResult。
- Application：独立成熟度阶段、GateSubject 和实现交付概念。仓库根是未来实现 workspace；不规定固定 `application/` 物理目录，语言原生源码目录只能由后继 AP00 在锁定上游架构、契约、Gate 和技术栈输入后决定，ApplicationDependencyLock 不决定物理目录。
- `modules/`：后续独立构建、治理和准入的可选 Module 生命周期资产。

根 `AGENTS.md`、`README.md`、`STATUS.md` 保持在仓库根目录；`plans/`、`spec/` 和 `modules/` 保持顶层生命周期资产，不移入 `docs/`。项目说明继续位于 `docs/`。目录位置不决定权威性；每份文档或资产只能承担上述职责，并继续遵守 Blueprint -> Contract -> Application 的权威顺序。Application 没有同名固定顶层目录，不改变其独立阶段、GateSubject、实现交付责任或任何成熟度 Gate。

## 变更控制

- 权威顺序固定为 Blueprint -> Contract -> Application：Blueprint 决定架构与领域边界，Contract 只把精确 accepted Blueprint 授权的语义变成机器可执行定义，Application 只消费锁定且已通过适用验收的上游输入。后继阶段不得反向定义或修补前序权威。
- 平台 Gate 的精确顺序、输入、证据、Decision、分类集合，以及 Module、Skill、Provider、Port/Profile 的生命周期、测试准入、正式准入和运行资格链，必须遵守未来 accepted Blueprint、Contract 与适用 Gate。Repository ProjectControl 计划只能记录待决问题、所有权和验收要求；根 `AGENTS.md` 不复制平台领域状态机，也不授予任何平台资格。
- 修改 Blueprint、Contract、Application 或 `modules/` 前，必须先在 `plans/README.md` 索引独立切片计划。
- 切片计划必须包含 Scope、Non-goals、权威输入或基线 Commit、阶段、所有权边界、验证、停止条件、Rollback 和剩余风险。平台 Gate 或 Evidence 只能按对应 Contract 使用，不能由仓库验证记录替代。
- `planned` 表示输入尚未补齐；`ready` 表示输入、范围和验证命令可执行；`in_progress` 表示修改已经开始；`blocked` 表示命中停止条件；`accepted` 表示交付 Commit、验证结果、必要审查、偏差和剩余风险均已记录。状态变化可以与实际变更放在同一提交中，不强制为每个状态创建独立控制 Commit。
- `readiness source commit` 与 `execution baseline commit` 是普通 Repository ProjectControl 文字字段且不可互换：前者只指向支撑 readiness 判断的已审查 closeout，后者只在计划真正 `ready -> in_progress` 时根据当时未漂移的 HEAD 锁定，并用于该切片完整 committed/working/staged/untracked 范围验证。readiness source 不得替代 execution baseline；尚未形成的 closeout Commit 不得预写 hash 或通过自引用成为任一字段。
- 开始修改前必须确认基线 Commit、工作树状态和计划所有权边界。实际变更只能落入计划白名单；同一所有权边界同时只允许一个写任务。
- 验证至少包含 `git diff --check`、实际路径核对和与改动相关的测试或文档检查。高风险或跨边界切片必须由未参与修改的审查者检查精确 Commit；低风险维护可以记录提交者自检。
- 输入、Scope、Non-goals、验证或停止条件发生实质变化时立即停止，更新计划并重新确认状态；不得用旧验证结果覆盖新输入。
- 命中停止条件时保留可审查 diff，记录原因和恢复条件。回滚已提交或已被下游消费的变更必须使用新的显式 Commit 或已索引切片，不重写共享历史。
- 发现权威缺口、基线或依赖锁漂移、必要审查存在未关闭发现、适用平台前置验收未通过或证据无效、外部副作用仍为 pending/unknown 或无法证明已经收敛时，停止受影响的后继写入。仓库状态与平台结果不能互相替代。
- `README.md`、`docs/ROADMAP.md` 或计划文字不能反向定义 Contract，也不能把目标描述提升为已实现事实。

## 成熟度

Blueprint Candidate、Contract artifact validation、Application dependency lock、Application component baseline、platform integration、extension qualification、reliability、security、compatibility evolution、kernel freeze、场景/产品 evaluation、module admission、deployment qualification、production readiness 和 production approval 是不可互相替代的成熟度层级。低层文档、Schema、单次调用、组件测试、参考项目能力或 Repository review 都不能提升为更高层结论。

各层的正式名称、顺序、前置输入、证据结构、通过条件、Decision 与兼容承诺只能由未来 accepted Blueprint 和 Contract 定义并由适用 Gate 验收；根 `AGENTS.md` 不枚举精确算法。任何通过结论只有具备 Contract 要求的有效证据才可被下游消费，且只覆盖其列明范围。

Kernel 语义、Contract 可执行性、Application 组件与集成、扩展可替换性、可靠性、安全、兼容性、场景质量、Module 资格、环境资格和生产批准必须分别举证。任一输入漂移、未决副作用、失效证据或未关闭审查 finding 都使受影响的后继成熟度声明停止。

## 外部依赖与协议

- 优先复用适用且成熟的框架能力，不重复实现已有的通用机制。
- 引入 package、源码、镜像、服务或 SDK 前，必须锁定版本并完成许可证、来源、安全、升级和供应链审查。
- 框架私有对象不得直接成为平台事实、Application-facing Contract 或公共扩展兼容承诺；只有未来 accepted Blueprint 与 Contract 明确规定的受治理归一化边界可以进入平台语义。
- 协议规范 Revision、SDK Revision 与实现 Revision 分别锁定；Client、Server、Adapter、Importer、Renderer、Payload Mapping 和带作用域的网关角色分别治理。

## Git 与外部操作

- 保留用户已有修改，不覆盖无关工作。
- 本地提交需要用户明确授权；提交不代表允许 push。
- 未经明确授权，不执行 push、PR、部署、生产写入或外部发布。
