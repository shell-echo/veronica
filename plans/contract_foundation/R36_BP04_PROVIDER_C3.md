# r36 bp04 provider observation/delivery limited C3 reference model

本页记录 CT411 对 bp04 **Provider observation / physical delivery / migration and recovery 79 父**的
limited C3 reference model：仅 Provider Convergence 写本类事实、raw producer 需认证、
operation/attempt/Binding revision 三字段非空、物理投递非 Dispatch authority、migration
succeeded/failed/unknown 三态、recovery 仅 exact succeeded。不覆盖 79 父全部要求，也不声明真实 source/current、读取、持久事务、fencing、
runtime/Gate、C4–C7 或成熟度。

## Coverage（79 父逐项）

0 encoded / 0 partial / 79 out-of-scope。判据：encoded = 专用谓词；partial = 部分检查；out = 无父专属
路径。ProviderObservation 为无父绑定 fixture，故全部 out。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-04-0438 | R4W-0438 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0439 | R4W-0439 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0440 | R4W-0440 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0441 | R4W-0441 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0442 | R4W-0442 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0443 | R4W-0443 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0444 | R4W-0444 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0445 | R4W-0445 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0446 | R4W-0446 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0447 | R4W-0447 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0448 | R4W-0448 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0449 | R4W-0449 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0450 | R4W-0450 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0451 | R4W-0451 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0452 | R4W-0452 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0453 | R4W-0453 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0454 | R4W-0454 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0455 | R4W-0455 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0456 | R4W-0456 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0457 | R4W-0457 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0458 | R4W-0458 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0459 | R4W-0459 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0460 | R4W-0460 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0461 | R4W-0461 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0462 | R4W-0462 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0463 | R4W-0463 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0464 | R4W-0464 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0465 | R4W-0465 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0466 | R4W-0466 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0467 | R4W-0467 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0468 | R4W-0468 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0469 | R4W-0469 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0470 | R4W-0470 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0471 | R4W-0471 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0472 | R4W-0472 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0473 | R4W-0473 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0474 | R4W-0474 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0475 | R4W-0475 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0476 | R4W-0476 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0477 | R4W-0477 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0478 | R4W-0478 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0479 | R4W-0479 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0480 | R4W-0480 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0481 | R4W-0481 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0482 | R4W-0482 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0483 | R4W-0483 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0484 | R4W-0484 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0485 | R4W-0485 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0486 | R4W-0486 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0487 | R4W-0487 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0488 | R4W-0488 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0489 | R4W-0489 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0490 | R4W-0490 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0491 | R4W-0491 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0492 | R4W-0492 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0493 | R4W-0493 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0494 | R4W-0494 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0495 | R4W-0495 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0496 | R4W-0496 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0497 | R4W-0497 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0498 | R4W-0498 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0499 | R4W-0499 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0500 | R4W-0500 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0501 | R4W-0501 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0502 | R4W-0502 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0503 | R4W-0503 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0504 | R4W-0504 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0505 | R4W-0505 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0506 | R4W-0506 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0507 | R4W-0507 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0508 | R4W-0508 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0509 | R4W-0509 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0738 | R4W-0738 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0749 | R4W-0749 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0780 | R4W-0780 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0781 | R4W-0781 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0782 | R4W-0782 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0783 | R4W-0783 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |
| O-04-0784 | R4W-0784 | Provider observation / physical delivery / migration and recovery | out | generic-fixture-only |

## What the model checks (all shallow/partial)

- convergence_only：仅 Convergence 写、raw producer authenticated。
- binding：operation/attempt/Binding revision 非空（非 exact/CAS）。
- delivery：观察不授权 Dispatch。
- migration：succeeded/failed/unknown 三态，unknown fields fail closed。
- recovery：仅 exact succeeded + current。

既有覆盖：CT350/CT351 已 accepted 有限 C3，提供 exact operation/attempt、Binding/configuration、
identity、locator/authentication、payload/sequence/observed_at 与 13 项定向测试；本片不重复、只作背景。

未编码：Provider 具体事实类型、physical delivery 协议、migration 字段映射、recovery 的 crash/fencing、
raw producer 的信任链。

## Tests

test_bp04_provider.py 5 个 case：convergence、binding、delivery、migration、recovery。
运行 python3 spec/contract/reference_models/bp04_provider_v1/test_bp04_provider.py → PASS 5 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；producer/fields 是 fixture premise。
- 8,600 父 C3 全域 all open；79 父全部 out（仅通用 fixture）；本片未关闭任何父；其中
  5,186 父尚无 matrix 入口（bp04 余 739；含 312 bp01 原父）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
