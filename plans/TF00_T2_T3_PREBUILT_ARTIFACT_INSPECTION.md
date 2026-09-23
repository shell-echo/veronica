# TF00 T2/T3 prebuilt artifact inspection

## Status and decision boundary

`blocked / reviewed-transfer-error-route-closed`。本切片是已接受的
[source screen](TF00_T2_T3_PREBUILT_TOOLCHAIN_SOURCE_SCREEN.md) 所指定的第 1 个
工具链资格关口后半段，只做一次固定集合的 artifact 获取与静态检查。
仓库所有者在得知下一步包含隔离下载、字节/许可证/动态依赖/清理检查后明确要求继续。
这项授权仅覆盖本计划的只读外部获取和 task-local scratch；不继承旧 U2 或
acquisition v1-v3 的设计与授权，不执行下载内容，不安装或运行 Temporal。
本切片以 `qualified-for-bounded-runtime-planning` 或 `not-qualified` 一次收口，
不因失败自动增加 correction/retry 步骤。

## Applicable authority and inputs

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划、上述 source screen。
- Accepted r24 `veronica-blueprint-kernel-v1-revision-0024`、Blueprint Digest
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`
  及 BP04 reliability / ADR-BP00-005-R2；current reviewed TF00 v2
  T2/T3=`unknown`、`bp05_authorized=false` 与 F1 mature-family/三次运行规则。
- [runtime v2 static lock](../feasibility/tf00/t2_t3_runtime_v2/LOCKS.json)
  `sha256:dbc54ed785fe44b94fadfa4741e4c885036d9e32cda24b16bf6fe611a32765dd`
  的 Python `>=3.10`、CLI `1.9.1`、SDK `1.33.0` 与 `preexecution-blocked`。
- Source screen 中发布方固定的 Python artifact；CLI、SDK 和四个 wheel 使用
  [旧 v3 lock](../feasibility/tf00/t2_t3_toolchain_acquisition_v3/LOCKS.json)
  的 **artifact identity/bytes/Digest/URL 作为 read-only comparator**，须在本切片
  重新核对发布方元数据，不沿用 v3 的进程、执行、资格或候选状态。

## Scope and ownership

允许写入：本计划、`plans/README.md`、`STATUS.md` 和
`feasibility/tf00/t2_t3_prebuilt_artifact_inspection/RESULT.md`。仅运行期间可在
`feasibility/tf00/.t2t3-prebuilt-inspection-*` 创建随机 task-local scratch；
终态必须确认 scratch 已删除。其他 tracked/untracked 内容只读，尤其保留既有
`.f4-research-capture-parent/`。当前 branch/HEAD、三棵树和上游 digest 须在
开始写入前核对；本次 execution baseline 只留在可见任务上下文，不写入长期文档。

固定取得 **8 个文件、每个最多一次请求**：Python
`cpython-3.12.14+20260901-aarch64-apple-darwin-install_only.tar.gz`
`25,135,464` bytes / `sha256:3ee3ee547cedfeb7c2b16b2b7156039f7b470bb8f857e226fd3d2eb11db83c76`；
Temporal CLI `1.9.1` archive 与 `checksums.txt`；`temporalio==1.33.0` arm64
wheel；`nexus-rpc==1.4.0`、`protobuf==7.36.2`、
`types-protobuf==7.35.1.20260906`、`typing-extensions==4.16.0` 四个 wheels。
后七项 exact bytes/Digest/URL 均在 source screen 引用的锁和发布方元数据内。
总压缩字节上限 `90,000,000`；Python URL 只能是 source screen 中的 exact URL，
其余只能是 v3 lock 中的 exact URL。仅 HTTPS，跳转最终主机仅允许 GitHub 的
`release-assets.githubusercontent.com` 或 PyPI 的 `files.pythonhosted.org`；
不读 credential。连接超时 15 秒，每文件总传输限时 180 秒，不重试。

静态解析的**硬上限**：每个 tar/wheel 最多 25,000 members，8 文件累计最多
35,000 members；单 member 声称/实际展开均不超过 256 MiB，单 archive/wheel
实际流式展开不超过 512 MiB，累计实际流式展开不超过 768 MiB。以 1 MiB 或更小
chunks 读取并逐块计数，不能只信 header 中的 size；member 数在开始读取正文前
计数。scratch 内压缩文件与受控 Mach-O 提取文件合计不超过 512 MiB，Mach-O
提取总量不超过 384 MiB、单文件不超过 256 MiB；仅写 `0600` regular files，
不创建 link。每个系统 `lipo`/`otool` 调用限时 10 秒，全部静态检查自首个
archive open 起总计限时 300 秒；超限或工具异常立即 `not-qualified`。所有
正常/异常终态均进入 scratch `finally` 清理并另行核对无残留；此资源上限
不作为平台可靠性承诺。

## Inspection and decision

1. 获取前重新核对 GitHub/PyPI 发布元数据与所有 8 个 name/bytes/SHA-256；
   drift 即 `not-qualified`，不下载。
2. 下载到 scratch 的 regular files，先以 bytes 与 SHA-256 验证。任一传输或
   digest 失败即 `not-qualified`，不解析/运行该 artifact，也不请求下一个。
3. 对经过 digest 验证的 tar/wheel 仅作静态成员读取：拒绝绝对、`..`、重复
   路径、设备/FIFO、目录外 link target；不 materialize archive link，不执行
   `pip`、`ensurepip`、CLI 或 Python。只把 regular Mach-O bytes 写入 scratch
   的受控检查目录。核对 bundle 内 license texts、wheel METADATA 的依赖和
   license、所有 Mach-O slices/动态依赖、CLI 内嵌 Server 版本/来源。按上述
   硬上限逐块计数，任何声明或实际超限都立即停止。
4. 仅在 artifact checks 已完成时评估正向资格：PyPI integrity provenance
   必须把 exact SDK wheel SHA-256 绑定已核对的 publisher repository、workflow
   和 commit；`checksums.txt` 中 CLI archive 名称必须恰好匹配一次且 Digest
   等于实际 archive；重新查询 5 个精确 PyPI release JSON 的 vulnerabilities
   和 CPython/Python-build/CLI/SDK/Server 官方发布安全记录或仓库公开 advisory，
   以及能够识别的
   archive 内嵌/native 组件及版本。公开列表为空不等于安全证明；任何已知
   相关 finding 未评估、身份/证明缺失、内嵌版本无法辨识或供应链来源断裂，
   均只能 `not-qualified`，不能发布正向结论。
5. 在 `RESULT.md` 写明各项已观察事实、未闭合项、命令/工具及终态；检查
   scratch 删除、无监听器/运行进程和工作树路径范围。独立 reviewer 对精确
   candidate Commit 审查；任何 blocker/major 未关闭则终态只能 `not-qualified`。

`qualified-for-bounded-runtime-planning` 只允许另行规划第 2 个关口，**不授权**
service/worker/workflow/fixture、结果发布或 BP05。若证据不足，直接判
`not-qualified`；不得把 metadata、静态候选或 reference 提升为 T2/T3 pass。

## Non-goals

不修改旧 acquisition/runtime candidates、r24、TF00 report 或任何 Blueprint、
Contract、Application/Module；不安装包、运行下载的代码、打开 listener、
访问 credential、执行 T2/T3 或使用生产/业务环境。此检查不形成平台 Gate/Evidence。

## Validation and review

验证输入 digest、8 个发布元数据、传输 bytes/SHA-256、展开/成员/时长上限、
tar/zip 成员安全、licenses、Mach-O slices/`otool -L`、wheel METADATA/
传递依赖、CLI 内嵌版本、PyPI attestation/CLI checksum 与精确版本 advisory、
scratch/进程/listener 收敛和结果自包含性。再检查 allowlist、UTF-8/LF/final LF、
本地链接、`git diff --check` 与相关现有 verifier。涉及供应链和可靠性，
未参与写入者必须审查精确 candidate Commit；不能用自检替代。

初始计划独立审查=`0 blocker / 2 major / 0 minor`：展开/静态检查资源没有
硬上限，正向资格缺少 provenance/checksum/security 闭包。本修正只补足这两项，
corrected exact review=`0 blocker / 0 major / 0 minor` 后才开始获取。
唯一一次受限获取的结果见
[RESULT](../feasibility/tf00/t2_t3_prebuilt_artifact_inspection/RESULT.md)：
前四文件 size/SHA-256 匹配，第五文件 `nexus_rpc-1.4.0` 的唯一请求发生
`URLError`，exit code `2`；后三文件未请求，也未解包/执行。scratch、目标
listener 和相关进程的结束检查均无残留。result candidate 独立审查=
`0 blocker / 0 major / 0 minor`；本路线已关闭，当前切片剩余步骤为 0。
第 1 个工具链资格关口仍未完成，第 2 个受限实验关口尚未开始；不得自动重试或
建立 successor。

## Stop conditions

上游 accepted 输入、source screen、发布元数据或 digest 漂移；任何网络
超时/错误、artifact 校验失败、资源上限触发、包内路径/许可/依赖/内嵌版本不明、
证明/checksum/security 条件未闭合、静态
检查需要执行下载内容或访问 credential、scratch 无法证明清理、review
仍有 blocker/major：停止并记录 `not-qualified`，不自动重试或扩展范围。

## Rollback

scratch 在每个终态收敛；提交前撤销本切片 allowlist 差异。提交或被下游
消费后用新显式修订纠正，不改写共享历史或旧 immutable candidates。

## Deviation

本路线用 task-local 预构建发行物检查替代旧 v3 source-build；这是新的
工具链资格输入，不改变 BP04 假设、TF00 disposition 或既有授权终态。

## Remaining risk

静态 inspection 不证明运行时行为、安全无漏洞或 T2/T3 假设。即便本关通过，
仍需另行完成真实 server/worker/fixture、三次独立运行、故障收敛、reducer
和报告；T5/T6/T7 及 BP05/CT00 仍受阻。
