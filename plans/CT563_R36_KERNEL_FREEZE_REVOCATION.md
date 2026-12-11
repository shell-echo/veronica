# CT563 r36 冻结决定的撤回与当前消费

`accepted`（有限 C3）。在本地单一 BP05 决定流中串行化新消费与撤回。

## 范围与权威

依据 accepted r36 member11 第 203–217 行，member12 第 44–72、129–141 行及
ADR-BP05-003-R1。单次新使用比较精确当前决定、支持政策和九项 Gate 证据，
以独立保护读取目的读取当前决定。撤回核同一流内的精确当前头、角色、当次政策和
绑定该动作的合成 BP03 许可。撤回及其空激活范围的发布意图与当前头同事务。
保留 CT562 历史记录及单独读取，重新冻结仅沿新基线和经过授权的精确前驱。

复用 CT562 SQLite 立即事务和 CT561 证据比较。使用同一个数据库写序约束，
一次本地复核读取在撤回写之前或之后完成。无需引入事务中间件。跨 owner 读写、
后继实际效果、在途工作收窄及对账、BP04 投递、实际恢复授权与正式 Gate 留后继。
[CT562](CT562_R36_KERNEL_FREEZE_DECISION_COMMIT.md) · [冻结追溯](contract_foundation/R36_KERNEL_FREEZE_TRACE.md)

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/{C2_C3_COMPLETION_PATH,R36_KERNEL_FREEZE_TRACE}.md`、
`spec/contract/source_inputs/contract_subject_r36/{README.md,kernel_freeze_decision_store.py,test_kernel_freeze_decision_store.py,test_kernel_freeze_revocation.py}`。

使用本机 CPython 3.9 和 3.13 默认断言模式，核撤回前后、历史读取、错误授权、旧前驱、
到期、事务回滚以及新基线接续。核原表、白名单、链接和 Git 空白。双独立 reviewer
审查精确候选。权威漂移、越界或 P1/P2 未关闭时停止接受。用新提交回滚已交付改动。

## 原义务映射

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0782 | B5-W0735 | freeze-activation | partial | 撤回后停止本地新的决定验证，历史仍可独立恢复。 |
| O-05-0783 | B5-W0736 | freeze-activation | partial | 撤回提交保留零目标范围及精确下游通知意图。 |
| O-05-0784 | B5-W0737 | freeze-activation | partial | 新消费核时效、政策、保护读取和 Gate 结果。 |
| O-05-0785 | B5-W0738 | freeze-activation | partial | 新决定须沿新基线与精确撤回头并重新获授权。 |

原父为 `open`，原案例为 `not_executed`。

## 验收

本机 CPython 3.9.6 和 3.13.16 默认断言模式各通过 49 项相关测试，含撤回 10 项、
冻结决定存储 8 项、冻结前置与决定输入 24 项、受保护内联证据 7 项。九条白名单路径、
四组原义务与处置及工作映射、八条新增相对链接和 Git 空白检查通过。无实施偏差。

独立语义复核 P1/P2/P3 为 0/0/0，结构复核为 0/0/1。当前读取在查询当前头前核验
收据和政策观察的专用保护证明，并以同一事务内的持久历史引用拒绝同版本异摘要。
重新冻结后的回归核验更早冻结事件的冲突和合法新版本。独立补测还核验更早撤回事件的
版本冲突、无效用途的拒绝顺序以及旧决定仍需独立保护证明才能恢复。

P3 为来源接口 README 对后继冻结条件的表述过宽。精确撤回引用约束撤回后的接续，
当前冻结头仍可在精确前驱及当次授权下直接接续。

四条原父和工作仍为 `open`，原案例为 `not_executed`。后续核 BP04 受保护发布和
BP02 消费。目标环境的实际投递与下游效果、在途收窄和对账、正式 Gate 仍待验收。
