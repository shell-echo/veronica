# r36 r33 Provisioning limited C3 reference model

本页记录 CT368 对 CT364 已接受的 r33 Provisioning 190 父中 **32 个父**的 limited C3 reference-model
定义与测试：local-commit 12（RP-W0117–W0128）、commit-revalidate 7（RP-W0110–W0116）、
retry-recovery 9（RP-W0149–W0157）、delivery 4（RP-W0025–W0028）。它只把四个 phase 的语义写成
可执行参考模型并跑通 normal/negative/unknown/replay，**不声明**真实 source/current、合法读取、
持久事务、physical fencing、runtime/Gate、C4–C7 或成熟度。

## What is encoded

参考模型 `spec/contract/candidates/provisioning_v1/provisioning.py` 的 `ProvisioningLedger`：

| phase | 父 | 模型规则 |
|---|---:|---|
| commit-revalidate | 7 | commit 前要求 `revalidated` 且 `current` 等于 grant current；否则 `not-revalidated` / `stale-current`。 |
| local-commit | 12 | `owner` 必须等于 grant owner（否则 `cross-owner`）；grant 存在（否则 `unknown-grant`）；revoked 不可提交；原子提交只产生一次 effect。 |
| retry-recovery | 9 | `retry` 未提交返回 `unknown`；已提交返回 committed digest；同 payload 重放 digest 相同且 effect 不增；冲突 payload 拒绝。 |
| delivery | 4 | 只交付 `selected_inputs`；consumer 声称 domain authority 即拒绝；`recover` 保留 committed facts 且不复活 revoked grant。 |

## Tests

`spec/contract/candidates/provisioning_v1/test_provisioning.py`，11 个 case：
normal commit、cross-owner、stale current、not revalidated、unknown grant、replay no second effect、
conflicting commit、retry unknown→committed、delivery selected inputs、delivery domain authority、
recovery preserves committed and does not reuse revoked。

运行：`python3 spec/contract/candidates/provisioning_v1/test_provisioning.py` → PASS 11 / FAILED 0。
本机 Docker 不可用（`docker: command not found`），按用户规则使用本机 Python 3.9，未安装任何依赖。

## Boundaries

- 这是 reference-model C3，不是真实执行：没有真实 source/current、no Git 读取、没有持久 store、
  没有 endpoint fencing、没有 runtime/Gate。
- 另外 158 个 r33 父（before-prepare 47、disclosure 36 等）与其余 8,568 父的 C3 仍 `open`。
- 模型不消费 C2 表作为权威输入；它只按 r36 ADR/member 的语义实现四个 phase 的显式规则。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
