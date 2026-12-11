# r36 BP00 OAD/use shape-only C3 reference model

CT434 为 11 父（0 encoded / 0 partial / 11 out）记录矩阵入口。每行仍 `open` / `not_executed`。

## Coverage（11 父逐项）

0 encoded / 0 partial / 11 out。测试覆盖 3 个 fixture case。使用 [CT315](../CT315_R36_OAD_USE_DISPOSITION.md) 中与 BP00 原义务表相交的父集合。work 逐项取 `current_delta_work_ids`，由 R36 work 的 `direct_parent_ids` 反向核对。phase 取同一父在 r34 transaction disposition 保留的 `current_phase`，原 `work_ids` 与 r34 work 的父键互证。
各行 `out` 的原因是 fixture 仅接收合成标签。逐行标出尚未编码的原要求主题。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-00-0404 | OU36-AT-W01\|OU36-K08 | 适用当前policy输入取得/核验→OAD评价发行；不是先发另一个Evaluationfact | out | 未编码「Operation Authorization fact policy evaluation」的 OAD/use 父谓词。 |
| O-00-0405 | OU36-AT-W02\|OU36-AT-W12\|OU36-K01\|OU36-K02\|OU36-K03\|OU36-K04\|OU36-K05\|OU36-K06\|OU36-K07\|OU36-K08\|OU36-K09\|OU36-K10\|OU36-K11 | 仅实际approvalrequired：原Decision/Grant及reservation输入→OAD评价；原决定/请求/观察不互相替代 | out | 未编码「Operation Authorization fact approval input」的 OAD/use 父谓词。 |
| O-00-0406 | OU36-AT-W03\|OU36-K08 | 实际适用Grant/ancestor/source输入→OAD评价；actualconsumer再核 | out | 未编码「Operation Authorization fact current-grant evaluation」的 OAD/use 父谓词。 |
| O-00-0407 | OU36-AT-W04\|OU36-K03\|OU36-K09\|OU36-K12 | 完整评价/发行；实际effect另acceptedboundary | out | 未编码「Operation Authorization fact operation authorization decision」的 OAD/use 父谓词。 |
| O-00-0408 | OU36-AT-W05\|OU36-AT-W12\|OU36-K01\|OU36-K02\|OU36-K03\|OU36-K04\|OU36-K05\|OU36-K06\|OU36-K07\|OU36-K08\|OU36-K09\|OU36-K10\|OU36-K11\|OU36-K12 | 本owner完整OADcommit/恢复；仅需finiteapproval的authorized分支另AT-W12 | out | 未编码「Operation Authorization transaction immutable operation decision」的 OAD/use 父谓词。 |
| O-00-0409 | OU36-AT-W06\|OU36-K02 | 已有合法actor输入→OAD发行绑定；实际消费核同actor | out | 未编码「Operation Authorization transaction actor binding」的 OAD/use 父谓词。 |
| O-00-0410 | OU36-AT-W07\|OU36-K06 | 仅实际OAD适用branch发行；initialadmission/parentspawn/已建instance各原phase | out | 未编码「Operation Authorization transaction target binding」的 OAD/use 父谓词。 |
| O-00-0411 | OU36-AT-W08\|OU36-K06 | 精确请求→OAD发行/幂等，actualconsumer核同payload | out | 未编码「Operation Authorization transaction payload binding」的 OAD/use 父谓词。 |
| O-00-0412 | OU36-AT-W09\|OU36-K08 | 发行时核/绑定输入→actualconsumer各自acceptedboundary重验 | out | 未编码「Operation Authorization transaction current input binding」的 OAD/use 父谓词。 |
| O-00-0413 | OU36-AT-W10\|OU36-AT-W12\|OU36-K01\|OU36-K02\|OU36-K03\|OU36-K04\|OU36-K05\|OU36-K06\|OU36-K07\|OU36-K08\|OU36-K09\|OU36-K10\|OU36-K11\|OU36-K12 | 同请求发行/恢复/replay；actualuse仍独立current核 | out | 未编码「Operation Authorization transaction idempotency key binding」的 OAD/use 父谓词。 |
| O-00-0414 | OU36-AT-W11\|OU36-K08\|OU36-K10\|OU36-K11\|OU36-K12 | ordinaryeffect acceptedboundary；exactOAD A/B披露各独立原前置 | out | 未编码「Operation Authorization」的 OAD/use 父谓词。 |

## Fixture verification

运行 `python3 -B spec/contract/reference_models/bp00_oad_use_v1/test_bp00_oad_use.py`。校验合成标签的存在与类型。父谓词、真实 source/current、合法读取、
持久或物理事务、fencing、runtime/Gate、C4–C7 与成熟度留待后继验收。
