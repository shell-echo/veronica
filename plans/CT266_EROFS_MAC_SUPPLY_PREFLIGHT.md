# CT266 erofs-utils Mac arm64精确供给与运行前置

## Scope、输入、状态与所有权

blocked / erofs-independent-trust-runtime。主会话唯一writer，两位独立只读
审查精确candidate；execution baseline仅锁任务上下文。前片PR未合并，
以其已审内容堆叠切片，不代人工合并或假定main已含输入。
输入为[成熟静态入口/停止点](../tools/sigstore_probe/DOCKER_GUEST_SOURCE_READER.md)、
[实际摘要/许可反证](../tools/sigstore_probe/docker-desktop-4.98.0-guest-reader.json)、
[完整对象/Apple边界](../tools/sigstore_probe/DOCKER_DESKTOP_COMPLETE_ARTIFACT.md)、
[既有Homebrew来源机制](../tools/sigstore_probe/OPENSSL_BOTTLE_PROVENANCE.md)
及[成熟attestation停点](../tools/sigstore_probe/GH_ATTESTATION_PREFLIGHT.md)。

固定erofs-utils1.9.4公开dump入口，不执行它来证明供给。比较原厂源构建、
MacPorts和Homebrew的Mac arm64实际可达供给后，选单一精确目标做静态
取证、原生依赖/许可维护与独立信任/运行前置核定。完整Docker DMG、
kernel/image SHA、Apple原时点、指纹/许可、旧38项和五密码/SDK未跑
状态按未变范围复用，不下载/重哈/挂载DMG，不重新调查kernel源。
保留LinuxKit7.0.14与Ubuntu标签不一致停点，不以reader准入补平。

同时纠正前片“指纹阶段已事前补计划”的记录：实际方法章节未完整
落入该阶段说明；如实列为已发生的记录偏差，不补造历史。原两次
readonly/精确回收、新原件/许可等证据按其原范围仍有效；计划更新
这一项结论不复用，不把更正当新执行许可。

## 白名单与Non-goals

最多十三路径：STATUS.md、plans/README.md、本计划、
plans/CT265_DOCKER_GUEST_SOURCE_READER.md、
plans/contract_foundation/{CT266_REVIEW.md,CT265_REVIEW.md,SOURCE_INPUTS.md,CONTRACT_CLOSEOUT.md}、
tools/sigstore_probe/{README.md,DOCKER_GUEST_SOURCE_READER.md,
EROFS_MAC_SUPPLY_PREFLIGHT.md,erofs-utils-1.9.4-mac-supply.json}、
tools/registry_probe/README.md。私有原件/收据/控制源只在本片0700目录。
旧制品/96MiB及旧证据不改删，根/子AGENTS、代码/原锁/profile/环境/
SDK关闭守卫、C1/机器/CSV和原五false不变。

不安装/重定位/重签/编译或执行reader/依赖/包脚本、brew/port/新verifier，
不启动app/VM/container/daemon、不连用户socket、不挂载guest/驱动。
不取新runtime或大源码图，不接受条款或付费、不修改系统/代理/TLS/
信任/Keychain/凭据/共享缓存，不修改或合并前片PR。PR只创建/更新，
最终人工审查并亲自合并，不启自动/定时、不绕过保护。

## 有界取证与比较

1. 原厂固定tag/source及读路径修复已核，直接复用；源码重建另需
   编译器/构建依赖/原生功能与producer。MacPorts1.9.4是成熟替代，但
   源构建与archive信任不能由Portfile校验和单独给出。比较后优先已有
   Homebrew Mac arm64 bottle，锁版本/revision/rebuild/具体OS tag、
   完整digest/metadata/原配方及实际字节；不将可达或配方当独立认证。
