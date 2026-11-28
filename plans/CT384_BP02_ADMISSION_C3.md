# CT384 bp02 test/qualification/admission limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp02 的 **test/qualification/admission 111 父**建立有限 C3 参考模型与测试：
载体 18 项绑定；outcome admitted/denied/unresolved；证据不完整/非 current → unresolved；unresolved
不是 permit；restricted test purpose 不能授权 production 流量。范围仅 reference model，不声明真实 source/current、
读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP02_ADMISSION_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp02_admission_v1/{bp02_admission.py,test_bp02_admission.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member03/09 等与 bp02 ADR；CT356 的 test/qualification/admission 111 父。

## Model and tests

`QualificationAdmission`：bind、admit、unresolved_not_permit、synthetic_scope。

测试 7 个 case：normal bind、replaced binding、missing binding、admit outcomes、unknown outcome、
unresolved not permit、synthetic purpose。

## Verification

运行 `python3 spec/contract/reference_models/bp02_admission_v1/test_bp02_admission.py`；并核对
`git diff --check`、白名单路径与 948 行 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 20 父的部分谓词、91 父 out。

当前候选已生成：`bp02_admission.py`、`test_bp02_admission.py`、`README.md`，7 个 case 全 PASS；
`R36_BP02_ADMISSION_C3.md` 记录 111 父矩阵（1/19/91）。独立审查尚未完成，CT384 仍不能 accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；948 行 bp02 C3 全 open，其余
762 个 bp02 父与 7,604 个非 bp02 父仍 open。
