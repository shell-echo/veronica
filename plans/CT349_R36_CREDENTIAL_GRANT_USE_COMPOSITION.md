# CT349 r36 Credential grant/use composition

`accepted有限C3 / r36-credential-grant-use-composition`。本片依据 accepted r36
Blueprint member04 的 Credential identity/reference/grant 与 F4/F5 边界，独立
重建一个无秘密材料的有限 Credential grant/use relation；不把旧 r27 CT17
候选、Provider label 或本地状态当作 r36 权威事实。

## Scope

- 校验 `CredentialRevision`/protected `CredentialRef` 与 exact operation
  context、authenticated actor/lineage、Port/Profile、Provider/Binding、
  purpose/resource/action/protocol/direction、OAD/approval/current watermark、
  validity、finite-use 与 expected-current 的 typed exact binding。
- 建模 `CredentialGrantDecision` 的 `granted|denied|unresolved`，以及只含引用
  和 Digest 的 synthetic grant checkpoint。
- 建模 one-use reservation/successor：same-payload replay、竞争 last-use、
  `released`、`consumed`、`unknown` quarantine 与 BP04 reconciliation；unknown
  不允许重试或推断恢复，consumed 不允许回滚。
- `Registry` 必须接收外部 authority-allocation claim map 与 grant-identity map；
  缺失时 unresolved，不能以每个实例的空 map 推断 A15 的唯一分配。
- 更新 `plans/README.md`、`STATUS.md`、C2/C3 路径与新的 `credential_r36`
  README/launcher/tests。

## Authoritative inputs

- accepted r36 Blueprint member04 的 Credential section、F4 Credential
  separation、F5 cross-slice non-authority、A9/A14/A15。
- accepted CT336/CT337/CT346 的 OAD exact content/current/no-effect boundaries。
- `plans/CT17_CREDENTIAL_GRANTS_AND_MATERIAL_RELEASE.md` 仅作为历史候选范围
  参考，不作为 r36 authority 或实现来源。

## Non-goals and stop conditions

不生成或读取秘密明文，不连接 resolver/secret store/KMS/Provider/network，不
实现真实密码认证、跨进程原子性、持久化 durability、BP04 dispatch/fencing 或
运行 Gate。synthetic grant/reservation/result 只证明有限关系；任何缺失、未知、
stale、revoked、rotated、expired、exhausted、cross-lineage、payload drift 或
reconciliation mismatch 均 fail closed。authority/input/Contract 漂移时停止。

## Verification and acceptance

运行 credential_r36 launcher、定向 unittest、`py_compile` 与 `git diff --check`。
独立 boundary/semantic reviewer 从 r36 Blueprint 推导正面、denied/unresolved、
grant-before-authorization、reservation 竞争、same-key replay、unknown quarantine、
BP04 reconciliation、authority allocation/identity conflict 与 no-secret/no-effect 场景；
credential launcher 19/19、py_compile、diff-check及两位 reviewer 各 P1/P2/P3=0/0/0通过。
接受结果仍限定为有限 C3，不提升真实 Credential、physical transaction、
runtime/Gate 或全域 C2/C3。

## Rollback and residual risk

只新增 CT349 文件与索引/状态记录；失败时保留可审查 diff，不修改旧 CT17 或已
accepted/immutable rejected 资产。真实 issuer/key/source/read、secret-store safety、
跨进程/介质 durability、BP04 attempt/reconciliation、runtime/Gate 与全域 C2/C3
继续 unresolved。
