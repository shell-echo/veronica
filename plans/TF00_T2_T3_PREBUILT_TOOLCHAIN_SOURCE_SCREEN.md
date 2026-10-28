# TF00 T2/T3 prebuilt toolchain source screen

## Status and decision

`accepted / reviewed-source-screen-closed`。本切片承接已接受的
[distinct re-entry assessment](TF00_T2_T3_DISTINCT_REENTRY_ASSESSMENT.md)，
只完成第 1 个工具链资格关口中的官方来源与发布元数据筛查。
**SourceScreen=admissible-for-contained-artifact-inspection；ToolchainQualification=not-qualified**。
这不选择执行工具链，也不恢复旧 U2、v1-v3 acquisition candidate 或其授权。
本切片只有一次三路径判断、验证和必要独立审查；finding 不自动增加步骤。
该判断已完成，本切片剩余 **0 步**。

## Scope, authority and inputs

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划和上述已接受的
  re-entry assessment。Execution baseline 从未漂移的当前 HEAD 临时锁定于本次任务上下文。
- Accepted Blueprint r24（revision `veronica-blueprint-kernel-v1-revision-0024`，Blueprint
  Digest `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`）
  的 BP04 reliability / ADR-BP00-005-R2；current reviewed TF00 v2 的 T2/T3=`unknown`、
  `bp05_authorized=false`，以及 [F1 baseline](../feasibility/tf00/CANDIDATES.md)。
  这些定义假设与 stop 边界；外部资料只提供工具链元数据。
- [runtime v2 lock](../feasibility/tf00/t2_t3_runtime_v2/LOCKS.json)
  `sha256:dbc54ed785fe44b94fadfa4741e4c885036d9e32cda24b16bf6fe611a32765dd`
  要求 task-local Python `>=3.10`、CLI `1.9.1`、SDK `1.33.0`，仍为 `preexecution-blocked`。
  旧 [acquisition v3 lock](../feasibility/tf00/t2_t3_toolchain_acquisition_v3/LOCKS.json)
  仅作 read-only 交叉核对，不消费其失败的 execution design 或授权。
- 本次只读来源检查日为 2026-09-23。发布方 API 是易变的外部输入；以下记录
  固定查询到的版本、asset identity 和 digest，不让其变成 Veronica 领域权威。

## Source screen result

