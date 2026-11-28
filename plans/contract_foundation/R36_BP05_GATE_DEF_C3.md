# r36 bp05 gate-definitions/execution/independence limited C3 reference model

本页记录 CT425 对 bp05 **gate-definitions 36 + execution 31 + independence 27 = 94 父**的 limited C3
reference model：gate 定义不自依赖/依赖未知拒绝、execution 无 aggregate、branches 独立。不覆盖任何
父专属要求（仅通用 fixture），也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、
C4–C7 或成熟度。权威：member11:182-191/203-217/318-345（catalog/result）+ member10:144-208（execution/
independence）+ ADR-BP05-002-R1。

## Coverage（94 父逐项）

0 encoded / 0 partial / 94 out-of-scope。判据：encoded = 专用谓词；partial = 部分检查；out = 无父
专属路径。GateDefinition 为无父绑定 fixture，故全部 out。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-05-0188 | B5-W0142 | independence | out | generic-fixture-only |
| O-05-0189 | B5-W0143 | independence | out | generic-fixture-only |
| O-05-0190 | B5-W0144 | independence | out | generic-fixture-only |
| O-05-0191 | B5-W0145 | independence | out | generic-fixture-only |
| O-05-0192 | B5-W0146 | independence | out | generic-fixture-only |
| O-05-0193 | B5-W0147 | independence | out | generic-fixture-only |
| O-05-0194 | B5-W0148 | independence | out | generic-fixture-only |
| O-05-0195 | B5-W0149 | independence | out | generic-fixture-only |
| O-05-0196 | B5-W0150 | independence | out | generic-fixture-only |
| O-05-0197 | B5-W0151 | independence | out | generic-fixture-only |
| O-05-0198 | B5-W0152 | independence | out | generic-fixture-only |
| O-05-0199 | B5-W0153 | independence | out | generic-fixture-only |
| O-05-0200 | B5-W0154 | independence | out | generic-fixture-only |
| O-05-0201 | B5-W0155 | independence | out | generic-fixture-only |
| O-05-0202 | B5-W0156 | independence | out | generic-fixture-only |
| O-05-0203 | B5-W0157 | independence | out | generic-fixture-only |
| O-05-0204 | B5-W0158 | independence | out | generic-fixture-only |
| O-05-0205 | B5-W0159 | independence | out | generic-fixture-only |
| O-05-0206 | B5-W0160 | independence | out | generic-fixture-only |
| O-05-0207 | B5-W0161 | independence | out | generic-fixture-only |
| O-05-0208 | B5-W0162 | independence | out | generic-fixture-only |
| O-05-0209 | B5-W0163 | independence | out | generic-fixture-only |
| O-05-0210 | B5-W0164 | independence | out | generic-fixture-only |
| O-05-0211 | B5-W0165 | independence | out | generic-fixture-only |
| O-05-0212 | B5-W0166 | independence | out | generic-fixture-only |
| O-05-0213 | B5-W0167 | independence | out | generic-fixture-only |
| O-05-0214 | B5-W0168 | execution | out | generic-fixture-only |
| O-05-0215 | B5-W0169 | execution | out | generic-fixture-only |
| O-05-0216 | B5-W0170 | execution | out | generic-fixture-only |
| O-05-0217 | B5-W0171 | execution | out | generic-fixture-only |
| O-05-0218 | B5-W0172 | execution | out | generic-fixture-only |
| O-05-0219 | B5-W0173 | execution | out | generic-fixture-only |
| O-05-0220 | B5-W0174 | execution | out | generic-fixture-only |
| O-05-0221 | B5-W0175 | execution | out | generic-fixture-only |
| O-05-0222 | B5-W0176 | execution | out | generic-fixture-only |
| O-05-0223 | B5-W0177 | execution | out | generic-fixture-only |
| O-05-0224 | B5-W0178 | execution | out | generic-fixture-only |
| O-05-0225 | B5-W0179 | execution | out | generic-fixture-only |
| O-05-0226 | B5-W0180 | execution | out | generic-fixture-only |
| O-05-0227 | B5-W0181 | execution | out | generic-fixture-only |
| O-05-0228 | B5-W0182 | execution | out | generic-fixture-only |
| O-05-0229 | B5-W0183 | execution | out | generic-fixture-only |
| O-05-0230 | B5-W0184 | execution | out | generic-fixture-only |
| O-05-0231 | B5-W0185 | execution | out | generic-fixture-only |
| O-05-0232 | B5-W0186 | execution | out | generic-fixture-only |
| O-05-0233 | B5-W0187 | execution | out | generic-fixture-only |
| O-05-0234 | B5-W0188 | execution | out | generic-fixture-only |
| O-05-0235 | B5-W0189 | execution | out | generic-fixture-only |
| O-05-0236 | B5-W0190 | execution | out | generic-fixture-only |
| O-05-0237 | B5-W0191 | execution | out | generic-fixture-only |
| O-05-0238 | B5-W0192 | execution | out | generic-fixture-only |
| O-05-0239 | B5-W0193 | execution | out | generic-fixture-only |
| O-05-0240 | B5-W0194 | execution | out | generic-fixture-only |
| O-05-0241 | B5-W0195 | execution | out | generic-fixture-only |
| O-05-0242 | B5-W0196 | execution | out | generic-fixture-only |
| O-05-0243 | B5-W0197 | execution | out | generic-fixture-only |
| O-05-0498 | B5-W0451 | gate-definitions | out | generic-fixture-only |
| O-05-0499 | B5-W0452 | gate-definitions | out | generic-fixture-only |
| O-05-0500 | B5-W0453 | gate-definitions | out | generic-fixture-only |
| O-05-0501 | B5-W0454 | gate-definitions | out | generic-fixture-only |
| O-05-0502 | B5-W0455 | gate-definitions | out | generic-fixture-only |
| O-05-0503 | B5-W0456 | gate-definitions | out | generic-fixture-only |
| O-05-0504 | B5-W0457 | gate-definitions | out | generic-fixture-only |
| O-05-0505 | B5-W0458 | gate-definitions | out | generic-fixture-only |
| O-05-0506 | B5-W0459 | gate-definitions | out | generic-fixture-only |
| O-05-0507 | B5-W0460 | gate-definitions | out | generic-fixture-only |
| O-05-0508 | B5-W0461 | gate-definitions | out | generic-fixture-only |
| O-05-0509 | B5-W0462 | gate-definitions | out | generic-fixture-only |
| O-05-0510 | B5-W0463 | gate-definitions | out | generic-fixture-only |
| O-05-0511 | B5-W0464 | gate-definitions | out | generic-fixture-only |
| O-05-0512 | B5-W0465 | gate-definitions | out | generic-fixture-only |
| O-05-0513 | B5-W0466 | gate-definitions | out | generic-fixture-only |
| O-05-0514 | B5-W0467 | gate-definitions | out | generic-fixture-only |
| O-05-0515 | B5-W0468 | gate-definitions | out | generic-fixture-only |
| O-05-0516 | B5-W0469 | gate-definitions | out | generic-fixture-only |
| O-05-0517 | B5-W0470 | gate-definitions | out | generic-fixture-only |
| O-05-0518 | B5-W0471 | gate-definitions | out | generic-fixture-only |
| O-05-0519 | B5-W0472 | gate-definitions | out | generic-fixture-only |
| O-05-0520 | B5-W0473 | gate-definitions | out | generic-fixture-only |
| O-05-0521 | B5-W0474 | gate-definitions | out | generic-fixture-only |
| O-05-0522 | B5-W0475 | gate-definitions | out | generic-fixture-only |
| O-05-0523 | B5-W0476 | gate-definitions | out | generic-fixture-only |
| O-05-0524 | B5-W0477 | gate-definitions | out | generic-fixture-only |
| O-05-0525 | B5-W0478 | gate-definitions | out | generic-fixture-only |
| O-05-0526 | B5-W0479 | gate-definitions | out | generic-fixture-only |
| O-05-0527 | B5-W0480 | gate-definitions | out | generic-fixture-only |
| O-05-0528 | B5-W0481 | gate-definitions | out | generic-fixture-only |
| O-05-0529 | B5-W0482 | gate-definitions | out | generic-fixture-only |
| O-05-0530 | B5-W0483 | gate-definitions | out | generic-fixture-only |
| O-05-0531 | B5-W0484 | gate-definitions | out | generic-fixture-only |
| O-05-0532 | B5-W0485 | gate-definitions | out | generic-fixture-only |
| O-05-0844 | B5-W0797 | execution | out | generic-fixture-only |
| O-05-0848 | B5-W0800 | independence | out | generic-fixture-only |
| O-05-0850 | B5-W0802 | gate-definitions | out | generic-fixture-only |

## What the model checks (all shallow/generic)

- definition：opaque catalog gate、九 branch、非空依赖、无 self-dependency。
- execution：verdict ∈ passed/failed/unresolved；aggregate 不得 override。
- independence：九 branch 两两不同 + 六绑定字段（source/build/state_model/transport/
adapter_mapping/failure）。

未编码：13 Gate 的完整闭集/有向无环图、catalog_gate 为 opaque fixture、GateDefinitionRevision
14 字段、GateResult 11 字段、applicability/exclusion、expected-negative。

## Tests

test_bp05_gate_def.py 3 个 case：definition、execution、independence。
运行 python3 spec/contract/reference_models/bp05_gate_def_v1/test_bp05_gate_def.py → PASS 3 / FAILED 0；
需默认解释器（非 -O，脚本已硬拦）。本机 Docker 不可用（docker: command not found），按用户规则
使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；gate/dependencies 是 fixture premise。
- 8,600 父 C3 全域 all open；bp05 remaining 805；扣除 CT420 141 + CT421 128 + CT422 145 + CT423 111 + CT424 93 与本片 94
  后余 93；其余累计余量 3,735（去重 3,767；含 312 bp01 原父；按切片累计口径，不可由单一 CSV 复算）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
