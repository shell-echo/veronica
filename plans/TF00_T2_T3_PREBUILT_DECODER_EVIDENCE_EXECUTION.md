# TF00 T2/T3 prebuilt decoder evidence execution

## Status and decision

`accepted / decoder-evidence-reviewed-limited`。本计划与 exact technical
receipt 的独立 review=`0 blocker / 0 major / 0 minor`；仓库所有者已授权继续下一项 decoder
evidence 交付。本计划是第 1 个 T2/T3 工具链资格关口内的独立执行切片，
承接已通过独立 `0 blocker / 0 major / 0 minor` technical review 的
[v3 resource-boundary correction](TF00_T2_T3_PREBUILT_RESOURCE_BOUNDARY_CORRECTION.md)。
前一计划的 Non-goals 限定其离线候选阶段；本计划授权的**一次**
decoder 证据尝试已执行。它不增加原定 2 个
关口；本项已完成，剩余 2 个交付步骤。工具链仍 `not-qualified`，T2/T3=`unknown`，
BP05 blocked。

唯一一次 `--stage decoder` 已执行：锁定 wheel/sdist 各一次 GET，
`artifact_get_attempts=2`、`artifact_gets=2`、合计 1,352,073 bytes，
两份 SHA-256 均与锁相符。[DECODER_RESULT.md](../feasibility/tf00/t2_t3_prebuilt_supplement_v3/DECODER_RESULT.md)
原始状态为 `evidence-review-pending`，`sha256:845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d`。
精确结果 candidate 的独立 review=`0 blocker / 0 major / 0 minor`，
接受为 limited inspection-only
decoder evidence。task scratch 已清空；锁定 wheel 保留于单一隔离区。
sdist 含 BSD 与 GPL 文本，静态扫描尚未关闭许可证、安全或来源判断。
尚无 decoder import、assets 获取或 runtime；后续 assets 需独立切片和授权。

## Applicable authority and inputs

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划、
  accepted [v3 correction plan](TF00_T2_T3_PREBUILT_RESOURCE_BOUNDARY_CORRECTION.md)、
  [resource-boundary method](TF00_T2_T3_PREBUILT_RESOURCE_BOUNDARY_SUCCESSOR.md)、
  accepted [toolchain source screen](TF00_T2_T3_PREBUILT_TOOLCHAIN_SOURCE_SCREEN.md)。
  Blueprint r24 仍是 current selected accepted input；本静态证据不改变
  Blueprint/Contract/Application 权威或 T2/T3 disposition。
- 精确技术输入为
  `feasibility/tf00/t2_t3_prebuilt_supplement_v3/LOCKS.json`
  `sha256:62af17b3c111a0ee681d5eea6f82544803fd9957ae299ee5fba3577eeb63b8b6`，
  `inspect_supplement.py`
  `sha256:995d2994f2e0ebe95acf5dbf391820df959fabb2c9ec32997b89d0d907acaf8c`。
  其独立 exact technical review=`0/0/0`，仅接受为 preexecution-only。
  既有 v1/v2 均是拒绝的历史输入，不继承执行权限。锁内来源、版本、
  URL、大小、Digest、预算和主机工具 Digest 不得在本切片更改。

## Scope and ownership

计划/dispatch writer 只可改本计划、`plans/README.md`、`STATUS.md`、
以及 v3 correction plan 中的一行 exact technical review receipt 与
当前执行状态；若 decoder result review 拒绝，可再写其要求的
`DecoderEvidenceReview=rejected` 清理授权标记。通过结果的 assets-stage
执行 receipt 不在本计划发布。独立计划/dispatch review 达
`0 blocker / 0 major` 后，
同一 writer 才可调用原样锁定的 `v3/inspect_supplement.py --stage decoder`
一次。允许该调用生成的唯一 tracked 技术输出是
`feasibility/tf00/t2_t3_prebuilt_supplement_v3/DECODER_RESULT.md`；task-local
`.t2t3-prebuilt-v3-scratch-*` 必须在调用结束时消失。成功取得并静态检查
后可保留一个 `.t2t3-prebuilt-v3-quarantine-*`，仅含锁定 wheel，供结果
独立审查；拒绝或失败时按受控 cleanup 清除并证明 absence。
不修改 v3 lock/code/tests、旧候选或上游输入；既有
`.f4-research-capture-parent/` 保持不动。

## Bounded execution and evidence

1. 先由未参与编写者审查本计划与 exact code/lock review receipt 的精确
   ProjectControl Commit。审查通过前不调用 decoder stage，不访问网络。
   执行前再核对 branch/HEAD、三棵树、code/lock 与上游 Digest、
   `DECODER_RESULT.md`/`RESULT.md` 及 v3 scratch/quarantine 缺失。
2. 单次调用先用同一 deny-default sandbox 启动路径验证环境、FD、stdin、
   凭据服务/网络/越界读写/派生进程拒绝、CPU/fd/output 限制、RSS
   采样超限 kill/reap；任一 canary/50 ms 采样失败即停止，不能放宽
   资源边界或自动重试。有限 `RLIMIT_AS` 在本机不可用，sampled RSS
   不宣称 1 GiB 硬内存限制。
