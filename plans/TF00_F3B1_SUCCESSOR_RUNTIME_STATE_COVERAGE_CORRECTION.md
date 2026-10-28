# TF00 F3B1 successor runtime-state coverage correction

## 状态

`accepted`。本 correction plan 已通过独立 `0 blocker / 0 major / 0 minor` review，r4 technical writer 已完成写入；r3 technical candidate 已冻结，但独立 review 为 `0 blocker / 0 major / 1 minor`：
Required validation 缺少直接驱动 global-state drift fail-closed 与 observation-on-failure 的集成测试。
本 distinct correction 只补齐该测试矩阵，r3 保持 immutable rejected history；本 plan review 通过前不得
写入 r4 technical namespace 或执行 acquisition。

### Technical candidate closeout

r4 technical candidate 已按 7-path allowlist 冻结，并通过独立 `0 blocker / 0 major / 0 minor` review。23
项变更相关测试、4 文件内存编译、pre-acquisition exact-tree/no-Git verifier、artifact-lock byte equality、
324 个 scalar fuzz 与残留/副作用检查均通过；两个新增 fixture 真实驱动 global-state drift 与 acquisition
failure，并证明 `AcquisitionError` fail-closed 且 `RUNTIME_OBSERVATION.json` 缺失。technical-candidate 阶段
未访问网络、未启动 service/worker/workflow、未创建持久 scratch 或 observation。该 acceptance 只关闭测试
覆盖 finding，不授权 acquisition、retry、F3B2 consumption 或 F3B3。

### Actual acquisition and post-run closeout

在 technical-candidate review、pre-acquisition verifier 与锁定输入核对均闭合后，owner 单独授权并完成了
唯一一次 r4 acquisition gate。7 个锁定 artifact 共 `80194803` bytes，CLI `1.8.2`、embedded Server
`1.31.2`、Python `3.14.7` 与 Temporal SDK `1.31.0` 均按锁定值完成受限 inspection；observation 的
`observation_sha256` 为 `sha256:ccc0f305ad16b883c1e8c7cd2ed9467d49ab231d1731fdd98889222df0156531`。
Observation verifier 与未参与 technical writer 的独立 post-run closeout review 均为
`0 blocker / 0 major / 0 minor`；51 个 phase events 无 failures/deviations，cleanup proof 的 process-group、
listener、global-state、scratch 与 no-service 字段均通过。technical helper 未启动 service/worker/workflow，
未运行 T2/T3，也未形成 disposition/report。主机 `pgrep/ps` 因 `sysmond` 不可用无法提供额外进程列表，但
helper 内部 process-group proof、listener snapshot 和无残留路径核对均通过；该限制作为环境风险保留。
该 observation 仅是 successor runtime fact，不能被 legacy F3B2 直接消费；F3B2 仍 blocked，后继消费仍需
独立计划、绑定与审查。

## Objective and bounded correction

建立 successor helper 的最小 synthetic integration coverage：

1. 在不访问网络、不启动子进程的 fixture 中，使 `global_state_signature` 在 guarded execution 前后漂移，
   断言 `_execute_guarded` fail closed，并且不留下 `RUNTIME_OBSERVATION.json`。
2. 在不访问网络、不启动子进程的 fixture 中，使 acquisition 返回 bounded failure，断言失败向上冒泡且
   `RUNTIME_OBSERVATION.json` 保持缺失。

该 correction 不改变 helper 的 artifact、version、host、redirect、security、deadline、resource、cleanup、
retry 或 service policy；只把已存在的 global-state guard 与 failure publication boundary 驱动一遍。

## Scope and ownership

Technical successor namespace 为 `feasibility/tf00/f3b1_successor_r4/`，identity 为
`tf00-f3b1-successor-failure-phase-v4`。candidate exact allowlist 恰为以下 7 个静态路径；review 阶段
`RUNTIME_OBSERVATION.json` 必须缺失：

- `feasibility/tf00/f3b1_successor_r4/README.md`
- `feasibility/tf00/f3b1_successor_r4/FAILURE_PHASE_CONTRACT.md`
- `feasibility/tf00/f3b1_successor_r4/RUNTIME_LOCK.md`
- `feasibility/tf00/f3b1_successor_r4/acquire_runtime.py`
- `feasibility/tf00/f3b1_successor_r4/verify_runtime_unit.py`
- `feasibility/tf00/f3b1_successor_r4/tests/test_acquire_runtime.py`
- `feasibility/tf00/f3b1_successor_r4/tests/test_verify_runtime_unit.py`

