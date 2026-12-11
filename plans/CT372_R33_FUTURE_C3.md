# CT372 r33 future-acceptance/design-boundary/prepare/audit limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 r33 Provisioning 剩余 **35 父**（future-acceptance 21、design-boundary 9、
prepare 3、audit-convergence 2）建立有限 C3 参考模型与测试：8 类 coverage gate（positive/negative 非空）、
缺根 unresolved、content/Digest 检查不执行/不认证/不发 GateResult、无 genesis/new actor/Kernel type、
profile 不选择设计维、prepare 不创建 trust/identity/read、audit 仅 Audit Append Authority append 且
不逆转 domain fact。范围仅 reference model，不声明真实 source/current、读取、事务、fencing、
runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_R33_FUTURE_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/provisioning_future_v1/{provisioning_future.py,test_provisioning_future.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/04/11 与 ADR-BP03-001-R6；CT364 的 35 父。

## Model and tests

`FutureAcceptance`：
- `cover(kind, positive, negative_faults)`：8 类；positive 非空、negative_faults 非空（覆盖登记门）。
- `unresolved(prior_root_present, na_claimed)`：缺根且 N/A → na-not-allowed。
- `non_admission(what)`：content check 执行/认证/GateResult、framework-private root、request、genesis/
  new actor/new Kernel type → 拒绝。
- `choose(design, value)`：6 设计维一律 profile-does-not-select。
- `prepare(creates_trust, creates_identity, creates_read)`：任一 true 或 None → 拒绝。
- `audit_append(authority, expected_missing, reverses_domain_fact)`：仅 Audit Append Authority；
  reverses_domain_fact 为真无条件拒绝；None → absent-dimension。

测试 14 个 case：cover、缺 positive、缺 fault、unknown kind、unresolved、non-admission 全 8 类、
no select 全 6 维、prepare、prepare None、audit authority、audit reverse（含 expected_missing=False）、
audit None。

## Verification

运行 `python3 spec/contract/reference_models/provisioning_future_v1/test_provisioning_future.py`。
Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 35 父的部分谓词。

当前候选已生成：`provisioning_future.py`、`test_provisioning_future.py`、`README.md`，14 个 case 全
PASS；`R36_R33_FUTURE_C3.md` 记录 35 父矩阵（19/7/9）。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `57eb3fd0`：语义 P1/P2=0/0；
  结构 P1/P2=0/0。
- P1（矩阵 5 个零谓词 partial、audit 逆转 fail-open、None fail-open）已修复：矩阵 19/7/9、
  audit 无条件拒绝逆转、prepare/audit None → absent-dimension；14 个 case PASS。
- 最终 candidate：35 父、14 case PASS；190 行 r33 c3_status/case_status 不变（全 open）。
- P3 residual：cover 为登记门、unresolved(True,True) 边界、non_admission 字符串 denylist、
  digest/json 死代码、falsy 非 None 按 False；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；CT368–CT372 共 190 父，其余
8,410 父 C3 仍 open。