2. 网络JSON/原文本每对象<=3MiB，固定制品每个<=8MiB，最多reader及
   其两直接Mac依赖（实际有新依赖则先停并更新范围），总新字节<=64MiB。
   新LC_BUILD_VERSION表明lz4 1.11.0 golden_gate minos27.2，高于复核
   本机27.0.1；该对象拒绝运行，不放宽OS门槛。允许第四个、也是唯一
   替代对象：同一已保存API快照的lz4 1.11.0 arm64_tahoe固定digest，
   同8MiB/64MiB/TLS界，只核静态minos/依赖，不执行验证可用性。
   用既有系统curl -q，默认TLS、HTTPS，限定官方host/redirect与匿名
   pull scope，不输出token，不改变用户认证/代理/信任。401仅按成熟
   registry Bearer挑战取得短时公开pull凭据，私有头文件用后删除。
   单对象deadline45秒、core0/CPU30/输出FSIZE有界；失败停止，不同义
   改参重试。校验完整大小/SHA；元数据、payload和源信任分别记。
   首次reader请求已取得正常HTTP307，但作者控制源只列302，故在
   下载blob前拒绝停止，组已结束/匿名头已清。保留该源及收据；仅从
   已保存307 Location校验官方HTTPS host后续取，不重发reader的
   registry/token请求。依赖正常GET的302/307按成熟HTTP重定向语义
   处理，不改变摘要/TLS/资源界。
3. 只用已有stdlib tarfile做元数据和明确普通文件读取，不extractall或
   执行归档；先核成员数<=1024、路径/类型/每普通文件<=32MiB、总展开
   <=64MiB，拒路径越界/重复/特殊节点。只复制reader、必要dylib和
   配方/tab/许可的固定普通成员到独占目录，不保留执行位、不安装。
   用可信系统file/otool/codesign作静态CPU/LC_BUILD_VERSION/LC_LOAD_
   DYLIB/RPATH及签名观察，不运行候选的--version/--help。对应源/许可
   和tab依赖声明不能替实际链接图；Homebrew test不是本项目行为测试。
4. 同平台依赖若完整两项可取则逐件核实际链接及系统依赖边界；不从
   Linux变体加入libfuse/util-linux/zlib-ng等。区分运行、构建与可选功能。
   不凭“cellar:any”、签名ad-hoc或上游GPL声明发重定位/全许可准入。
5. 独立认证复用已核Homebrew机制与gh成熟入口停止点，不重建密码或
   重跑旧信任调查。新对象若有attestation，只作有界原声明/subject/
   预期producer关联；不从payload自选root/身份，不执行未准入verifier。
   Apple签名、签名声明、GitHub verdict、公式摘要各不等完整独立认证。
6. 明确实际部署目标、固定输入、动态加载/重定位、系统库、根/时间/
   current、完整初始化、拒网络/执行/写入与group内存等OS资源硬界。
   未闭就停运行，不以静态供给或配置CPU/FSIZE替OS/512MiB硬界。

## 验证、停止、Rollback与风险

Git diff --check、白名单、UTF8-LF、新本地链接、元数据/归档/新摘要/
原配方/tab/静态Mach-O输出及许可来源绑定，按实际变化定向验证。
独立双审先从需求推正常/边界/失败再审精确candidate；不重跑旧全量。
前片记录偏差只修文字与审查范围，不重做旧DMG/原生取证。

版本/锁/依赖范围漂移、来源/current/许可安全/独立信任、资源或必要
审查未闭，停止受影响后继，留准确diff/恢复条件；不把发布/双审写成
完整供给或运行通过。实质方法/边界变化先更新计划。Rollback用新显式
提交或切片，不重写共享历史。现有偏差为前片计划记录遗漏，按本片
范围纠正，其他偏差待如实记。进程结束后仅清明确本片无用途临时物，
保留必要原件/诊断/验证/审查和一份当前恢复入口。

## 已证结果与剩余项

四bottle/202成员、所选三对象、五Mach-O/27静态命令、六控制源绑定及
三份配方/三份subject声明的定向核通过；十三路径/18新增本地链接与
UTF8-LF/diff check通过。reader及XZ minos27.0，拒绝lz4 golden_gate
minos27.2后仅核同版Tahoe26.0；未执行。独立信任、完整系统/许可维护、
实际重定位/OS硬界未闭，OCI child404及不同workflow声明按范围保留，
不重试或从声明放宽身份。前片三处记录偏差已纠正，不补造历史。
独立双审初审同一P3（dylib自身ID误列依赖）已拆分并按原输出定向
验证，增量双审均关闭该项，最终各P1/P2/P3=0/0/0，无必要finding。
38旧项复用，5密码/完整SDK未跑，整体blocked，原五false
与安装执行/VM/SDK继续关闭。后继需先闭合精确对象的独立身份/根/
时间/当前性与对应源、系统/许可和OS前置，不能先运行parser补证据。
