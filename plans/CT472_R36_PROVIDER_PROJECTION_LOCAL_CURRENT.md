# CT472 r36 外部服务投影的本地当前性与原源复核

`accepted`（有限 C3）。对照单个已发行投影的本地当前记录，复核当时绑定的
原源与本次独立选定的来源及读观察。

## 范围与权威

采用 CT312 选定的 accepted r36。依据 member01 第 31 行、member03 第
189–227 行及 P1/P2/P6、member09 第 123–131 行和 ADR-BP02-004-R2。承接
PV-W056、PV-W059、PV-W071–078、PV-W080。分别核 CT466 当时的来源/读观察
摘要、新选定观察与本次观察。投影的精确本地 head 与完整不可变字节须匹配，
同一个原 issuer、服务身份、原修订及内容完整性保持绑定。新读观察可独立变化，
源漂移、读撤回、历史投影及发出时观察错配均阻断。匹配返回一个只读切点的
摘要，供后续与 Binding 的精确投影前置关联。

本片是合成参考模型。真实原源认证、合法读取、跨 owner 顺序和当前性、实际
发布、Binding 使用、物理持久性和 Gate 各按原前置验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。八路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_PROVIDER_DISPOSITION.md`，以及
`spec/contract/source_inputs/provider_r36/` 的 `projection_issuance.py`、
`tests/test_projection_issuance.py` 与 `README.md`。

实跑 CPython 3.13.16 的 Provider 套件。核历史回执、只读重开、来源换版或内容
漂移、原读与当期撤回、当前 head 及原发行观察。核路径、链接、原工作与
`git diff --check`。双独立 reviewer 审查精确候选。权威输入漂移、证据失效、
既有接口或存储不兼容及 P1/P2 未闭时停止接受。回滚用新显式提交。偏差及 P3
余项随验收记录。

## 验收

CPython 3.13.16 / SQLite 3.53.1 的 Provider 套件通过 165/165，含四项本片
回归。八路径、五链接、十一项既有工作和 `git diff --check` 通过。

独立语义和结构审查各为 P1/P2/P3 0/0/0。结构审查用 CT466 实现发行两版后以
本片只读重开，原历史回执精确恢复。两路补测验证了撤回、错原发行观察、错原
issuer 或身份以及历史发布意图缺失。无实施偏差或 P3 余项。原父和案例为
`open` / `not_executed`。
