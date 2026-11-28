# CT377 installation commissioning-lifecycle limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 installation 剩余 **52 父**（actual_consumption 11、input_read 9、resume 9、
recovery 7、bp03_prepare 6、after_handoff 5、rotation 4、claim_terminal 1）建立有限 C3 参考模型与
测试：mandate 不授权 business effect；exact inputs 且内部身份非豁免；resume 限 same claim/payload；
changed partial inputs 需 recovery mandate；bp03_prepare 只经合法窄路径；handoff 后 credential 不可
用；rotation 走 ordinary current governance；claim terminal 不写 owner fact。范围仅 reference model，
不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_INSTALLATION_LIFECYCLE_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/installation_lifecycle_v1/{installation_lifecycle.py,test_installation_lifecycle.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/04/11 与 installation ADR；CT358 的剩余 52 父。

## Model and tests

`CommissioningLifecycle`：consume（business effect 拒绝）、input_read（internal bypass 拒绝、exact）、
resume（same claim/payload/results）、recover（changed + no mandate 拒绝）、bp03_prepare（lawful +
committed）、after_handoff（credential 必须不可用）、rotate（ordinary current）、claim_terminal（custody、
不写 owner fact）。

测试 12 个 case：normal、business effect、internal bypass、exact inputs、resume、recovery、bp03
prepare、credential、rotation、claim terminal、absent。

## Verification

运行 `python3 spec/contract/reference_models/installation_lifecycle_v1/test_installation_lifecycle.py`。
Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 22 父的部分谓词、30 父 out。

当前候选已生成：`installation_lifecycle.py`、`test_installation_lifecycle.py`、`README.md`，12 个 case
全 PASS；`R36_INSTALLATION_LIFECYCLE_C3.md` 记录 52 父矩阵（0/22/30）。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `254a870e`：语义 P1/P2=0/0；
  结构 P1/P2=0（3 处记录级 P2：CT376 11、49 记账、22/30 措辞，已在 acceptance commit 修正）。
- P1（30 个零谓词父应 out）与原 P2（encoded 过称）已修复：矩阵 0/22/30、12 个 case。
- 最终 candidate：52 父、12 case PASS；214 行 installation c3_status/case_status 不变（全 open）。
- P3 residual：digest/consumed/resumed 死状态、-O 假绿、note 模板、O099–O102 泛化；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；214 行 installation C3 全 open，
49 个 out 父仍无模型覆盖，8,386 个其他域父仍 open。
