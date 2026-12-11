# r36 bp04 planning/lifecycle limited C3 reference model

本页记录 CT415 对 bp04 **planning / lifecycle successor / bounded use / protected effect 59 父**的
limited C3 reference model：governed identity 发 versioned lifecycle（caller config 非权威）、phase
from→to、bounded use、protected effect 需 fence + authorization。不覆盖任何父专属要求（仅通用
fixture），也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。
权威：ADR-BP04-004-R1 / member08:153-245（member02:220-244 仅作 Workspace allocation 交叉引用，属
CT414）。

## Coverage（59 父逐项）

0 encoded / 0 partial / 59 out-of-scope。判据：encoded = 专用谓词；partial = 部分检查；out = 无父
专属路径。Lifecycle 为无父绑定 fixture，故全部 out。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-04-0185 | R4W-0185 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0186 | R4W-0186 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0187 | R4W-0187 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0188 | R4W-0188 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0189 | R4W-0189 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0190 | R4W-0190 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0191 | R4W-0191 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0192 | R4W-0192 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0193 | R4W-0193 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0194 | R4W-0194 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0195 | R4W-0195 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0196 | R4W-0196 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0197 | R4W-0197 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0198 | R4W-0198 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0199 | R4W-0199 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0200 | R4W-0200 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0201 | R4W-0201 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0202 | R4W-0202 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0203 | R4W-0203 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0204 | R4W-0204 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0205 | R4W-0205 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0206 | R4W-0206 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0207 | R4W-0207 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0208 | R4W-0208 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0209 | R4W-0209 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0210 | R4W-0210 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0211 | R4W-0211 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0212 | R4W-0212 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0213 | R4W-0213 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0214 | R4W-0214 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0215 | R4W-0215 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0216 | R4W-0216 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0217 | R4W-0217 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0218 | R4W-0218 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0219 | R4W-0219 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0220 | R4W-0220 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0221 | R4W-0221 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0222 | R4W-0222 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0223 | R4W-0223 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0224 | R4W-0224 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0225 | R4W-0225 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0226 | R4W-0226 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0227 | R4W-0227 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0228 | R4W-0228 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0229 | R4W-0229 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0230 | R4W-0230 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0231 | R4W-0231 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0232 | R4W-0232 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0233 | R4W-0233 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0234 | R4W-0234 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0235 | R4W-0235 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0236 | R4W-0236 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0237 | R4W-0237 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0741 | R4W-0741 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0775 | R4W-0775 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0776 | R4W-0776 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0777 | R4W-0777 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0778 | R4W-0778 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |
| O-04-0779 | R4W-0779 | planning / lifecycle successor / bounded use / protected effect | out | generic-fixture-only |

## What the model checks (all shallow/generic)

- issue：五类 lifecycle kind、source proof 入 digest、caller config 拒绝。
- phase：模块 phase 词汇 + terminal absorbing；from→to 允许集合。
- bounded_use：budget > 0、consumed <= budget、二者入 digest。
- protected_effect：fence current + effect authorized（裸 True，非 grant）。

未编码：五类 lifecycle 的具体 phase/权限、successor CAS/generation、time/clock/skew/suspension、
cleanup succeeded/failed/unknown 与禁止复用、initial expected absence、protected effect 的真实 fencing
（generation/FencingToken/scope/binding）。bounded use 的 budget 是 fixture 计数，非 Lease 授予。四个方法互不
链接，无跨方法顺序证明；`protected_effect` 返回裸 True，不是 grant。

## Tests

test_bp04_lifecycle.py 4 个 case：issue、phase、bounded use、protected effect。
运行 python3 spec/contract/reference_models/bp04_lifecycle_v1/test_bp04_lifecycle.py → PASS 4 / FAILED 0；
需默认解释器（非 -O，脚本已硬拦）。本机 Docker 不可用（docker: command not found），按用户规则
使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；kind/phase 是 fixture premise。
- 8,600 父 C3 全域 all open；59 父全部 out（仅通用 fixture）；本片未关闭任何父；其中 4,781 父尚无
  matrix 入口（bp04 余 334；含 312 bp01 原父）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
