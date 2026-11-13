# 完整 OAD 与 owner-local 当前处置

[CT307](../../../../plans/CT307_OAD_CONTENT_DISPOSITION.md) 的 unissued r34 内部 C3 组合候选。
固定复用 CT293 四方内容绑定和 CT184/185 SQLite LocalStore；旧组件保持原输入与字节，
新 launcher 独立核完整 accepted r34，不调用旧 r31 accepted_inputs/main。

有限 profile 仅 ExecutionGrantSnapshot/ExecutionGrantStatusSnapshot 普通 read 的
ProjectionReadAuthorizationContent；没有接入其它操作或任意 OAD 编码。不支持的编码
不能由本组件推定为领域非法，须后继按原规范单独接入。

`adapter.inspect_current(store, payload_raw, decision_raw, consumer_raw,
selection_raw=..., expected_context=...)` 先核原四帧/独立选择及 owner-assigned context，
再从真实本地事务读取该 whole OAD Ref 的完整 committed restriction/successor 知识。
LocalStore 与连接由原 owner 独占指派；context 独立选择，不由 OAD、reader、WorkOrder
或 Grant 推导，不产生新的 key/head。只选择原本地 Schema 可表示的 BP03 namespace。

返回 `ContentDisposition(content, local, remaining_proofs)`，保原 `ContentBinding` 的
native outcome/gap，以及 `LocalDisposition(disposition, cut_digest)`。四种本地知识
`unknown/restricted/superseded/no-local-restriction` 与三种 native outcome 独立；没有
authorized/current/admitted/effect 布尔值。unknown 不证明 absence；无本地 restriction
不证明 native authorized 或外部输入 current。合法内部核对 denied/unresolved 不需第二
OAD，也不因此获得合法 B 披露。缺项不会被另一项结果填平。

调用不写 domain 事实、register 或 claim，不返回 journal、其它 OAD、publication/audit
metadata。旧完整历史、committed anchor、损坏拒绝及64事件/64KiB界保持；原四 bytes
每帧64KiB/总256KiB，在 SQL 前验证。读取结束后 cut 可能立即过时；重复调用必须新读，
旧 bytes/历史 register replay 不恢复 restriction/supersession，旧结果不可作为后续许可。

本地真实 snapshot 仍不等独立服务认证、native OAD 首次发行/成功 commit 证明、最小
合法 A 表示、完整 OAD 自身 Handling/B 响应、原 input 当前性或实际 effect 边界重验。
所有原 content 未证项保持；本片未提供跨 owner 事务、fence、approval-use writer/key、
未来未撤销保证或安装执行准入。不可对外披露 result/cut/存在性而绕过原治理。

运行仅本组件合成/本地事务测试：

```sh
<admitted-python> -I -S -B spec/contract/source_inputs/oad_content_disposition/run.py --tool-root <admitted-tools>
```

launcher 完整核工具与 r34 accepted 前后状态。依赖选择写在 source_binding.json，
不安装或联网；新测试不重跑既有重链。SQLite 内存/临时数据库不等生产部署或真实 source。
