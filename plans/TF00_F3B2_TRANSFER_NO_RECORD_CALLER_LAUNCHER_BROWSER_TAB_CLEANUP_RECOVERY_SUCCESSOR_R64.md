# TF00 F3B2 transfer no-record caller launcher browser-tab cleanup recovery successor r64

## 状态

`blocked`。P0 independent exact-plan review=`1 blocker / 2 major / 0 minor`；被审candidate hash=
`c5793652f9da3e14ec695c5ecbd28ac0c269f81d39c5f1fdba612c6d453deb1f`。R64整体rejected，不得进入P1或原位修补，
没有执行CUA/browser调用、inventory、getTab或close，没有形成CleanupResult。R64无active phase或剩余cleanup授权。

R63在P1 node16 create命中30秒timeout后停止；其唯一允许的inventory又因Mac锁定失败，因此tab ID `11`是否仍存在无法证明。
Repository owner随后确认Mac解锁，但这不能补足可复用tab ID的task ownership、timeout create的terminal quiescence或atomic
compare-and-close语义。

R63 frozen hash=`c9f4ff8a92a670fa0c0033cae6d832e7adb230fd5586368d2b4d9ec1752d84a9`。R63无完整18-node notes、assessment或route，
不得消费其partial reads。R64完成cleanup只关闭Repository外部副作用，不形成candidate、Blueprint、Contract、Application、Gate、
Evidence、maturity或TF00技术结论。

## Scope and non-goals

Scope：对in-app browser执行一次bounded initial inventory；只在inventory中存在恰一个同时满足以下全部条件的tab时取得该exact对象并
关闭，随后执行一次final inventory证明exact match为零：

- browser=`iab`；
- exposed tab/provider identity逐字等于R63 timeout返回的`11`；
- observed URL逐字等于`https://docs.python.org/3.14/library/subprocess.html#subprocess.Popen`。

先分别计算exact match与partial match；partial match是ID或URL恰一项匹配。只有partial match=0且exact match=0时才不执行
getTab/close，initial inventory同时作为final inventory。若exact match大于一、partial match非零、字段缺失或任何identity不确定，立即停止
且不关闭任何tab。Unrelated tabs可以存在；R64不持久化其title/URL/content，只记录非负数量，不要求整个browser tab list为空。

Non-goals：不create/reload/navigate/read page accessibility content；不关闭任何非exact-match tab；不恢复或引用R63 nodes1..15观察；
不启动node16/17/18或P2；不运行Python/tests/target process，不查询/修改service，不安装dependency，不修改`feasibility/**`、`spec/**`、
`modules/**`或R49-R63；不stage/Commit/push，不retry F3B2 target/F3B3/BP05。

## Applicable inputs and ownership

- Repository协作规则：root `AGENTS.md`、`STATUS.md`、`plans/README.md`、本计划与主TF00计划。
- Cleanup source：frozen R63的node16 timeout/tab ID/exact URL/failed inventory事实；它只授权识别task-created browser side effect。
- Frozen preservation set：
  - R49 `b48a77e787ceb832edd3207a1b6292a5865bf10e362b10f66b98d71b92f16324`；
  - R50 `b7a14cc0b7bed741f512aa1c22b4e5f8ab5300635ee7e8853cdc4a64ca746cbf`；
  - R51 `79d601c513a6c36d28d2363437bd55161cbfb68f2dc14b6c818785a4be506eae`；
  - R52 `9b1502153328df3d04fb071638ea14154414452c8dfeac83280f802d5de7d286`；
  - R53 `8b228da162515f7d7576c71aef653699e49c2873246a6b0d688ab6b2d53bb737`；
  - R54 `7a90e1ace2ae7330a00c5a02cba4a88532959c889b506455934e6b0fb4b261ce`；
  - R55 `b45aec2eb17d56c9e73e9b079aba0c0337576a662de2c9bb046646a9fa8dec37`；
  - R56 `54f20186537b165bc2390fb5b77b7bbc8095296d775d0c48da4cc48174604e6a`；
  - R57 `f05d8bf485fd1742e55cc2009ad16017d8a107ae847be1be11289cf958880667`；
  - R58 `fbdd90c95a4d1b0ad38cf798fab9407c52fa5086e1170a1faa9025c60848c564`；
  - R59 `09239aeaa6271b716b2f2937533d2d3c7ee24427811b7b60ec84c10b0f37e126`；
  - R60 `81d8e51dde692c7933558098d10ca9664a85d72480dcead9b7d374bedc22af0c`；
  - R61 `a4bfb8dff8b749c9578a29847486ec6b503bf057a1a926fcd5c38711b106a6c6`；
  - R62 `4e37b9730f9ab00ff2b9aec0f6ce37d966e7dbab8049cdae7380b868d70f84ea`；
  - R63 `c9f4ff8a92a670fa0c0033cae6d832e7adb230fd5586368d2b4d9ec1752d84a9`。
