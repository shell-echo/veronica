# CT489 r36 内联证据的逐项验证

`accepted`（有限 C3）。在一个合成内联包内分别核 Manifest、Bundle 和所有成员的
选择、完整性、发行者和当前验证请求。

## 范围与权威

采用 CT312 的 accepted r36。依据 member11 第 282–307、211–217 行及
`ADR-BP05-002-R1` 第 3779 行。承接 [CT487](CT487_R36_EVIDENCE_MANIFEST_BUNDLE_TRACE.md)
的 B5-W0489–0491、B5-W0504–0513、B5-W0796 与 B5-W0803。复用 CT488 内容闭包与
CT486 验证请求。完整内联内容先比较，随后要求清单、包和每个成员各自的原验证帧，
按选定类、精确引用、执行、主题、范围和 producer 比较。本地政策变化在全部验证后
从各自当前读取再次核验，任一失败或缺失时组合维持 unresolved。组合入口独立选定
reader 和 lineage，所有证据帧须归属同一个消费方。

本片使用独立选择的合成发行者、观察、验证器及本地政策。真实装配授权、源认证、真实
合法读取、保护引用解析、跨 owner 一致时点、正式 Contract、Gate 和 Application 分别验收。
主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_EVIDENCE_MANIFEST_BUNDLE_TRACE.md`，以及
`spec/contract/source_inputs/evidence_trust_r36/` 下的 `authenticated_inline.py`、
`test_authenticated_inline.py` 和 `README.md`。

## 验证、停止与回滚

默认 CPython 3.9、3.13 运行定向测试。核独立清单和包、自有成员证明、错类/错主题/错执行、
缺项和顺序、单项验证失败、后续项验证时前项政策撤回。核原工作与路径、链接、
`git diff --check`，独立语义与结构审查精确候选。遇权威漂移、范围变化或 P1/P2 未闭停止接受。
回滚用显式新提交，验收记录偏差和 P3 余项。

## 验收

CPython 3.13.16 默认模式 39/39。CPython 3.9.6 为 38 项通过、1 项因 SQLite
拒绝关闭回滚日志而跳过。核 15 项工作及原父、8 个白名单路径、6 个新增链接及
`git diff --check`。首审后为各帧绑定独立选定的 reader 和 lineage。两路独立复审
均为 P1/P2/P3 0/0/1。P3 余项是 B5-W0506–0513 的直接追溯入口应引 CT483。
无实施偏差。原工作和案例为 `open` 和 `not_executed`。
