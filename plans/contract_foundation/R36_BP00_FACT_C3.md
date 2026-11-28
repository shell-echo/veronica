# r36 bp00 fact-authority-matrix limited C3 reference model

本页记录 CT395 对 bp00 fact-authority-matrix 128 父的 limited C3 reference model：仅原文 writer 拥有
original ExecutionIntent/ExecutionGrant/commercial entitlement/settlement/ClientApplication/
ServicePrincipal/Tenant/Principal/canonical local identity mapping；下游副本/consumer 不获决定权；
Veronica 不加入 Business Application 事务；跨 owner 收敛用 signed/versioned source + verified
projection，source 不可用 fail closed；本地 Lineage/Identity 事务在适用分支共同提交。不覆盖 128 父
全部要求，也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（128 父逐项）

0 encoded / 128 partial / 0 out-of-scope。判据：encoded = 专用谓词；partial = 仅通用前置/部分检查；
out = 无代码路径；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-00-0354 | BW-W0347 | fact-authority-matrix | partial | generic precondition only |
| O-00-0355 | BW-W0348 | fact-authority-matrix | partial | generic precondition only |
| O-00-0356 | BW-W0349 | fact-authority-matrix | partial | generic precondition only |
| O-00-0357 | BW-W0350 | fact-authority-matrix | partial | generic precondition only |
| O-00-0358 | BW-W0351 | fact-authority-matrix | partial | generic precondition only |
| O-00-0359 | BW-W0352 | fact-authority-matrix | partial | generic precondition only |
| O-00-0360 | BW-W0353 | fact-authority-matrix | partial | generic precondition only |
| O-00-0361 | BW-W0354 | fact-authority-matrix | partial | generic precondition only |
| O-00-0362 | BW-W0355 | fact-authority-matrix | partial | generic precondition only |
| O-00-0363 | BW-W0356 | fact-authority-matrix | partial | generic precondition only |
| O-00-0364 | BW-W0357 | fact-authority-matrix | partial | generic precondition only |
| O-00-0365 | BW-W0358 | fact-authority-matrix | partial | generic precondition only |
| O-00-0366 | BW-W0359 | fact-authority-matrix | partial | generic precondition only |
| O-00-0367 | BW-W0360 | fact-authority-matrix | partial | generic precondition only |
| O-00-0368 | BW-W0361 | fact-authority-matrix | partial | generic precondition only |
| O-00-0369 | BW-W0362 | fact-authority-matrix | partial | generic precondition only |
| O-00-0370 | BW-W0363 | fact-authority-matrix | partial | generic precondition only |
| O-00-0371 | BW-W0364 | fact-authority-matrix | partial | generic precondition only |
| O-00-0372 | BW-W0365 | fact-authority-matrix | partial | generic precondition only |
| O-00-0373 | BW-W0366 | fact-authority-matrix | partial | generic precondition only |
| O-00-0374 | BW-W0367 | fact-authority-matrix | partial | generic precondition only |
| O-00-0375 | BW-W0368 | fact-authority-matrix | partial | generic precondition only |
| O-00-0376 | BW-W0369 | fact-authority-matrix | partial | generic precondition only |
| O-00-0377 | BW-W0370 | fact-authority-matrix | partial | generic precondition only |
| O-00-0378 | BW-W0371 | fact-authority-matrix | partial | generic precondition only |
| O-00-0379 | BW-W0372 | fact-authority-matrix | partial | generic precondition only |
| O-00-0380 | BW-W0373 | fact-authority-matrix | partial | generic precondition only |
| O-00-0381 | BW-W0374 | fact-authority-matrix | partial | generic precondition only |
| O-00-0382 | BW-W0375 | fact-authority-matrix | partial | generic precondition only |
| O-00-0383 | BW-W0376 | fact-authority-matrix | partial | generic precondition only |
| O-00-0384 | BW-W0377 | fact-authority-matrix | partial | generic precondition only |
| O-00-0385 | BW-W0378 | fact-authority-matrix | partial | generic precondition only |
| O-00-0386 | BW-W0379 | fact-authority-matrix | partial | generic precondition only |
| O-00-0387 | BW-W0380 | fact-authority-matrix | partial | generic precondition only |
| O-00-0388 | BW-W0381 | fact-authority-matrix | partial | generic precondition only |
| O-00-0389 | BW-W0382 | fact-authority-matrix | partial | generic precondition only |
| O-00-0390 | BW-W0383 | fact-authority-matrix | partial | generic precondition only |
| O-00-0391 | BW-W0384 | fact-authority-matrix | partial | generic precondition only |
| O-00-0392 | BW-W0385 | fact-authority-matrix | partial | generic precondition only |
| O-00-0393 | BW-W0386 | fact-authority-matrix | partial | generic precondition only |
| O-00-0394 | BW-W0387 | fact-authority-matrix | partial | generic precondition only |
| O-00-0395 | BW-W0388 | fact-authority-matrix | partial | generic precondition only |
| O-00-0396 | BW-W0389 | fact-authority-matrix | partial | generic precondition only |
| O-00-0397 | BW-W0390 | fact-authority-matrix | partial | generic precondition only |
| O-00-0398 | BW-W0391 | fact-authority-matrix | partial | generic precondition only |
| O-00-0399 | BW-W0392 | fact-authority-matrix | partial | generic precondition only |
| O-00-0400 | BW-W0393 | fact-authority-matrix | partial | generic precondition only |
| O-00-0401 | BW-W0394 | fact-authority-matrix | partial | generic precondition only |
| O-00-0402 | BW-W0395 | fact-authority-matrix | partial | generic precondition only |
| O-00-0403 | BW-W0396 | fact-authority-matrix | partial | generic precondition only |
| O-00-0415 | BW-W0397 | fact-authority-matrix | partial | generic precondition only |
| O-00-0416 | BW-W0398 | fact-authority-matrix | partial | generic precondition only |
| O-00-0417 | BW-W0399 | fact-authority-matrix | partial | generic precondition only |
| O-00-0418 | BW-W0400 | fact-authority-matrix | partial | generic precondition only |
| O-00-0419 | BW-W0401 | fact-authority-matrix | partial | generic precondition only |
| O-00-0420 | BW-W0402 | fact-authority-matrix | partial | generic precondition only |
| O-00-0421 | BW-W0403 | fact-authority-matrix | partial | generic precondition only |
| O-00-0422 | BW-W0404 | fact-authority-matrix | partial | generic precondition only |
| O-00-0423 | BW-W0405 | fact-authority-matrix | partial | generic precondition only |
| O-00-0424 | BW-W0406 | fact-authority-matrix | partial | generic precondition only |
| O-00-0425 | BW-W0407 | fact-authority-matrix | partial | generic precondition only |
| O-00-0426 | BW-W0408 | fact-authority-matrix | partial | generic precondition only |
| O-00-0427 | BW-W0409 | fact-authority-matrix | partial | generic precondition only |
| O-00-0428 | BW-W0410 | fact-authority-matrix | partial | generic precondition only |
| O-00-0429 | BW-W0411 | fact-authority-matrix | partial | generic precondition only |
| O-00-0430 | BW-W0412 | fact-authority-matrix | partial | generic precondition only |
| O-00-0431 | BW-W0413 | fact-authority-matrix | partial | generic precondition only |
| O-00-0432 | BW-W0414 | fact-authority-matrix | partial | generic precondition only |
| O-00-0433 | BW-W0415 | fact-authority-matrix | partial | generic precondition only |
| O-00-0434 | BW-W0416 | fact-authority-matrix | partial | generic precondition only |
| O-00-0435 | BW-W0417 | fact-authority-matrix | partial | generic precondition only |
| O-00-0436 | BW-W0418 | fact-authority-matrix | partial | generic precondition only |
| O-00-0437 | BW-W0419 | fact-authority-matrix | partial | generic precondition only |
| O-00-0438 | BW-W0420 | fact-authority-matrix | partial | generic precondition only |
| O-00-0439 | BW-W0421 | fact-authority-matrix | partial | generic precondition only |
| O-00-0440 | BW-W0422 | fact-authority-matrix | partial | generic precondition only |
| O-00-0441 | BW-W0423 | fact-authority-matrix | partial | generic precondition only |
| O-00-0442 | BW-W0424 | fact-authority-matrix | partial | generic precondition only |
| O-00-0443 | BW-W0425 | fact-authority-matrix | partial | generic precondition only |
| O-00-0444 | BW-W0426 | fact-authority-matrix | partial | generic precondition only |
| O-00-0445 | BW-W0427 | fact-authority-matrix | partial | generic precondition only |
| O-00-0446 | BW-W0428 | fact-authority-matrix | partial | generic precondition only |
| O-00-0447 | BW-W0429 | fact-authority-matrix | partial | generic precondition only |
| O-00-0448 | BW-W0430 | fact-authority-matrix | partial | generic precondition only |
| O-00-0449 | BW-W0431 | fact-authority-matrix | partial | generic precondition only |
| O-00-0450 | BW-W0432 | fact-authority-matrix | partial | generic precondition only |
| O-00-0451 | BW-W0433 | fact-authority-matrix | partial | generic precondition only |
| O-00-0452 | BW-W0434 | fact-authority-matrix | partial | generic precondition only |
| O-00-0453 | BW-W0435 | fact-authority-matrix | partial | generic precondition only |
| O-00-0454 | BW-W0436 | fact-authority-matrix | partial | generic precondition only |
| O-00-0455 | BW-W0437 | fact-authority-matrix | partial | generic precondition only |
| O-00-0456 | BW-W0438 | fact-authority-matrix | partial | generic precondition only |
| O-00-0457 | BW-W0439 | fact-authority-matrix | partial | generic precondition only |
| O-00-0458 | BW-W0440 | fact-authority-matrix | partial | generic precondition only |
| O-00-0459 | BW-W0441 | fact-authority-matrix | partial | generic precondition only |
| O-00-0460 | BW-W0442 | fact-authority-matrix | partial | generic precondition only |
| O-00-0461 | BW-W0443 | fact-authority-matrix | partial | generic precondition only |
| O-00-0462 | BW-W0444 | fact-authority-matrix | partial | generic precondition only |
| O-00-0463 | BW-W0445 | fact-authority-matrix | partial | generic precondition only |
| O-00-0464 | BW-W0446 | fact-authority-matrix | partial | generic precondition only |
| O-00-0465 | BW-W0447 | fact-authority-matrix | partial | generic precondition only |
| O-00-0466 | BW-W0448 | fact-authority-matrix | partial | generic precondition only |
| O-00-0467 | BW-W0449 | fact-authority-matrix | partial | generic precondition only |
| O-00-0468 | BW-W0450 | fact-authority-matrix | partial | generic precondition only |
| O-00-0469 | BW-W0451 | fact-authority-matrix | partial | generic precondition only |
| O-00-0470 | BW-W0452 | fact-authority-matrix | partial | generic precondition only |
| O-00-0471 | BW-W0453 | fact-authority-matrix | partial | generic precondition only |
| O-00-0472 | BW-W0454 | fact-authority-matrix | partial | generic precondition only |
| O-00-0473 | BW-W0455 | fact-authority-matrix | partial | generic precondition only |
| O-00-0474 | BW-W0456 | fact-authority-matrix | partial | generic precondition only |
| O-00-0475 | BW-W0457 | fact-authority-matrix | partial | generic precondition only |
| O-00-0476 | BW-W0458 | fact-authority-matrix | partial | generic precondition only |
| O-00-0477 | BW-W0459 | fact-authority-matrix | partial | generic precondition only |
| O-00-0478 | BW-W0460 | fact-authority-matrix | partial | generic precondition only |
| O-00-0479 | BW-W0461 | fact-authority-matrix | partial | generic precondition only |
| O-00-0480 | BW-W0462 | fact-authority-matrix | partial | generic precondition only |
| O-00-0481 | BW-W0463 | fact-authority-matrix | partial | generic precondition only |
| O-00-0482 | BW-W0464 | fact-authority-matrix | partial | generic precondition only |
| O-00-0483 | BW-W0465 | fact-authority-matrix | partial | generic precondition only |
| O-00-0484 | BW-W0466 | fact-authority-matrix | partial | generic precondition only |
| O-00-0485 | BW-W0467 | fact-authority-matrix | partial | generic precondition only |
| O-00-0486 | BW-W0468 | fact-authority-matrix | partial | generic precondition only |
| O-00-0487 | BW-W0469 | fact-authority-matrix | partial | generic precondition only |
| O-00-0488 | BW-W0470 | fact-authority-matrix | partial | generic precondition only |
| O-00-0489 | BW-W0471 | fact-authority-matrix | partial | generic precondition only |
| O-00-0490 | BW-W0472 | fact-authority-matrix | partial | generic precondition only |
| O-00-1046 | BW-W0853 | fact-authority-matrix | partial | generic precondition only |
| O-00-1047 | BW-W0854 | fact-authority-matrix | partial | generic precondition only |

## What the model checks (all shallow/partial)

- owns：writer 拥有 fact、consumer 不在 writer 集合。
- copy_not_decision：副本/consumer 不得决定。
- transaction_boundary：Veronica 不加入跨 owner 事务。
- convergence：signed/versioned + verified projection，不可用 fail closed。
- local_commit：同分支必须同事务提交。

未编码：每个 fact 的原 writer 逐一映射、BusinessApplication 事务边界细节、signed/versioned source
的签名/版本验证、projection 的 verified 语义、跨 owner 收敛的完整流程、Lineage/Identity 分支条件。

## Tests

test_bp00_fact.py 5 个 case：writer、copy、transaction、convergence、local commit。
运行 python3 spec/contract/reference_models/bp00_fact_v1/test_bp00_fact.py → PASS 5 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；writer/fact 是 fixture premise。
- 876 行 bp00 C3 全 open；128 父（0 encoded/128 partial）有本片子覆盖、0 父 out；本片未动 8,472 父；
  其中 6,371 父（313 bp00 + 6,058 其他域）尚无矩阵入口。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
