# CT470 r36 Provider Binding 本地当前性复核

`accepted`（有限 C3）。从 CT469 已提交的 Binding 日志取得一个只读比较切点。

## 范围与权威

采用 CT312 选定的 accepted r36，依据 member01 第 31 行、member03 第
157–178、189–204 行及 P2/P6/P7、member09 第 123–131 行与 ADR-BP02-004-R2。
承接 CT442 的 PV-W063、PV-W066、PV-W069–070。调用方独立选定单个 Binding key、
该 Binding 的 revision、发行事件 Digest 和完整事实 Digest。在一次 SQLite 读事务中
校验 CT469 的完整日志，并比较选定 revision 及 Digest 与当前本地记录。缺席、历史
revision、错 key、Digest 不符和损坏日志均拒绝。匹配时返回绑定该切点的检查点。

本片限内部参考模型，不生成真实来源、合法读取或 BP02 使用/撤销决定。跨 owner
当前性、发布、物理持久性、配置、激活、派发、fencing 与 Gate 另按各自前置验收。

## 所有权、验证、停止与回滚

本会话为唯一 writer。八路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_PROVIDER_DISPOSITION.md`，以及
`spec/contract/source_inputs/provider_r36/` 下的 `binding_issuance.py`、
`tests/test_binding_issuance.py` 和 `README.md`。

按 Provider 入口在本机默认 Python 3.9 及 CT469 使用的 CPython 3.13 运行套件。
验证只读重开、缺席、错内容或事件、水位推进后拒绝旧切点及可疑发布记录，并比较
原回执和状态。核边界、路径、链接、工作引用及 `git diff --check`。精确候选交独立
语义和结构审查。输入漂移、既有日志不兼容、证据不足或 P1/P2 未闭时停止接受并
保留差异。回滚使用新显式提交。验收记录附实测、偏差及 P3 余项。

## 验收

本机 CPython 3.13.16 / SQLite 3.53.1 默认模式运行 Provider 入口，154/154，
含 5 项本地当前性回归。八路径、五链接、四项既有工作和 `git diff --check` 通过。
本机 Python 3.9.6 的 Provider 入口有三个导入错误，CT469 导出的未修改组件复现
同样结果。既有投影代码使用 Python 3.10 起支持的 `str | None` 注解。本片以
CT469 同版 CPython 3.13 套件结果验收。

独立语义审查 P1/P2/P3 为 0/0/1，独立结构审查为 0/0/0。结构复核用 CT469
实现发行两个 revision，检查本片只读重开及旧回执逐字段恢复。语义复核独立验证
了错误 revision 搭配正确事件 Digest 的情形。P3 余项是在套件中加入该组合的
独立回归断言。实施无偏差，验证环境差异如上。关联父和案例保 `open` /
`not_executed`。
