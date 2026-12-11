# CT513 r36 Gate 适用性与当前规则

`accepted`（有限 C3）。核本次 Gate 定义、主体、用途、当前规则和原适用性权威。

## 范围与权威

以 accepted r36 member00 第 191–200 行和 member11 第 101–130、193–201、325–339、410–416 行为准。
复用 CT511 的 13 项定义目录、Contract 内容检查点和 CT486/CT489 的独立证明复核。
夹具比较 BP05 Gate Applicability Authority 的决定和独立规则来源的当前观察，核精确选择、
主体分支、相应 owner 及引用、用途、规则版本和观察时间。消费方是定义指定的 Result Authority，两份证明
覆盖各自的原记录并在消费时复核本地信任前置。
后冻结四项按 r36 固定用途，以夹具标签表示正式 Module 准入、部署资格和生产就绪。
Evaluation 只用于生产就绪。用途标签属于本夹具的编码。

目录内八个 Kernel freeze 前置始终要求 `required`，含零扩展目标。当前目录列出的
首基线排除只适用于 `predecessor-migration` 义务。本片缺少已选且可执行的 Gate 级
正向排除谓词，收到 `not-applicable` 时停在 `unresolved`。已认证的未知决定停止消费。
范围限于合成输入的验真与消费前置比较。主体分支的正式内容解析、真实原来源、合法读取、规则求值、资格内容、
结果签发及持久化由各自后继切片核验。

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0514 | B5-W0467 | gate-definitions | partial | 核精确定义、主体、用途、当次规则和适用性权威的证明。真实来源及完整求值待验。 |
| O-05-0515 | B5-W0468 | gate-definitions | partial | 拒错分支、未知、缺证和 Gate 级无依据排除，保留八前置。正向谓词与 ExtensionFreezeGate 的空声明验证待按各自范围验收。 |

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_GATE_DEFINITION_APPLICABILITY_TRACE.md`，及
`spec/contract/source_inputs/contract_subject_r36/` 下的 `gate_applicability.py`、
`test_gate_applicability.py`、`README.md`。

Docker daemon 不可用，使用本机 CPython 3.9 和 3.13 默认模式。核同一主体和用途、
当前规则、两份独立证明、原权威、八前置和条件排除、未知与历史重放。核原表映射、
白名单、链接和 `git diff --check`。独立语义和结构审查精确候选。
输入漂移、越界、实质权威缺口或 P1/P2 未闭时停止受影响验收。已提交变更用新提交回滚。

## 验收

CPython 3.9.6 和 3.13.16 默认模式各运行 10 项最终定向测试，均通过。
复用同源码的 143 项 Contract/Evidence Trust 回归与 122 项环境回归。
3.13.16 合计覆盖 275 项，3.9.6 通过 274 项并跳过 1 项既有 SQLite 日志模式用例。
环境偏差为 Docker daemon 不可用和该 SQLite 跳过。核两条原表映射、八条白名单路径、
新增文档链接及 `git diff --check`。

独立终审 P1/P2/P3 为语义 0/0/1、结构 0/0/0。初审复现了错来源主体和错后冻结用途
可借两份有效夹具证明进入比较。修复后，两路均独立预验变体的两份证明，再确认 13 个
Gate 的错 owner 和四个后冻结 Gate 的错用途均被入口拒绝。八前置和零目标 Gate 要求通过复核。

P3 为原规则来源的唯一当前性。同规则、同观察版本和同一时点的 `current` 与 `revoked`
内容可分别有有效夹具证明。单独收到 `current` 可复验，单独收到 `revoked` 会停止。
真实源的唯一当前记录和同版本冲突阻断待接入原权威后验证。

两条原工作仍为 `open`，原案例仍为 `not_executed`。全域 C2/C3 仍 `in_progress`。
后继从 B5-W0469 核 GateResult 的精确定义、主体和适用性绑定。
