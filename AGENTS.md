# Veronica 项目协作规则

## 适用范围

本文件适用于整个仓库。子目录可以通过自己的 `AGENTS.md` 增加更严格的规则，但不能降低根规则。

所有修改只发生在当前 Veronica 仓库。外部项目和既有资料只能作为非权威、只读设计参考，不得成为 Veronica 的架构来源、契约事实或成熟度依据。

## Repository ProjectControl 权威域

`AGENTS.md` 是独立于 Veronica Blueprint、Contract 和 Application 的仓库协作规则。仓库所有者负责授权本地提交与外部操作；Git 只作为 Repository project-management、history 与 provenance 工具，不是 Veronica 项目含义、架构或内容权威。tracked 项目文档不复制可由 Git 重建的提交链、Parent、候选/closeout、任务身份、命令流水或历史状态。

当前 tracked 内容必须自包含：移除 `.git` 和 Git object database 后，读者仍能理解并继续当前项目含义、架构输入、当前状态、开放风险和后继计划。Git history/provenance 的丢失只影响历史追溯、差异定位与回滚便利性，不得使任何唯一的当前项目含义、权威输入、状态或计划随之丢失。

Repository ProjectControl 只管理当前计划、修改范围、验证结果、审查结论和当前状态，不定义 Veronica 领域事实。仓库不要求专用校验脚本、全量内容 Manifest、ProjectControl Gate/Evidence Schema 或多段控制 Revision。标准 Git 检查、变更相关测试和按风险审查是默认验证方式；这些记录不能转换为 Blueprint 冻结、Contract 通过、平台 Gate/Evidence 或生产成熟度。

精确 Commit 只在执行中的 writer/reviewer 任务、标准 Git 检查和必要的漂移、回滚、审查争议或事故调查中临时用于 Repository project management，不回填长期指导文档或成为内容输入。开始实际修改时，writer 从未漂移的当前 HEAD 临时锁定 execution baseline 于可见任务上下文；独立 reviewer 仍接收精确 candidate Commit。

## 必读顺序

1. 根 `AGENTS.md`。
2. `STATUS.md`。
3. `plans/README.md` 与当前切片计划。
4. 当前计划明确列出的项目级或对应层权威输入，以及适用的更严格子目录 `AGENTS.md`。

默认启动只检查当前 branch/HEAD、working/staged/untracked、当前状态、当前计划和计划声明的适用权威输入。不要默认读取全部历史计划或所有无关文档；历史仅在漂移、回滚、审查争议或事故调查时按需查询。

## 文档职责

- `README.md`：长期稳定的项目介绍、总体架构和边界。
- `STATUS.md`：当前已证明状态和未关闭风险，不替代 GateResult 或 EvidenceBundle。
- `docs/README.md`：项目文档索引与权威等级说明。
- `docs/TERMINOLOGY.md`：项目级规范命名与最低语义边界，不替代 Blueprint 或 Contract。
- `docs/ROADMAP.md`：阶段顺序与阶段边界，不可直接作为实施任务。
- `docs/REFERENCES.md`：候选依赖、参考项目和协议入口，不形成选型或兼容承诺。
- `plans/`：唯一可派发的实施切片计划索引和当前执行记录。
- `spec/blueprint/`：未来架构、领域边界、决策和验收标准的 canonical 根路径。
- `spec/contract/`：未来机器可执行契约、Fixture、ContractManifest 和 ConformanceSuite 的 canonical 根路径；目录位置不形成 Contract authority 或 GateResult。
- Application：独立成熟度阶段、GateSubject 和实现交付概念。仓库根是未来实现 workspace；不规定固定 `application/` 目录，语言原生源码目录只由后继 AP00 在锁定上游输入后决定。
- `modules/`：后续独立构建、治理和准入的可选 Module 生命周期资产。

根 `AGENTS.md`、`README.md`、`STATUS.md` 保持在仓库根；`plans/`、`spec/` 和 `modules/` 保持顶层生命周期资产。目录位置不决定权威性；所有资产继续遵守 Blueprint -> Contract -> Application 的权威顺序。

