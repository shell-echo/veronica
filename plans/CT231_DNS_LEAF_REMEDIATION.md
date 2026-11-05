# CT231 DNS 单叶候选修复

## 状态、Scope 与输入

`accepted / dns-leaf-static-remediation`。已核三棵树、当前状态和适用输入，
精确execution baseline只锁在任务上下文。主会话负责关键实现及整合；独立
topic写入，双reviewer未参与设计实施，只读精确候选，无子代理。

沿[目标wheel供给核定](contract_foundation/SIGSTORE_WHEEL_SUPPLY.md)、
[单一keyless边界](contract_foundation/SIGSTORE_VERIFIER_COMPARISON.md)、
[原工具边界](contract_foundation/TOOLCHAIN_ADMISSION.md)和
[r34完整输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)，本片仅Repository
软件候选，不定义领域source/current或提升Blueprint/Contract/Application。

先比较dnspython单叶替换、整体新resolver及原生owner新wheel路径：
原作者已明确2.9.0起修复DNS通告；email-validator2.3.0原声明dnspython>=2.0.0。
原生PyO3/lru/block-buffer须更换上层制品及重核ABI/依赖/来源；新resolver
还需工具准入。本片选**仅dnspython2.8.0→2.9.1**，不自制DNS修补或通用
解析/验证器，不改变其余28个选定wheel或选择新的SDK。

2.9.0实际wheel未携带命名许可文件，既有reader已拒绝；改核原作者已发布
2.9.1的完整制品，不能仅凭License-Expression或版本号跳过守卫。若2.9.1
仍不满足原前置则停止选入，不私补/重打wheel或自行放宽归档许可条件。

核原通告/固定tag源码/修复及原tests；静态采集精确2.9.1纯Python wheel，
核原PyPI与实际size/SHA/METADATA/完整RECORD、全wheel命名许可/通知及源
blob对应；核目标Python与直接consumer约束、不新增适用依赖及未启用extra。
把原publisher锁明确降为seed图，单列本次独立leaf替换，不冒称原锁已发行
新图、fresh resolution或运行兼容。成功时更新当前候选表/库存/共享状态。

## Non-goals、所有权与白名单

仅以下10个tracked路径，主会话唯一writer：

- `STATUS.md`
- `plans/README.md`
- `plans/CT231_DNS_LEAF_REMEDIATION.md`
- `plans/contract_foundation/CT231_REVIEW.md`
- `plans/contract_foundation/SIGSTORE_WHEEL_SUPPLY.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `tools/sigstore_probe/README.md`
- `tools/sigstore_probe/requirements.lock`
- `tools/sigstore_probe/THIRD_PARTY_LICENSES.md`

调查/下载仅本片`.checks/ct231-20261103/`，旧证据/环境只读。宿主标准库
以`/usr/bin/python3 -I -S -B`作JSON/ZIP/hash/文本读取；系统curl仅同一
精确公开HTTPS URL、禁curlrc/继承凭据/重定向、默认TLS、限长/限时；不
引入工具。必要时可复用Repository标准库静态reader，不运行setup安装。
候选wheel0400只作数据，不安装/import/运行旧新包/PoC/原tests或加载原生
库，不运行pip/uv/Go/Cosign/OpenBao/help/version/server/KV；不新建venv。
不改其余28wheel、native安全/许可/认证原结果、原资产/根/signers/准入false、
上游/机器/C1/32CSV/旧计划证据。不修所有native风险，不删依赖或时间材料。

## 验证、审查与停止条件

独立预期来自原作者通告/修复、固定源码及原tests、真实wheel/consumer
METADATA，不能只从新版本号或本次表推预期。只证明已核原修复/制品/约束，
不称SDK实际测试或完整调用可达性。新单版本OSV/PyPI观察独立记时间与范围，
其余旧快照保持各自范围；空结果不当全局安全，provenance存在不当认证。

验证至少包含白名单、原28wheel/图/安全/原生证据未变、全RECORD与源内容/
许可证、target/parent/extras、坏hash/旧版本/漏必需边及任何准入翻转的拒绝、
本地链接/UTF8-LF/非软链、git diff/show --check。静态表没有运行消费者，
不写镜像实现的产品测试；旧50+50/4仅在两树各33输入未变时复用，不重跑
无关suite。两名独立reviewer先据原输入列正常/边界/失败预期，再审精确
candidate；沿用实际模型元数据不可见限制，不称跨模型盲审；最多两轮集中返修。

若新版本改变适用依赖、consumer范围/目标不满足、许可/源/实际字节不符或
输入/Scope/方法实变，先停受影响写入并更新计划，不伪装单叶。未知来源/
安全/认证不产生安装或执行授权；native和其它未关闭项继续独立阻断。
必要finding未关闭不收口，可交付有界阻断核定但不假称修复成功。

Rollback以新显式提交恢复精确seed候选或新已索引方案，不重写共享历史、
覆盖用户工作或清旧环境。沿用提交/push/PR授权，核实际远端/本地0/0与
干净状态；新head自动审查空值/失败不计通过。PR依当前协作约定待人工合并，
不改保护/额度或启用自动合并。

## 当前交付、验证与剩余风险

有限单叶交付已提交，精确实质独立双审均P1/P2/P3=0/0/0，无集中返修。
实际2.9.0归档缺许可触发原守卫，先更新版本输入后才选2.9.1；未扩大范围、
修改reader或放宽前置，除此输入改选无Scope偏差。

实质验证通过10路径/1110本地链接/2578保护文件/32原CSV；新叶166RECORD/
162源成员与原许可已核，当前29项共1354RECORD，28原项与37适用边保持。
6静态表反例和真实缺许可制品拒绝通过；原tests只读，不记运行通过。
旧两树各50测试及4输入反例仅按各33未变输入复用，未重跑。最终管理文字
只补查受影响差异、链接和Git标准检查，复用未变制品/源码/原生证据。

`accepted`只指本片Repository静态交付；新head的实际远端/自动审查在Git/PR
现场另核，不提前记通过。剩余native安全/完整通知/独立发布认证及SDK运行
兼容仍阻断后继安装和执行；全部admission=false，领域source/current未知不授权。
