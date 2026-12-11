# r36 r33 Provisioning prior/evaluate limited C3 reference model

本页记录 CT369 对 r33 Provisioning 的 prior-inputs 21 + provision-evaluate 19 = 40 父的 limited C3
reference model。它只编码 actor/namespace/parent 三个 prior roots 由 Lineage 提供、各自 current
匹配，以及 evaluate 的 fail-closed 子集；不覆盖 40 父全部要求，也不声明真实 source/current、读取、
持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（40 父逐项）

3 encoded / 5 partial / 32 out-of-scope。partial 表示只编码了子集谓词；out 表示本参考模型未实现，
仍属 C3 缺口。

| parent | work | phase | status | note |
|---|---|---|---|---|
| OP33-O004 | RP-W0004 | prior-inputs | encoded | actor root by Lineage |
| OP33-O005 | RP-W0005 | prior-inputs | encoded | namespace root by Lineage |
| OP33-O006 | RP-W0006 | prior-inputs | encoded | parent root by Lineage |
| OP33-O007 | RP-W0007 | prior-inputs | out | not modeled |
| OP33-O008 | RP-W0008 | prior-inputs | out | not modeled |
| OP33-O009 | RP-W0009 | prior-inputs | partial | current equality per root; validity semantic not modeled |
| OP33-O010 | RP-W0010 | prior-inputs | out | not modeled |
| OP33-O011 | RP-W0011 | prior-inputs | out | not modeled |
| OP33-O012 | RP-W0012 | prior-inputs | out | not modeled |
| OP33-O013 | RP-W0013 | prior-inputs | out | not modeled |
| OP33-O014 | RP-W0014 | prior-inputs | out | not modeled |
| OP33-O015 | RP-W0015 | prior-inputs | out | not modeled |
| OP33-O016 | RP-W0016 | prior-inputs | out | not modeled |
| OP33-O017 | RP-W0017 | prior-inputs | out | not modeled |
| OP33-O018 | RP-W0018 | prior-inputs | out | not modeled |
| OP33-O019 | RP-W0019 | prior-inputs | out | not modeled |
| OP33-O020 | RP-W0020 | prior-inputs | out | not modeled |
| OP33-O021 | RP-W0021 | prior-inputs | partial | producer_authorized bool; BP03 root not modeled |
| OP33-O022 | RP-W0022 | prior-inputs | out | not modeled |
| OP33-O023 | RP-W0023 | prior-inputs | out | not modeled |
| OP33-O024 | RP-W0024 | prior-inputs | out | not modeled |
| OP33-O094 | RP-W0094 | provision-evaluate | partial | actor must be in prior; authentication is fixture premise |
| OP33-O095 | RP-W0095 | provision-evaluate | partial | single producer bool; per-producer roots not modeled |
| OP33-O096 | RP-W0096 | provision-evaluate | out | not modeled |
| OP33-O097 | RP-W0097 | provision-evaluate | out | not modeled |
| OP33-O098 | RP-W0098 | provision-evaluate | out | not modeled |
| OP33-O099 | RP-W0099 | provision-evaluate | out | not modeled |
| OP33-O100 | RP-W0100 | provision-evaluate | out | not modeled |
| OP33-O101 | RP-W0101 | provision-evaluate | out | not modeled |
| OP33-O102 | RP-W0102 | provision-evaluate | out | not modeled |
| OP33-O103 | RP-W0103 | provision-evaluate | out | not modeled |
| OP33-O104 | RP-W0104 | provision-evaluate | out | not modeled |
| OP33-O105 | RP-W0105 | provision-evaluate | out | not modeled |
| OP33-O106 | RP-W0106 | provision-evaluate | out | not modeled |
| OP33-O107 | RP-W0107 | provision-evaluate | out | not modeled |
| OP33-O108 | RP-W0108 | provision-evaluate | partial | unknown-roots keeps unresolved |
| OP33-O109 | RP-W0109 | provision-evaluate | out | not modeled |
| OP33-O188 | RP-W0188 | provision-evaluate | out | not modeled |
| OP33-O189 | RP-W0189 | provision-evaluate | out | not modeled |
| OP33-O190 | RP-W0190 | provision-evaluate | out | not modeled |

## What the model actually encodes

- provide(kind, name, lineage_current, source)：kind ∈ actor/namespace/parent；source 必须是 Lineage；
  同值幂等，不同值 prior-conflict。
- evaluate(actor, producer, namespace, parent, producer_authorized, currents, roots_present)：
  roots 缺失/未提供 → unknown-roots；每个 root 与其自身 current 比较，任一不等 → stale-prior；
  producer 未授权 → producer-unauthorized；producer==actor → self-supply。

未编码（out）：product lineage、identity mappings、source owner 独立提供各 scope、BP03 policy/
authorization 根、source 声明不授权改 policy、source owner 不写他 owner 事实、own OAD 已提交/
current/不 fetch、grant/approval/handling/disclosure 不豁免、object/representation scope、BP03 policy 适用。

## Tests

test_provisioning_prior.py 14 个 case：normal、per-root independent currents、missing roots、unknown
prior、stale actor/namespace/parent、producer unauthorized、self-supply、namespace/parent mismatch、
non-Lineage source、unknown kind、prior conflict。
运行 python3 spec/contract/reference_models/provisioning_prior_v1/test_provisioning_prior.py →
PASS 14 / FAILED 0；需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户
规则使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；调用方的 Lineage/producer 授权是 fixture premise，不由模型认证。
- 8,600 父的 C3 全 open；40 父中 8 父（3 encoded/5 partial）有本片子覆盖、32 父 out；其余 8,560
  父本片未动。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
