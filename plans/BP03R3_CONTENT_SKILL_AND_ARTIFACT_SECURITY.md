# BP03R3 Untrusted content、Skill 与 Artifact security predicates

## 状态

`planned`。等待 BP03R2 accepted 后重新执行 readiness reconciliation；当前无 writer。

## 目标

定义 indirect prompt injection/confused-deputy、多媒体与 active content、opaque pass-through、跨 trust
boundary transformation、executable-bearing Skill 和 ArtifactScanDecision 的 BP03-owned 安全谓词；只消费
BP01 provenance/precedence 与 BP02 content/lifecycle，不获得其 authority。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划及未来 accepted BP03R2 successor。
- r16 BP01 source-cut/provenance/precedence/final authorization 与 BP02 Artifact/transformation/Skill seams。
- BP04 只作为 sandbox、cleanup、scan/delivery、attempt/reconciliation reliability consumer。

## Scope

- 定义不可信 Prompt、History、Memory、retrieval、Tool/Provider/model output、Skill/Artifact/external content
  的 threat model；内容不能扩大 Grant、Policy、Credential、Capability、scope、precedence 或控制权威。
- 多媒体风险类别保持开放；source/type spoofing、active payload、parser/decoder、resource exhaustion、
  secret/privacy、lineage tampering 和 cross-trust transformation 至少被覆盖，unknown fail closed。
- 分离 opaque storage/download/pass-through 与 parse/render/execute/model-consume/transformation 的 policy/
  authorization；opaque retention 不授予解释能力。
- 消费 BP02 `SkillPackageRevision` classification，定义 provenance/supply-chain/trust/isolation/Credential/
  network/file/process/data/cleanup/revocation/tenant predicates；classification 不授予 install/execute/admission。
- 定义唯一 BP03-owned `ArtifactScanDecision`，供 BP02 eligibility 单向消费；scan pass 不创建 promotion 或 eligibility。

## Non-goals

- 不定义 BP01 context assembly、BP02 transformation/Artifact/Skill lifecycle、minimum-test admission、BP04
  sandbox/delivery reliability，不实现 scanner/sandbox/parser，不创建 Contract、Gate/Evidence 或 maturity。

## 所有权边界

本计划与 `plans/README.md`、`STATUS.md` 是未来 readiness ProjectControl 范围；Blueprint exact paths 必须在
BP03R2 accepted 后另行冻结并授权。其他路径只读。

## 验证与审查

- 覆盖 nested instruction、retrieval/Memory poisoning、model-generated privileged intent、Tool/Provider
  injection、stale authorization、media masquerade、parser bomb、opaque bypass、dynamic Skill download、
  Credential/network/file/process、cross-Tenant escape、scan drift 和 cleanup/revocation。
- 证明每个 side effect 重新消费 current final authorization，BP03 predicates 不创建 BP01/BP02 lifecycle。
- exact candidates 需未参与修改者 adversarial security review；非零 finding fail closed。

## 停止条件

- 上游未 accepted/漂移，或 content 能取得 instruction/control authority、unknown 类别 fail open、Skill 名称/
  manifest 可绕过安全谓词、scan 可直接授予 eligibility，或必须复制 BP01/BP02 lifecycle 才能治理。

## Rollback

提交前只撤销获准 allowlist；提交后使用新 Commit，已被下游消费时先索引 rollback/successor。

## 偏差

- 从原 BP03 拆出，并置于 data governance 后，以消费已接受的 classification/handling/no-export predicates。

## 剩余风险

- 动态代码、未知媒体和 parser 漏洞持续演进，部分内容可能长期 unresolved/forbidden。
- 安全谓词一致不证明 Sandbox、scanner 或 cleanup 实现可靠；这些仍需 Contract、BP04 与后继验证。
