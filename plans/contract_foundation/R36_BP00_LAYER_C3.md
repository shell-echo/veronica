# r36 bp00 information-layers/eligibility limited C3 reference model

本页记录 CT390 对 bp00 information-layers 20 + eligibility-applicability 24 = 44 父的 limited C3
reference model：四层为 Authoritative State/Audit/Recording/Telemetry；Authoritative State 拥有自身
logical context 且不可假设重建，Audit/Recording/Telemetry 按各自权威边界（Telemetry 非权威）；discover/resolve/dispatch 是独立 checkpoint，各自消费合法 current 输入、不制造上游事实、
不授予下游（resolution/installation/activation/invocation/dispatch/operation authorization/success/
retry safety/maturity）；unknown mapping/metadata mismatch/规则冲突 fail closed。不覆盖 44 父全部
要求，也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（44 父逐项）

0 encoded / 31 partial / 13 out-of-scope。判据：encoded = 专用谓词；partial = 仅通用前置/部分检查；
out = 无代码路径；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-00-0318 | BW-W0315 | eligibility-applicability | partial | subset only |
| O-00-0319 | BW-W0316 | eligibility-applicability | partial | subset only |
| O-00-0320 | BW-W0317 | eligibility-applicability | partial | subset only |
| O-00-0321 | BW-W0318 | eligibility-applicability | partial | subset only |
| O-00-0322 | BW-W0319 | eligibility-applicability | partial | subset only |
| O-00-0323 | BW-W0320 | eligibility-applicability | partial | subset only |
| O-00-0324 | BW-W0321 | eligibility-applicability | partial | subset only |
| O-00-0325 | BW-W0322 | eligibility-applicability | partial | subset only |
| O-00-0326 | BW-W0323 | eligibility-applicability | partial | subset only |
| O-00-0327 | BW-W0324 | eligibility-applicability | partial | subset only |
| O-00-0328 | BW-W0325 | eligibility-applicability | partial | subset only |
| O-00-0329 | BW-W0326 | eligibility-applicability | partial | subset only |
| O-00-0330 | BW-W0327 | eligibility-applicability | partial | subset only |
| O-00-0331 | BW-W0328 | eligibility-applicability | partial | subset only |
| O-00-0332 | BW-W0329 | eligibility-applicability | partial | subset only |
| O-00-0333 | BW-W0330 | eligibility-applicability | partial | subset only |
| O-00-0334 | BW-W0331 | eligibility-applicability | partial | subset only |
| O-00-0335 | BW-W0332 | eligibility-applicability | partial | subset only |
| O-00-0336 | BW-W0333 | eligibility-applicability | partial | subset only |
| O-00-0337 | BW-W0334 | eligibility-applicability | partial | subset only |
| O-00-0338 | BW-W0335 | eligibility-applicability | partial | subset only |
| O-00-0339 | BW-W0336 | eligibility-applicability | partial | subset only |
| O-00-0340 | BW-W0337 | eligibility-applicability | out | not modeled |
| O-00-0342 | BW-W0338 | eligibility-applicability | partial | subset only |
| O-00-0534 | BW-W0515 | information-layers | partial | subset only |
| O-00-0535 | BW-W0516 | information-layers | out | not modeled |
| O-00-0536 | BW-W0517 | information-layers | partial | subset only |
| O-00-0537 | BW-W0518 | information-layers | out | not modeled |
| O-00-0538 | BW-W0519 | information-layers | out | not modeled |
| O-00-0539 | BW-W0520 | information-layers | partial | subset only |
| O-00-0540 | BW-W0521 | information-layers | out | not modeled |
| O-00-0541 | BW-W0522 | information-layers | partial | subset only |
| O-00-0542 | BW-W0523 | information-layers | out | not modeled |
| O-00-0543 | BW-W0524 | information-layers | out | not modeled |
| O-00-0544 | BW-W0525 | information-layers | partial | subset only |
| O-00-0545 | BW-W0526 | information-layers | out | not modeled |
| O-00-0546 | BW-W0527 | information-layers | partial | subset only |
| O-00-0547 | BW-W0528 | information-layers | out | not modeled |
| O-00-0548 | BW-W0529 | information-layers | out | not modeled |
| O-00-0549 | BW-W0530 | information-layers | partial | subset only |
| O-00-0550 | BW-W0531 | information-layers | out | not modeled |
| O-00-0551 | BW-W0532 | information-layers | partial | subset only |
| O-00-0552 | BW-W0533 | information-layers | out | not modeled |
| O-00-0553 | BW-W0534 | information-layers | out | not modeled |

## What the model checks (all shallow/partial)

- layer：四层映射 Authoritative State/Audit/Recording/Telemetry；Authoritative State 必须 sole
authority 且不可重建，其余层可为非权威/可部分重建。
- checkpoint：discover/resolve/dispatch 之一、inputs current。
- no_grant：checkpoint 不得授予下游。
- fail_closed：unknown mapping/Profile、metadata mismatch、规则冲突、Provider 自报 not_applicable
  任一拒绝。

未编码：层 retention/deletion 的 BP03 policy、审计 append-only 语义、Recording 的 source/transform
条件、Telemetry 统计性、checkpoint 的具体 lineage/visibility/classification/consumer/namespace/scope/
compatibility/budget/lease/side-effect 输入、headless/cache/direct address 无豁免。

## Tests

test_bp00_layer.py 4 个 case：layer authority、checkpoints、no grant、fail closed。
运行 python3 spec/contract/reference_models/bp00_layer_v1/test_bp00_layer.py → PASS 4 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；layer/checkpoint inputs 是 fixture premise。
- 876 行 bp00 C3 全 open；44 父（0 encoded/31 partial）有本片子覆盖、13 父 out；本片未动 8,556 父；
  8,600 父 C3 全域全 open；本片未动 8,556 父，其中 6,890 父（832 bp00 + 6,058 其他域）尚无矩阵入口。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