- Protected accepted inputs：r26 `35c23348e880ac12ba667e2c33153cd1596ee52a010afef498b77c4d1cae8efd`；r30
  `542fe06a96ad46e2d5b20c97f7c63e7dfdc3f92199805473ca262d3a72e5ab1a`；r48
  `0bc362345070a4361547ec9fdd5ba5b2f736c80f180f6d12d7bab5a45988c15a`。

任何上述hash漂移立即停止。

P0-P3 exact candidate set恰十九paths：四个writable readers（本R64、`plans/README.md`、主TF00 plan、`STATUS.md`）加R49-R63十五个
frozen paths。其他Repository paths只读；browser mutation只允许下述exact tab close。同一所有权边界只有当前writer。

## Cleanup protocol

P1只允许以下顺序，每个tool call `timeout_ms=30000`：

1. 单次`let r64InitialState = await cua.getState();`，只判断`iab` tab inventory以及exact/partial match cardinality。
2. Exact match=0且partial match=0：不得调用getTab/close；记录`not-needed`，该inventory即final。
3. Exact match=1且partial match=0：单次`let r64ResidualTab = await cua.getTab(11, { browser: "iab" });`取得同一tab对象；returned state不得作为
   source/capability evidence，只复核identity仍同时满足ID与exact URL。若漂移立即停止且不得close。
4. Identity仍exact：单次`await r64ResidualTab.close();`。
5. Close成功后单次`let r64FinalState = await cua.getState();`；exact match与partial match都必须为0。

禁止第二次initial inventory、重复getTab/close、click/search/reload/create/navigation、替代URL或用title近似匹配。任一tool timeout、Mac
再次锁定、binding/reference error、identity/cardinality drift、close failure或final exact match非零立即停止；失败后不自动重试。

`R64CleanupResult=(initial_exact_match_count,initial_partial_match_count,target_tab_identity,target_url,close_outcome,
final_exact_match_count,final_partial_match_count,initial_unrelated_tab_count,final_unrelated_tab_count,limitations)`。
`close_outcome=closed | not-needed | not-attempted | uncertain`。Success只允许：

- `(0,0,null,exact_url,not-needed,0,0,n,n,())`；或
- `(1,0,11,exact_url,closed,0,0,n,m,())`，其中`n,m`都是非负整数。

任何其他结果为blocked；只记录最小事实，不存储full UI state或unrelated tab metadata。该结果是Repository cleanup record，不是平台
Gate/Evidence。

## Phases and authorization

