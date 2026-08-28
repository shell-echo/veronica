# TF00 F3B1 successor runtime-state recovery

## 状态

`blocked`。本 recovery plan 已通过独立 `0 blocker / 0 major / 0 minor` review，r3 technical writer 已完成写入；immutable r3 technical candidate 的独立 review 为 `0 blocker / 0 major / 1 minor`，因此 r3 不接受且不得原位修复。`f3b1_successor_r2` technical candidate 已通过独立 `0 blocker / 0 major / 0 minor`
review，但其唯一 actual acquisition gate 因 `global cache or package state changed` fail closed，
未生成 observation。失败后在 Python cache prefix 映射的仓库缓存树中观察到
`acquire_runtime.cpython-39.pyc`；这支持“helper 自身或并发 Python 写入被 global-state guard 捕获”的
可能性，但不能证明具体写入者或底层 acquisition 根因。本计划创建 distinct r3 successor，禁止重试
r2 gate，禁止在 plan review 和 technical-candidate review 完成前访问网络。

### Review outcome and recovery

独立 reviewer 对精确 immutable r3 candidate 完成 21 项测试、pre-acquisition verifier、4 文件内存编译、
324 个 synthetic scalar fuzz 与副作用审查，功能层未发现 blocker/major。唯一 minor 是 Required
validation 所列的集成覆盖缺口：测试没有直接驱动 global-state signature 漂移 fail-closed，也没有
直接驱动 acquisition failure 后 `RUNTIME_OBSERVATION.json` 缺失。standalone verifier 在外部自定义
`PYTHONPYCACHEPREFIX` 且未设置 `PYTHONDONTWRITEBYTECODE` 时可能产生 loader bytecode，该项是 residual
risk，不是本次 finding。r3 失败原因和恢复条件已固定为新的 indexed correction plan；不得 retry r3
candidate 或 acquisition gate。

## Objective and bounded correction

验证并修正 helper 自身 bytecode 写入与 global-state guard 的边界：r3 helper 必须在任何非 builtin
模块加载前设置 `sys.dont_write_bytecode = True`，测试必须证明该 guard 已启用；global-state signature
仍保留对既有 Python cache/package 状态的外部漂移监控，不得通过删除监控范围掩盖变化。该修正只
改善 failure attribution，不把 cache 漂移归因于网络、artifact、操作系统或远端原因。

## Scope and ownership

Technical successor namespace 为 `feasibility/tf00/f3b1_successor_r3/`，identity 为
`tf00-f3b1-successor-failure-phase-v3`。candidate exact allowlist 恰为以下 7 个静态路径；review
阶段 `RUNTIME_OBSERVATION.json` 必须缺失：

- `feasibility/tf00/f3b1_successor_r3/README.md`
- `feasibility/tf00/f3b1_successor_r3/FAILURE_PHASE_CONTRACT.md`
- `feasibility/tf00/f3b1_successor_r3/RUNTIME_LOCK.md`
- `feasibility/tf00/f3b1_successor_r3/acquire_runtime.py`
- `feasibility/tf00/f3b1_successor_r3/verify_runtime_unit.py`
- `feasibility/tf00/f3b1_successor_r3/tests/test_acquire_runtime.py`
- `feasibility/tf00/f3b1_successor_r3/tests/test_verify_runtime_unit.py`

ProjectControl writer allowlist 为本计划、`plans/README.md` 和 `STATUS.md`。Technical writer 只能
写入上述 7 个 r3 文件；r2、legacy `feasibility/tf00/f3b1_successor/` 与 `feasibility/tf00/f3/`
以及所有 accepted upstream inputs 都是 immutable read-only inputs。r3 必须使用新 namespace、
新 contract identity 和新 provenance digests，不得 rebind r2 observation 或 issued bytes。

## Applicable inputs

读取根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、本计划、已接受的
`TF00_F3B1_SUCCESSOR_TECHNICAL_DESIGN_DISPATCH.md`、`TF00_F3B1_SUCCESSOR_PROVENANCE_CONTRACT_READINESS.md`、
`TF00_F3B1_SUCCESSOR_TECHNICAL_CANDIDATE_CORRECTION.md`、r2 technical files、accepted r24/F1/F2/F3A/F3B1
inputs 及 legacy lock/helper/verifier/tests/observation；上述输入只读。r2 actual-gate failure record
是 recovery trigger，不是新的 artifact、network 或 root-cause authority。

## Non-goals and gates

- 不修改 r2、legacy、artifact/version/host/redirect/security/deadline/resource/retry policy 或上游输入。
- 不在本计划阶段 acquisition、network、scratch、service/worker/workflow、socket、T2/T3、F3B2 retry、
  observation、disposition/report 或 F3B3。
- r3 technical candidate 必须先完成 exact-tree/no-Git、静态 digest、synthetic tests、in-memory compile、
  `git diff --check` 和未参与修改者独立 `0 blocker / 0 major / 0 minor` review。
- 只有 r3 candidate 冻结、review 通过、pre-acquisition verifier 通过且 owner 另行 dispatch 后，才可
  尝试一次新的 acquisition gate；该 gate 失败、超时、中断或 cleanup 不完整时不得 retry 或生成
  observation。成功也必须经过独立 post-run observation/closeout review 后才能由 F3B2 successor 消费。

## Required validation

- r3 恰有 7 个静态路径，observation、`.git`、`__pycache__` 和 scratch 在 review 阶段缺失；r2/legacy
  无 diff，artifact-lock bytes 与 inherited bindings 保持不变。
- 测试覆盖 `sys.dont_write_bytecode` guard、global-state signature 保留、failure wrapping、phase/schema/
  provenance/redaction/no-Git 边界，以及 r2 已有的完整 synthetic matrix；测试无网络和 service。
- 运行 20 项以上变更相关测试、4 文件内存编译、pre-acquisition verifier、`git diff --cached --check`
  和 exact immutable candidate review。任何 finding、漂移、未捕获异常、秘密/路径泄露或副作用立即停止。

## Rollback and remaining risk

r2 candidate 与其失败 gate 记录保持 immutable；r3 candidate 保持新的 rejected successor，
不得原位修复或重试。coverage correction 使用新的 indexed successor，不得把新增测试写回 r3。
`sys.dont_write_bytecode` 只能阻止 helper 自身 Python bytecode 写入，不能证明并发进程或系统
服务没有修改 global cache；global-state drift 仍应 fail closed。即使 r3 acquisition 成功，也只产生
digest-bound runtime observation，不构成技术选型、正式支持、Gate/Evidence、BP05 input 或 maturity
结论。
