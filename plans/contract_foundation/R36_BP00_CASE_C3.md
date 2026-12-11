# r36 bp00 case-requirements/admission-execution limited C3 reference model

本页记录 CT392 对 bp00 case-requirements 40 + admission-execution-boundary 17 = 57 父的 limited C3
reference model：跨 Tenant/ClientApplication/Principal 身份不得混用；visible/resolvable/dispatchable
独立且不得跳过；expired authorization/stale lease 拒绝；Provider 自报 not_applicable 不构成适用性
决定；RuntimeRecording/Telemetry/AuditRecord 不是 authority；framework ID 不是 identity。不覆盖 57 父
全部要求，也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（57 父逐项）

0 encoded / 8 partial / 49 out-of-scope。判据：encoded = 专用谓词；partial = 仅通用前置/部分检查；
out = 无代码路径；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-00-0308 | BW-W0305 | case-requirements | partial | subset only |
| O-00-0309 | BW-W0306 | case-requirements | out | not modeled |
| O-00-0310 | BW-W0307 | case-requirements | out | not modeled |
| O-00-0311 | BW-W0308 | case-requirements | out | not modeled |
| O-00-0312 | BW-W0309 | case-requirements | partial | subset only |
| O-00-0313 | BW-W0310 | case-requirements | partial | subset only |
| O-00-0314 | BW-W0311 | case-requirements | partial | subset only |
| O-00-0315 | BW-W0312 | case-requirements | out | not modeled |
| O-00-0316 | BW-W0313 | case-requirements | partial | subset only |
| O-00-0317 | BW-W0314 | case-requirements | out | not modeled |
| O-00-0554 | BW-W0535 | case-requirements | partial | subset only |
| O-00-0555 | BW-W0536 | case-requirements | partial | subset only |
| O-00-0556 | BW-W0537 | case-requirements | out | not modeled |
| O-00-0557 | BW-W0538 | case-requirements | out | not modeled |
| O-00-0703 | BW-W0684 | case-requirements | partial | subset only |
| O-00-0704 | BW-W0685 | case-requirements | out | not modeled |
| O-00-0705 | BW-W0686 | case-requirements | out | not modeled |
| O-00-0706 | BW-W0687 | case-requirements | out | not modeled |
| O-00-0707 | BW-W0688 | case-requirements | out | not modeled |
| O-00-0968 | BW-W0820 | admission-execution-boundary | out | not modeled |
| O-00-0969 | BW-W0821 | admission-execution-boundary | out | not modeled |
| O-00-0970 | BW-W0822 | admission-execution-boundary | out | not modeled |
| O-00-0971 | BW-W0823 | admission-execution-boundary | out | not modeled |
| O-00-0972 | BW-W0824 | admission-execution-boundary | out | not modeled |
| O-00-0973 | BW-W0825 | admission-execution-boundary | out | not modeled |
| O-00-0974 | BW-W0826 | admission-execution-boundary | out | not modeled |
| O-00-0975 | BW-W0827 | admission-execution-boundary | out | not modeled |
| O-00-0976 | BW-W0828 | admission-execution-boundary | out | not modeled |
| O-00-0977 | BW-W0829 | admission-execution-boundary | out | not modeled |
| O-00-0979 | BW-W0830 | case-requirements | out | not modeled |
| O-00-0980 | BW-W0831 | case-requirements | out | not modeled |
| O-00-0981 | BW-W0832 | case-requirements | out | not modeled |
| O-00-0982 | BW-W0833 | case-requirements | out | not modeled |
| O-00-0983 | BW-W0834 | case-requirements | out | not modeled |
| O-00-0984 | BW-W0835 | case-requirements | out | not modeled |
| O-00-0985 | BW-W0836 | case-requirements | out | not modeled |
| O-00-0986 | BW-W0837 | case-requirements | out | not modeled |
| O-00-0987 | BW-W0838 | case-requirements | out | not modeled |
| O-00-0988 | BW-W0839 | case-requirements | out | not modeled |
| O-00-1000 | BW-W0840 | case-requirements | out | not modeled |
| O-00-1001 | BW-W0841 | case-requirements | out | not modeled |
| O-00-1002 | BW-W0842 | case-requirements | out | not modeled |
| O-00-1003 | BW-W0843 | case-requirements | out | not modeled |
| O-00-1004 | BW-W0844 | case-requirements | out | not modeled |
| O-00-1005 | BW-W0845 | case-requirements | out | not modeled |
| O-00-1006 | BW-W0846 | case-requirements | out | not modeled |
| O-00-1007 | BW-W0847 | case-requirements | out | not modeled |
| O-00-1008 | BW-W0848 | case-requirements | out | not modeled |
| O-00-1009 | BW-W0849 | case-requirements | out | not modeled |
| O-00-1010 | BW-W0850 | case-requirements | out | not modeled |
| O-00-1063 | BW-W0870 | admission-execution-boundary | out | not modeled |
| O-00-1064 | BW-W0871 | admission-execution-boundary | out | not modeled |
| O-00-1065 | BW-W0872 | admission-execution-boundary | out | not modeled |
| O-00-1066 | BW-W0873 | admission-execution-boundary | out | not modeled |
| O-00-1067 | BW-W0874 | admission-execution-boundary | out | not modeled |
| O-00-1068 | BW-W0875 | admission-execution-boundary | out | not modeled |
| O-00-1069 | BW-W0876 | admission-execution-boundary | out | not modeled |

## What the model checks (all shallow/partial)

- tenant_isolation：tenant、principal tenant、client application tenant 三者必须一致。
- visible_not_resolvable：resolvable 需 visible，dispatchable 需 resolvable。
- stale_or_expired：authorization/lease 必须 current。
- provider_not_applicable_ignored：Provider 自报不覆盖 accepted mapping。
- observation_not_authority：Runtime/Telemetry 不得替代 authoritative state（只表达不得提升，未编码
  state unchanged/closure blocked 的结果语义）。
- framework_id_not_identity：framework ID 不得当 identity。

未编码：同 external user 跨 Tenant 的两 identity、service principal + invented Tenant、Principal-private
asset 跨 scope、direct API 无 UI 的 evaluate、unknown Profile mapping、search/vector projection 的删除/
撤销、schema presence ≠ authority、TF00/BP05 的 veto/no-report 情形、admission 与 execution 状态的
精确边界。

## Tests

test_bp00_case.py 6 个 case：tenant、visibility、stale、provider、observation、framework ID。
运行 python3 spec/contract/reference_models/bp00_case_v1/test_bp00_case.py → PASS 6 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；tenant/observation 是 fixture premise。
- 876 行 bp00 C3 全 open；57 父（0 encoded/8 partial）有本片子覆盖、49 父 out；本片未动 8,543 父；
  其余 6,742 父（684 bp00 + 6,058 其他域）仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
