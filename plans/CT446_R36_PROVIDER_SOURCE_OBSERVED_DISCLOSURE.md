# CT446 r36 Provider 原源披露观察校验

`accepted`（有限 C3）。将 CT445 发现的披露类型修复应用到 Provider 共用的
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

## 验收

本机 Darwin arm64 CPython 3.13.16 跑 Provider suite 120/120。定向回归先
复现非布尔数值错误接受及下游继续复验，再验证共享入口阻断。初审发现实际 False
可被数据类等值掩盖，且原拒绝原因需保留。修订用单独断言复现并关闭两项问题，
保留 False、0、None 的原 drift 原因。CT445 的非法输入与无摘要回归通过。

独立语义和结构复审各 P1/P2/P3 0/0/0。无偏差或 P3 剩余项。核对九路径、
三项工作、链接和 `git diff --check`。原父与 P1–P7 保持 `open` /
`not_executed`。原 owner 认证、真实 current、合法读取、投影发行和运行 Gate
仍依各自条件验收。
