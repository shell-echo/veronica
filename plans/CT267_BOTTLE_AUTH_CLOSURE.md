# CT267 三份bottle独立认证闭合路径

## Scope、输入、状态与所有权

blocked / independent-auth-execution-inputs-required。主会话唯一writer；独立双审只读精确
candidate。execution baseline仅锁任务上下文。以[前片精确供给](../tools/sigstore_probe/EROFS_MAC_SUPPLY_PREFLIGHT.md)、
[所选三对象](../tools/sigstore_probe/erofs-utils-1.9.4-mac-supply.json)、
[成熟gh静态入口](../tools/sigstore_probe/GH_ATTESTATION_PREFLIGHT.md)、
[gh发行与PGI根停点](../tools/sigstore_probe/GH_PUBLISHER_ROOT.md)、
[OS/资源停点](../tools/sigstore_probe/NPM_REGISTRY_OS_PREFLIGHT.md)和
[专用目标前置](../tools/sigstore_probe/DOCKER_DESKTOP_FIXED_SUPPLY.md)为输入。
从已审CT266内容推进；不假定main包含前片，发布前核实际base/head。

有限目标：从候选外官方源码选择三制品各自的预期workflow/issuer/
repo身份，核原run与声明的关系，复用现有gh/TUF/OS证据判断当前已证
输入能否闭合密码认证与首运行。必须给出明确已闭/未闭及所需恢复输入，
不因某义务未闭就继续递归获取新runtime/verifier或扩大候选。
既有Docker/bottle/kernel/image/许可/native/三原bundle及有效验证复用，
不重哈或重下，不以reader认证抹平kernel版本不一致或旧计划记录偏差。

## 白名单与Non-goals

最多十一条：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/{CT267_REVIEW.md,SOURCE_INPUTS.md,CONTRACT_CLOSEOUT.md}、
tools/sigstore_probe/{README.md,EROFS_MAC_SUPPLY_PREFLIGHT.md,BOTTLE_AUTH_CLOSURE.md,
erofs-bottle-auth-closure.json}、tools/registry_probe/README.md。
私有源/收据/临时物仅本片0700目录，前片原件/证据只读、不删改。
根/子AGENTS、代码/锁/profile/环境/SDK关闭守卫、C1/机器/CSV与五false不改。

不安装/执行/重定位/重签或编译candidate、reader、gh/新verifier、
Go/PGP/SDK/包管理器，不启动VM/container/daemon、不连用户socket、
不挂载/读取guest，不取新bottle/runtime/source大归档，不重试原OCI404，
不更新TUF/cache/root或按payload选信任，不查私密变量/凭据/用户日志。
不变更TLS/代理/Keychain/系统配置，不发消息联系厂商，不付费或建共享
设施。只创建/更新本片PR，最终人工亲自合并，不启自动/定时或绕保护。

## 方法与有界证据

1. 预期repo沿候选外Homebrew入口固定Homebrew/homebrew-core，不从
   DSSE自选。先取官方当前main引用并锁源码；当前引用不可达时，只用
   先前API选择、独立于bundle的固定15bd78e715ad494b25d7937eaa097d31660ee1fd
   快照作静态期望，当前控制状态明确未知。核dispatch-build-bottle.yml
   与publish-commit-bottles.yml的触发、attestation步骤/subject和调用方，
   区分上传签名job与实际native builder，不把通用workflow当本版成功证明。
2. 仅对三原声明已保存的run编号作固定Homebrew仓库官方API读取：
   reader34686599850、lz441908234886、xz34718601482，各attempt1。
   校验响应repo/owner/ID/path/head/ref/attempt，记录actual API报告与
   DSSE自述分别是否对应；原run/head快照按其实际身份再读必要workflow。
   这些API字段是候选外观察，仍不是bundle密码、完整source/build或
   当前owner/根/撤销证明。失败即记范围，不跟随任意payload URI。
   新API观察到xz attempt1整体cancelled，而原bundle自述仍存在；只补
   该attempt的jobs第一页元数据（<=100项、无log/artifact下载），区分
   upload/attestation步骤和run总状态。若分页不全或元数据不足，不推
   全部构建成功/失败或撤销；不扩展到其它run的全量jobs调查。
3. 新网络只取必要原文本/JSON，每对象<=3MiB、总<=24MiB、<=24对象。
   优先连接器；缺功能或transport失败时，现有系统curl -q、默认TLS、
   HTTPS、无用户认证/自动跳转、最小env，CPU20秒/wall30秒/输出有界，
   自有组结束。无原样失败循环、无元数据失败即扩大凭据/接口/日志。
   保存连接器内容不称wire证据。临时匿名URL不需要传播或重放。
4. 复用固定gh2.103.3、官方PGI/CLI身份策略、原trusted_root/TUF的已证
   来源/格式和未证角色/current边界，以及OS启动/总内存/独占target
   停点；不重跑旧源码调查、密码/OS探针或读旧原件来证明未变。
   将CLI独立发行认证、完整初始化/许可native图、root/time/current、
   credential/HTTP面与OS硬界分别列必要输入，不以新声明代验签。
5. 只形成限定三对象的静态预期期望/闭合判断，非可执行allowlist/
   profile、平台Gate或全局信任根。每对象精确workflow/SAN/issuer/
   repo/subject，不放宽为owner-only/宽regex，不因payload出现另一
   workflow就扩身份；将来必须经已准入成熟验证器实际输出核条件。
   若现有输入仍不能闭合，明确此路径到达运行停止点和恢复所需独立
   输入，结束本片；不再自动派生另一轮同义供给/解码/工具路线调查。

## 当前后继指引维护

认证路线无新独立输入时继续保持停止；一次针对实际kernel摘要、固定
build和本版SBOM的官方入口检索未取得新绑定，不推全网不存在。
后继核对发现收口板仍将r34有限首次安装逐叶追溯列作待开始，和
[CT215已交付范围](contract_foundation/R34_INITIAL_INSTALLATION_TRACE.md)
及[当前原子追溯](contract_foundation/ATOMIC_TRACE.md)冲突。只更正本计划
和白名单内CONTRACT_CLOSEOUT.md的C2行/后继派发指引，不再调查工具，
不改CT215原产物/计数/未证明义务或C2/C3总体状态。该维护补查精确链接、
原已接受范围、diff与相对baseline的两路径，不重跑原矩阵或密码路径。

## 验证、停止、Rollback与风险

Git diff --check、白名单、UTF8-LF及新增链接、新来源/原run字段与
固定三声明关系的定向核对。精确身份/路径选择或编解码关系有新逻辑时，
按独立要求补少量有效/无效/边界、JSON往返检查，不从实现抄预期。
独立双审从用户要求推正常/边界/失败，再审精确candidate；有效证据
直接复用，38旧policy不重跑，5密码/完整SDK仍未跑。

输入漂移、source/identity/root/time/current/许可/OS资源或必要审查
未闭，停止受影响后继，保留准确diff与恢复输入，不提升安装执行或
平台成熟度。实质scope/方法/验证变更先更计划。Rollback用新显式提交
或切片，不重写共享历史。本片十一条/新链接/JSON及三对象/run/jobs定向关系验证通过，独立双审
各0/0/0；见[审查结论](contract_foundation/CT267_REVIEW.md)。无必要finding，
无实质偏差；当前路线停止，未闭项不进入后继执行。
偏差尚无。进程/代理结束后清理明确本片
无用途helper/缓存/重复物，保留必要原源/诊断/审查与一份当前入口。
