# r36 bp02 decision-carrier/public-target/boundary limited C3 reference model

本页记录 CT382 对 bp02 的 common-governed-decision 22 + public-target-baseline 19 + cross-owner-boundary
9 = 50 父的 limited C3 reference model：载体精确绑定 identity/Digest/actor/subject/scope/purpose/
operation/payload/idempotency/policy/current-inputs，缺 scope 不是 wildcard；decision/local successor/
claim/intent 同本地事务 co-commit；same key/payload 同 outcome，changed/stale/lineage/Digest 错拒绝；
denied/unresolved 是不可变观察而非 positive head；zero target 显式选择且不授予 Port/Profile/
classification/promise/promotion；BP02 只写本 member 语义、cache 非 canonical、Lease/fencing/activation
仍属 BP04/BP03/BP05。不覆盖 50 父全部要求，也不声明真实 source/current、读取、持久事务、fencing、
runtime/Gate、C4–C7 或成熟度。

## Coverage（50 父逐项）

13 encoded / 25 partial / 12 out-of-scope。判据：encoded = 专用谓词；partial = 仅通用前置/部分检查；
out = 无代码路径；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-02-0212 | R5W-0204 | cross-owner-boundary | partial | subset only |
| O-02-0411 | R5W-0403 | cross-owner-boundary | partial | subset only |
| O-02-0412 | R5W-0404 | cross-owner-boundary | out | not modeled |
| O-02-0413 | R5W-0405 | cross-owner-boundary | out | not modeled |
| O-02-0414 | R5W-0406 | common-governed-decision | partial | subset only |
| O-02-0415 | R5W-0407 | common-governed-decision | encoded | dedicated predicate |
| O-02-0416 | R5W-0408 | common-governed-decision | encoded | dedicated predicate |
| O-02-0417 | R5W-0409 | common-governed-decision | encoded | dedicated predicate |
| O-02-0418 | R5W-0410 | common-governed-decision | partial | subset only |
| O-02-0419 | R5W-0411 | common-governed-decision | encoded | dedicated predicate |
| O-02-0420 | R5W-0412 | common-governed-decision | encoded | dedicated predicate |
| O-02-0421 | R5W-0413 | common-governed-decision | encoded | dedicated predicate |
| O-02-0422 | R5W-0414 | common-governed-decision | encoded | dedicated predicate |
| O-02-0423 | R5W-0415 | common-governed-decision | encoded | dedicated predicate |
| O-02-0424 | R5W-0416 | common-governed-decision | encoded | dedicated predicate |
| O-02-0425 | R5W-0417 | common-governed-decision | encoded | dedicated predicate |
| O-02-0426 | R5W-0418 | common-governed-decision | partial | subset only |
| O-02-0427 | R5W-0419 | common-governed-decision | partial | subset only |
| O-02-0428 | R5W-0420 | common-governed-decision | partial | subset only |
| O-02-0429 | R5W-0421 | common-governed-decision | partial | subset only |
| O-02-0430 | R5W-0422 | common-governed-decision | partial | subset only |
| O-02-0431 | R5W-0423 | common-governed-decision | encoded | dedicated predicate |
| O-02-0432 | R5W-0424 | common-governed-decision | encoded | dedicated predicate |
| O-02-0433 | R5W-0425 | common-governed-decision | encoded | dedicated predicate |
| O-02-0434 | R5W-0426 | common-governed-decision | out | not modeled |
| O-02-0740 | R5W-0695 | cross-owner-boundary | out | not modeled |
| O-02-0741 | R5W-0696 | cross-owner-boundary | out | not modeled |
| O-02-0742 | R5W-0697 | cross-owner-boundary | partial | subset only |
| O-02-0743 | R5W-0698 | cross-owner-boundary | out | not modeled |
| O-02-0744 | R5W-0699 | cross-owner-boundary | partial | subset only |
| O-02-0745 | R5W-0700 | public-target-baseline | partial | subset only |
| O-02-0746 | R5W-0701 | public-target-baseline | partial | subset only |
| O-02-0747 | R5W-0702 | public-target-baseline | out | not modeled |
| O-02-0748 | R5W-0703 | public-target-baseline | partial | subset only |
| O-02-0749 | R5W-0704 | public-target-baseline | out | not modeled |
| O-02-0750 | R5W-0705 | public-target-baseline | out | not modeled |
| O-02-0751 | R5W-0706 | public-target-baseline | out | not modeled |
| O-02-0752 | R5W-0707 | public-target-baseline | partial | subset only |
| O-02-0753 | R5W-0708 | public-target-baseline | partial | subset only |
| O-02-0754 | R5W-0709 | public-target-baseline | partial | subset only |
| O-02-0755 | R5W-0710 | public-target-baseline | partial | subset only |
| O-02-0756 | R5W-0711 | public-target-baseline | partial | subset only |
| O-02-0757 | R5W-0712 | public-target-baseline | partial | subset only |
| O-02-0758 | R5W-0713 | public-target-baseline | partial | subset only |
| O-02-0969 | R5W-0920 | public-target-baseline | partial | subset only |
| O-02-0970 | R5W-0921 | public-target-baseline | partial | subset only |
| O-02-0971 | R5W-0922 | public-target-baseline | partial | subset only |
| O-02-0972 | R5W-0923 | public-target-baseline | out | not modeled |
| O-02-0973 | R5W-0924 | public-target-baseline | out | not modeled |
| O-02-0976 | R5W-0927 | common-governed-decision | partial | subset only |

## What the model actually encodes

- bind：11 项绑定非空；expected_absence 非 None；expected 提供时逐项比对；绑定与 replay 共享 key
  状态（payload 不符 → bind-mismatch）。
- replay：positive 与 negative 分账；同 key 异 payload/outcome → replay-conflict；denied 不进 positive head。
- zero_target：要求 selection_explicit，selected 必须 0，不得授予 Port/promise。
- co_commit：decision/local_successor/claim/intent 全真。
- replay：same key/payload 同 outcome；changed payload/outcome → replay-conflict。
- negative_is_not_transition：denied/unresolved 不得声称 positive head。
- zero_target：selected_members 必须 0；不得授予 Port/promise。
- boundary：不写其他 owner、不以复制 package/config 取得 scope。

未编码：载体 identity/revision 的 authority-issued 语义、DCD/classification/scope 的 current 证明、
durable publication intent、跨 owner BP04 传播/对账、public target 的 new revision 选择、BP05 witness/
qualification/freeze、member09 deferred 语义。

## Tests

test_bp02_carrier.py 10 个 case：normal/replay、missing binding、replaced binding、absent expected absence、co-commit、
replay conflict、negative not positive、zero target、boundary。
运行 python3 spec/contract/reference_models/bp02_carrier_v1/test_bp02_carrier.py → PASS 10 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；issuer/binding/target 是 fixture premise。
- 948 行 bp02 C3 全 open；50 父（13 encoded/25 partial）有本片子覆盖、12 父 out；本片未动 8,550 父；
  其余 946 个 bp02 父（898 表内 + 48 provider 表）与 7,604 个非 bp02 父仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
