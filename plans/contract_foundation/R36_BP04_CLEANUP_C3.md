# r36 bp04 cleanup proposal/binding/endpoint limited C3 reference model

本页记录 CT413 对 bp04 **cleanup proposal / Binding authorization / issued Binding / final effect
auth / admission / one attempt / endpoint 147 父**（G-cleanup-finite 集合）的 limited C3 reference
model：retirement 仅退役 exact allocation-scoped resource（exactness 为 fixture），不授权 Workspace
merge/reset/delete/head mutation/writer reassignment（仅 5/7，resource key remap 与 positive Lease
未编码）；Binding 绑 allocation + one attempt（new identity 拒绝）；endpoint 需 final effect authorized。
权威：ADR-BP03-004-R1 + ADR-BP04-011-R1。不覆盖 147 父全部
要求，也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（147 父逐项）

0 encoded / 0 partial / 147 out-of-scope。判据：encoded = 专用谓词；partial = 部分检查；out = 无父
专属路径。Cleanup 为无父绑定 fixture，故全部 out。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-04-0297 | R4W-0297 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0298 | R4W-0298 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0299 | R4W-0299 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0300 | R4W-0300 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0301 | R4W-0301 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0302 | R4W-0302 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0303 | R4W-0303 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0304 | R4W-0304 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0305 | R4W-0305 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0306 | R4W-0306 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0307 | R4W-0307 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0308 | R4W-0308 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0309 | R4W-0309 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0310 | R4W-0310 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0311 | R4W-0311 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0312 | R4W-0312 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0313 | R4W-0313 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0314 | R4W-0314 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0315 | R4W-0315 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0316 | R4W-0316 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0317 | R4W-0317 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0318 | R4W-0318 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0319 | R4W-0319 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0320 | R4W-0320 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0321 | R4W-0321 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0322 | R4W-0322 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0323 | R4W-0323 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0324 | R4W-0324 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0325 | R4W-0325 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0326 | R4W-0326 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0327 | R4W-0327 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0328 | R4W-0328 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0329 | R4W-0329 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0330 | R4W-0330 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0331 | R4W-0331 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0332 | R4W-0332 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0333 | R4W-0333 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0334 | R4W-0334 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0335 | R4W-0335 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0336 | R4W-0336 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0337 | R4W-0337 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0338 | R4W-0338 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0339 | R4W-0339 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0340 | R4W-0340 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0341 | R4W-0341 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0342 | R4W-0342 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0343 | R4W-0343 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0344 | R4W-0344 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0345 | R4W-0345 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0346 | R4W-0346 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0347 | R4W-0347 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0348 | R4W-0348 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0349 | R4W-0349 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0350 | R4W-0350 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0351 | R4W-0351 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0352 | R4W-0352 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0353 | R4W-0353 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0354 | R4W-0354 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0355 | R4W-0355 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0356 | R4W-0356 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0357 | R4W-0357 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0358 | R4W-0358 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0359 | R4W-0359 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0360 | R4W-0360 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0361 | R4W-0361 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0362 | R4W-0362 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0363 | R4W-0363 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0364 | R4W-0364 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0365 | R4W-0365 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0366 | R4W-0366 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0367 | R4W-0367 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0368 | R4W-0368 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0369 | R4W-0369 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0370 | R4W-0370 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0371 | R4W-0371 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0372 | R4W-0372 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0373 | R4W-0373 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0374 | R4W-0374 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0375 | R4W-0375 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0376 | R4W-0376 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0377 | R4W-0377 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0378 | R4W-0378 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0379 | R4W-0379 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0380 | R4W-0380 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0381 | R4W-0381 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0382 | R4W-0382 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0383 | R4W-0383 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0384 | R4W-0384 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0385 | R4W-0385 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0386 | R4W-0386 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0387 | R4W-0387 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0388 | R4W-0388 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0389 | R4W-0389 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0390 | R4W-0390 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0391 | R4W-0391 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0392 | R4W-0392 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0393 | R4W-0393 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0394 | R4W-0394 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0395 | R4W-0395 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0396 | R4W-0396 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0397 | R4W-0397 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0398 | R4W-0398 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0399 | R4W-0399 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0400 | R4W-0400 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0401 | R4W-0401 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0402 | R4W-0402 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0403 | R4W-0403 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0404 | R4W-0404 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0405 | R4W-0405 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0406 | R4W-0406 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0407 | R4W-0407 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0408 | R4W-0408 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0409 | R4W-0409 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0410 | R4W-0410 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0411 | R4W-0411 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0412 | R4W-0412 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0413 | R4W-0413 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0414 | R4W-0414 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0415 | R4W-0415 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0416 | R4W-0416 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0417 | R4W-0417 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0418 | R4W-0418 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0419 | R4W-0419 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0420 | R4W-0420 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0421 | R4W-0421 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0422 | R4W-0422 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0423 | R4W-0423 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0424 | R4W-0424 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0425 | R4W-0425 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0426 | R4W-0426 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0427 | R4W-0427 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0428 | R4W-0428 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0429 | R4W-0429 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0430 | R4W-0430 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0431 | R4W-0431 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0432 | R4W-0432 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0433 | R4W-0433 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0434 | R4W-0434 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0435 | R4W-0435 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0436 | R4W-0436 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0437 | R4W-0437 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0755 | R4W-0755 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0805 | R4W-0805 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0806 | R4W-0806 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0807 | R4W-0807 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0808 | R4W-0808 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |
| O-04-0809 | R4W-0809 | cleanup proposal / Binding authorization / issued Binding / final effect auth / admission / one attempt / endpoint | out | generic-fixture-only |

## What the model checks (all shallow/generic)

- proposal：retire exact allocation-scoped resource；五类 Workspace mutation 拒绝。
- binding：current + one attempt + allocation 绑 new-identity 拒绝。
- admission：issued Binding + current inputs。
- endpoint：admission issued + final effect authorized + endpoint declared。

未编码：new-identity/payload/config bypass、call 前 claim/possibly-dispatched/unknown、negative Lease、
endpoint 认证 + admission/command/scope/fence 排序、late observation/collection、owner 分离、issued
Binding 内容、admission 具体谓词、final effect 真实证据。三个方法互不链接，无跨方法顺序证明。

## Tests

test_bp04_cleanup.py 4 个 case：proposal、binding、binding not current、endpoint。
运行 python3 spec/contract/reference_models/bp04_cleanup_v1/test_bp04_cleanup.py → PASS 4 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；allocation/scope 是 fixture premise。
- 8,600 父 C3 全域 all open；147 父全部 out（仅通用 fixture）；本片未关闭任何父；其中 4,964 父尚无
  matrix 入口（bp04 余 517；含 312 bp01 原父）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