| 候选 / 来源 | 已核对的固定值 | 筛查结论与未闭合处 |
|---|---|---|
| [python-build-standalone `20260901` release](https://github.com/astral-sh/python-build-standalone/releases/tag/20260901) / [GitHub release API](https://api.github.com/repos/astral-sh/python-build-standalone/releases/tags/20260901) | 发布 API 标记 `immutable=true`。`cpython-3.12.14+20260901-aarch64-apple-darwin-install_only.tar.gz`，25,135,464 bytes，`sha256:3ee3ee547cedfeb7c2b16b2b7156039f7b470bb8f857e226fd3d2eb11db83c76`；[exact asset URL](https://github.com/astral-sh/python-build-standalone/releases/download/20260901/cpython-3.12.14%2B20260901-aarch64-apple-darwin-install_only.tar.gz)。 | **允许作为后继只读 artifact inspection 的唯一 Python 比较对象**；尚未下载或检验字节。发行项目代码的 MPL-2.0 不是整个 Python bundle 的单一许可证；archive 内 license texts 尚未核对。`install_only` 不含 full archive 的 `PYTHON.json`，因此不能用未取得的 metadata 假称依赖闭包。 |
| [Temporal CLI `v1.9.1` release](https://github.com/temporalio/cli/releases/tag/v1.9.1) / [release API](https://api.github.com/repos/temporalio/cli/releases/tags/v1.9.1) | macOS arm64 archive 43,195,714 bytes，`sha256:41e0425378fcb4fb5766340b97435e20fe47bbff2d7bf644ec2d51f7662b7c56`；`checksums.txt` 836 bytes，`sha256:cc22cb0df0a9bab358500dce212616e8622b0649df68317d9858867d7dc69bd2`。这与既有 static lock 一致。 | 发布 API 标记 `immutable=false`；仅有元数据和 checksum 相符不等于 archive 已认证。源码 [LICENSE](https://github.com/temporalio/cli/blob/v1.9.1/LICENSE) 为 MIT；archive 内容、内嵌 Server 版本/许可证与 Mach-O 仍待检。 |
| [PyPI `temporalio==1.33.0`](https://pypi.org/project/temporalio/1.33.0/) / [release JSON](https://pypi.org/pypi/temporalio/1.33.0/json) | `cp310-abi3-macosx_11_0_arm64` wheel 13,572,589 bytes，`sha256:a46970c35acf77dfe142ee2aa3504462a3ff7aa12abdada57e7e8e2488930cbc`；`requires_python>=3.10`、MIT。PyPI 展示该 wheel 的 Trusted Publishing provenance。 | 元数据匹配 Python 3.12 的基本兼容条件；wheel 字节、签名/证明验证、安装后 metadata 与 native linkage 未验。 |

[Python version status](https://devguide.python.org/versions/) 将 3.12 列为 security
maintenance，预计 2028-10 EOL；[Python 3.12.14 release](https://www.python.org/downloads/release/python-31214/)
是其安全更新，且 PSF 不为该安全维护版本提供二进制 installer；本筛查的
python-build-standalone 是第三方发行物，不是 PSF 官方 Python binary。选它仅用于
短期受限实验候选，不形成 Application 或生产版本承诺。
[python-build-standalone distribution docs](https://github.com/astral-sh/python-build-standalone/blob/20260901/docs/distributions.rst)
说明 `install_only` 的内容范围；[running/licensing docs](https://github.com/astral-sh/python-build-standalone/blob/20260901/docs/running.rst)
要求逐项理解随包依赖的许可证。

SDK 在 Python 3.12、不选 extras 时，PyPI `requires_dist` 给出的直接依赖为
`nexus-rpc==1.4.0`、`protobuf>=3.20,<8`、`types-protobuf>=3.20,<8`、
`typing-extensions>=4.2,<5`；`python-dateutil` 的 `<3.11` marker 不适用。
旧 v3 锁定的 `nexus-rpc==1.4.0`、`protobuf==7.36.2`、
`types-protobuf==7.35.1.20260906`、`typing-extensions==4.16.0` 四个 wheel 的
名称、bytes 和 SHA-256 与各自 PyPI release JSON 逐项相符；`nexus-rpc` 对
`typing-extensions>=4.12.2` 的传递要求也被所锁 `4.16.0` 满足。这是
**元数据一致性**，不是安装闭包或许可证/安全验收。
上述五个 PyPI release JSON 的 `vulnerabilities` 列表与三个相关 GitHub 仓库的公开
security-advisory API 在检查时均返回空列表；空列表不能证明不存在漏洞，执行前须
按当时的精确组件与版本重新核对，并检查 archive 内嵌组件。

## Comparison and next boundary

直接使用用户级 mise Python 仍缺安装字节来源锁；旧 CPython source-build v3
审查为 `5 blocker / 3 major / 0 minor` 且 immutable；container 路线增加 image、
daemon、network、credential 和清理边界。预构建候选避免旧 `make -j2` 的构建
拓扑，因此值得**仅进入 artifact inspection**，但不继承旧候选的执行资格。

后继仍属第 1 个工具链资格关口：先索引一个固定范围的 artifact inspection，
只在 task-local 隔离目录获取上述 exact bytes，严格核对来源/size/SHA-256、
安全解包、license 清单、所有 Mach-O slices 与动态依赖、SDK wheel/传递依赖、
CLI 内嵌 Server 和退出/清理；任何不符就判 `not-qualified` 并终止该路线。
只有完整资格与必要独立审查通过，才可另行进入第 2 个受限 T2/T3 实验关口。
当前两个宏观关口均未完成，T2/T3 仍是 `unknown`。

## Non-goals and ownership

本切片 writer 仅可修改本计划、`plans/README.md`、`STATUS.md`。不获取或解包
artifact，不安装 SDK、启动 CLI/Server/worker、打开 listener、执行 fixture、访问
credential、改写 TF00 report/Blueprint/Contract/Application 或发布结果。旧
acquisition v1-v3 与 runtime v2 均保持原状，用户未跟踪内容保持原状。

## Validation and review

核对 accepted r24、TF00 v2、runtime v2 原值；用发布方 GitHub/PyPI API 独立读取
exact asset name/bytes/digest 与 SDK requirements，并与旧锁只读比较。核对三路径
白名单、链接、UTF-8/LF/final LF、`git diff --check`。因本判断涉及供应链与跨
BP01/BP03R1/BP04 reliability，独立 reviewer 审查精确 candidate Commit；有
blocker/major 时不得收口为 accepted。

最终三路径 candidate 的独立 exact-Commit 审查=`0 blocker / 0 major / 0 minor`；
r24 accepted-consumption、TF00 portable report verifier 与 23 项测试、官方发布
元数据交叉核对、链接/格式和 Git 检查均通过。审查结论只接受 source screen，
不授予 artifact acquisition、install、runtime 或 T2/T3 disposition。

## Stop conditions

Accepted authority/TF00 digest 漂移、发布方元数据与记录不符、来源/版本/许可证
或安全约束无法表达、需要 acquisition/install/runtime/credential/网络下载、
三路径外修改或独立审查 blocker/major 未关闭时，保留差异并停止，不自动创建
correction chain。

## Rollback

提交前只撤销本切片三路径；提交或被下游消费后以新显式修订纠正，不重写共享历史。

## Deviation

本次未改动 accepted r24、F1、TF00 v2、旧技术候选或项目级 T2/T3 结论。
与旧 source-build 比较后仅选择一个预构建 artifact 作为后继检查对象。

## Remaining risk

尚未读取任何 artifact 字节、完成多许可证和动态依赖闭包、安全/签名验证或
临时目录清理演练；后继真正的 T2/T3 service/worker、三次独立运行和 reducer
也未开始。T5/T6/T7 仍为 `unknown`，BP05/CT00 仍受阻。