ProjectControl writer allowlist 为本计划、`plans/README.md` 和 `STATUS.md`。Technical writer 只能写入
上述 7 个 r4 文件；immutable r3 candidate、r2、legacy `feasibility/tf00/f3b1_successor/` 与
`feasibility/tf00/f3/` 以及所有 accepted upstream inputs 均为 immutable read-only inputs。r4 必须使用
新的 namespace、contract identity 和 provenance digests，不得 rebind r3/r2 observation 或 issued bytes。

## Applicable inputs

读取根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、本计划、
`TF00_F3B1_SUCCESSOR_RUNTIME_STATE_RECOVERY.md`、已接受的
`TF00_F3B1_SUCCESSOR_TECHNICAL_DESIGN_DISPATCH.md`、
`TF00_F3B1_SUCCESSOR_PROVENANCE_CONTRACT_READINESS.md`、
`TF00_F3B1_SUCCESSOR_TECHNICAL_CANDIDATE_CORRECTION.md`、r3 technical candidate、r2 technical files、
accepted r24/F1/F2/F3A/F3B1 inputs 及 legacy lock/helper/verifier/tests/observation；上述输入只读。
r3 review finding 是 correction trigger，不是新的 artifact、network 或 root-cause authority。

## Required corrections and validation

- 从 r3 复制完整 phase/schema/provenance/redaction/no-Git 实现到独立 r4 namespace，仅更新 successor
  identity、namespace 与由此产生的 provenance digests；保留 `sys.dont_write_bytecode = True` 的导入顺序
  和既有 global-state signature 范围。
- 在 `test_acquire_runtime.py` 新增两个无网络 fixture：一个 monkeypatch guarded execution 的
  `global_state_signature` 为 before/after 不同值并断言 `AcquisitionError` 与 observation 缺失；一个
  monkeypatch bounded acquisition failure 并断言失败与 observation 缺失。测试必须还原 monkeypatch，不能
  创建持久 scratch、listener、socket、service 或 process。
- 保留 r3 原有 21 项 synthetic matrix，新增测试后变更相关测试不少于 23 项；运行 4 文件内存编译、
  exact-tree/no-Git pre-acquisition verifier、`git diff --check`、artifact-lock byte equality、scalar
  fuzz 与副作用/残留检查。所有验证命令使用 `PYTHONDONTWRITEBYTECODE=1`。
- r4 candidate 必须冻结为 immutable commit，并由未参与修改者对精确 commit 独立 review；只有
  `0 blocker / 0 major / 0 minor` 才可接受。

## Non-goals and stop conditions

- 不修改 r3、r2、legacy、artifact lock、accepted upstream inputs、version/host/redirect/security/deadline/
  resource/retry policy；不把测试补齐误写成 root-cause、support、selection、Gate/Evidence、BP05 或 maturity
  结论。
- technical-candidate 阶段不执行 acquisition、网络、scratch、service/worker/workflow、socket、T2/T3、
  F3B2 retry、observation、disposition/report 或 F3B3；实际 gate 仅按上方独立授权与 post-run closeout
  规则执行一次。
- 任一 allowlist/protected input 漂移、测试或 verifier 失败、secret/raw error/path 持久化、残留副作用或
  independent review 非 `0/0/0` 时立即停止；r4 失败必须保留为新的 rejected successor，不得原位修复。
- standalone verifier 在外部自定义 `PYTHONPYCACHEPREFIX` 且未设置 `PYTHONDONTWRITEBYTECODE` 时的 loader
  bytecode 风险继续作为 residual context risk，不在本 correction 扩大为实现变更；标准验证固定禁用 bytecode。

## Ownership and gates

本 plan 已完成独立 `0 blocker / 0 major / 0 minor` review、technical writer、candidate freeze 与独立
`0 blocker / 0 major / 0 minor` candidate review，slice 现为 `accepted`。candidate review 本身不授权
acquisition；本次唯一 gate 已按单独 owner dispatch 完成，不能在该 namespace 再次执行。后继消费仍需独立
计划、绑定与审查。

## Rollback and remaining risk

r3 candidate 与 r2/legacy assets 保持 immutable；r4 未提交 diff 只撤销本计划 allowlist，已提交错误 candidate
使用新的显式 successor 修正，不重写共享历史。测试 fixture 只能证明本地 guard/failure publication 边界，不能
证明并发进程或系统服务没有修改 global cache，也不能解释 r2 的 acquisition 根因。即使 r4 technical candidate
被接受，F3B2 仍 blocked，不能消费 observation 或派发 F3B3。
