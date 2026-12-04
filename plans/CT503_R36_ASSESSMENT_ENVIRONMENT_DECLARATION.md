# CT503 r36 环境声明字段与已声明来源闭包

`accepted`（有限 C3）。覆盖完整声明候选和该声明列出的所有直接来源切点。

## 范围与权威

依据 accepted r36 member11 第 114–150 行及 ADR-BP05-002-R1。沿用 CT152 的逐字段类型、
显式缺口、已声明直接来源派生及闭包规则，在 r36 中编码完整声明候选，保留五种已选来源
的原 owner 和版本绑定。未选具体编码的候选引用保留其版本或追加观察身份。
支撑来源由字段内的值引用和支撑引用派生。每项精确来源必须有独立切点条目，核缺失、多余、重复和冲突。
同一来源已知切点与未决切点可同时保留，每个切点分别记录编码和引用缺口。
所选声明的精确引用绑定完整内容。配置、激活的适用性尚无已选输入时保留缺口。

实际签发、原事实语义与合法认证读取、切点真实性、全部应有及传递来源、
环境 current 与 CT502/后继消费者的多来源复核按对应切片验收。结果范围为声明候选比较。

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0447 | B5-W0400 | assessment-env | partial | 保留 Contract 原来源引用和切点。 |
| O-05-0448 | B5-W0401 | assessment-env | partial | 保留依赖锁原来源引用和切点。 |
| O-05-0449 | B5-W0402 | assessment-env | partial | 保留组件基线原来源引用和切点。 |
| O-05-0450 | B5-W0403 | assessment-env | partial | 保留平台集成原来源引用和切点。 |
| O-05-0451 | B5-W0404 | assessment-env | partial | 保留部署配置原来源引用和切点。 |
| O-05-0452 | B5-W0405 | assessment-env | partial | BP02 原来源候选保留在闭包，具体事实类型和权威验证待接。 |
| O-05-0453 | B5-W0406 | assessment-env | partial | BP03 原来源候选保留在闭包，具体事实类型和权威验证待接。 |
| O-05-0454 | B5-W0407 | assessment-env | partial | BP04 原来源候选保留在闭包，具体事实类型和权威验证待接。 |
| O-05-0455 | B5-W0408 | assessment-env | partial | 核 BP05 类型、原 owner 和精确版本身份。 |
| O-05-0456 | B5-W0409 | assessment-env | partial | 核完整声明内容摘要。 |
| O-05-0457 | B5-W0410 | assessment-env | partial | 摘要绑定声明用途。 |
| O-05-0458 | B5-W0411 | assessment-env | partial | 摘要绑定声明作用域及 lineage。 |
| O-05-0459 | B5-W0412 | assessment-env | partial | 核平台版本组及支撑引用。 |
| O-05-0460 | B5-W0413 | assessment-env | partial | 核工具链版本组及支撑引用。 |
| O-05-0461 | B5-W0414 | assessment-env | partial | 分别核构建和依赖版本组及支撑引用。 |
| O-05-0462 | B5-W0415 | assessment-env | partial | 核组件版本组及支撑引用。 |
| O-05-0463 | B5-W0416 | assessment-env | partial | 分别保留配置和激活引用，未决按显式缺口。 |
| O-05-0464 | B5-W0417 | assessment-env | partial | 核隔离政策引用。 |
| O-05-0465 | B5-W0418 | assessment-env | partial | 核网络政策引用。 |
| O-05-0466 | B5-W0419 | assessment-env | partial | 核文件政策引用。 |
| O-05-0467 | B5-W0420 | assessment-env | partial | 核数据政策引用。 |
| O-05-0468 | B5-W0421 | assessment-env | partial | 分别核资源限制及资源类别引用。 |
| O-05-0469 | B5-W0422 | assessment-env | partial | 核拓扑描述及支撑引用。 |
| O-05-0470 | B5-W0423 | assessment-env | partial | 核故障域描述及支撑引用。 |
| O-05-0471 | B5-W0424 | assessment-env | partial | 分别核时钟与观察接口引用。 |
| O-05-0472 | B5-W0425 | assessment-env | partial | 核运维责任主体及支撑引用。 |
| O-05-0473 | B5-W0426 | assessment-env | partial | 核有效时间范围及支撑引用。 |
| O-05-0474 | B5-W0427 | assessment-env | partial | 闭合每个已声明直接来源及其原切点。 |
| O-05-0475 | B5-W0428 | assessment-env | partial | 要求全部字段组出现，未知显式保留。 |
| O-05-0476 | B5-W0429 | assessment-env | partial | 使用受保护引用表示，拒非结构化内容填入引用字段。 |

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`，以及
`spec/contract/source_inputs/assessment_environment_r36/` 的 `declaration.py`、`test_declaration.py` 与 `README.md`。

本机两版 CPython 按默认模式运行新增声明及既有受限测试比较。
复核十九组字段、显式缺口、已知来源错 owner、未选追加引用、同身份冲突、缺漏切点、序列、
摘要变化、有效性与正向闭包。核原义务、work、disposition 对齐和实际路径，运行 `git diff --check`。
精确候选独立语义和结构审查。改动越界、基线漂移、出现新的权威缺口或 P1/P2 未闭时停受影响验收。
已提交变更用新显式提交回滚。

## 验收

CPython 3.9.6 和 3.13.16 默认模式各通过 52 项，含 12 项声明候选、25 项受限测试和
15 项 Evidence Trust 回归。逐行核 30 项原义务、work、disposition、七条白名单路径、五处链接及 `git diff --check`。
首审 P2 已关闭。同一来源的已知切点与缺编码或缺引用的切点可共存。旧摘要被拒，重新封装后仍报告显式缺口。

独立终审语义 P1/P2/P3 为 0/0/0，结构为 0/0/1。P3 涉及另外四种已选来源的错误 owner 或缺版本，
以及同类型合法字段变更的持久摘要断言。独立补测确认五种来源的十个变体被拒，十九组字段的合法改写均使原摘要失效。
偏差为无。原工作为 `open`，原案例为 `not_executed`，全域 C2/C3 仍在进行。
