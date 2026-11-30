# CT471 r36 Provider Binding 使用决定复核

`accepted`（有限 C3）。把显式 BP02 使用或撤销观察与 CT470 已发行 Binding
的本地当前切点以及本次选定前置绑定。

## 范围与权威

采用 CT312 选定的 accepted r36，依据 member03 第 157–178、189–227 行、
member09 第 15–31、123–131 行和 ADR-BP02-004-R2。承接 PV-W063、PV-W069、
PV-W070、PV-W076、PV-W078–083，复用 CT468 与 CT470 的比较。有限用例按
独立选定的 BP02 决定修订和观察切点核决定内容 Digest、精确 Binding 引用和本地
当前检查点。仅在显式使用分支校验本次所需的五组前置及其检查点，旧观察、前置
漂移及未知输入均阻断。确切适用的撤销直接阻止新用，保留已有历史。

本片只有内部、合成的决定消费检查。真实 BP02 决定生产/持久化、独立来源认证、
合法读取、跨 owner 当前性和顺序、实际动作关口、激活、派发、fencing 与正式
Gate 均待各自验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。八路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_PROVIDER_DISPOSITION.md`，以及
`spec/contract/source_inputs/provider_r36/` 下的 `binding_use_check.py`、
`tests/test_binding_use_check.py` 和 `README.md`。

在 CPython 3.13.16 默认模式跑 Provider 入口。验证发行/回执本身无许可、显式使用
和撤销、决定内容和切点漂移、旧 Binding、跨 key/Scope/lineage、前置撤回、历史
恢复及原库只读。核路径、链接、关联工作、`git diff --check` 与两位只读 reviewer
审查。输入漂移、历史不兼容、证据失效或 P1/P2 未闭时停止接受并保留差异。回滚
采用新显式提交。偏差和 P3 余项随验收记录。

## 验收

CPython 3.13.16 / SQLite 3.53.1 的 Provider 套件 161/161，含七项比较回归。
核八路径、五链接、十项原工作和 `git diff --check`。结构审查在只读内存库
复核了精确匹配、负向和历史回执，比较前后数据库导出 14 行全部相同。

独立语义审查 P1/P2/P3 为 0/0/1，结构审查为 0/0/0。P3 余项是在现有套件中
加入两份观察同时指向撤销修订，而传入正文仍为旧使用决定的组合。独立补测确认
实现阻断该组合且不返回检查点。无偏差。原父与案例保 `open` / `not_executed`。
