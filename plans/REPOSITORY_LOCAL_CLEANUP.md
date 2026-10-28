# 本地验证产物与 Git 分支整理

## 状态、范围与授权

`accepted / repository-local-cleanup`。所有者授权检查过时本地文件、提交推送需保留
改动并整理分支。此项只管理 Repository，不发行 Blueprint 身份、不改变架构、
Contract 或 Application；CT179 已审提案仍待 owner 另行发行。

主会话唯一 writer；开始写入前已核当前开发分支、HEAD、暂存/工作区/未跟踪及远端
实际 refs，execution baseline 保留在执行上下文。restored 开发 checkout 与旁边 main
checkout 是两个独立 Git 目录；源码/文档整理只在 restored，另一个工作树不写。

当前 tracked 白名单仅 `.gitignore`、`plans/README.md`、`plans/REPOSITORY_HANDOFF.md`、
本计划。清理中发现交接入口仍将 CT10/Artifact 当下一步且引用待删除备份分支，先
扩展本维护计划，再把它改为当前入口与归档 tag 恢复指引；不改变任何领域输入。
未跟踪写入/压缩整理仅 `plans/contract_foundation/.checks/`，保留 CT177/178/179 的最近原始验证目录，
其余 137 个历史目录先完整归档、逐项验证内容和类型后才删除展开副本。唯一证据
和历史辅助脚本保留在本地压缩包，不暂存/推送；已锁定工具/venv/artifacts 保持。

Git 范围：删除已为当前 HEAD 祖先、无 worktree 使用的两个 CT71 本地分支；旧 handoff
远端只有三个备份文件、含两个独有备份提交，先以归档 tag 和可验证本地 bundle 保全
精确对象，再以预期旧 tip 保护删除其 branch ref。不改 main/开发 branch 内容，不改
既有 tag、不强推历史；另一个 checkout 仅更新远端 tracking refs。

main 是开发分支祖先，可无内容冲突集成；协作规则要求最终合并由人工亲自执行。
准备指向 main 的 draft PR 供人工审查，不 merge、不启用 auto-merge；开发分支在人工
合并前保留，避免丢失尚未进入 main 的工作。

## 适用输入、方案与非目标

输入为当前 root AGENTS、STATUS、plans 索引、CT179 计划与已审提案、标准 Git refs/
ancestry、实际远端分支与 open PR 查询；Git 只提供 Repository 事实，不作内容权威。
原 `.checks` 约 4.4 GB/15.9 万文件，绝大部分是导出/临时验证；没有遗漏源码改动或
本地未推送提交。采用标准 Git ancestry/bundle/tag 和 Python 标准库 tar/gzip，避免
新依赖。比较直接清空与完整压缩归档，选择后者以保全原始离线证据和独有脚本。

Non-goals：不按名字删除 tracked 旧规范包/候选/测试/历史计划，不删整个 checkout，
不重写共享 history，不修改 AGENTS/凭据/权限，不发版/部署，不执行任何分支或 PR 合并。

## 验证与停止

归档前清点精确 137 目录/各 file type/字节/hash 与 symlink target，拒绝额外路径、
设备、socket、未结束 writer 或漂移；只保存 link 本身、不跟随 link。归档后逐成员
验证再去除相同展开副本，保留 manifest 与 archive hash，删除前再次核原文件未变。
Git bundle verify、祖先/worktree 检查、旧 ref lease、远端 tag 对象和 branch 消失实查，
均须通过。tracked 实际变更只四路径，diff/show --check、Markdown 链接、ignore
仅命中本地 checks 且不屏蔽 tracked 源码；开发 branch 推送后 HEAD/tracking/actual remote
一致、ahead/behind 0/0。这是维护文档/ignore 与本地产物整理，组件字节不变，不
无故重跑业务全量；按低风险维护由提交者自检，领域成熟度保持。

遇新业务修改、active writer、无法验证归档或 ref 漂移只停止受影响操作，保留现场；
不得把失败当已清理/已推送。Rollback：从已验证本地 tar 恢复需要的原路径；Git ref
可从已验证 bundle/tag 恢复，tracked 改动用新显式 commit 撤销，不改共享历史。

## 当前结果与剩余事项

137 个历史目录的 191,486 个成员已完整压缩并逐项验证，原文件约 4.25 GB，归档
约 898 MB；三个 symlink 均保存 link 本身。移除相同展开副本后，整个 checks 的
本地占用从约 4.4G 降至 1.0G。归档位于
`plans/contract_foundation/.checks/archive-20261028/closed-checks.tar.gz`，同目录
`manifest.json` 保存逐项内容摘要；本轮本地维护目录保存已验证的 Git bundle。
这些本机资料均被精确 ignore，不提交。近期三个原始目录和工具安装/下载保持。

两个 CT71 本地分支已用祖先检查和安全删除完成；旧 handoff 的两个独有备份提交
完整保存到远端 `archive/handoff-veronica-20260924` 标签，创建 tag 与删除原分支
以预期旧 tip 保护原子完成，并核对实际远端。两个 checkout 的 tracking 均刷新，
旁边 main checkout 的 HEAD/工作树未变；旧交接文档已去掉过时下一步并改用 tag。

四路径/链接/编码/diff 检查和 ignore 范围通过，56 受测文件、107 保护输入及 CT179
已审提案保持原字节。主会话亲核全部维护差异；无领域实现变化，不重跑业务全量。
维护改动随当前开发分支提交推送，并逐项核实际远端；draft PR 供人工集成审查，
不执行 merge 或 auto-merge。Git 交付与 PR 结果保留在执行上下文，不作为架构输入。

保留 `main` 作为默认集成目标，当前开发分支保存尚未合入 main 的工作，须在人工
合并后才判断是否删除。tracked 历史资产仍受已有引用/不可变要求约束，不因本地
空间整理删除。剩余事项是人工审查集成；领域后继仍按 CT179 的身份发行条件推进。
