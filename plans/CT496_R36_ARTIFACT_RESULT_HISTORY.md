# CT496 r36 ContractArtifactGate 结果本地历史

`accepted`（有限 C3）。在单一主体、定义及指定发行者的合成日志内，验证结果首发、后继、撤回和历史恢复。

## 范围与权威

采用 CT312 选定的 accepted r36，依据 member11 第 182–191、203–217、327 行。
承接 [CT495](CT495_R36_ARTIFACT_RESULT_COMPARISON.md) 及 [结果追溯](contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md)，
关联 B5-W0481–0485、B5-W0802。以 CT485 的本地历史验证方式作实现比较。
日志绑定独立选定的定义、精确 Contract 主体与指定发行者。首发在期望缺席下写入，替换及撤回匹配唯一当前记录。
首发和替换重跑 CT495 核对同一评估，替换使用新结果和评估身份。
撤回核独立选定的命令、该结果、前驱、发行者和本地有效时点，保留原历史。
同请求只恢复原回执，冲突及过时前驱阻断写入。本地读取核独立结果和 checkpoint，并拒绝已撤回或失效的结果。
日志与读取的证明限 SQLite 测试环境。真实发行者认证、合法读、跨 owner 当前性、平台持久性、正式结果消费及 C4–C7 按原阶段验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、`plans/contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md`，
以及 `spec/contract/source_inputs/contract_subject_r36/` 下 `artifact_result_store.py`、`test_artifact_result_store.py`、`README.md`。

默认 CPython 3.9 和 3.13。核精确命令、重新评估、首发/替换/撤回、同键重放与冲突、错前驱、过期端点、
历史恢复、两个连接竞争、写入失败回滚、损坏日志、原工作表、路径、链接及 `git diff --check`。
独立语义与结构复核精确候选。输入或范围漂移、证据不足、P1/P2 未闭时停止接受。
回滚采用新显式提交，验收记录偏差和 P3 余项。

## 验收

CPython 3.9.6 与 3.13.16 默认模式各通过 55/55，含 15 项本片测试。
核 6 项原工作及其父项、8 个白名单路径、7 个本地链接及 `git diff --check`。
首审修正本次撤回的精确发行者观察、尾行丢失后恢复校验及撤回容量预留。
事件、计数和当前指针同事务更新，回归覆盖撤回授权、截断、满槽及指针失败回滚。
独立语义和结构复审均为 P1/P2/P3 0/0/1。P3 余项为替换时损坏证据的独立回归及接近字节上限的撤回测试。
无实施偏差。原工作和架构案例仍为 `open` / `not_executed`。
