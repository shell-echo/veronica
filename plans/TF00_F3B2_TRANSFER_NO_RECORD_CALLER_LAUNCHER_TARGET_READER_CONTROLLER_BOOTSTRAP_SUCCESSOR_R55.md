# TF00 F3B2 transfer no-record caller launcher target-reader controller bootstrap successor r55

## 状态

`in_progress`。当前唯一 active tuple 是
`{r55, in_progress, plan_review, ten-path-plan-ProjectControl}`，authority token 是
`r55-plan-review-v1`。repository owner 已授权建立、评审并在计划通过后实现独立 r55 target-reader controller
bootstrap；当前 P0 只允许十路径 ProjectControl candidate 与 independent exact-plan review，不允许创建 technical
paths、运行 Python/tests/process、target/source read、network、dependency、stage、Commit、retry、F3B3 或 BP05。

R54 P0 exact plan review=`0 blocker / 0 major / 0 minor`，但 P1 无法构造 compliant TargetReadEnvelope：当前 callable
command interface 不返回独立 stdout/stderr EOF timestamp、target PID 或 ordered cleanup receipts；accepted F1
`environment_probe.py` 合并 stderr 到 stdout，且没有 R54 receipt；带部分 nonblocking reap 的 historical launchers 均为
rejected/non-input。授权不能替代执行能力，因此 R54 停在 P1，不得伪造 receipt 或直接进入 P2。

## Frozen predecessor identities

- frozen r49：`b48a77e787ceb832edd3207a1b6292a5865bf10e362b10f66b98d71b92f16324`。
- frozen r50：`b7a14cc0b7bed741f512aa1c22b4e5f8ab5300635ee7e8853cdc4a64ca746cbf`。
- frozen r51：`79d601c513a6c36d28d2363437bd55161cbfb68f2dc14b6c818785a4be506eae`。
- frozen r52：`9b1502153328df3d04fb071638ea14154414452c8dfeac83280f802d5de7d286`。
- frozen r53：`8b228da162515f7d7576c71aef653699e49c2873246a6b0d688ab6b2d53bb737`。
- frozen blocked r54：`7a90e1ace2ae7330a00c5a02cba4a88532959c889b506455934e6b0fb4b261ce`。
- protected accepted r48：`0bc362345070a4361547ec9fdd5ba5b2f736c80f180f6d12d7bab5a45988c15a`。

这些 hashes 只用于 Repository preservation，不形成 Veronica capability、dependency 或 maturity evidence。

## Scope and outcome boundary

Scope 是创建一个 repository-owned、Python standard-library-only 的 bounded target child controller candidate，使未来
distinct R56 能在不依赖 outer command output stream semantics 的情况下审查：

1. exact program/envelope validation；
2. separate stdout/stderr nonblocking drain 与实际 EOF timestamp；
3. same monotonic operation/cleanup cutoffs；
4. exact direct-child PID status 与 nonblocking reap；
5. bounded group abort、pipe close 与 ordered action receipts；
6. bounded retained bytes、Digest、evidence IDs 与 strict terminal frame；
7. launch-error、nonzero、signal、timeout、descendant-held-pipe、byte-limit 与 cleanup-timeout fail-closed behavior。

R55 只产生 controller candidate、offline verifier/tests 与 ProjectControl review。它不运行 R54 target program，不读取
target environment 或 external source，不生成 R54 TargetEnvironment/claims/assessment，不选择 K1-K4，不恢复 retry，
不形成 TF00 report、Blueprint、Contract、Application、Gate/Evidence 或 dependency admission。R55 technical review
`0/0/0` 也只允许进入 closeout authorization pending；没有单独 owner Commit 授权就不得 stage/Commit。只有后继
distinct indexed R56 才能在锁定 accepted controller identity/runtime/invocation transport 后重新提出 R54 assessment。

## Mature-candidate comparison

