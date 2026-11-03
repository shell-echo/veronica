# CT227 trusted_root.json 的有限 TUF 核验

## 状态、范围与适用输入

`accepted / trusted-root-tuf-dated-observation-subset`。main/实际远端及三棵树
已核，execution baseline只在任务上下文锁定；独立topic，主会话唯一tracked
writer。本次沿用用户提交/推送/处理PR授权；不改AGENTS、凭据、模型或保护。

起点为[CT226单目标结果](contract_foundation/TUF_ARTIFACT_KEY_VERIFICATION.md)、
[Cosign执行阻断](contract_foundation/COSIGN_VERIFIER_ADMISSION.md)与[采集表](../tools/bao_probe/artifacts.lock.json)。
保持[完整r34 C1输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)及原来源/current
未知不得授权边界。本片仅Repository软件供给核验，不定义领域事实或平台Gate。

Scope只新增`trusted_root.json`的实际TUF目标核验并对回独立已锁6787-byte/SHA
预期；已有`artifact.pub`继续受限支持，不复制下载/签名/轮换/缓存实现。
原预期来自固定官方root-signing快照，不能从待验bundle、刚下载的target或
本次metadata反选。CT226已验targets v14所列大小/hash与它一致，仅作为可达
证据；必须重新refresh并核实际下载原字节，不能复用旧成功冒称当前读取。

预期依据[TUF 1.0.37 §5.2–5.7](https://theupdateframework.github.io/specification/latest/)、
[Sigstore安装流程](https://docs.sigstore.dev/cosign/system_config/installation/)和
[Python TUF 7.0.1公开接口](https://theupdateframework.readthedocs.io/en/stable/)。
比较延续已审Python TUF与新增Go TUF/自制实现：前者具备目标选择/长度/hash
验证能力，不需新工具链或复制机制；沿用原选择，不新增package/服务/协议。

## 实现不变量与边界

只允许两个固定名称；CLI必须显式选择目标，独立目标预期从本地锁读取。
将原bootstrap中的单目标预期移至两目标映射，原bootstrap/六wheel/CPython/
installer/许可原文/原资产及预期signer保持；无历史CLI兼容层。共同路径仍由
成熟Updater执行逐版旧/新根阈值、最终根/metadata有效期、版本/可选hash关联
及目标完整性；额外核精确名称、独立长度/SHA及下载实际原字节。返回值必须
标明所选目标与实际UTC，不把两个不同时间点结果称整树联合当前观察。

错目标/另一允许目标代替、缺目标、独立大小/hash不符、同大小篡改、有效签名
下过期metadata均拒绝；未完成时不写成功/授权。trusted_root.json本片仅作
opaque目标字节，不解析成已准入CA/Rekor/CT key，不证明内含key当前用途/
撤销状态、SCT/TLog/keyless、完整发布认证或Cosign执行准入。

使用原显式官方HTTPS root10 bootstrap，保留首次仪式到10未证及seed过期
事实；只允许按规范更新到未过期最终根，不回拨时钟/skip/fallback。TLS、
清空环境、固定无凭据localhost代理或显式直连、当前UID的CF编码限制、
120秒墙钟/10秒socket/32根/8delegations/metadata大小上界均保留。
当前执行目录改为专属`.checks/ct227-20261103/`；TMPDIR与新cache均须在该
子树内并拒绝已有cache/其它任务路径，原CT226缓存只读。

## 所有权、白名单与Non-goals

白名单14路径，主会话独占写入：

- `STATUS.md`
- `plans/README.md`
- `plans/CT227_TRUSTED_ROOT_TUF_VERIFICATION.md`
- `plans/contract_foundation/TRUSTED_ROOT_TUF_VERIFICATION.md`
- `plans/contract_foundation/CT227_REVIEW.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `plans/contract_foundation/COSIGN_VERIFIER_ADMISSION.md`
- `tools/bao_probe/README.md`
- `tools/bao_probe/artifacts.lock.json`
- `tools/tuf_probe/README.md`
- `tools/tuf_probe/probe.py`
- `tools/tuf_probe/tests/test_probe.py`
- `tools/tuf_probe/requirements.lock`

调查/验证记录只在本片checks，复用现有工具自有忽略环境且不重新安装/覆盖。
两独立reviewer仅只读tracked，可用本片自有review子目录，无tracked写入或
子代理。不执行Cosign/help/version、OpenBao/Go/Syft/server/KV原生诊断，不取
凭据、真实委任或原组织source。不改Blueprint/Contract机器/三Schema/32CSV/
C1/CT215/其它旧域，不清用户工作或旧证据，不追加新根/protobuf认证框架。

## 验证、审查与交付

复核原锁/六wheel实际字节与RECORD、已安装payload/原运行时/伴随许可未变，
复用同一有限用途许可/安全审查，不把复用称全面安全通过。先运行本地合成
SDK用例；**新的公网执行脚本须精确执行前独立双审关闭finding后才实读**。
本次无新SDK引入；本地fixture可用已审SDK，不先运行待核软件候选。

保留原14项并增新目标正常、错名称/合法替代、独立大小/hash、同大小篡改及
过期targets拒绝；区分SDK目标守卫与网络/参数失败。实际读采用当前UTC与
新cache，只记真实观察。执行后精确双审，最后核管理组合；未变字节证据
按覆盖复用，最多两轮集中返修，不为可选美化扩大范围。

核14路径/UTF8-LF/非软链/本地链接、Git diff/show --check与其余tracked保护。
旧50+50/4仅在当前/原无Git导出的33输入、依赖和配置未变时复用，不重跑
无关suite；新探针运行另记。沿用已确认的actual model metadata不可见限制，
不称跨模型盲审。提交/推送后核新head自动结果，配额/服务失败记未覆盖，
不改保护/买额度/绕过强制检查。PR按当前授权和实际规则处理，最终核已审
树/本地/实际远端一致；若合并，清理精确已合并topic，保留archive tag。

## 当前验证与审查结论

22项本地测试与一次实际公开读通过；2026-11-03T09:01:46.862654Z至
09:01:50.843581Z，从root10逐版更新到16，metadata16/824/166/14与独立
6787-byte原目标相同。14路径/1,091链接/2,560保护/32原CSV保持；两树各33
输入未变，旧50+50/4复用而非重跑。执行前/后精确独立双审均各0/0/0，
一轮集中措辞修复关闭执行阶段P3；正常调试修正过期targets文案，未弱化拒绝。
accepted仅本片Repository时间点字节交付，不提升payload语义/工具/平台准入。
最终组合/新head自动审查、推送和实际同步按Git/PR现场另核，不提前记通过。

## 停止、Rollback、偏差与剩余风险

原输入/Scope/验证实变先停并更新计划；字节/依赖/预期漂移、目标未通过却
报成功、根或metadata过期、缓存/环境越界、必要finding未闭或真实source/
current未知而产生授权均停止受影响后继，保留可审查现场，不降校验制造通过。
若合法上游目标更新导致独立快照不符，保持拒绝，另核原来源，不照抄新值。
Rollback用新显式提交/切片，不重写共享历史或清旧证据。无Scope/权威偏差；此目标
成功，仍只证明所选bootstrap下单一软件目标在该时刻的关系，其内语义、
完整发布/许可安全、Cosign/OpenBao准入及Veronica原组织/current均分别未证。
