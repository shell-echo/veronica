# T2/T3 prebuilt artifact inspection result

## Terminal observation

`not-qualified / transfer-error-before-archive-inspection`。这是一条 Repository
ProjectControl 工具链检查记录，不是 TF00 T2/T3 HypothesisDisposition、平台
Evidence 或 Blueprint/Contract/Application 成熟度。仅有 4/8 个固定文件完成了
本次下载字节的大小与 SHA-256 比较；第 5 个文件的唯一请求以 Python `URLError`
终止，检查程序 exit code `2`。其余三个文件未请求；没有 archive/wheel 解析、
Mach-O、许可证或安装闭包结论，因此 `ToolchainQualification=not-qualified`。

输入为 accepted [source screen](../../../plans/TF00_T2_T3_PREBUILT_TOOLCHAIN_SOURCE_SCREEN.md)
与 reviewed [inspection plan](../../../plans/TF00_T2_T3_PREBUILT_ARTIFACT_INSPECTION.md)。
执行前再次从 GitHub/PyPI 发布方 API 逐项核对 8 个目标的名称、size、Digest、
未 yank 状态（适用 PyPI），全部匹配；runtime v2 lock、TF00 v2 REPORT /
REPORT_INPUTS / TF00_RESULT 的摘要未漂移。本检查只消费发布方工具链资料，
不改变 r24 或 F1 定义。

## One-shot acquisition evidence

本次使用主机 Python 3.9 标准库 `urllib.request`、`hashlib.sha256` 和
`tempfile.TemporaryDirectory`：只请求计划列明的 HTTPS URL，检查跳转最终主机，
以至多 1 MiB chunk 流式写入 task-local scratch，逐文件比较 exact bytes 与
SHA-256；任何错误停止后续请求。下载内容未执行、安装或解包。

| 顺序 | 精确文件 | 观察 |
|---|---|---|
| 1 | `cpython-3.12.14+20260901-aarch64-apple-darwin-install_only.tar.gz` | `VERIFIED`，25,135,464 bytes，与锁定 SHA-256 `3ee3ee547cedfeb7c2b16b2b7156039f7b470bb8f857e226fd3d2eb11db83c76` 相符 |
| 2 | `checksums.txt` | `VERIFIED`，836 bytes，与锁定 SHA-256 `cc22cb0df0a9bab358500dce212616e8622b0649df68317d9858867d7dc69bd2` 相符；**未解析 checksum 内容** |
| 3 | `temporal_cli_1.9.1_darwin_arm64.tar.gz` | `VERIFIED`，43,195,714 bytes，与锁定 SHA-256 `41e0425378fcb4fb5766340b97435e20fe47bbff2d7bf644ec2d51f7662b7c56` 相符 |
| 4 | `temporalio-1.33.0-cp310-abi3-macosx_11_0_arm64.whl` | `VERIFIED`，13,572,589 bytes，与锁定 SHA-256 `a46970c35acf77dfe142ee2aa3504462a3ff7aa12abdada57e7e8e2488930cbc` 相符 |
| 5 | `nexus_rpc-1.4.0-py3-none-any.whl` | 唯一请求失败：`INSPECTION_FAIL URLError unclassified`；未验证任何下载字节，原因未能进一步归因 |
| 6–8 | `protobuf-7.36.2`、`types-protobuf-7.35.1.20260906`、`typing-extensions-4.16.0` wheels | 按停止条件未请求 |

本次终端输出还报告 `SCRATCH_REMOVED True`。结束后独立检查
`feasibility/tf00/.t2t3-prebuilt-inspection-*` 无残留；目标 TCP 端口
`7233/7243/9090` 无 listener；无本检查、Temporal dev server 或 T2/T3 runner
残留进程。下载的四个文件已随 scratch 删除，不能被后继当作可复用或已审查资产。
独立 result review 为 `0 blocker / 0 major / 0 minor`。reviewer 无法在 scratch
删除后重新计算这四个文件的 Digest；上述匹配仅是本次终端观察，不构成可复用的
artifact 资格证据，也不影响 `not-qualified` 结论。

## Decision and remaining risk

计划的网络错误停止条件已触发，**不重试**该文件或继续后三个请求；本路线
以 `not-qualified` 关闭。传输失败不证明 Python、CLI、SDK 或 T2/T3 不可行，
也不产生 T2/T3 的 negative evidence。包内 license、所有 Mach-O slices/动态
依赖、wheel metadata/传递闭包、CLI 内嵌 Server、PyPI provenance 与 exact
security advisories 均未进入静态检查阶段，不能宣称工具链资格。

TF00 v2 仍是 `T1/T4=pass; T2/T3/T5/T6/T7=unknown; blocked-terminal`；
BP05 仍为 `planned`、CT00 未启动。第 1 个工具链关口未完成，第 2 个受限实验
关口未启动；当前 T2/T3 路线没有自动 successor 或 retry。
