# 换机交接与继续工作

## 状态与范围

`accepted / handoff-complete`。交接内容与旧草稿备份均已提交并推送至现有远端；
两条分支的远端 refs 已核对一致。备份已通过 17 个文件逐字节比较、干净基线恢复
及重复恢复拒绝覆盖验证，临时测试目录已清理；文本、链接、路径与 Git 检查通过。
本次交接无剩余同步动作，项目开发的剩余工作见下文。后续提交是否同步仍以 Git 为准。

本计划只负责保存并同步当前项目内容、状态、进度和后续入口。仓库所有者已于
2026-10-07 明确授权本次本地提交与向现有 `origin` 推送。它不改变 Blueprint、
Contract、已有审查结论或任何实验调用权限。Git 分支名只用于获取文件；项目含义
和适用权威仍由当前文件内容定义。

当前项目入口为根 [AGENTS.md](../AGENTS.md)、[STATUS.md](../STATUS.md) 和
[计划索引](README.md)。已接受架构为 r27，CT00—CT10 已关闭。最新完成的
[CT10](CT10_PROVIDER_REFERENCES_AND_LIFECYCLE_CONSUMPTION.md) 通过当前／无 Git
6 个场景、43 项测试及 CT09 63 项回归，最终安全／语义复审均为 0/0/0。

## 获取当前项目

继续开发使用 `codex/tf00-bp05-entry-20260922`。远端 `main` 保留旧路线，不能用它
判断当前项目进度；本次不把旧草稿合并到当前项目，也不改写共享历史。

在已获得该仓库 GitHub 访问权限的新电脑执行：

```sh
git clone --branch codex/tf00-bp05-entry-20260922 https://github.com/shell-echo/veronica.git veronica
cd veronica
git status --short --branch
git log -1 --oneline
```

如已有该分支的本地 checkout，先核对未提交内容，再 fetch 并只允许 fast-forward；
不要用 reset 或强制覆盖保存新电脑上的工作。提交与远端一致性由 Git 检查，不在
项目文档复制提交链。

## 下一步与剩余工作

先按根规则读取当前状态、计划索引和 CT10 收口，再为 **F02.4 Artifact** 索引
独立实施计划。输入锁定 accepted r27 member03 Artifact 章节与 ADR-BP02-005-R1；
实现逻辑身份、不可变版本、内容 Digest／长度、来源关系、提升请求和独立交付资格。
保留 BP03 安全／数据／授权判断及 BP04 物理交付／回执的所有权边界。

后续还有 F02.5 Transformation、F02.6 Skill、F03—F11、完整拥有者组合及 Contract
收口，再进入 Application 和后续成熟度验收。完整项目尚未完成，不把尚未拆分的工作
说成固定步骤数。已消费的可行性实验、旧失败路线和历史计划不自动重跑。

## 恢复验证工具

项目内容、锁定清单、测试与恢复脚本均在 Git 中。`tools/contract/.venv/` 和
`tools/contract/artifacts/` 是忽略的本机下载／安装资产，按已有
[工具说明](../tools/contract/README.md) 不提交、不以 Git 传输。

目前准入平台仅为 **Darwin arm64（Apple Silicon macOS）**，使用已锁定的独立
CPython 3.13.16 和八个包。新电脑可先阅读文档、制定计划；运行契约测试前，按照
工具说明核对平台和 Python 3.9+ bootstrap，再执行其精确恢复流程。下载需要官方
源网络可用。Windows、Linux 或 Intel Mac 需要独立平台准入，不能换用系统 Python
或随意升级依赖来绕过锁。不要拷贝或拼接旧虚拟环境。

工具恢复成功后，以 CT10 的隔离入口检查现有基线：

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/provider_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/provider_v1/run.py tests
```

这些是离线契约检查，不是旧可行性 runtime 的再次调用。

## 旧工作与本机残留的保存

`codex/handoff-veronica-20260924` 是独立迁移备份分支。分支名保留创建日期，最新
README 和快照可更新；它不是当前项目树。其归档保存旧 main 的 3 个修改文件、
12 个未跟踪文件，以及任务工作树的 2 个 preflight 日志，共 17 个文件。
未完成／拒绝的旧内容按原始字节保留，不提升为 accepted 内容，也不与 CT10 混合。

需要恢复这些旧草稿时，先读取备份分支 README，再按其 manifest 在单独的干净
checkout 中恢复。恢复器校验精确基线、原文件与归档摘要，并拒绝覆盖已有工作。
继续当前 Artifact 工作不需要恢复这些旧草稿。

## 所有权与验证

本次只写根 STATUS、计划索引、本计划和备份分支的迁移 README／归档／恢复器摘要。
保留原 main 工作树和任务日志的原始内容；不执行旧 launcher，不修改契约或架构。
使用临时隔离索引更新备份，只有一个 writer。验证包括实际路径与文本检查、
`git diff --check`、备份与本机逐文件比较、干净测试 checkout 恢复验证及远端 refs
核对；本次属于低风险迁移维护，由提交者自检，不重复已完成的领域审查与测试。

## 停止与回滚

遇到文件漂移、备份校验失败、远端非 fast-forward 或访问失败时停止受影响的同步，
保留本机内容并报告未完成部分。不得强制推送或删除原始工作。后续修正使用新的
提交，不重写共享历史。

## 偏差与剩余风险

SSH 通道在本机连接失败，本次使用现有 GitHub 登录的 HTTPS 通道；不改变远端
仓库或认证范围。新电脑的 GitHub 权限和已准入工具环境需要在当地恢复；会话历史
不属于 Git 项目内容，继续工作所需状态和计划均以 tracked 文件为入口。
