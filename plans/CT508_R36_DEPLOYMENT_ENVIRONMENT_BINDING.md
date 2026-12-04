# CT508 r36 部署资格与评估的环境绑定

`in_progress`（有限 C3）。执行基线在当前任务上下文锁定。

## 范围与权威

依据 accepted r36 member11 第 121–122、133–158、170–178、337–339 行，
member10 第 216–237 行及 member12 第 95–110 行。复用当前 r36 类型化环境声明、
SQLite 环境当前头、精确直接来源观察和 fixture 结果类型。旧 `environment_v1`
已有一致性谓词，但依赖旧版本 subject 和 evidence encoding。本片在当前 r36
声明与原 owner 边界上复用该谓词的语义。无新增依赖。

分别核对部署资格和评估执行的独立选定记录。部署绑定一份精确 BP05 环境及正式激活
集合。资格结果引用自身定义和部署证据。评估 Profile、Subject、执行观察需保同一
部署、环境和正式激活集合。Subject 声明本夹具唯一覆盖的执行，观察绑定该执行的
独立引用。部署资格与评估分别检查
本次选定的直接来源观察与本地环境 checkpoint。更换环境时，原记录只保留历史用途。

范围限于记录投影、合成证据与本地快照。正式结果验证、原来源认证、合法读、
真实部署与评估执行、正式激活集合成员闭包及显式测试义务的适用性仍开放。

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0491 | B5-W0444 | assessment-env | partial | 比较独立选定的部署与精确 BP05 声明。真实部署配置来源待证。 |
| O-05-0492 | B5-W0445 | assessment-env | partial | 核有界资格结果与自身部署环境、部署证据的同一性。正式定义、来源与实际裁决待验。 |
| O-05-0493 | B5-W0446 | assessment-env | partial | 核 Profile 的部署环境与激活集合。完整 Profile 内容及发行待验。 |
| O-05-0494 | B5-W0447 | assessment-env | partial | 核 Subject 的部署、Profile、环境与激活集合。正式主体闭包待验。 |
| O-05-0495 | B5-W0448 | assessment-env | partial | 核执行观察的同一绑定和覆盖，保留部署用途。现场执行、测量与持久证据待验。 |

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`，以及
`spec/contract/source_inputs/assessment_environment_r36/` 下的 `deployment.py`、
`restricted_test.py`、`test_deployment.py`、`README.md`。

Docker daemon 不可用，使用本机 CPython 3.9 和 3.13 默认模式。验证分阶段匹配、
环境与激活替换、主体错绑、测试证据重标、来源覆盖与撤回、过期及历史头拒绝。
核对五条原义务和工作映射、白名单、链接与 `git diff --check`。独立语义和结构审查
精确候选。输入漂移、越界、实质权威缺口或 P1/P2 未闭停止受影响验收。已提交变更
用新显式提交回滚。

## 验收

验证、偏差和剩余风险待候选审查后记录。全域 C2/C3 仍 `in_progress`。
