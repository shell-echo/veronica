# TF00 F4 Provider replaceability readiness

## 状态

`blocked`。当前唯一断言是：

`CurrentF4Readiness={f4-readiness, blocked, maturity_eligibility_unresolved, four-path-static-ProjectControl}; token=f4-readiness-maturity-unresolved-v1`

首轮 exact four-path candidate 的两份 independent reviews 分别为 `0 blocker / 2 major / 0 minor` 与
`0 blocker / 2 major / 1 minor`。前者发现 current/future blocked 时态混写及 P1 bytes 缺少 re-review；后者
发现 four-reader equality 要求过宽、F1 exact hash 基准缺失及 untracked whitespace 检查缺口。首轮 candidate
未进入 P1。corrected P0 exact bytes 随后取得两份 independent re-reviews=`0 blocker / 0 major / 0 minor`；
当前已按 reviewed transition 进入 P1 `readiness_blocked_candidate`。P1 exact candidate 随后取得两份
independent reviews=`0 blocker / 0 major / 0 minor`；P2 record-only closeout 已记录下述 hashes/checks并完成
提交者自检。当前没有 active writer；只允许另行索引 maturity-resolution ProjectControl successor，不允许
直接进入 technical work。

本计划只建立 F4/T5 的 ProjectControl readiness；P1 blocked candidate exact re-reviews与P2 record-only
closeout均已闭合。它不授权创建
`feasibility/tf00/f4/`、修改 F1、选择或引入依赖、运行 Python/tests/provider/service/subprocess、绑定
listener、访问 credential、生成 observation/result/report，或形成 T5 disposition。R63/R64 browser-cleanup
链保持 frozen blocked/rejected history；可能遗留 tab 仍为 `unknown`，本计划不调用 CUA/browser、不执行
cleanup，也不消费其 partial reads。

## 已证明事实与问题

- accepted r24 的 T5 只允许验证：两个 materially different provider implementations 满足同一 minimal
  normalized boundary。私有对象泄漏为平台事实，或 replacement 只是 endpoint/model-name switch，均为 veto。
- F1 固定 T5 family 为 `http-sse-provider` 与 `subprocess-stdio-provider`，并要求两者都独立 pass；family
  不能替换、投票或隐藏 `excluded|unknown`。F1 同时要求 T-level pass 具备预声明资格的 mature candidate。
- F1 `CANDIDATES.md` 对 T5 只记录 future repository-owned standard-library implementations，并明确为
  `pair definition only`；它没有锁定任何成熟 provider implementation、package version、artifact Digest、
  license/security disposition 或 execution admission。标准库存在、family 名称或测试通过都不能补出成熟性。
- F1 runner 可原样复用 `RunOutcome`、`CandidateDisposition`、`HypothesisDisposition`、T5 family/all-of
  pass rule、resource model、seed/fault schedule 与最终 reduction。它只要求 candidate 至少三次 run，且单个
  `observations_digest` 不证明 fixture coverage、normalized/private boundary、material difference 或 cleanup。
- F3B2 及 R63/R64 的 blocked 状态不构成 F4 authority，也不被 F4 解除。F4 readiness 不依赖 browser、
  Temporal acquisition 或 T2/T3 observation，因此允许进行本地静态 ProjectControl assessment；这不等于允许
  跳过 F3、并行执行 F4 technical work，或改变 TF00/F7/BP05 的顺序和通过条件。

## 成熟方案与自定义方案比较

以下内容是 2026-09-07 对官方来源的只读候选研究摘要，仅用于 Repository planning；它不是 Veronica
authority、dependency lock、兼容承诺或成熟度证明。任何实际采用仍需锁定 exact revision/version、source/artifact
Digest、许可证、安全、供应链、升级/退出与运行环境。

