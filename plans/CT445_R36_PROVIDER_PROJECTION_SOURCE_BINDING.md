# CT445 r36 Provider 外部服务投影原源绑定

`in_progress`（有限 C3）。逐项绑定一份 ExternalProviderServiceRef 候选内容与
独立选定的原源和 BP03 trust/read 观察，保留 provenance 与使用资格边界。

## 范围与适用权威

CT312 选定的完整 accepted r36 为输入。使用 member01 第 31 行、member03
第 189–195、206–221 行及有效 ADR-BP02-004-R2 的同一分配。接续 CT442
的 PV-W047、PV-W056、PV-W071–078。复用 provider.py 的候选内容、CT331
source 验证及已有 trust/read binding。选定每次仅一份原源的有限 profile，
比较原 issuer、源 identity/revision、protected integrity、精确源 Ref、四段
lineage、适用 verification/currentness 与 read scope/purpose/target。原 source
read 关口显式消费同一个 source Ref，原 owner 保留认证、当前性与披露职责。

候选校验输出局部 checkpoint，维持 unresolved 和不可用。完整跨 owner 的
Lineage mapping、授权评估、真实认证、合法 read、投影原子发行与发布、
binding/runtime 和 Gate 待后继独立验收。无新公共 wire、信任根或真实 I/O。

## 所有权、验证、停止与回滚

主会话唯一 writer。八路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/R36_PROVIDER_DISPOSITION.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`，以及
`spec/contract/source_inputs/provider_r36/` 下的 `projection_source_binding.py`、
`tests/test_projection_source_binding.py` 和 `README.md`。

验证完整输入、两层各自合法但组合错配、缺失原根/当前观察、scope 漂移和重放
无法刷新，运行本机 CPython 3.13.16 的 Provider suite，核来源、路径、链接和
`git diff --check`。两位独立 reviewer 只读复核精确候选。若缺适用权威或
P1/P2 未闭则保留差异并停止受影响接受。用新显式提交回滚。原父、P1–P7 和
全域 C2/C3 依旧按各自验收条件推进。

## 候选交付

本机 Darwin arm64 CPython 3.13.16 跑 Provider suite 117/117，含 12 项定向测试。
验证内容/键错配、两层分别合法但组合错配、原 lineage owner/space、读取边界、
撤销和未知状态。输出保持 unresolved、不可用及无发行效果。初审发现披露类型和观察编码边界。
定向测试复现后已修正，独立复审待完成。
