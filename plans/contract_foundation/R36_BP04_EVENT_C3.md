# r36 bp04 event append/read/operability limited C3 reference model

本页记录 CT412 对 bp04 **event append / pre-read parameters / post-read item / affected-authority
operability 75 父**的 limited C3 reference model：event 是 immutable append projection，不得创建/修复
source state；envelope sequence/cursor 下限 + gap 非空；pre-read declared cut（允许 replay，拒绝 guessed）；post-read
单调 fixture；operability boolean fixture。

## What the model checks不覆盖 75 父全部要求，也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、
C4–C7 或成熟度。

## Coverage（75 父逐项）

0 encoded / 0 partial / 75 out-of-scope。判据：encoded = 专用谓词；partial = 部分检查；out = 无父
专属路径。EventAppend 为无父绑定 fixture，故全部 out。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-04-0551 | R4W-0551 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0552 | R4W-0552 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0553 | R4W-0553 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0554 | R4W-0554 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0555 | R4W-0555 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0556 | R4W-0556 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0557 | R4W-0557 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0558 | R4W-0558 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0559 | R4W-0559 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0560 | R4W-0560 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0561 | R4W-0561 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0562 | R4W-0562 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0563 | R4W-0563 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0564 | R4W-0564 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0565 | R4W-0565 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0566 | R4W-0566 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0567 | R4W-0567 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0568 | R4W-0568 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0569 | R4W-0569 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0570 | R4W-0570 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0571 | R4W-0571 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0572 | R4W-0572 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0573 | R4W-0573 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0574 | R4W-0574 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0575 | R4W-0575 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0576 | R4W-0576 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0577 | R4W-0577 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0578 | R4W-0578 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0579 | R4W-0579 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0580 | R4W-0580 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0581 | R4W-0581 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0582 | R4W-0582 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0583 | R4W-0583 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0584 | R4W-0584 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0585 | R4W-0585 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0586 | R4W-0586 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0587 | R4W-0587 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0588 | R4W-0588 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0589 | R4W-0589 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0590 | R4W-0590 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0591 | R4W-0591 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0592 | R4W-0592 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0593 | R4W-0593 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0594 | R4W-0594 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0595 | R4W-0595 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0596 | R4W-0596 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0597 | R4W-0597 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0598 | R4W-0598 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0599 | R4W-0599 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0600 | R4W-0600 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0601 | R4W-0601 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0602 | R4W-0602 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0603 | R4W-0603 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0604 | R4W-0604 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0605 | R4W-0605 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0606 | R4W-0606 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0607 | R4W-0607 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0608 | R4W-0608 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0609 | R4W-0609 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0610 | R4W-0610 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0611 | R4W-0611 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0612 | R4W-0612 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0613 | R4W-0613 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0614 | R4W-0614 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0615 | R4W-0615 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0740 | R4W-0740 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0750 | R4W-0750 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0757 | R4W-0757 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0758 | R4W-0758 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0759 | R4W-0759 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0790 | R4W-0790 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0791 | R4W-0791 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0792 | R4W-0792 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0793 | R4W-0793 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |
| O-04-0794 | R4W-0794 | event append / pre-read parameters / post-read item / affected-authority operability | out | generic-fixture-only |

## What the model checks (all shallow/generic)

- append：event 不得创建 source state。
- envelope：sequence>=1、cursor>=0、gap 非空（无 stream identity/monotonic）。
- pre_read：declared cut 非空、不超 head、拒绝 guessed；允许 replay/backfill。
- post_read：cursor 单调 fixture（非 post-read 绑定语义）。
- operability：authority 不可操作即拒绝（fail closed）；boolean fixture，非三态。

未编码：PlatformEvent 的 source payload、append binding 9 字段（O-04-0560..0568）、envelope policy
具体规则、cursor/gap 表示、pre-read 参数集、post-read item 内容、affected-authority operability 三态。

## Tests

test_bp04_event.py 5 个 case：append、envelope、pre-read、post-read、operability。
运行 python3 spec/contract/reference_models/bp04_event_v1/test_bp04_event.py → PASS 5 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；event/fields 是 fixture premise。
- 8,600 父 C3 全域 all open；75 父全部 out（仅通用 fixture）；本片未关闭任何父；其中 5,111 父尚无
  matrix 入口（bp04 余 664；含 312 bp01 原父）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