| 方向 | 官方来源中可核实的能力 | 对 T5 的结论 |
|---|---|---|
| Model Context Protocol 与官方 Python SDK `2.1.1` | MCP 2025-06-18 transport specification 定义 `stdio` 与 `Streamable HTTP` 两种标准 transport；SDK/PyPI 将 `2.1.1` 标为 stable/Production，支持 stdio、Streamable HTTP 与 SSE，MIT，要求 Python `>=3.10` | 是成熟 protocol/SDK 候选方向，但同一 SDK/server core 上切换 transport 只能证明 transport compatibility，不能证明两个 materially different provider implementations；直接以此作为 pair 有同 SDK wrapper/transport-only veto 风险，且当前 3.9.6 环境不满足 runtime 要求 |
| aiohttp `3.14.3` + AnyIO `4.15.1` | PyPI 将二者标为 Production/Stable，均要求 Python `>=3.10`；aiohttp `StreamResponse` 提供 streaming HTTP 状态机，AnyIO 提供 subprocess byte streams、signal 与 wait primitives | 是当前最可行的成熟 framework/primitives 方向，但 framework 成熟性不会自动传递给新写的 provider implementations。只有 persistent aiohttp service 与 per-attempt AnyIO child 各自拥有 engine/framing/cancel/lifecycle，才可能证明 material difference；exact artifacts、传递依赖、安全与 cleanup 尚未锁定 |
| repository-owned Python 3.9 standard-library pair | 可在无 credential、无公网 runtime 的本地 loopback/stdio 环境精确控制 protocol、fault 与 cleanup | 仍是 custom/reference implementation，不是已证明 mature candidate。Python `http.server` 官方明确不推荐 production；Python 3.9 已在 2025-10-31 EOL，且 subprocess timeout/process-tree/EOF closure 仍需自定义证明，不能用“stdlib 无第三方 package”表述成无供应链或安全风险 |

核验入口：

- MCP transport specification：<https://modelcontextprotocol.io/specification/2025-06-18/basic/transports>
- MCP Python SDK：<https://github.com/modelcontextprotocol/python-sdk>
- MCP Python SDK `2.1.1` release/PyPI：<https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.1.1>、
  <https://pypi.org/project/mcp/>
- aiohttp `3.14.3` PyPI/StreamResponse：<https://pypi.org/project/aiohttp/>、
  <https://docs.aiohttp.org/en/stable/web_reference.html#aiohttp.web.StreamResponse>
- AnyIO `4.15.1` PyPI/subprocess：<https://pypi.org/project/anyio/>、
  <https://anyio.readthedocs.io/en/stable/subprocesses.html>
- Python `http.server` warning：<https://docs.python.org/3/library/http.server.html>
- Python 3.9 release schedule/EOL：<https://peps.python.org/pep-0596/>

## Readiness 结论

当前不能派发 F4 technical candidate。r24 没有把 T5 排除在 TF00/F1 的 mature pass eligibility 之外；
ProjectControl 不能把 `pair definition only` 静默解释成 mature，也不能用 shared SDK transport wrappers 冒充
materially different providers。若现在运行 custom pair，即使全部 fixture 通过，当前 F1 语义也不足以支持
T5 `pass`，因此会形成已知的 dead-end 或错误成熟度提升。

P0 期间只禁止 F4 technical dispatch，不把当时 current tuple 表述为 `blocked`；corrected P0 exact bytes 已取得
两份 `0 blocker / 0 major / 0 minor` re-reviews。P1 已把 readiness slice 转成 blocked candidate，其 exact bytes
又取得两份 `0 blocker / 0 major / 0 minor` reviews；P2 record-only closeout已完成。唯一允许的后继方向是单独
索引 maturity-eligibility resolution：
要么锁定两个确实成熟、实质不同且可在 bounded/no-credential 条件下运行的 provider implementations；要么
显式提出 F1 baseline correction，说明为什么 T5 是特例及其替代资格、风险和验证规则。后一方向会改变已闭合
F1 的实质语义，必须先独立 ProjectControl review，不能在本计划或技术实现中顺带修改。该后继闭合前，F4
technical dispatch 保持禁止，`feasibility/tf00/f4/` 必须不存在。

## Scope

- 索引 `TF00-F4-READINESS` 并把四 reader 绑定到同一 current tuple/token。
- 核对 r24 T5、F1 family/pass/maturity/reduction、F3/R63/R64 与 BP05 stop boundary。
- 记录上述成熟 protocol/SDK、framework/primitives 与 custom pair 的能力、缺口和非权威比较；该只读
  official-source research 已在 plan candidate 冻结前完成，本计划不授权继续访问外部来源。
- 冻结 future resolution 必须回答的两个问题：candidate maturity 如何证明；material difference 如何独立于
  transport 名称、共同 SDK/core 与 mock/canned response 证明。
- 只做文本、链接、路径、hash 与 Git 静态检查，并取得未参与写入者的 exact candidate review。

## Non-goals