| Candidate | Fact | Gap / disposition |
|---|---|---|
| current callable command interface | 可返回 bounded captured output、exit code 或 running session | 不返回 separate stream EOF timestamps、target PID、wait/kill/close receipts；不能直接满足 R54 |
| accepted F1 `environment_probe.py` | Python stdlib read-only probe，使用 bounded `subprocess.run` | stderr 合并到 stdout；没有 monotonic dual-cutoff、per-call receipts 或 descendant-held-pipe proof；保留只读，不扩写 |
| POSIX shell / system timeout wrappers | 成熟、可限制 wall duration | 无 typed dual-stream EOF/PID/reap/action ledger；shell expansion 与 wall/relative timeout 不满足 R54 |
| third-party async/process package | 可能提供 cancel/process APIs | 当前无锁定 version/license/security/supply-chain/dependency admission，引入包不能先于独立治理；本切片排除 |
| Python stdlib `os.posix_spawn` + manual pipes + `selectors` + `time.monotonic_ns` + `os.waitpid(...,WNOHANG)` | 成熟 POSIX/runtime primitives；无 `Popen` exec-error pipe wait，可用 thin normalized adapter 输出 R54-shaped receipts | 仍需 repository-owned adapter、Darwin/POSIX cleanup matrix、framing 与 adversarial tests；选为唯一 technical candidate |

选择 stdlib adapter 不是声明 Python 提供完整平台语义。自定义部分只负责 R54 的 receipt normalization、finite state
machine 与 framing；process、pipe、selector、clock 和 wait primitives 复用标准库/OS。若 exact runtime 不提供任一 primitive、
无法阻止 blocking wait、无法清理测试子进程或 framing 仍依赖 outer EOF，则 candidate fail closed，不改用 hidden fallback。

## Exact paths and ownership

P0 ProjectControl candidate 恰为以下十路径。

Writable：

