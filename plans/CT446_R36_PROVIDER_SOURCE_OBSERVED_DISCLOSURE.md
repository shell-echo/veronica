# CT446 r36 Provider 原源披露观察校验

`in_progress`（有限 C3）。将 CT445 发现的披露类型修复应用到 Provider 共用的
source 校验。source/current、OAD 与 runtime 的组合路径应在原源不成立时停止。

## 范围与权威

CT312 选定的完整 accepted r36 为输入。使用 member03 第 206–221 行与
有效 ADR-BP02-004-R2，关联 PV-W075、PV-W076 和 PV-W078。披露所需事实
未知或类型失配时返回未决。要求 expected 与 actual 的披露输入均为字面布尔
True。共用校验通过后供既有组合调用。CT445 的来源和读取观察无法规范化时
继续按其局部摘要边界处理。

本片用于准确比较已有观察。原 owner 认证、真实 source/current、合法读取、
投影发行、物理事务、runtime/Gate 和成熟度需按原条件验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单九路径为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/R36_PROVIDER_DISPOSITION.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`，以及
`spec/contract/source_inputs/provider_r36/` 下的 `provider_source.py`、
`projection_source_binding.py`、`tests/test_provider_source.py`、
`tests/test_source_current_composition.py`。

用本机 CPython 3.13.16 跑原源不对称披露回归、source/current 组合和 Provider
suite。验证真实布尔 True 的既有局部结果、不同位置的非布尔观察、已有错误结果
和拒绝原因，以及 CT445 的无摘要边界。核路径、链接和 `git diff --check`，
独立双审精确候选。输入漂移、已支持行为的变更未经证实或 P1/P2 未闭时停止
接受，保留差异。回滚用新显式提交。原父及 P1–P7 按原状态。

## 候选交付

在初始版本定向复现四个错误接受。修订后 CPython 3.13.16 的 Provider suite
120/120。验证共享入口拒整数和浮点披露观察，组合入口在任一观察位置失败时
均不进行 current 复验。CT445 的摘要失败和既有成功/失败行为通过回归。
首轮补充观察 False 与已有 drift 原因的回归。独立复审待完成。