- 不修改 r24、AcceptanceRecord、F1 六文件、F2/F3 assets、BP05、Blueprint、Contract、Application 或 Module。
- 不决定 MCP、aiohttp、AnyIO、Python 或其他技术的采用，不引入 package/source/image/SDK，不修改全局 runtime。
- 不创建 F4 schema、provider、runner、test、observation 或 result，不预授权后继 technical writer/runtime。
- 不执行 browser cleanup，不声称 R63/R64 tab 已关闭，也不要求重启 Codex；candidate freeze 后不再调用
  CUA/browser 或访问 public network。
- 不形成 T5 `pass|fail|unknown`、TF00 report/closeout、Gate/Evidence、compatibility 或 maturity conclusion。

## 适用输入

- 根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、
  `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md` 与本计划。
- accepted Blueprint revision=`veronica-blueprint-kernel-v1-revision-0024`，Blueprint Digest=
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`，AcceptanceRecord
  identity=`acc91327-c65a-45dd-a99b-c8e9f7ce74d0`，record Digest=
  `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。
- r24 `08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md` 的 T5 hypothesis/non-authority boundary，以及 F1
  `README.md`、`CANDIDATES.md`、`runner.py`、`environment_probe.py`、`verify_baseline.py` 与
  `tests/test_baseline.py` 的当前 exact bytes。自包含 expected SHA-256 依次为：
  - `README.md`：`09751a9e8aa985750ab886d5c619e2f205dce5de11a95d5689cecceb88d4d303`
  - `CANDIDATES.md`：`fb6a0dc3730a94be899fdcc69533a46ee166a66b45be9c652d58c9cf334358f4`
  - `environment_probe.py`：`cbb751410e6fac02fc2e68381499e3fcb04ac5be5e528cf919f03b971ac793ca`
  - `runner.py`：`94835c5ddc79220cf2b0075ae285224297e84e812ce5022efcf4519df25f9323`
  - `verify_baseline.py`：`bf2dfb56dca8d342d32b3ab6071e27c7966183760a409989f6800faf81d8bab4`
  - `tests/test_baseline.py`：`7988df3392071395b394e97406b0ac2bd7d1f572ed10b9fc48a1d8a9157984b6`
  F1 六文件均只读；任一 hash 不等立即停止。
- 上述官方 URLs 只作为日期绑定的候选研究来源；其内容不能覆盖 accepted r24 或 F1 frozen semantics。
- R63/R64 只作为“不消费、不 cleanup”的风险边界；其 source notes、partial reads 与 browser state 不是 F4 input。

## 所有权边界与阶段

本切片唯一 writable paths 恰为：

- `plans/TF00_F4_PROVIDER_REPLACEABILITY_READINESS.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- `plans/README.md`
- `STATUS.md`

其余路径只读。当前 shared ProjectControl writer 仅覆盖这四路径；已存在的 reader 修改予以保留并在当前 bytes
上追加，不重写用户或历史工作。index 保持为空；未经 owner 新的明确授权，不 stage、Commit 或 push。

阶段顺序唯一为：

1. P0 `readiness_plan_review`：写入并静态验证 corrected exact four-path candidate；已完成。首轮非零 findings
   未授权 P1，corrected bytes 已重新取得两份 independent reviews=`0/0/0`。
2. P1 `readiness_blocked_candidate`：仅在 corrected P0 review=`0 blocker / 0 major / 0 minor` 后，把四 reader 同步为
   `{f4-readiness, blocked, maturity_eligibility_unresolved, four-path-static-ProjectControl}`，token=
   `f4-readiness-maturity-unresolved-v1`。该新 exact four-path candidate 必须重新执行全部静态验证，并由未参与
   写入者独立 re-review=`0 blocker / 0 major / 0 minor`；已完成，两份 exact re-reviews 均=`0/0/0`。
3. P2 `readiness_blocked_closeout`：只记录 P1 exact review 的真实 verdict、candidate hashes 与检查结果；不得
   改变 blocked tuple、Scope、Non-goals、ownership、stop 或任何 authorization。P2 只属于低风险 Repository
   result-recording maintenance，执行同一静态检查并记录提交者自检；已完成。当前没有 active writer；只允许
   另行索引 maturity-resolution ProjectControl successor。

P0 不授权 P1 之外的任何后继操作；P1/P2 也不授权 technical files、dependency acquisition 或 runtime。

## P2 closeout record

P1 independent review target hashes 与 verdict：

- `STATUS.md`：`f76a296e21a7f27333abfee5587777d45eb067d5cc304933ea1f994b562146f8`
- `plans/README.md`：`f4a080653488aea659faaeabe7a2811b78d2aba860503b51e9e31f72249d377b`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`：
  `10e96a51a36d51374b558f6dd42c644ae3a9092628ee75963215c9321c77e8b6`
