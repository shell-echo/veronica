# CT534 r36 派发证据的受保护读取

`in_progress`（有限 C3）。以已同步的 CT533 为基线。

## 范围与权威

按 accepted r36 member04 第 104–138、469–508、1010 行与 member06 第 69–103、
134–142 行，普通 Capability 派发先认证两条读取准入，再通过原来源适配器取得
各自的证据字节及证明。每次读取前复核两份准入及当前信任。返回必须绑定确切请求、
原 owner 披露和信任 cut。消费者检查所读字节与所选观察一致，再验证原签名。
登记前复核准入、信任与本地 OAD。历史回放只返回原尝试。

| 原父 | 工作 | 阶段 | 覆盖 | 理由 |
|---|---|---|---|---|
| O-03C-0458 | BC-W0458 | fixtures | partial | 两条已准入的合成来源读取及返回字节绑定。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`plans/README.md`、`STATUS.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_BP03_CORE_DISPOSITION.md`，以及
`spec/contract/source_inputs/approval_use_r36/` 下的 `README.md`、
`dispatch_source_access.py`、`dispatch_preparation.py`、`tests/test_dispatch_preparation.py`。

用本机 CPython 3.13.16 默认模式运行 approval-use，核原表、实际路径、链接和
`git diff --check`。验证准入失败时零读取，先后读取之间撤销，返回请求、cut、
内容与签名不符，已协调重试和精确历史回放。两位独立 reviewer 审精确候选。
输入漂移、历史不兼容或 P1/P2 未关闭时停在候选。用新提交回滚。

## 边界与偏差

复用 CT533 的准入及验证和 CT490 的先核权限再调用 resolver 方式。夹具调用注入的
来源适配器取得真实测试字节，不调用网络。实际准入凭据、目标环境的原 owner 服务、
原子披露及动作边界继续按原阶段验收。派发入口接收读取准入证明，来源证明由读取
适配器给出。现有历史格式继续沿原语义读取。
