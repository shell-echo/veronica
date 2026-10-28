# TF00 F3B2 successor consumption ordering correction

## 状态

`accepted`。这是 `TF00-F3B2S` 的 distinct ProjectControl correction successor。
首轮 consumption plan 的独立 review 发现 `0 blocker / 1 major / 0 minor`：
`DEV_SERVER_OBSERVATION.json` 被写成必须在 post-run closeout 之后才发布，但 closeout
又必须审查该 observation，形成不可满足的顺序循环。首轮 candidate 保持 immutable
rejected history，不原位修改；本 correction 只修正 publication 与 post-run closeout
的先后顺序。本 correction candidate 已通过未参与修改者的独立
`0 blocker / 0 major / 0 minor` review。

## 修正目标

把以下可执行顺序写成唯一语义：

1. technical-candidate review 阶段 `DEV_SERVER_OBSERVATION.json` 必须缺失；
2. owner 授权的一次 bounded F3B2 smoke 完成 readiness、teardown、process/listener/
   SQLite/socket/root/global-state cleanup，且 final verifier 通过；
3. reviewed runner 在目标不存在时以 exclusive atomic publication 创建
   `DEV_SERVER_OBSERVATION.json`；
4. observation 创建后，由未参与 technical writer 的 reviewer 审查 exact observation、
   所有 digest binding、lifecycle facts 与 cleanup proof，形成 post-run closeout；
5. 只有 post-run closeout 为 `0 blocker / 0 major / 0 minor` 时，新的 F3B2 successor
   verifier 才能消费该 observation；否则 F3B2 保持 `blocked`，不得 retry 或派发 F3B3。

该 correction 不改变 observation schema、r4 provenance/digest、technical allowlist、
smoke envelope 或任何运行授权。

## Scope

1. 在本 distinct correction 中重述并 supersede `TF00_F3B2_SUCCESSOR_CONSUMPTION.md` 的
   observation publication、post-run closeout 和 consumption gate 顺序，使后继消费只采用
   这一一致语义：publication 在完整 smoke/cleanup/final verification 之后、post-run
   closeout 之前；消费在 closeout 通过之后。首轮 plan 文件保持 immutable rejected history。
2. 保持未来 technical namespace 和 exact allowlist 不变：
   `feasibility/tf00/f3b2_successor_r1/` 及其 README、execution lock、runner、verifier、
   synthetic tests 和成功运行后生成的 `DEV_SERVER_OBSERVATION.json`。
3. 保持 r4 successor input 的显式 digest-bound binding：r4 helper、failure-phase
   contract、runtime lock、verifier、tests、artifact lock、observation digest、accepted
   r24 tuple、版本事实和 cleanup proof 均必须重算和比较；不得以 closeout 顺序修正替代
   完整性验证。
4. 将首轮 finding、停止条件和恢复前提记录在本 correction、`plans/README.md`、
   `STATUS.md` 与 TF00 主计划中；这些文件是本 correction 的 ProjectControl writer
   allowlist。

## Non-goals

- 不修改首轮 consumption plan、legacy F3B2、legacy F3B1、r4 successor、F3A artifact
  lock、accepted r24 或任何 Blueprint/Contract/Application/Module 输入；首轮 plan 保持
  immutable rejected history。
- 不创建或修改 `feasibility/tf00/f3b2_successor_r1/` technical files，不下载 artifact、
  访问网络、创建 scratch、启动 service/worker/workflow、运行 smoke/T2/T3、生成 observation、
  disposition/report 或派发 F3B3。
- 不改变任何 digest、identity、schema、phase semantics、URL、version、host、deadline、
  resource、retry、cache、credential、SQLite、listener 或 service flags。
- 不把 observation publication 或 post-run closeout 提升为 feasibility disposition、
  technology selection、Gate/Evidence、兼容承诺或 BP05 输入。

## 适用输入

- 根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、TF00 主计划、首轮
  `TF00_F3B2_SUCCESSOR_CONSUMPTION.md` 及本 correction。
- 首轮 candidate 的 independent review finding：publication 与 post-run closeout
  的循环顺序；该 finding 是唯一 correction trigger。