- `plans/TF00_F4_PROVIDER_REPLACEABILITY_READINESS.md`：
  `85b124dd591c8b5e93f06b02202b7d2ea77d82c3103ee1a36c2ea9b851e1495a`
- 两名未参与写入的 reviewers 分别给出 `0 blocker / 0 major / 0 minor`；没有 finding 被降级或隐藏。

P2 对当前 record-only bytes 的提交者自检：tracked `git diff --check`、untracked trailing-whitespace、index-empty、
四-reader canonical tuple count、F1 六 hash、local paths、UTF-8/LF、secret scan 与 `feasibility/tf00/f4/` absence
均为 `pass`。P2 没有访问 network、运行 Python/tests/provider/service/subprocess、调用 CUA/browser、清理 tab、
stage、Commit 或 push，也没有改变 P1 blocked tuple 或任何 authorization。

## 验证

- tracked readers 执行 `git diff --check`；untracked 新计划另执行等价 trailing-whitespace/no-index check；index
  为空；本切片实际 diff 只新增/修改 exact four-path allowlist，不覆盖既有 unrelated changes。
- 四 reader 的 canonical current tuple/token 必须逐字一致且各恰出现一次。其余字段按语义核对：P0/P1 的
  active successor=`TF00-F4-READINESS`，P2 closeout 后 active successor=`none`；R63/R64 state=
  `blocked/rejected`、tab=`unknown`、cleanup authorization=`false`；
  allowed phase=`local/static ProjectControl readiness`；technical/dependency/runtime authorization=`false`；
  maturity eligibility=`unresolved`。
- 本地 Markdown link/path 检查；UTF-8/LF、regular-file 与 secret scan；确认 `feasibility/tf00/f4/` 不存在。
- 复核 r24/F1 exact input hashes未漂移；只读官方来源摘要不被表述为架构 authority 或 dependency admission。
- 未参与写入者对 exact four-path candidate 做独立 review，必须为 `0 blocker / 0 major / 0 minor`。

## 停止条件

- 任一 r24/F1 input 漂移、四 reader 不一致、allowlist 外写入、index 非空或 existing user work 被覆盖。
- reviewer finding 非零，或无法证明当前成熟候选资格缺口与 material-difference veto 被 fail closed。
- 需要运行 Python/test/provider/service/subprocess、监听端口、访问 credential、下载/安装依赖、修改 F1 或清理
  browser tab 才能完成本计划。
- 任何文字把 custom/stdlib/framework/SDK 的存在或单次测试提升为 mature candidate、T5 disposition、Gate、
  Application dependency lock 或更高成熟度。

## Rollback

提交前只移除本切片新增内容并恢复本切片对三 reader 的追加，不触碰既有 R49-R64 与其他 user changes。
本切片没有 runtime/browser/network/credential 副作用可回滚。若未来已有本地 Commit，只能用新的显式 Commit
回滚，不改写共享历史；push 始终需要单独授权。

## 偏差与剩余风险

- 偏差：TF00 原阶段叙述没有明确说明 F3 blocked 时能否进行 F4 ProjectControl assessment。本计划只允许
  无 technical/runtime side effect 的 readiness；它不推导 F4 可并行执行，也不解除 F3/F3B3/BP05 stop。
- 成熟性仍未解决：MCP/shared SDK 方向可能只证明 transport replacement；framework primitives 与 custom code
  不等于 mature provider implementation；目前没有锁定的 exact eligible pair。
- Python 3.9.6 是 F1 历史环境观察，不是 live execution lock；其 EOL 增加安全/供应链风险。任何 future Python
  harness 必须重新冻结 canonical executable、version/source/license/security 与 exact source hashes；无法闭合即
  `unknown`/stop，且不得擅自安装新 Python。
- future F4 仍必须补充恰好两个 candidates、每 family 恰一个、每 candidate 恰三次、closed observation
  schema、mandatory fixture coverage、semantic/raw Digests、cleanup proof 与 materiality verifier，再调用 F1 原样归约。
- synthetic provider error/cancel 是 fixture observation，不等于 `RunOutcome.FAIL`；transport EOF/HTTP 200/process
  exit 0 也不能冒充 normalized terminal、semantic cancellation 或 usage closure。
- 本计划不关闭 R63/R64 可能遗留 tab；该不确定性保持显式，但不授权对 browser state 做任何推测或操作。
