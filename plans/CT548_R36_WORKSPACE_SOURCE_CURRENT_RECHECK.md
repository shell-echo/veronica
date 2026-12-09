# CT548 r36 Workspace 合并的双来源当前性复验

`accepted`（有限 C3）。承接本地 BP01 来源读取与 Content Safety 决定当前头。
[CT547](CT547_R36_WORKSPACE_CONTEXT_SOURCE_STORE.md) ·
[CT544](CT544_R36_WORKSPACE_SAFETY_DECISION_HISTORY.md)

## 范围与权威

按 accepted r36 member02 第 278–286 行、member07 第 61–76、92–108 行、member06
第 88–103、134–144 行及 member11 第 36、42 行，在同一个 Workspace 合并比较的末段
分别重核 BP01 与 Content Safety。扩展披露先走 CT546 的各自普通读准入和签名载荷。
两次读取通过后，为每个原来源发起一次独立的随机挑战，原来源复读其当前记录并签出
相同披露、请求和载荷摘要。每次检查绑定读准入检查点和当前信任，结束时再核两路准入。
[原文与工作](CT545_R36_WORKSPACE_CONTEXT_SOURCE_TRACE.md#原文与工作)

复用 CT543 的读准入、来源信任材料和验证入口，复用 CT544/CT547 的本地存储读取。
新增签名消息只携带载荷摘要，便于将源状态复验与原始载荷披露分开。
测试覆盖 CT546 扩展披露路径。目标服务、其他独立合并谓词、实际端点、写入和 fencing
沿原阶段验收。两路查询各自提供其读取时点的局部快照。

| 原父 | 工作 | 阶段 | 本片覆盖 |
|---|---|---|---|
| O-03R3-0091 | BT-W0091 | decision-discipline | partial，复查所选决定头和 BP01 披露时发现漂移即停止正向比较。 |
| O-03R3-0092 | BT-W0092 | decision-discipline | partial，原响应或此前同动作的签名无法回答新挑战。 |
| O-05-0322 | B5-W0275 | workspace | partial，分别核两路来源及其读取准入和信任。 |
| O-05-0328 | B5-W0281 | workspace | partial，受限组合入口要求源复验，实际写入端点另验。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/{C2_C3_COMPLETION_PATH,R36_WORKSPACE_WRITER_CASE_TRACE}.md`，
及 `spec/contract/source_inputs/workspace_writer_r36/` 下的 `safety_source_access.py`、
`test_context_disclosure.py`、`test_context_source_store.py` 与 `README.md`。

CPython 3.13.16 默认断言模式运行 Workspace 定向与 approval-use 组合。实跑同一合并的
双来源正向复验、来源独立漂移、载荷损坏、挑战重放、信任或准入漂移与兼容场景。
核四组原父和工作、白名单、相对链接及 `git diff --check`。两位独立只读 reviewer 审精确候选。
权威漂移或 P1/P2 开放时暂停验收。用新显式提交回滚，验收时记录偏差和余项。

## 验收

CPython 3.13.16 默认断言模式下 Workspace 99/99、含 approval-use 的组合 225/225。
原实现复现 BP01 在第二路披露期间已换切点而组合仍通过。修订后，两种独立变化均
阻止正向结果。场景覆盖等字节 BP01 切点替换、Content Safety 拒绝后继、旧签名重放和
信任漂移。CT547 的组合载荷损坏回归与 README 数据库路径措辞余项已关闭。

语义与结构独立审查分别为 P1/P2/P3 0/0/1 和 0/0/0。语义 P3 为仓库回归同时改变
跨 owner 的挑战与引用，仍缺只替换验签材料 owner 的固定用例。独立内存单故障探针
已确认仅替换 owner 就会拒绝。四组原父和工作、九条白名单路径、八处相对链接及 Git
空白检查通过。无实施偏差。

四组原父和工作均为 `open`，原矩阵为 `out`，原案例为 `not_executed`。
各复验只证明本地原来源的相应读取时点。Workspace 端点还需核实际提交者、当前 assignment、
两类准入和端点顺序，目标环境需提供实际效果、fencing 及正式验收证据。