- 已接受的 `TF00_F3B1_SUCCESSOR_RUNTIME_STATE_COVERAGE_CORRECTION.md`、r4 namespace
  files/observation、`TF00_F3B1_SUCCESSOR_TECHNICAL_DESIGN_DISPATCH.md`、r24/F1/F2/F3A/
  F3B1 inputs，以及 legacy F3B2 timeout/attribution plans；均保持只读。

## 所有权边界与阶段

### ProjectControl correction writer

本阶段 writer allowlist 恰为：

- 本 correction
- `plans/README.md`
- `STATUS.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`

同一 ownership boundary 同时只允许一个 writer。首轮 plan、r4 namespace、legacy F3B2
technical tree 与所有 accepted upstream inputs 不得修改。

### 后继 technical candidate

只有本 correction 独立 review 为 `0 blocker / 0 major / 0 minor` 后，才能考虑后继
technical candidate。candidate review 阶段 observation 必须缺失；一次 smoke 只有在
所有 pre-smoke gate 通过并获得单独 owner authorization 后才可能执行。runner 必须在
smoke/teardown/cleanup/final verifier 全通过后、post-run closeout 之前发布 observation；
closeout reviewer 只能审查已发布的 exact observation，不能要求一个尚不存在的文件。

## 验证

ProjectControl correction 至少执行：

- branch/HEAD、working/index/untracked 三棵树与四路径 allowlist 核对；
- `git diff --check`、regular UTF-8/LF、secret 与链接/实际路径检查；
- 逐条对照首轮 plan 的 publication、closeout、consumption 语句，确认本 correction 已明确
  supersede 其矛盾顺序，后继唯一采用
  `smoke/cleanup/final verifier -> publication -> post-run closeout -> consumption`；
- 只读重算 r4 observation canonical digest，运行 r4 verifier，确认 legacy F3B2、r4
  technical files、r24 与其他 protected inputs 无漂移；
- 确认 `feasibility/tf00/f3b2_successor_r1/` 仍不存在，且没有 7233 listener、`.pyc`、
  `__pycache__` 或 task-local residue。

该 correction 不运行 artifact acquisition、service、worker/workflow、smoke、T2/T3，也
不生成新的 observation。修正后的 ProjectControl candidate 必须由未参与修改者对精确
candidate commit 独立 review。

## 停止条件

- correction review 不是 `0 blocker / 0 major / 0 minor`，或 reviewer 不独立；立即停止，
  保留可审查 diff，首轮 candidate 和本 correction 均不得原位修复。
- correction 改变 publication 顺序之外的 scope、binding、schema、allowlist、runtime
  envelope 或任何 protected input；停止并另建 distinct successor。
- observation 在 technical-candidate review 阶段存在、被复制/手工编辑、或在 cleanup/final
  verifier 之前发布；不得继续消费。
- smoke、cleanup、publication、post-run closeout 或 final verifier 任一失败/缺失，F3B2
  保持 `blocked`，不得 retry、手工补写 observation 或派发 F3B3。

## Rollback

未提交 diff 只撤销本 correction 四路径 allowlist；首轮 immutable rejected candidate 不
重写。已提交错误 correction 使用新的显式 successor，不删除或改写 r4 observation、legacy
F3B2 或 accepted upstream input。后继运行失败时只能清理 runner 独占的 task-local resources，
不能以 rollback 方式重试。

## 偏差与剩余风险

- 本 correction 只解决一个文档级顺序矛盾，不证明 future runner 的 publication 原子性、
  cleanup 或 F3B2 技术可行性；这些仍需 technical candidate 和运行后 closeout 验证。
- observation 在 post-run closeout 之前已存在，但在 closeout 通过前不可消费；若 closeout
  失败，必须保留为不可消费的审查对象或按后继明确的 ownership/rollback 规则处理，不得
  把失败 observation 当作 F3B2 输入。
- `pgrep/ps` 的 Darwin `sysmond` 限制、网络 acquisition 成本和额外 successor namespace
  维护成本仍然存在；它们不能被本 correction 隐藏或解释为根因。
