# r36 r33 Provisioning limited C3 reference model

本页记录 CT368 对 r33 Provisioning 的四个 phase（local-commit 12、commit-revalidate 7、retry-recovery 9、
delivery 4）建立的 limited C3 **reference model**。它把四 phase 的部分规则写成可执行谓词并跑通
normal/negative/unknown/replay，但**不覆盖 32 父的全部谓词**，也不声明真实 source/current、合法读取、
持久事务、physical fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（32 父逐项）

6 encoded / 16 partial / 10 out-of-scope。partial 表示只编码了子集谓词；out 表示本参考模型未实现，
仍属 C3 缺口。

| work | parent | phase | status | note |
|---|---|---|---|---|
| W0025 | OP33-O025 | delivery | encoded | exact consumer |
| W0026 | OP33-O026 | delivery | out | storage attribution |
| W0027 | OP33-O027 | delivery | out | endpoint scope |
| W0028 | OP33-O028 | delivery | encoded | no domain authority |
| W0110 | OP33-O110 | commit-revalidate | partial | single current+revalidated; named predicates collapsed |
| W0111 | OP33-O111 | commit-revalidate | partial | same |
| W0112 | OP33-O112 | commit-revalidate | partial | same |
| W0113 | OP33-O113 | commit-revalidate | partial | same |
| W0114 | OP33-O114 | commit-revalidate | partial | same |
| W0115 | OP33-O115 | commit-revalidate | partial | same |
| W0116 | OP33-O116 | commit-revalidate | partial | same |
| W0117 | OP33-O117 | local-commit | encoded | BP03 writer boundary + owner-scoped commit |
| W0118 | OP33-O118 | local-commit | out | own revision immutability not modeled |
| W0119 | OP33-O119 | local-commit | encoded | exact idempotency |
| W0120 | OP33-O120 | local-commit | partial | current compared; absence not modeled |
| W0121 | OP33-O121 | local-commit | out | current disposition |
| W0122 | OP33-O122 | local-commit | out | durable publication |
| W0123 | OP33-O123 | local-commit | out | durable audit |
| W0124 | OP33-O124 | local-commit | partial | owner check only; no Lineage tx |
| W0125 | OP33-O125 | local-commit | partial | owner check only; no source-owner tx |
| W0126 | OP33-O126 | local-commit | out | no other-owner fact inference |
| W0127 | OP33-O127 | local-commit | out | partial work obligation |
| W0128 | OP33-O128 | local-commit | out | byte copy is not trusted binding |
| W0149 | OP33-O149 | retry-recovery | encoded | retry same result |
| W0150 | OP33-O150 | retry-recovery | encoded | same idempotency, different payload conflicts |
| W0151 | OP33-O151 | retry-recovery | partial | first-claim via conflicting-commit |
| W0152 | OP33-O152 | retry-recovery | out | rotation |
| W0153 | OP33-O153 | retry-recovery | partial | authorized recovery |
| W0154 | OP33-O154 | retry-recovery | partial | revoked input blocked only when required_keys passed |
| W0155 | OP33-O155 | retry-recovery | partial | drift not distinguished |
| W0156 | OP33-O156 | retry-recovery | partial | restricted vs revoked |
| W0157 | OP33-O157 | retry-recovery | partial | historical replay vs revoked not separated |

## What the model actually encodes

| 规则 | 编码 |
|---|---|
| BP03 writer boundary | grant 的 owner 必须是 BP03 Authorization Authority；否则 not-bp03-writer。 |
| owner-scoped atomic commit | local_commit 要求 owner==grant owner、grant 存在、非 revoked、revalidated 为真、current 匹配。 |
| commit revalidate | revalidated 为真；current 为 None → unknown-current；不等 → stale-current。 |
| idempotency/replay | 同 payload 同 owner 返回同 digest，effect 不增；冲突 payload 拒绝。 |
| first claim | 通过 grant-conflict/conflicting-commit 代理，不区分竞争与一般冲突。 |
| recovery | recover(authorized_by) 要求 independent-governance，否则拒绝；保留 committed facts。 |
| delivery | consumer 必须等于 expected_consumer；声称 domain authority 拒绝；required_keys 中任一 revoked 才拒绝（默认不传则不检查）。 |

未编码（out）：own revision immutability、current disposition、durable publication/audit、other-owner
fact 推断、partial work obligation、byte-copy-as-trust、rotation、storage attribution、endpoint scope。

## Tests

test_provisioning.py 17 个 case：normal、cross-owner、stale、unknown-current、not-revalidated、
unknown-grant、non-BP03 grant、duplicate grant、grant-conflict、replay、conflicting、retry、exact
consumer、domain authority、revoked input、recovery authorization、recovery no reuse。
运行 python3 spec/contract/reference_models/provisioning_v1/test_provisioning.py → PASS 17 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9，未安装依赖。

## Boundaries

- reference model，不是真实执行；调用方 BP03 授权是 fixture premise，不由模型认证；没有真实
  source/current、不读取 Git、无持久 store、无 endpoint fencing、无 runtime/Gate。
- 8,600 父的 C3 全 open；32 父有本片矩阵，其中 22 父（6 encoded/16 partial）有子覆盖、10 父 out
  未实现；158 个其余 r33 父无本片覆盖；其余 8,410 父本片未动。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
