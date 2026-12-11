# r36 bp04 publication/dispatch attempts limited C3 reference model

本页记录 CT416 对 bp04 **source publication / publication attempts 53 + new attempt / protected
observations / explicit reconciliation 50 = 103 父**的 limited C3 reference model：publication 精确绑
source identity/revision/Digest/transaction；attempt 仅 Dispatch Reliability 写、claim 先提交、同
dispatch 重放返回历史；observation current、reconciliation 显式。不覆盖任何父专属要求（仅通用
fixture），也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。
权威：ADR-BP04-001-R1（publication 53）+ ADR-BP04-003-R1（attempt 50；3 父见 ADR-BP04-005-R1）
+ member08。ADR-BP04-006 不属本片。

## Coverage（103 父逐项）

0 encoded / 0 partial / 103 out-of-scope。判据：encoded = 专用谓词；partial = 部分检查；out = 无父
专属路径。Publication 为无父绑定 fixture，故全部 out。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-04-0055 | R4W-0055 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0056 | R4W-0056 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0057 | R4W-0057 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0058 | R4W-0058 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0059 | R4W-0059 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0060 | R4W-0060 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0061 | R4W-0061 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0062 | R4W-0062 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0063 | R4W-0063 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0064 | R4W-0064 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0065 | R4W-0065 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0066 | R4W-0066 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0070 | R4W-0070 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0071 | R4W-0071 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0072 | R4W-0072 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0073 | R4W-0073 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0074 | R4W-0074 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0075 | R4W-0075 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0076 | R4W-0076 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0077 | R4W-0077 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0078 | R4W-0078 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0079 | R4W-0079 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0080 | R4W-0080 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0081 | R4W-0081 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0082 | R4W-0082 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0083 | R4W-0083 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0084 | R4W-0084 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0085 | R4W-0085 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0086 | R4W-0086 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0087 | R4W-0087 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0088 | R4W-0088 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0089 | R4W-0089 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0090 | R4W-0090 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0091 | R4W-0091 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0092 | R4W-0092 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0093 | R4W-0093 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0098 | R4W-0098 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0099 | R4W-0099 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0100 | R4W-0100 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0101 | R4W-0101 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0102 | R4W-0102 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0103 | R4W-0103 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0104 | R4W-0104 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0105 | R4W-0105 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0106 | R4W-0106 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0107 | R4W-0107 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0108 | R4W-0108 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0142 | R4W-0142 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0143 | R4W-0143 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0144 | R4W-0144 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0145 | R4W-0145 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0146 | R4W-0146 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0147 | R4W-0147 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0148 | R4W-0148 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0149 | R4W-0149 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0150 | R4W-0150 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0151 | R4W-0151 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0152 | R4W-0152 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0153 | R4W-0153 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0154 | R4W-0154 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0155 | R4W-0155 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0156 | R4W-0156 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0157 | R4W-0157 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0158 | R4W-0158 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0159 | R4W-0159 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0160 | R4W-0160 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0161 | R4W-0161 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0162 | R4W-0162 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0163 | R4W-0163 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0164 | R4W-0164 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0165 | R4W-0165 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0166 | R4W-0166 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0167 | R4W-0167 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0168 | R4W-0168 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0169 | R4W-0169 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0170 | R4W-0170 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0171 | R4W-0171 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0172 | R4W-0172 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0173 | R4W-0173 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0174 | R4W-0174 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0175 | R4W-0175 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0176 | R4W-0176 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0177 | R4W-0177 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0178 | R4W-0178 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0179 | R4W-0179 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0180 | R4W-0180 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0181 | R4W-0181 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0182 | R4W-0182 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0183 | R4W-0183 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0184 | R4W-0184 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0735 | R4W-0735 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0737 | R4W-0737 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0745 | R4W-0745 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0760 | R4W-0760 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0761 | R4W-0761 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0762 | R4W-0762 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0763 | R4W-0763 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0764 | R4W-0764 | source publication / publication attempts / incoming final application | out | generic-fixture-only |
| O-04-0770 | R4W-0770 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0771 | R4W-0771 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0772 | R4W-0772 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0773 | R4W-0773 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |
| O-04-0774 | R4W-0774 | new attempt / protected observations / explicit reconciliation | out | generic-fixture-only |

## What the model checks (all shallow/generic)

- bind：source identity/revision/Digest/transaction 四维非空（无 conflict 规则）。
- attempt：disposition 词表 + no-prior-dispatch 证明 + same-dispatch replay 历史。
- outcome：succeeded/failed/cancelled/unknown。
- owner_only：dispatch 知识仅 Dispatch Reliability 写。
- reconciliation：observation 入 digest + current + explicit。

未编码：publication attempt/receipt 的真实内容、same identity 不同 Digest conflict、InboxProcessingAttempt、
final IdempotentInboxReceipt、watermark、crash window、protected observation 集合、reconciliation
具体义务。

## Tests

test_bp04_publication.py 4 个 case：bind、attempt、owner、reconcile。
运行 python3 spec/contract/reference_models/bp04_publication_v1/test_bp04_publication.py → PASS 4 /
FAILED 0；需默认解释器（非 -O，脚本已硬拦）。本机 Docker 不可用（docker: command not found），按
用户规则使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；fields 是 fixture premise。
- 8,600 父 C3 全域 all open；103 父全部 out（仅通用 fixture）；本片未关闭任何父；其中 4,678 父尚无
  matrix 入口（bp04 余 231；含 312 bp01 原父；按切片入口累计，不可由单一 CSV 复算）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
