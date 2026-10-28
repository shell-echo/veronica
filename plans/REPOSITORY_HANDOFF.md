# 仓库获取与本机资料恢复

## 当前入口

先读根 [AGENTS.md](../AGENTS.md)、[STATUS.md](../STATUS.md) 和[计划索引](README.md)，
再按当前计划读取其适用输入。当前架构选择、开放风险、正在执行的切片和后继
授权条件均以这些 tracked 内容为准。本页不固定旧阶段的“下一步”，也不提供
Blueprint、Contract、Gate 或 Application 的额外权威。

当前开发分支为 `codex/tf00-bp05-entry-20260922`。远端 `main` 仍是其较早祖先，
待人工审查集成；不能用旧 main 的状态覆盖当前开发状态。分支名只用于获取文件，
不定义项目含义。最终合并须由仓库所有者亲自执行。

## 获取当前项目

在已有该私有仓库访问权限的新电脑执行：

```sh
git clone --branch codex/tf00-bp05-entry-20260922 https://github.com/shell-echo/veronica.git veronica
cd veronica
git status --short --branch
```

已有 checkout 时先核对当前分支、暂存、未暂存和未跟踪内容，再 fetch 并检查
本地与实际远端。仅在不会覆盖已有工作的前提下 fast-forward；不要用 reset 或
强制覆盖。两份独立 clone 的远端跟踪引用各自刷新，一份同步不代表另一份已更新。

继续工作使用当前计划列明的验证入口和授权边界；旧 CT10、Artifact 或可行性实验
的交接快照不再决定后继任务。移除 `.git` 后，当前项目含义、输入、状态和计划
仍须可从 tracked 内容理解；Git 只负责历史、差异和恢复便利性。

## 恢复验证工具

锁定清单、测试与恢复脚本在 Git 中。按[工具说明](../tools/contract/README.md)核对
准入平台及当前锁定版本，再恢复环境；不要复制、拼接虚拟环境，或以系统 Python
替代受测运行时。`.venv/`、下载的 `artifacts/` 都是本机资产，不提交、不通过 Git
传输，也不包含可替代真实来源认证的服务或凭据。

业务验证按当前切片影响范围执行。历史全量结果只能在相应输入、测试、配置和
环境未变的范围复用，不能把旧交接中通过的少量场景当当前整体通过。

## 旧工作备份

旧迁移容器已从分支转为远端归档标签 `archive/handoff-veronica-20260924`，不再
保留同名 handoff 分支。该标签保全旧 README、`main-task-wip.zip` 和 `restore.py`
及其原历史。zip 保存旧 main 的 3 个修改文件、12 个未跟踪文件和 2 个 preflight
日志，共 17 项；这些是未接受的旧工作，不并入当前源码或后继计划。

仅需调查或恢复这些旧草稿时，先获取标签并只读其说明：

```sh
git fetch origin refs/tags/archive/handoff-veronica-20260924:refs/tags/archive/handoff-veronica-20260924
git show archive/handoff-veronica-20260924:README.md
```

备份 README 中使用旧 branch ref 的获取步骤应改用上述 tag；内容和恢复器本身
保持原字节。需要恢复时仍须按 manifest 校验精确基线、文件/归档摘要和目标路径，
在独立干净 checkout 中进行，拒绝覆盖已有工作。本轮维护没有运行旧恢复器。

## 本地验证资料

`plans/contract_foundation/.checks/` 是忽略的本地导出、检查日志与恢复资料，不能
当作未提交源码一起推送。近期原始证据保留，较早展开副本按
[本地整理计划](REPOSITORY_LOCAL_CLEANUP.md)归档；压缩包、逐项 manifest 和 Git bundle
只留本机。要恢复特定原目录，先核对本地归档摘要和 manifest，再恢复到无冲突的
原相对路径；不能假设另一台电脑有这些未跟踪资料。

归档不是领域权威；当前项目继续所必需的唯一含义不得只留在本地资料或 Git 中。
后续修正用新提交，保留共享历史；访问失败、文件漂移或恢复校验失败时，停止
受影响操作并保留现场。
