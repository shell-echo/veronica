# r36 R30 Grant c3-meta shape-only C3 reference model

CT436 为 2 父（0 encoded / 0 partial / 2 out）记录矩阵入口。每行仍 `open` / `not_executed`。

## Coverage（2 父逐项）

0 encoded / 0 partial / 2 out。测试覆盖 3 个 fixture case。使用 [CT362](../CT362_R30_GRANT_REMAINING_PARENT_SEMANTICS.md) 中 c3-meta phase 的两条父项。矩阵 work、phase 逐行取 disposition 的 `work_ids`、`current_phase`，由 work 的 `original_parent_id`、`work_id`、`phase` 互证。
各行 `out` 的原因是 fixture 仅接收合成标签。逐行标出尚未编码的原要求主题。

| parent | work | phase | status | note |
|---|---|---|---|---|
| G30-O239 | RG-W0239 | c3-meta | out | 未编码 Grant profile 的资格、范围与成熟度边界。 |
| G30-O240 | RG-W0240 | c3-meta | out | 未编码具名正例和单故障反例的逐项义务。 |

## Fixture verification

运行 `python3 -B spec/contract/reference_models/r30_grant_meta_v1/test_r30_grant_meta.py`。校验合成标签的存在与类型。父谓词、真实 source/current、合法读取、
持久或物理事务、fencing、runtime/Gate、C4–C7 与成熟度留待后继验收。