- `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_TARGET_READER_CONTROLLER_BOOTSTRAP_SUCCESSOR_R55.md`
- `plans/README.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- `STATUS.md`

Byte-identical preservation：

- `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_PRESOURCE_CAPABILITY_ASSESSMENT_SUCCESSOR_R49.md`
- `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_COMPLETE_CAPABILITY_ASSESSMENT_SUCCESSOR_R50.md`
- `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_DETERMINISTIC_CAPABILITY_ASSESSMENT_SUCCESSOR_R51.md`
- `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_AUDITABLE_CAPABILITY_ASSESSMENT_SUCCESSOR_R52.md`
- `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_TOTAL_CAPABILITY_ASSESSMENT_SUCCESSOR_R53.md`
- `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CLOSED_PROJECTION_CAPABILITY_ASSESSMENT_SUCCESSOR_R54.md`

## Exact technical paths

P1 后才可创建，且恰为四个 initially absent regular UTF-8/LF files：

- `feasibility/tf00/r55_target_reader_controller/README.md`
- `feasibility/tf00/r55_target_reader_controller/controller.py`
- `feasibility/tf00/r55_target_reader_controller/verify_controller.py`
- `feasibility/tf00/r55_target_reader_controller/tests/test_controller.py`

同一时刻只有本任务是 writer。不得修改 F1、historical launchers、R49-R54、accepted r24/r26/r30/r48、`spec/**`、
`modules/**` 或其他 untracked paths。technical code 不 import repository historical launcher 或第三方 package，不写
cache/persistent artifact，不访问 network，不读取 credential/environment values；测试用 `PYTHONDONTWRITEBYTECODE=1`、
显式 minimal environment，并只启动 bounded local fixture processes。唯一临时写入是 verifier caller 以 `mktemp -d`
创建的 verification-only 四文件 no-Git copy；路径必须在进入前记录、只复制四个 candidate files、`finally`/trap 清理并
在 phase 结束确认 absent。controller 与 tests 自身不创建文件。

## Closed controller input

CLI 恰为 `controller.py --envelope-base64 <RFC4648-padded-base64>`；无其他 flag、stdin、config、environment semantic
input。decoded envelope 是 UTF-8 JSON、无 BOM、single line、final LF；keys 按顺序恰为：

`schema,controller_source_sha256,network_policy,max_invocations,max_total_output,max_frame_bytes,max_operation_ms,
max_cleanup_ms,program`。

- schema=`r55-target-reader-controller-envelope-v1`。
- source Digest 必须等于 controller 当前 regular non-symlink source bytes；不一致时 target call count=0。
- network_policy 只接受 `deny`；controller 自身无 network API。future R56 还必须逐 command 证明 exact argv 是 local-only；
  若需要 kernel-enforced network confinement则停止，R55 不声称提供该能力。
- maxima 分别是 positive JSON integers，且 `max_invocations<=16`、`max_total_output<=524288`、
  `max_frame_bytes<=1048576`、`max_operation_ms<=10000`、`max_cleanup_ms<=5000`。controller 必须在写首字节前在内存中
  构造完整 frame 并验证其 exact byte length 不超过 max_frame_bytes，否则输出零字节并 nonzero exit。
- program 是 1..max_invocations 个 spec 的 array；ordinals 从 1 连续且 unique。

每个 spec keys 恰为
`ordinal,spec_id,absolute_command_path,exact_argv,exact_env,expected_field_ids,operation_timeout_ms,cleanup_timeout_ms,
stdout_limit,stderr_limit`。command path 必须 absolute、regular、非 symlink；argv 是 nonempty string array 且 argv[0]
value-identical 于 command path，无 shell。`exact_env` 是按 ASCII key 严格升序的 JSON object，key/value 都是
nonempty ASCII strings，无 NUL、credential name 或继承 marker；controller 将它原样作为 target 的完整 environment，
不得读取或合并 ambient values。IDs 是 nonempty ASCII strings。durations/caps 是 positive JSON integers且不超
envelope maxima；全部 stdout+stderr limits 总和不超 max_total_output。expected fields 必须在 whole program exact partition
R54 九字段。unknown/extra/duplicate key、NUL、surrogate、relative path、duplicate spec/field 或 limit mismatch 在任何
target launch 前拒绝。

## Controller state machine and receipt

每个 spec 严格 ordinal 串行且最多一次。controller 手工创建独立 stdout/stderr pipes，以 `os.posix_spawn(...,
file_actions=...,setsid=True)` 创建 direct child；不使用 `subprocess.Popen`、shell、fork callback或exec-error pipe wait。
runtime若不支持 exact constants/`setsid`则在 target call count=0 时拒绝。所有 read pipes 设 nonblocking并由 one selector
loop读取。一次 monotonic start 同时派生
`operation_cutoff_ns=start_ns+operation_timeout_ms*1000000` 与
`cleanup_cutoff_ns=operation_cutoff_ns+cleanup_timeout_ms*1000000`，永不 rebase。

operation loop 只做 selector poll、bounded `os.read` 与 exact child `poll/waitpid(WNOHANG)`；每次 read 返回 `b''` 才记录
该 stream EOF timestamp。direct child exit 0 只有在 exact PID 已 reaped且双 stream 都在 operation cutoff 前实际 EOF
时才是 `exit-0`。PID exit 0 但 descendant 持 pipe、任一 cap 先到或 EOF 晚到都归 `timeout` +
`incomplete-cutoff`；captured prefix不能升级。nonzero/signal/launch-error按R54 domain记录。

timeout/error cleanup 只按 frozen顺序尝试 process-group TERM、bounded selector drain、process-group KILL、bounded drain、
exact-PID WNOHANG reap与read-FD close；每项记录 `(ordinal,action,start_ns,end_ns,result)`，所有 call 不晚于 cleanup
cutoff。禁止 blocking wait。cutoff时仍未 exact reap即 `cleanup-timeout/unresolved`，controller立即停止后续 specs。
close read endpoint 不是 EOF；cleanup期才见 EOF保留 timestamp但stream仍 `incomplete-cutoff`。

每 spec 恰一 receipt，字段/enum/equality与 R54 `R54TargetReadReceipt` 相同；每个 nonempty captured stream 恰一 evidence
block，empty stream用 exact empty digest。target_field_record_ids 只按 expected fields派生 deterministic IDs；controller
不生成 normalized values，future R56 必须从 retained complete stream bytes按 frozen rules构造或在 nonqualifying receipt
中生成零 field records。bundle 中还包括 exact controller source/runtime identity、envelope digest、ordered receipts、
ordered evidence blocks、total byte count、target calls count与 terminal status。

## Outer transport framing

controller 自己不写 Repository 文件。stdout 恰为以下 ASCII frame，stderr 必须为空：

`R55FRAME1 <decimal_payload_bytes> <lowercase_payload_sha256>\n`

随后一行 padded/no-whitespace base64 payload，再随后：

`R55END <same_lowercase_payload_sha256>\n`

decoded payload 是 canonical compact JSON 加 final LF，不含其自身 Digest。caller 必须要求 command exit 0、未返回 running
session、captured output byte length不超预授权 tool cap、frame header/terminal marker恰一次、无 prefix/suffix/extra line、
decimal length与decoded bytes一致、两个 Digest一致且重算匹配、JSON/schema/receipt全部重验；captured frame bytes还必须
不超过 envelope `max_frame_bytes`，outer tool capture cap必须预授权为至少该 exact envelope值。任何截断都缺 terminal
marker或length/hash不符并 fail closed；完整 frame 后的隐藏 suffix同样拒绝。controller source保证 target stdout/stderr
只进入 payload，不继承到 outer streams。outer tool不提供 EOF/PID receipt，因此只承载一个自校验 bounded frame，不能
代替 target receipt。

## Verification matrix

`test_controller.py` 至少覆盖：valid双非空EOF、empty EOF、stdout/stderr分离、nonzero、signal、launch-error、direct-child
exit0但descendant持stdout、operation timeout、per-stream byte limit、TERM后退出、TERM忽略后KILL、late EOF不升级、
exact PID reap、cleanup cutoff、second-spec suppression after unresolved、nine-field partition、all malformed envelope cases、
frame truncation/Digest/length/extra bytes与deterministic repeat。fixtures只用当前测试 interpreter `-I -B -S -c` 与
stdlib，无 sleep-probability assertion；同步由pipe/event或宽松bounded cutoff完成，失败后必须证明无存活 child/group。

`verify_controller.py` 必须验证 exact四路径、regular/no symlink/UTF-8/LF/final-LF、controller AST/import allowlist、无
`subprocess`/shell/network/file-write/blocking wait/third-party import、closed constants/schema/enums、测试模块可发现，并可在 current
tree与无 `.git` 四文件copy中运行。验证命令恰为：

- `PYTHONDONTWRITEBYTECODE=1 python3 feasibility/tf00/r55_target_reader_controller/verify_controller.py`
- `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest feasibility.tf00.r55_target_reader_controller.tests.test_controller`

还需 `git diff --check`、四个 technical paths 的 no-index whitespace、candidate path/hash、verification scratch已删除、无
pycache/persistent temp/process/network residue。tests 或 reviewer 发现任一 leak、hang、receipt ambiguity、self-report authority、outer framing prefix acceptance、
blocking cleanup或R54 semantic mismatch即拒绝；不得原位掩盖。

## Exact phases and path sets

ProjectControl P0 candidate 恰为上文逐项列出的十路径。Technical P1-P4 candidate 恰十四路径：上述十路径加四个
technical paths。P5 closeout只修改四 readers；
frozen/technical bytes不变。其他所有 paths只读。

| Phase | Exact tuple | Token | Allowed effect |
|---|---|---|---|
| P0 | `{r55, in_progress, plan_review, ten-path-plan-ProjectControl}` | `r55-plan-review-v1` | plan candidate/static/independent review only |
| P1 | `{r55, in_progress, technical_candidate_write, fourteen-path-technical}` | `r55-technical-write-v1` | plan review=0/0/0 后四 technical files与offline tests |
| P2 | `{r55, in_progress, technical_candidate_review, fourteen-path-technical}` | `r55-technical-review-v1` | frozen exact technical candidate independent review only |
| P3 | `{r55, ready, closeout_authorization_pending, fourteen-path-closeout-ProjectControl}` | `r55-closeout-pending-v1` | review=0/0/0 后等待 owner；index empty |
| P4 | `{r55, in_progress, candidate_commit_review, fourteen-path-closeout-ProjectControl}` | `r55-candidate-commit-v1` | owner explicit授权后 exact stage/Commit/review |
| P5 | `{r55, accepted, accepted_closeout, four-path-closeout-ProjectControl}` | `r55-accepted-closeout-v1` | candidate review=0/0/0 后 four-reader closeout Commit/review |

transition content-first：先核前 tuple与全部 frozen hashes，只改适用 writable readers；四 readers equality后才能产生
本 phase effect。P0 review=0/0/0 且 owner当前授权才进P1；P1 tests/static全通过才进P2；P2 review非零则整体
blocked并保留diff，0/0/0只进P3。P3没有Commit授权；P4/P5必须等新的明确owner授权。任何 mixed tuple、staged
transient、hash/path/input drift、越phase effect立即停止。

## Rollback, deviations and remaining risks

P0-P3未提交，只撤R55/四technical paths与三个external readers，绝不改frozen R49-R54。提交后的问题用distinct
successor/Commit，不amend共享历史。当前没有controller candidate、runtime proof或R54 target evidence。Python stdlib
adapter仍受interpreter/runtime、Darwin signal/process-group、scheduler jitter与outer tool capture cap影响；offline tests
只能证明candidate behavior，不能提升为R54 assessment、hostile same-UID confinement或production maturity。R55即使通过，
future R56仍须冻结exact interpreter/controller bytes、invocation cap、target commands/rules并独立review后才能调用。
