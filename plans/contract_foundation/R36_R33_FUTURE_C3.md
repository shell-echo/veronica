# r36 r33 Provisioning future-acceptance/design-boundary/prepare/audit limited C3 reference model

本页记录 CT372 对 r33 Provisioning 剩余 35 父的 limited C3 reference model：future-acceptance 21
（8 类具名 positive+single-fault negative、缺根 unresolved、content/Digest 检查不执行/不认证/不
发 GateResult、无 genesis/new actor/Kernel type）、design-boundary 9（profile 不选择 proof/signature/
cert hierarchy/root schema/port/topology、framework-private root/provisioning request 不获 Kernel
admission）、prepare 3（不创建 trust/identity/read）、audit-convergence 2（Audit Append Authority
append、缺 expected audit 不逆转 domain fact）。不覆盖 35 父全部要求，也不声明真实 source/current、
读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（35 父逐项）

26 encoded / 5 partial / 4 out-of-scope。partial/encoded/out 均未关闭。

| parent | work | phase | status |
|---|---|---|---|
| OP33-O091 | RP-W0091 | prepare | encoded |
| OP33-O092 | RP-W0092 | prepare | encoded |
| OP33-O093 | RP-W0093 | prepare | encoded |
| OP33-O129 | RP-W0129 | audit-convergence | encoded |
| OP33-O130 | RP-W0130 | audit-convergence | encoded |
| OP33-O158 | RP-W0158 | design-boundary | encoded |
| OP33-O159 | RP-W0159 | design-boundary | encoded |
| OP33-O160 | RP-W0160 | design-boundary | encoded |
| OP33-O161 | RP-W0161 | design-boundary | encoded |
| OP33-O162 | RP-W0162 | design-boundary | encoded |
| OP33-O163 | RP-W0163 | design-boundary | encoded |
| OP33-O164 | RP-W0164 | design-boundary | encoded |
| OP33-O165 | RP-W0165 | design-boundary | encoded |
| OP33-O166 | RP-W0166 | design-boundary | partial |
| OP33-O167 | RP-W0167 | future-acceptance | encoded |
| OP33-O168 | RP-W0168 | future-acceptance | encoded |
| OP33-O169 | RP-W0169 | future-acceptance | encoded |
| OP33-O170 | RP-W0170 | future-acceptance | encoded |
| OP33-O171 | RP-W0171 | future-acceptance | encoded |
| OP33-O172 | RP-W0172 | future-acceptance | encoded |
| OP33-O173 | RP-W0173 | future-acceptance | encoded |
| OP33-O174 | RP-W0174 | future-acceptance | encoded |
| OP33-O175 | RP-W0175 | future-acceptance | encoded |
| OP33-O176 | RP-W0176 | future-acceptance | partial |
| OP33-O177 | RP-W0177 | future-acceptance | out |
| OP33-O178 | RP-W0178 | future-acceptance | out |
| OP33-O179 | RP-W0179 | future-acceptance | out |
| OP33-O180 | RP-W0180 | future-acceptance | out |
| OP33-O181 | RP-W0181 | future-acceptance | partial |
| OP33-O182 | RP-W0182 | future-acceptance | partial |
| OP33-O183 | RP-W0183 | future-acceptance | encoded |
| OP33-O184 | RP-W0184 | future-acceptance | encoded |
| OP33-O185 | RP-W0185 | future-acceptance | encoded |
| OP33-O186 | RP-W0186 | future-acceptance | partial |
| OP33-O187 | RP-W0187 | future-acceptance | encoded |

## What the model actually encodes

- cover(kind, positive, negative_faults)：8 类之一；positive 非空、至少 1 个 single-fault negative。
- unresolved(prior_root_present, na_claimed)：缺根且声称 N/A → na-not-allowed；否则 resolved/unresolved。
- non_admission(what)：content check 执行/认证/发 GateResult、framework-private root、provisioning
  request、genesis/new actor/new Kernel type → kernel-admission 拒绝。
- choose(design, value)：6 个设计维一律 profile-does-not-select。
- prepare(creates_trust/identity/read)：任一 true → prepare-creates-authority。
- audit_append(authority, expected_missing, reverses)：非 Audit Append Authority → 拒绝；缺 expected
  audit 且逆转 domain fact → 拒绝。

未编码：Grant/Approval/Handling/原 disclosure 前置保留、独立 prior 与递归 target 的区分、fixture
假设显式化、真实 installation 根证明、阶段分离。

## Tests

test_provisioning_future.py 10 个 case：cover positive/negative、缺 positive、缺 fault、unknown kind、
unresolved not N/A、non-admission、profile no select、prepare no authority、audit authority、audit no
reverse。
运行 python3 spec/contract/reference_models/provisioning_future_v1/test_provisioning_future.py →
PASS 10 / FAILED 0；需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户
规则使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；fixture/authority 是 premise。
- 8,600 父的 C3 全 open；35 父中 31 父（26 encoded/5 partial）有本片子覆盖、4 父 out；本片未动
  8,565 父；CT368–CT372 共 190 父（r33 全覆盖），其余 8,410 父仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
