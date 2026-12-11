# r36 bp05 subject-branches/evaluation limited C3 reference model

本页记录 CT422 对 bp05 **subject-branches 86 + evaluation 59 = 145 父**的 limited C3 reference
model：EvaluationDecision satisfied/not-satisfied/unresolved（satisfied 需 evidence）、九分支封闭集合、
branch 需 subject、coverage sanity（非 aggregate-override 规则）。不覆盖任何父专属要求（仅通用 fixture），也不声明真实 source/current、
读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。权威：member10:241-248（EvaluationDecision）+ member11:103-130（subject branches）+ ADR-BP05-004-R1/
002-R1。

## Coverage（145 父逐项）

0 encoded / 3 partial / 142 out-of-scope（0291/0293/0361）。判据：encoded = 专用谓词；partial = 部分检查；out = 无父
专属路径。Evaluation 为无父绑定 fixture，故全部 out。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-05-0244 | B5-W0198 | evaluation | out | generic-fixture-only |
| O-05-0245 | B5-W0199 | evaluation | out | generic-fixture-only |
| O-05-0246 | B5-W0200 | evaluation | out | generic-fixture-only |
| O-05-0247 | B5-W0201 | evaluation | out | generic-fixture-only |
| O-05-0248 | B5-W0202 | evaluation | out | generic-fixture-only |
| O-05-0250 | B5-W0203 | evaluation | out | generic-fixture-only |
| O-05-0251 | B5-W0204 | evaluation | out | generic-fixture-only |
| O-05-0252 | B5-W0205 | evaluation | out | generic-fixture-only |
| O-05-0253 | B5-W0206 | evaluation | out | generic-fixture-only |
| O-05-0254 | B5-W0207 | evaluation | out | generic-fixture-only |
| O-05-0255 | B5-W0208 | evaluation | out | generic-fixture-only |
| O-05-0256 | B5-W0209 | evaluation | out | generic-fixture-only |
| O-05-0257 | B5-W0210 | evaluation | out | generic-fixture-only |
| O-05-0258 | B5-W0211 | evaluation | out | generic-fixture-only |
| O-05-0259 | B5-W0212 | evaluation | out | generic-fixture-only |
| O-05-0260 | B5-W0213 | evaluation | out | generic-fixture-only |
| O-05-0261 | B5-W0214 | evaluation | out | generic-fixture-only |
| O-05-0262 | B5-W0215 | evaluation | out | generic-fixture-only |
| O-05-0263 | B5-W0216 | evaluation | out | generic-fixture-only |
| O-05-0264 | B5-W0217 | evaluation | out | generic-fixture-only |
| O-05-0265 | B5-W0218 | evaluation | out | generic-fixture-only |
| O-05-0266 | B5-W0219 | evaluation | out | generic-fixture-only |
| O-05-0267 | B5-W0220 | evaluation | out | generic-fixture-only |
| O-05-0268 | B5-W0221 | evaluation | out | generic-fixture-only |
| O-05-0269 | B5-W0222 | evaluation | out | generic-fixture-only |
| O-05-0270 | B5-W0223 | evaluation | out | generic-fixture-only |
| O-05-0271 | B5-W0224 | evaluation | out | generic-fixture-only |
| O-05-0272 | B5-W0225 | evaluation | out | generic-fixture-only |
| O-05-0273 | B5-W0226 | evaluation | out | generic-fixture-only |
| O-05-0274 | B5-W0227 | evaluation | out | generic-fixture-only |
| O-05-0275 | B5-W0228 | evaluation | out | generic-fixture-only |
| O-05-0276 | B5-W0229 | evaluation | out | generic-fixture-only |
| O-05-0277 | B5-W0230 | evaluation | out | generic-fixture-only |
| O-05-0278 | B5-W0231 | evaluation | out | generic-fixture-only |
| O-05-0279 | B5-W0232 | evaluation | out | generic-fixture-only |
| O-05-0280 | B5-W0233 | evaluation | out | generic-fixture-only |
| O-05-0281 | B5-W0234 | evaluation | out | generic-fixture-only |
| O-05-0282 | B5-W0235 | evaluation | out | generic-fixture-only |
| O-05-0283 | B5-W0236 | evaluation | out | generic-fixture-only |
| O-05-0284 | B5-W0237 | evaluation | out | generic-fixture-only |
| O-05-0285 | B5-W0238 | evaluation | out | generic-fixture-only |
| O-05-0286 | B5-W0239 | evaluation | out | generic-fixture-only |
| O-05-0287 | B5-W0240 | evaluation | out | generic-fixture-only |
| O-05-0288 | B5-W0241 | evaluation | out | generic-fixture-only |
| O-05-0289 | B5-W0242 | evaluation | out | generic-fixture-only |
| O-05-0290 | B5-W0243 | evaluation | out | generic-fixture-only |
| O-05-0291 | B5-W0244 | evaluation | partial | subset only |
| O-05-0292 | B5-W0245 | evaluation | out | generic-fixture-only |
| O-05-0293 | B5-W0246 | evaluation | partial | subset only |
| O-05-0294 | B5-W0247 | evaluation | out | generic-fixture-only |
| O-05-0295 | B5-W0248 | evaluation | out | generic-fixture-only |
| O-05-0296 | B5-W0249 | evaluation | out | generic-fixture-only |
| O-05-0297 | B5-W0250 | evaluation | out | generic-fixture-only |
| O-05-0298 | B5-W0251 | evaluation | out | generic-fixture-only |
| O-05-0299 | B5-W0252 | evaluation | out | generic-fixture-only |
| O-05-0300 | B5-W0253 | evaluation | out | generic-fixture-only |
| O-05-0301 | B5-W0254 | evaluation | out | generic-fixture-only |
| O-05-0302 | B5-W0255 | evaluation | out | generic-fixture-only |
| O-05-0361 | B5-W0314 | subject-branches | partial | subset only |
| O-05-0362 | B5-W0315 | subject-branches | out | generic-fixture-only |
| O-05-0363 | B5-W0316 | subject-branches | out | generic-fixture-only |
| O-05-0364 | B5-W0317 | subject-branches | out | generic-fixture-only |
| O-05-0365 | B5-W0318 | subject-branches | out | generic-fixture-only |
| O-05-0366 | B5-W0319 | subject-branches | out | generic-fixture-only |
| O-05-0367 | B5-W0320 | subject-branches | out | generic-fixture-only |
| O-05-0368 | B5-W0321 | subject-branches | out | generic-fixture-only |
| O-05-0369 | B5-W0322 | subject-branches | out | generic-fixture-only |
| O-05-0370 | B5-W0323 | subject-branches | out | generic-fixture-only |
| O-05-0371 | B5-W0324 | subject-branches | out | generic-fixture-only |
| O-05-0372 | B5-W0325 | subject-branches | out | generic-fixture-only |
| O-05-0373 | B5-W0326 | subject-branches | out | generic-fixture-only |
| O-05-0374 | B5-W0327 | subject-branches | out | generic-fixture-only |
| O-05-0375 | B5-W0328 | subject-branches | out | generic-fixture-only |
| O-05-0376 | B5-W0329 | subject-branches | out | generic-fixture-only |
| O-05-0377 | B5-W0330 | subject-branches | out | generic-fixture-only |
| O-05-0378 | B5-W0331 | subject-branches | out | generic-fixture-only |
| O-05-0379 | B5-W0332 | subject-branches | out | generic-fixture-only |
| O-05-0380 | B5-W0333 | subject-branches | out | generic-fixture-only |
| O-05-0381 | B5-W0334 | subject-branches | out | generic-fixture-only |
| O-05-0382 | B5-W0335 | subject-branches | out | generic-fixture-only |
| O-05-0383 | B5-W0336 | subject-branches | out | generic-fixture-only |
| O-05-0384 | B5-W0337 | subject-branches | out | generic-fixture-only |
| O-05-0385 | B5-W0338 | subject-branches | out | generic-fixture-only |
| O-05-0386 | B5-W0339 | subject-branches | out | generic-fixture-only |
| O-05-0387 | B5-W0340 | subject-branches | out | generic-fixture-only |
| O-05-0388 | B5-W0341 | subject-branches | out | generic-fixture-only |
| O-05-0389 | B5-W0342 | subject-branches | out | generic-fixture-only |
| O-05-0390 | B5-W0343 | subject-branches | out | generic-fixture-only |
| O-05-0391 | B5-W0344 | subject-branches | out | generic-fixture-only |
| O-05-0392 | B5-W0345 | subject-branches | out | generic-fixture-only |
| O-05-0393 | B5-W0346 | subject-branches | out | generic-fixture-only |
| O-05-0394 | B5-W0347 | subject-branches | out | generic-fixture-only |
| O-05-0395 | B5-W0348 | subject-branches | out | generic-fixture-only |
| O-05-0396 | B5-W0349 | subject-branches | out | generic-fixture-only |
| O-05-0397 | B5-W0350 | subject-branches | out | generic-fixture-only |
| O-05-0398 | B5-W0351 | subject-branches | out | generic-fixture-only |
| O-05-0399 | B5-W0352 | subject-branches | out | generic-fixture-only |
| O-05-0400 | B5-W0353 | subject-branches | out | generic-fixture-only |
| O-05-0401 | B5-W0354 | subject-branches | out | generic-fixture-only |
| O-05-0402 | B5-W0355 | subject-branches | out | generic-fixture-only |
| O-05-0403 | B5-W0356 | subject-branches | out | generic-fixture-only |
| O-05-0404 | B5-W0357 | subject-branches | out | generic-fixture-only |
| O-05-0405 | B5-W0358 | subject-branches | out | generic-fixture-only |
| O-05-0406 | B5-W0359 | subject-branches | out | generic-fixture-only |
| O-05-0407 | B5-W0360 | subject-branches | out | generic-fixture-only |
| O-05-0408 | B5-W0361 | subject-branches | out | generic-fixture-only |
| O-05-0409 | B5-W0362 | subject-branches | out | generic-fixture-only |
| O-05-0410 | B5-W0363 | subject-branches | out | generic-fixture-only |
| O-05-0411 | B5-W0364 | subject-branches | out | generic-fixture-only |
| O-05-0412 | B5-W0365 | subject-branches | out | generic-fixture-only |
| O-05-0413 | B5-W0366 | subject-branches | out | generic-fixture-only |
| O-05-0414 | B5-W0367 | subject-branches | out | generic-fixture-only |
| O-05-0415 | B5-W0368 | subject-branches | out | generic-fixture-only |
| O-05-0416 | B5-W0369 | subject-branches | out | generic-fixture-only |
| O-05-0417 | B5-W0370 | subject-branches | out | generic-fixture-only |
| O-05-0418 | B5-W0371 | subject-branches | out | generic-fixture-only |
| O-05-0419 | B5-W0372 | subject-branches | out | generic-fixture-only |
| O-05-0420 | B5-W0373 | subject-branches | out | generic-fixture-only |
| O-05-0421 | B5-W0374 | subject-branches | out | generic-fixture-only |
| O-05-0422 | B5-W0375 | subject-branches | out | generic-fixture-only |
| O-05-0423 | B5-W0376 | subject-branches | out | generic-fixture-only |
| O-05-0424 | B5-W0377 | subject-branches | out | generic-fixture-only |
| O-05-0425 | B5-W0378 | subject-branches | out | generic-fixture-only |
| O-05-0426 | B5-W0379 | subject-branches | out | generic-fixture-only |
| O-05-0427 | B5-W0380 | subject-branches | out | generic-fixture-only |
| O-05-0428 | B5-W0381 | subject-branches | out | generic-fixture-only |
| O-05-0429 | B5-W0382 | subject-branches | out | generic-fixture-only |
| O-05-0430 | B5-W0383 | subject-branches | out | generic-fixture-only |
| O-05-0431 | B5-W0384 | subject-branches | out | generic-fixture-only |
| O-05-0432 | B5-W0385 | subject-branches | out | generic-fixture-only |
| O-05-0433 | B5-W0386 | subject-branches | out | generic-fixture-only |
| O-05-0434 | B5-W0387 | subject-branches | out | generic-fixture-only |
| O-05-0435 | B5-W0388 | subject-branches | out | generic-fixture-only |
| O-05-0436 | B5-W0389 | subject-branches | out | generic-fixture-only |
| O-05-0437 | B5-W0390 | subject-branches | out | generic-fixture-only |
| O-05-0438 | B5-W0391 | subject-branches | out | generic-fixture-only |
| O-05-0439 | B5-W0392 | subject-branches | out | generic-fixture-only |
| O-05-0440 | B5-W0393 | subject-branches | out | generic-fixture-only |
| O-05-0441 | B5-W0394 | subject-branches | out | generic-fixture-only |
| O-05-0442 | B5-W0395 | subject-branches | out | generic-fixture-only |
| O-05-0443 | B5-W0396 | subject-branches | out | generic-fixture-only |
| O-05-0444 | B5-W0397 | subject-branches | out | generic-fixture-only |
| O-05-0445 | B5-W0398 | subject-branches | out | generic-fixture-only |
| O-05-0846 | B5-W0799 | subject-branches | out | generic-fixture-only |
| O-05-0853 | B5-W0805 | evaluation | out | generic-fixture-only |

## What the model checks (all shallow/generic)

- evaluate：三 token + satisfied 需 valid evidence；unresolved 不得 valid；九 branch。
- branch_subject：九分支封闭集合 + subject 非空。
- coverage_sanity：covered <= total（sanity，不是 aggregate-override）。

未编码：每 branch 的 typed canonical content Digest、每 Gate 的 branch 绑定、evidence schema、
aggregate-override 规则、EvaluationDecision 绑定全部 metric results、13 Gate 闭包。

## Tests

test_bp05_eval.py 3 个 case：evaluate、branch、aggregate。
运行 python3 spec/contract/reference_models/bp05_eval_v1/test_bp05_eval.py → PASS 3 / FAILED 0；
需默认解释器（非 -O，脚本已硬拦）。本机 Docker 不可用（docker: command not found），按用户规则
使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；gate/branch 是 fixture premise。
- 8,600 父 C3 全域 all open；bp05 remaining 805，扣除 CT420 141 + CT421 128 后，本片登记 145，归入 bp05 余 391；其余累计余量
  4,033（去重 4,065；含 312 bp01 原父；按切片累计口径）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
