# r36 bp04 reliability profile/authorization limited C3 reference model

本页记录 CT418 对 bp04 **ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning
47 + current BP03R1 decision to authorized A-path application 41 = 88 父**的 limited C3 reference model：TF00/App planning 非权威、
profile current 才可评估、authorization 需 current BP03R1 决定。不覆盖任何父专属要求（仅通用
fixture），也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。
权威：ADR-BP04-009-R1 / ADR-BP04-002-R1 / member08。

## Coverage（88 父逐项）

0 encoded / 0 partial / 88 out-of-scope。判据：encoded = 专用谓词；partial = 部分检查；out = 无父
专属路径。ReliabilityProfile 为无父绑定 fixture，故全部 out。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-04-0109 | R4W-0109 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0110 | R4W-0110 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0111 | R4W-0111 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0112 | R4W-0112 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0113 | R4W-0113 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0114 | R4W-0114 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0115 | R4W-0115 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0116 | R4W-0116 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0117 | R4W-0117 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0118 | R4W-0118 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0119 | R4W-0119 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0120 | R4W-0120 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0121 | R4W-0121 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0122 | R4W-0122 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0123 | R4W-0123 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0124 | R4W-0124 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0125 | R4W-0125 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0126 | R4W-0126 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0127 | R4W-0127 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0128 | R4W-0128 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0129 | R4W-0129 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0130 | R4W-0130 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0131 | R4W-0131 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0132 | R4W-0132 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0133 | R4W-0133 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0134 | R4W-0134 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0135 | R4W-0135 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0136 | R4W-0136 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0137 | R4W-0137 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0138 | R4W-0138 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0139 | R4W-0139 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0140 | R4W-0140 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0141 | R4W-0141 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0663 | R4W-0663 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0664 | R4W-0664 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0665 | R4W-0665 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0666 | R4W-0666 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0667 | R4W-0667 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0668 | R4W-0668 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0669 | R4W-0669 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0670 | R4W-0670 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0671 | R4W-0671 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0672 | R4W-0672 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0673 | R4W-0673 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0674 | R4W-0674 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0675 | R4W-0675 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0676 | R4W-0676 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0677 | R4W-0677 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0678 | R4W-0678 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0679 | R4W-0679 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0680 | R4W-0680 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0681 | R4W-0681 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0682 | R4W-0682 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0683 | R4W-0683 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0684 | R4W-0684 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0685 | R4W-0685 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0686 | R4W-0686 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0687 | R4W-0687 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0688 | R4W-0688 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0689 | R4W-0689 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0690 | R4W-0690 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0691 | R4W-0691 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0692 | R4W-0692 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0693 | R4W-0693 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0694 | R4W-0694 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0695 | R4W-0695 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0696 | R4W-0696 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0697 | R4W-0697 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0698 | R4W-0698 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0699 | R4W-0699 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0700 | R4W-0700 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0701 | R4W-0701 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0702 | R4W-0702 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0703 | R4W-0703 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0704 | R4W-0704 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0734 | R4W-0734 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0739 | R4W-0739 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0744 | R4W-0744 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0748 | R4W-0748 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0752 | R4W-0752 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0754 | R4W-0754 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0765 | R4W-0765 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0766 | R4W-0766 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0767 | R4W-0767 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0768 | R4W-0768 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0769 | R4W-0769 | current BP03R1 decision to authorized A-path application | out | generic-fixture-only |
| O-04-0800 | R4W-0800 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |
| O-04-0801 | R4W-0801 | ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning | out | generic-fixture-only |

## What the model checks (all shallow/generic)

- issue：planning 非权威 + 必须是 Reliability Profile Authority。
- evaluate：satisfied/not_satisfied/unknown，仅 satisfied 正向 + current。
- authorize：current + BP03R1 + admission allowed（denied/unresolved 拒绝）。

未编码：RPA 发行者身份/CAS、三值 evaluation 全表、decision 的 ledger/scope/payload 绑定、A-path
完整授权链。4,488 为按切片累计口径（不可由单一 CSV 复算）。

## Tests

test_bp04_reliability.py 3 个 case：issue、evaluate、authorize。
运行 python3 spec/contract/reference_models/bp04_reliability_v1/test_bp04_reliability.py → PASS 3 /
FAILED 0；需默认解释器（非 -O，脚本已硬拦）。本机 Docker 不可用（docker: command not found），按
用户规则使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；profile/decision 是 fixture premise。
- 8,600 父 C3 全域 all open；88 父全部 out（仅通用 fixture）；本片未关闭任何父；其中 4,488 父尚无
  matrix 入口（bp04 余 41；含 312 bp01 原父）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