| Phase | Exact tuple | Token | Allowed effect |
|---|---|---|---|
| P0 | `{r64, in_progress, cleanup_plan_review, nineteen-path-cleanup-ProjectControl}` | `r64-cleanup-plan-review-v1` | local/static checks与independent exact-plan review |
| P1 | `{r64, in_progress, browser_tab_cleanup, nineteen-path-cleanup-ProjectControl}` | `r64-tab-cleanup-v1` | review=0/0/0后执行exact cleanup protocol |
| P2 | `{r64, ready, cleanup_closeout_authorization_pending, nineteen-path-cleanup-closeout-ProjectControl}` | `r64-cleanup-closeout-pending-v1` | cleanup success后等待owner；index empty |
| P3 | `{r64, in_progress, candidate_commit_review, nineteen-path-cleanup-closeout-ProjectControl}` | `r64-candidate-commit-v1` | 新owner明确Commit授权后stage/Commit/exact review |
| P4 | `{r64, accepted, accepted_closeout, four-path-cleanup-closeout-ProjectControl}` | `r64-accepted-closeout-v1` | candidate review=0/0/0后four-reader closeout Commit/review |

Transition全部content-first：先核前tuple/hashes/index，再只改four readers建立相同next tuple，静态验证后才产生phase effect。P0任一finding
整体reject且不得原位修复；P0=0/0/0且现有owner cleanup授权才进入P1。P1 success只进入P2，不自动索引source-assessment successor。
P3/P4都需要新的owner明确Commit授权；cleanup授权不是Commit授权。

## Validation, stop and rollback

P0：确认HEAD/branch/working/staged/untracked、index empty、十九path allowlist、R49-R63 hashes、R63 frozen blocked且R64为唯一active
successor、四reader singleton tuple、`git diff --check`、R49-R64 no-index whitespace、regular UTF-8/LF/final-LF、links与no secret。
P1：复核protocol调用次数、exact identity/cardinality、只关闭exact target、final exact match=0、minimal CleanupResult、四reader tuple与index empty。

Stop：input/hash/path/phase drift；Mac lock/tool timeout；inventory或identity不完整/歧义；需要关闭非exact tab；需要create/navigation/content
read；任何target/service/dependency/technical action；staged transient或外部副作用超出exact close。命中stop保留可审查diff并记录恢复条件，
不得重试。

Rollback：P0-P2未提交时只撤R64与三个external readers，保留R49-R63。Exact tab close不可原位撤销；若已关闭，只记录结果且不得为
模拟回滚重新create。P3/P4需新owner授权；已提交错误使用new indexed successor/Commit，不amend/rewrite。

## Deviations and remaining risks

Accepted authority deviation：none。R64是R63明确要求的distinct cleanup/recovery successor。它允许一次getTab对象获取，是cleanup专用
操作，不是R63 source-read continuation或second source snapshot；其输出不得进入任何source note或assessment。

Remaining risks：tab ID可能已被关闭或复用，URL可能已canonicalize或漂移，unrelated user tabs可能存在，Mac可能再次锁定。Exact match
不成立时宁可保持blocked也不关闭可能属于用户的tab。

## R64 cleanup result

P0 independent exact-plan review=`1 blocker / 2 major / 0 minor`：

1. Blocker：`(iab, 11, exact URL)`没有绑定R63原CUA session/creation epoch且tab ID可能复用；旧tab消失后，用户tab若复用ID并访问同一
   URL也会被误认。`getTab`复核与后续独立close之间另有navigation/identity TOCTOU窗口，因此不可回滚的close没有exact task ownership。
2. Major：R63 timeout create没有terminal cancellation/quiescence receipt；单次无匹配inventory不能同时证明final，因为原create可能在
   snapshot后异步完成或恢复导航。
3. Major：candidate只定义两个success tuple，没有闭合timeout、partial match、identity drift、close uncertainty与final mismatch到nullable
   fields、`not-attempted | uncertain`、blocked tuple/token/transition的唯一映射，失败分支不能形成可独立验证的typed result和一致reader状态。

R64未进入P1，没有追加`R64CleanupResult`。不得在R64内调用CUA、manual cleanup、retry或修补。恢复只能选择其一：Repository owner在UI
中人工处置并明确报告结果；或distinct indexed successor取得provider-operation terminal/quiescence proof以及不可复用且session/creation-
bound identity或atomic compare-and-close能力，并闭合全部blocked result/phase分支。否则保持R63可能遗留tab状态unknown。
