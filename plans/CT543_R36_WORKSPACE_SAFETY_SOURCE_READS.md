# CT543 r36 Workspace 内容安全观察的受保护读取

`accepted`（有限 C3）。承接 [CT542](CT542_R36_WORKSPACE_CONTENT_SAFETY_CURRENT.md)。

## 范围与权威

按 [CT312](CT312_R36_CONTRACT_INPUT_SELECTION.md) 选定的 accepted r36，核 member02
第 278–286 行、member04 第 469–508 行、member06 第 134–144 行、member07 第 33–89、
92–108 行。以 [CT534](CT534_R36_DISPATCH_SOURCE_DISCLOSURE.md) 的准入、披露、字节和
签名顺序为仓内参照，接入选择了受保护来源的 Workspace 合并比较。两次普通读取分别绑定
当次动作、读方、用途、表示、目的端点、环境、原目标引用与 cut。各自验 Lineage 读方、
读取 Handling、读取 OAD 和原 owner 披露。读取链分别绑定其上游，不借用合并 Handling 或
合并 OAD。每项原发行者再签该准入的当次当前处置及 checkpoint，整个链绑定精确前驱及其 cut。
两条准入通过后才取得 Context 及 Content Safety Authority 的归一化观察字节，
逐字节核对预期观察。原 owner 响应签入整个披露引用、其 cut、当次披露 checkpoint 和信任。
读取前与验收前复查准入和信任。

本片采用注入式本地适配器及验证材料，保留 CT542 纯观察比较入口。目标环境的信任配置、
读取服务、真实时钟、原子披露和动作事务由相应阶段验收。修复 CT542 P3 的超大整数时间：
该有限编码接受非负整数 tick，最大为 `2**63-1`，编码前越界按 `unresolved` 处理。

| 原父 | 工作 | 阶段 | 本片覆盖 |
|---|---|---|---|
| O-05-0322 | B5-W0275 | workspace | partial，普通读取分别核原权限及当次观察。 |
| O-05-0328 | B5-W0281 | workspace | partial，动作关口核两路精确披露及返回字节。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/` 下 `C2_C3_COMPLETION_PATH.md`、`R36_WORKSPACE_WRITER_CASE_TRACE.md`，
及 `spec/contract/source_inputs/workspace_writer_r36/` 下 `safety_source_access.py`、
`handling_coverage.py`、`merge_preconditions.py`、`test_merge_preconditions.py`、
`test_safety_source_access.py`、`README.md`。

CPython 3.13.16 默认断言模式执行 Workspace 定向与 approval-use 组合。核两条准入拒绝时零
读取、两次读取间漂移、返回字节和证明错配、重放、读取循环与时间越界。核原父、工作、
原矩阵、白名单、链接及 `git diff --check`。两位独立只读 reviewer 审精确候选。权威漂移或
P1/P2 开放暂停接受。回滚使用新显式提交，偏差及余项随验收记录。

## 验收

CPython 3.13.16 默认断言模式下 Workspace 定向 68/68，含 approval-use 的组合 194/194。
语义和结构终审各复核定向 68/68，均为 P1/P2/P3 0/0/0。11 条路径、两组来源与工作映射、
9 处相对链接和 Git 空白检查通过。

审查后补齐独立当前准入证明、前驱原切点与回调重入防护。披露切点或当次 checkpoint 改变后，
须提供与新观察匹配的签名。两路终审已复核旧签名拒绝。CT542 的时间整数越界 P3 已关闭。

无实施偏差和本片 P3 余项。两组原父与工作仍为 `open`，原案例为 `not_executed`，原矩阵为 `out`。
目标环境的原服务、信任配置及真实动作边界继续按原阶段验收。
