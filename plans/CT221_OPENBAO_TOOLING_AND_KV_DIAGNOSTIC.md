# CT221 OpenBao 工具准入与一次有界 KVv2 合成诊断

## 状态、现场与输入

`blocked / tooling-execution-preconditions`。已核main/HEAD、三棵树、权限和
本机Darwin arm64，干净execution baseline仅在任务上下文锁定。独立topic执行；
沿用提交推送与PR审查/修复授权；依本轮协作约定，PR保留人工亲自合并，不修改AGENTS。
真实部署组织/designation/material/合法read/current仍未提供，接入保持blocked。

唯一领域架构输入仍为[C1完整accepted r34](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
和[独立接受预期](contract_foundation/R34_BLUEPRINT_ACCEPTANCE.md)，15成员/60有效
ADR不变。member04 commissioning/原current与恢复、member00/01原actor/writer、
member11:244–260和完整BP03-001-R6约束未知不得授权。原[实施提案](contract_foundation/NONPRODUCTION_COMMISSIONING_SUPPLY_PROPOSAL.md)
仅为本有限工具计划导航；外部官方资料/实验结果不是领域authority或成熟度。

## 已命中停止条件与当前有限交付

隔离的实际OpenBao SPDX清单含291个package条目，其中原模块
`github.com/yeqown/reedsolomon@v1.0.0`许可证不能从该tag树/README/源码核定；
不能用当前master许可证回填。Cosign清单260项，另有原SBOM LicenseRef未含
正文、版本UNKNOWN及尚未关闭的安全候选。489个不同组件/版本OSV查询含4个
不可用于结论的UNKNOWN值；485个有效版本查询有13个匹配候选，未完成主源
时间/运行可达性/修复判定，不能写成13个确认可利用漏洞，也不能判安全通过。

按原停止条件停止可执行准入及server后继。本片没有执行Cosign/OpenBao、
下载/提取OpenBao归档、生成token/unseal材料或启动原生诊断；系统OpenSSL
只在固定公开key下验证已有Cosign KMS签名，未完成TUF/透明日志/发布信任链。
原单次启动claim尚未创建，server执行数0，不把“未启动”算“诊断通过”。

当前所选交付收敛为阻断审计：保留精确制品元数据/已核事实、许可证/安全/
根信任缺口及分别恢复条件，10路径。工具/探针/离线模拟测试代码停止写入，
不交付未能准入的空probe。原执行目标保留下述预期，须先以新独立切片关闭
前置再实现/执行，不通过本审计自动重跑。该Scope变更先于后续资料写入。

## Scope、选择与执行前置

先准入OpenBao v2.7.2 Darwin arm64和有限发布验证器，再仅一次原生KVv2诊断。
系统无GPG；Cosign shim不可直接执行，已找到本机3.1.3实体，优先核其官方
字节/来源/许可证/SBOM/安全与KMS签名后复制到专属目录使用。与3.1.4/重新
安装GPG/自制crypto比较：复用适用既有成熟实体，签名验证用原系统OpenSSL及
已验证Cosign，不实现crypto、不改系统安装/mise/用户配置。版本不满足窄用途
安全或完整性时停止，不为复用而降验证。

采集只读官方release/签名身份/原key及SBOM等元数据；锁版本、URL、大小、SHA、
source和许可后，下载只进专属quarantine作静态检查，不导入/执行未准入代码。
独立选Sigstore发布artifact key/根材料；不得从待验bundle自选trust key/SAN。
先以OpenSSL验Cosign KMS签名，后以Cosign验证透明日志/issuer/精确identity及
OpenBao归档和SBOM的签名。禁用ignore-signature/identity/tlog/SCT等跳过选项。
不把publisher声明Digest当实际下载/签名证明；供应链/许可证/安全未闭则不启动。

根材料采用官方Sigstore root-signing固定公开快照，经独立官方源读取、固定
URL/字节hash后再消费待验bundle；以本次有限工具信任选择送执行前独立双审。
这不是TUF协议验证，不声称阈值签名/根轮换/元数据新鲜度/当前生产target或
撤销状态已验证。每次Cosign都显式传专属本地trusted-root与bundle，避免其
默认TUF客户端写用户HOME；若此信任范围不足则停止，不用自制TUF/crypto补齐。

官方安装/同tagrelease workflow及独立发布run支持OpenBao预期身份
`https://github.com/openbao/openbao/.github/workflows/release.yml@refs/heads/release/2.7.x`，
OIDC issuer为`https://token.actions.githubusercontent.com`。完整实际采集和边界
记入[工具说明](contract_foundation/OPENBAO_TOOLING_ADMISSION.md)与tracked候选采集表，
不形成Application lock/平台Gate；新材料/身份/版本需先更新计划再执行。

仅在归档/签名/来源、SBOM/许可证/安全与工具隔离就绪、离线失败测试和执行前
独立双审完成后启动一次自有server。准备一个新专属run及不可覆盖的启动claim，
不因失败静默重启/重跑。失败保留结果、先核清理及恢复条件；不抹失败或续权。

## 诊断边界与不变量

主会话唯一writer/原生资源owner。一位只读调查者仅核发布验证链，不能参与
最终独立双审；另两名未参与设计实现者先据原文/官方接口列正常/边界/失败，
审精确执行前candidate，再审最终组合。沿用已确认模型配置与实际调用metadata
不可见限制，不递归/改模型权限。成熟JSON/下载/监听/PID清理函数按精确原
source hash复用；不改旧工具或复制通用认证/存储/crypto机制。

只向两处预选127.0.0.1 API/cluster端口绑定，HTTP仅合成非秘密数据，先查端口
空闲，随后在每次请求前后校自有PID/PGID/监听归属；端口竞争时不请求竞争者，
不强杀非自有进程。以单次server、专属文件存储、明确init/unseal建立合成
测试状态；root/unseal/token只在内存或专属受保护位置，不入argv/输出/公开
日志，永不成为Veronica身份或真实委任。不开启dev token缓存或用户HOME写入。

资源受单次总时限、每请求/体积/日志上限和TERM/KILL清理约束；只停止自有
进程组并验证空组/端口释放，清除自有敏感临时文件。无法确认停写则保留现场，
不转移所有权/宣布收尾；不以SIGKILL失败处理为正常优雅退出。

覆盖明确版本读、CAS失败不改状态、受限reader读/metadata拒绝且无list/写权，
soft-delete/destroy及历史仍可读、metadata→data→metadata间变化、undelete及
metadata删后重建的版本复用。前后head相同、token或存储成功不证明领域current/
ABA/restore连续性，不产生授权；真实current缺失仍未证。结果只报合成机制与
资源退出，不做真实source/seed/claim/owner/closure/handoff/Audit或原226场景。

## 路径、Non-goals与所有权

仅写10路径，所有下载/提取/实验/缓存/临时输出都在`.checks/ct221-20261102/`，
不得复用旧实验secret、触碰用户缓存/凭据/共享设施、引入paid设施或真实后台。

- `STATUS.md`
- `plans/README.md`
- `plans/CT221_OPENBAO_TOOLING_AND_KV_DIAGNOSTIC.md`
- `plans/contract_foundation/CT221_REVIEW.md`
- `plans/contract_foundation/OPENBAO_TOOLING_ADMISSION.md`
- `plans/contract_foundation/OPENBAO_KV_DIAGNOSTIC.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `tools/bao_probe/README.md`
- `tools/bao_probe/artifacts.lock.json`

不修改Blueprint/record/C1/Contract/三Schema/原32CSV/CT215/旧源码；不定义新
Kernel类型、public Port、wire或兼容承诺。只准本有限工具实验，不部署服务
或认证真实designation/current，C2/U2/C3–C7/Gate/Application均不据此退出。

## 验证、停止、Rollback与剩余风险

实际路径/UTF8-LF/链接/无软链、git diff/show --check及2538旧tracked保护。
后继前置齐备时的离线测试预期按行为覆盖错误hash/大小/签名identity、unsafe archive/symlink/逃逸、
HTTP/数据边界、CAS/权限/缺值/漂移判定及生命周期失败清理，不能镜像实现或
弱化预期；真实实验仅一次。先用固定官方语义/独立合成fixture锁预期，不从
实际输出反推成功。变更相关suite、实际签名正/负例和最终组合检查完成，旧
50+50/4仅按未变33输入复用，不重跑无关native/全量领域suite。

执行前candidate精确双审关闭必要finding后才原生启动；结果与实际副作用
收敛后最终精确双审/提交推送/PR自动审查，并核本地topic与远端一致。PR由
人工亲自合并；自动审查按head核，必要finding/失败检查保留，安全空计数不作0。

输入/Scope/验证实变先停并改计划。签名/来源/许可证/安全无法证明、原tool
漂移、未知被放权、越出监听/资源边界、副作用或清理不明即停止相关后继。
最多两轮集中返修不限制正常离线调试；单次原生失败不自行重跑。Rollback用
新明确提交/切片，不改共享历史或清用户工作。实际偏差为命中准入停止条件，
执行目标未完成，仅交付阻断审计；制品真实性不等
可重现构建，合成机制不等真实原供给、当界current或物理fence。

## 当前验证策略调整

本次只改资料和候选 acquisition 表，无消费者执行该表；不新增文档镜像测试。
验证10实际路径、编码/链接/Git、2538原tracked与32CSV/机器/三Schema/C1/CT215/
上游保护；核已下载6份公开元数据的实际大小/SHA、原Cosign实体大小/SHA及
OpenSSL签名正/篡改负例，原模块精确tag和Go漏洞主源。公开根快照只证所选HTTPS源
及字节，未做TUF/完整发布信任链；两个主源记录日期占位，不能判当前可利用。
原33输入及两树各50/4反例按未变字节复用，本次完整suite/server均0。独立
双审审精确审计交付，不把报告正确的0/0/0当工具准入通过。前置未闭，原目标
仍blocked；提交阻断记录不会开启provider或提升平台成熟度。

## 本次审计交付验证与双审

10实际路径/1,040本地链接/UTF8-LF/Git/2,538旧tracked保护和32CSV保持通过；
6公开元数据/2根快照/已有Cosign大小/SHA与系统OpenSSL正/篡改负例通过。
原33输入/原导出未变，按覆盖复用旧50+50/4，本次完整suite/server执行均0。
精确实质独立双审各0/0/0，无集中返修；具体可见范围/未核边界见
[审查记录](contract_foundation/CT221_REVIEW.md)。四实质保持，只补管理导航，
最终精确组合另核；原目标仍blocked，不把报告提交当依赖准入或诊断通过。