3. 仅访问锁内 PyPI 与 GitHub 官方 release/tag metadata、必要的 OSV
   公共安全通告 API；逐项验证 wheel/sdist 的名称、URL、大小、SHA-256、
   PyPI/GitHub 双来源 Digest、tag commit 和 yanked 状态，然后仅对两项
   decoder 文件各发起一次锁定 HTTPS GET。metadata 每项不超过 8 MiB、
   总计 32 MiB、15 秒/请求；单 GET 连接 15 秒、每项 180 秒、阶段
   600 秒，1 MiB chunk、总 transfer 120 MiB、至多 3 次 allowlisted
   redirect，禁用 proxy/credential。任何来源漂移、超时、字节数或
   Digest 不符即 fail closed，不改 URL、镜像、版本或预算。
4. 不导入 wheel。只读扫描 wheel RECORD/METADATA、Mach-O 架构、
   load/id/RPATH、sdist 成员与许可证文本，并按锁定 OSV 查询收集
   通告。wheel/sdist 分别最多 2,000 成员、4 MiB/成员、32 MiB 展开；
   archive path/target、PAX、工具输出和 scratch 使用 v3 lock 原值。
   `DECODER_RESULT.md` 最多 4 MiB，必须明确 `not-qualified`、尝试/完成
   GET 数、Digest、预算、未解决问题与 quarantine 身份。不得把静态
   关联当成可复现构建、attestation、运行资格或 T2/T3 结果。
5. 调用后核对 RESULT 终态、两次 GET 记录或失败阶段、task scratch
   absence、quarantine 的 owner/type/mode/size/SHA；将精确结果作为
   candidate 提交并交未参与编写者独立审查。只有 decoder evidence
   review 达 `0 blocker / 0 major`，且明确接受 limited inspection-only
   用途，才可另行考虑后续 assets 阶段；本计划不发布其执行 receipt。
   若 review 拒绝，写入拒绝状态后通过 `cleanup-decoder` 清理并核对
   absence；任何清理/结果发布不确定都停止且不声称资格通过。

## Non-goals

不运行/导入 decoder，不获取另外三个 Python full/CLI/protobuf 工件，
不安装或执行下载的二进制，不启动 Temporal、worker、workflow、DB、
listener、runtime network、fixture 或 T2/T3 run。不使用凭据、代理、
通用包管理器，不改变版本/来源/预算/sandbox，不修改 Blueprint、
Contract、Application、Module、BP05、TF00 v2 或原技术文件。不执行
push、PR、部署或生产写入。一次 decoder 证据尝试不形成工具链正向资格。

## Validation and review

计划/dispatch 阶段核对精确输入 Digest、白名单与空结果状态、链接、
UTF-8/LF/final LF、`git diff --check`，由独立 reviewer 审查精确
ProjectControl Commit。执行阶段保留原样技术 candidate 的 41 项离线
测试、offline CLI 观察；正式调用的内部 canary 与来源校验不能用
旧结果代替。结果阶段验证实际路径、预算、Digest、scratch/quarantine
状态、`git diff --check`，再做独立 exact result review。计划 review
最多一次同范围修正复审；结果 review 有 blocker/major 时不自动
修补、重试或进入 assets。

## Stop conditions

技术/上游/主机工具 Digest 漂移、plan/dispatch review 未通过、
执行 receipt 不匹配、sandbox/canary/采样不可用、网络/来源/归档/
native/许可证/通告证据不闭合、预算/路径/cleanup/结果发布异常、
结果 review blocker/major：立即停止受影响执行，保留可审查状态。
阶段调用仅一次，失败不得自动再次 GET、改镜像或绕过预检；
quarantine 未证明属于本任务时不得盲删。

## Rollback

计划提交后通过新显式修订处理 ProjectControl 差错，不改写已通过的
技术 Commit。调用失败时只清理当前任务可证明拥有的 scratch/
quarantine；已发出的网络 GET 不可撤销，记录实际次数。若结果 review
拒绝，依 v3 cleanup-only 路径清理已验证隔离区，保留失败证据，
不重跑本切片。

## Deviation

本切片只把前一计划授权边界推进到 decoder 静态证据。50 ms sampled
RSS 是已审查的有条件受限方案，不替代硬内存上限；真实调度超时可导致
本次调用在下载前或受控阶段 fail closed。

## Remaining risk

PyPI/GitHub 同名与 Digest 关联不证明 wheel 可复现或附带构建证明；
静态许可、原生依赖与安全通告审查仍未闭合；sdist 中同时存在 BSD 与 GPL
文本，须在后续资格判断中按实际交付组成评估。quarantine 保存的是
task-local wheel 字节，不是仓库 accepted dependency。结果 review 即使
通过也只允许后续另行授权的 assets 静态阶段，不证明 T2/T3 durability、
工具链资格、BP05 或生产成熟度。当前剩余 2 个关口/2 个交付步骤。
