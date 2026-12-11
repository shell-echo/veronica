# CT348 r36 Provider source trust/read binding checkpoint

`accepted有限C3 / r36-provider-source-trust-read-binding`。本片在 accepted CT344
source/current 与 CT346 runtime checkpoint 之后，编码 accepted r36 Blueprint
BP03 对 OAD/source-read 的有限边界：独立 trust policy、Lineage reader
authentication、original-owner source mapping/currentness 与 lawful disclosure
必须绑定同一 exact target/action/purpose/representation/destination/environment。

## Scope

- 新增 Provider source trust/read input 的 typed exact relation 与 fail-closed
  failure precedence。
- 校验 trust policy、verification material、reader authentication、source
  authentication observation、source mapping、current/disclosure refs 的精确
  identity/revision/status/scope/lineage 绑定；单一 target Ref 的 foreign/identity
  drift fail closed。
- 只返回 unresolved checkpoint；不读取外部服务、不返回 OAD/source bytes，
  不发行 OAD、Credential、attempt 或 effect。
- 更新计划索引、`STATUS.md` 与 C2/C3 当前路径。

## Authoritative inputs

- accepted r36 Blueprint member04 的 “Independent trust and reader admission”
  与 member06 的 bounded OAD source-read Handling boundary。
- `plans/contract_foundation/OAD_SOURCE_AUTHORITY_GAPS.md` 记录的当前真实
  source/reader/authentication 缺口与停止条件。
- accepted CT331/CT332/CT344 的 Provider source/current relations，以及 CT346
  的 runtime no-effect boundary。

## Non-goals and stop conditions

不选择密码算法、密钥/attestation 服务、网络协议、部署拓扑或真实 producer；
不把 caller 提供的 ref、Digest、policy 或布尔状态当作真实 authentication、
currentness 或 lawful read。缺少可独立验证的真实 trust root、reader、source
owner 或 disclosure service 时保持 unresolved，并停止任何读取、Credential、
BP04 attempt、physical effect 或 runtime/Gate 写入。

## Verification and acceptance

运行 Provider r36 launcher、定向 unittest、`py_compile` 与 `git diff --check`。
独立 boundary/semantic reviewer 从 Blueprint 推导正常、缺失、stale/revoked、
scope/lineage/purpose drift、foreign/identity drift、malformed 与
unauthorized disclosure 场景；Provider launcher 93/93、定向测试11/11，
py_compile、diff-check及两位独立 reviewer 各 P1/P2/P3=0/0/0。结果证据仅限有限
typed composition，不提升真实 source/auth/read/use 或全域 C2/C3。

## Rollback and residual risk

只新增本片文件及索引/状态记录；若验证或审查失败，保留可审查 diff 并停止后继
消费，不修改已 accepted 或 immutable rejected predecessor。真实 issuer/key
authentication、ordinary lawful read、Credential/BP04 physical transaction、
OS/介质 durability、runtime/Gate 与全域 C2/C3 继续 unresolved。