## 变更控制

- Blueprint 决定架构与领域边界；Contract 只把精确 accepted Blueprint 授权的语义变成机器可执行定义；Application 只消费锁定且通过适用验收的上游输入。后继阶段不得反向定义或修补前序权威。
- 平台 Gate 的顺序、输入、证据、Decision、分类集合及扩展生命周期只能由未来 accepted Blueprint、Contract 与适用 Gate 定义。Repository 计划只能记录待决问题、owner 和验收要求。
- 修改 Blueprint、Contract、Application 或 `modules/` 前，必须先在 `plans/README.md` 索引独立切片计划。
- 计划至少包含 Scope、Non-goals、适用权威输入、状态/阶段、所有权边界、验证、停止条件、Rollback、偏差和剩余风险。平台 Gate/Evidence 只能按对应 Contract 使用。
- `planned` 表示上游输入、范围或验证尚未就绪；`ready` 表示可派发输入和验证已完整；`in_progress` 表示写入已开始；`blocked` 表示命中停止条件；`accepted` 表示交付已提交且验证、必要审查、偏差和剩余风险已记录。
- 开始写入前确认当前 branch/HEAD、三棵树、当前状态、计划输入和所有权边界，并在任务上下文临时锁定 execution baseline。实际变更只能落入白名单；同一所有权边界同时只允许一个 writer。
- 验证至少包含 `git diff --check`、实际路径核对和变更相关测试或文档检查。跨领域、共享契约、安全、可靠性或不可逆变更需要未参与修改者审查精确 candidate Commit；低风险维护可以记录提交者自检。
- 输入、Scope、Non-goals、验证或停止条件实质变化时立即停止，先更新计划再继续；旧验证结果不得覆盖新输入。
- 命中停止条件时保留可审查 diff，记录原因和恢复条件。回滚已提交或已被下游消费的变更使用新的显式 Commit 或已索引切片，不重写共享历史。
- 权威缺口、依赖锁漂移、必要审查未关闭、适用平台前置验收失败、证据无效、外部副作用未收敛或当前状态不可证明时，停止受影响的后继写入。
- `README.md`、`docs/ROADMAP.md` 或计划文字不能反向定义 Contract，也不能把目标提升为已实现事实。

## 成熟度

Blueprint Candidate、Contract artifact validation、Application dependency lock、Application component baseline、platform integration、extension qualification、reliability、security、compatibility evolution、kernel freeze、场景/产品 evaluation、module admission、deployment qualification、production readiness 和 production approval 是不可互相替代的层级。

各层正式名称、顺序、输入、证据、通过条件、Decision 与兼容承诺只能由未来 accepted Blueprint 和 Contract 定义并由适用 Gate 验收。低层文档、Schema、单次调用、组件测试、参考项目能力或 Repository review 不能提升为更高层结论。输入漂移、未决副作用、失效证据或未关闭 finding 会停止受影响的后继成熟度声明。

## 外部依赖与协议

- 优先复用适用且成熟的框架能力，不重复实现通用机制。
- 具体实施或技术选型前，必须围绕当前问题比较适用的成熟候选方案与自定义方案；只有候选方案无法满足已明确的功能、权威、安全、兼容、运维或升级/退出要求时，才可提出自定义设计，并记录缺口、取舍、Adapter 边界和验证方式。
- 引入 package、源码、镜像、服务或 SDK 前，必须锁定版本并完成许可证、来源、安全、升级和供应链审查。
- 框架私有对象不得直接成为平台事实、Application-facing Contract 或公共扩展兼容承诺；只有 accepted Blueprint/Contract 明确规定的归一化边界可以进入平台语义。
- 协议规范 Revision、SDK Revision 与实现 Revision 分别锁定；Client、Server、Adapter、Importer、Renderer、Payload Mapping 和带作用域的网关角色分别治理。

## Git 与外部操作

- 保留用户已有修改，不覆盖无关工作。
- 本地提交需要仓库所有者明确授权；提交不代表允许 push。
- 未经明确授权，不执行 push、PR、部署、生产写入或外部发布。
