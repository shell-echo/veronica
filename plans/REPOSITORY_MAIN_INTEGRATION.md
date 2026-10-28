# 当前开发基线集成到 main

## 状态、授权与输入

`accepted / repository-main-integration`。仓库所有者在本轮明确要求由 Agent 直接
处理需要的合并，此次指令授权当前开发基线集成，覆盖此前本项只交人工合并的
限制；不修改 AGENTS、凭据、权限或通用协作配置，不启用自动合并。

输入是根 AGENTS、STATUS、plans 索引、[已完成整理](REPOSITORY_LOCAL_CLEANUP.md)、
[当前交接入口](REPOSITORY_HANDOFF.md)和 CT179 已审提案。精确执行基线、PR、head/
base、实际远端和审查/检查结果保留在任务上下文。Git 提供集成及历史事实，
不发行 Blueprint 身份，不定义领域语义或成熟度。

## Scope、所有权与非目标

主会话是唯一 writer。先核两个 checkout 都无用户改动、远端和 PR 精确 head/base、
main 的祖先关系、适用检查和既有验证证据；使用 GitHub merge commit 保留现有
提交历史。合并后两个 checkout 只允许 fast-forward 或从已验证远端 main 建立
本地 main，核对合并文件树与候选一致，再按祖先关系和预期旧 tip 清理旧开发分支。

restored 的 tracked 写入白名单仅本计划、`plans/README.md`、
`plans/REPOSITORY_HANDOFF.md`、`plans/REPOSITORY_LOCAL_CLEANUP.md`：合并前索引计划，
完成后把当前获取入口和剩余分支说明归并为 main。旁边原 main checkout 在确认
干净后同步已验证 main，不恢复旧草稿；本地归档、近期证据及工具安装保留。
临时证据仅在 `plans/contract_foundation/.checks/repository-main-integration-20261028/`。

采用标准 Git/GitHub 的 merge commit 和 fast-forward，避免 squash/rebase 改写现有
历史或额外实现同步机制；不引入依赖。不改 Blueprint、Contract、Application、
业务源码、测试、锁或接受记录；不启动旧可行性服务，不部署、不发布。
CT179 仍仅发行前提案，r31/两个 ADR/24 条候选路径尚待 owner 另行发行。

## 验证与停止条件

GitHub review/checks/Actions 结果区分空集合、通过、失败与不可用；空列表不等于
有 CI 通过。不绕过 branch protection、必要审查、失败检查或未关闭 finding。
核对主线为候选祖先、已有受测文件/保护输入和已审提案保持；新提交只允许上述
文档路径，diff/show --check、Markdown 链接及当前声明由主会话亲核。

API 合并绑定精确 expected head，临近合并再核实际远端 base；发生漂移先停。
合并结果必须有旧 base 和候选两个 parent，文件树须与候选相同。文件树相同且
测试/依赖/环境未变时复用既有组件验证，不因分支整合重跑业务全量，也不称本轮
全量重跑。若产生新组合、冲突或实际失败，停止同步/删除并先界定补测范围。

最终核两个 checkout 的 HEAD、main tracking 和实际远端一致，ahead/behind 0/0、
tracked/index 净；归档 tag 对象不变、旧开发 branch ref 消失，PR 为 merged，
关闭自有传输/命令。当前状态和后继计划仍由 tracked 内容自包含提供。

## Rollback、偏差与剩余事项

输入/写范围/验证实变先更新计划，保留现场。Git 访问或自动审批拒绝时说明具体
未完成动作，不换途径绕过；不强推、reset、清理用户工作。已合并内容如需撤回，
使用新的显式 revert commit 并重新核对，不改写共享历史；旧开发 tip 已被 main
历史保全，既有本地 bundle 和远端归档 tag 继续保留。

## 当前结果与后继

精确候选的提交状态、Actions、review 和未解决讨论均为空，未将空集合称为 CI
通过。用户本轮明确授权后已通过 GitHub merge commit 完成集成，保留全部既有
历史；合并的两个 parent 与预期一致，文件树逐对象等同最终候选，没有新代码组合。
两个 checkout 已同步到 main，旧开发分支的本地/远端引用已清理；迁移归档 tag、
本地归档、近期证据及锁定工具保持。当前获取入口统一为 main。

最终四文档收口由主会话亲核路径/链接/编码/diff/show 检查；56 受测文件、107 保护
输入及 CT179 已审提案保持原字节，既有组件证据按未变范围复用，未重跑业务全量。
收口提交随 main 推送，再核两个 checkout 与实际远端一致、0/0 及干净状态。
Git/API 结果和精确提交仅保留在执行上下文，不作领域输入。

默认地域 SSH 连接超时；使用 GitHub 官方公布的另一 Git 主机地址完成传输，保持
严格主机密钥校验和原认证，不改网络、凭据或全局配置。没有绕过保护规则或
自动审批，没有执行部署、服务或平台验收。

后继仍是 CT179 已审发行前提案的 owner 独立身份/路径发行，然后建立 CT180
候选计划；新包、正式接受、C1 重选和 Contract 编码按原生命周期分别推进。
Repository 合并不会解除真实 OAD 来源读取阻塞，也不关闭 C2/U2/C3 或 Application
准入义务，当前没有遗留的分支集成工作。
