# PC10 Git-independent Blueprint identity and Digest verification hardening

## 状态

`accepted`。唯一 writer threadId=`019fdbbc-7a42-78f2-a553-c3b0dc13e048`、hostId=`local`；source ProjectControl threadId=`019fd14b-4b5a-72d3-9a3b-b1d3f46b3743`、hostId=`local` 保持只读。启动与 PC10 execution baseline 精确为 `main@ecfba8d37629fffcd907cfc5f5675182e2f34a3f`。计划 Commit `cfd63ec7cb186ad8d1813867b948fc5f300a7a25`、原 candidate `55e2f6c662416e226dcc79a4576ce0977f45fe9c`、replan `a5b869af3149015dcff60ea8286880ab12f9a3b3`、corrected candidate `31626222ba1344361ada4bbca56a6f69d3b8dab0` 与 closeout `09dd85e45d62b666d12c581e93337b5f6fb78ac0` 形成精确线性链。reviewer `019fdbda-b2c4-7911-90b0-ffef4f03aa5c@local` 的两次独立只读审查依次为 blocker=`0`、major=`1`、minor=`0` 和 blocker=`0`、major=`0`、minor=`0`，原 Major 已关闭且无新增 finding；source ProjectControl 复核无新增 finding。closeout 已冻结并成为本独立 BP00 readiness 的当前 source；本 readiness Commit 不预写自身 SHA，不锁定 BP00 execution baseline 或开始 Blueprint。未授权 push、PR、部署、生产写入、外部发布、Git 配置修改或历史重写。

本切片只维护 Repository ProjectControl 计划与状态，并最小加固 BP00 对 Git-independent BlueprintRevision identity/canonical Digest 的未来验证要求。BP00 readiness 曾因 verification hardening 从 `ready` 撤回为 `planned`，这是 `readiness withdrawn for verification hardening` 而非 blocked finding；PC10 closeout 冻结后，本独立 readiness 将 BP00 恢复为 `ready`。PC10 不开始 BP00 或 Blueprint，不形成 BlueprintRevision、ADR Decision Revision、Contract、Application、Module、GateResult、EvidenceBundle、EvidenceManifest 或任何平台成熟度。

## 目标

- 将 Repository Git provenance 与 BlueprintRevision identity、canonical Digest、Git-independent verifier 的输入边界明确分离。
- 要求未来 BP00 在不含 `.git` 与 Git object database 的自包含导出中重算并验证 canonical Digest，同时保持机器可读 Manifest 为可选方案。
- 分离 Revision identity 的读取/绑定验证与 content-addressed identity 的可选架构决定，避免计划预判 identity 算法。
- 冻结独立计划 Commit 与候选 Commit；候选完成后停止，等待未参与修改者对精确候选作 findings-first 独立只读审查，不自行 closeout PC10 或恢复 BP00 readiness。

## 独立审查与修正计划

- reviewer=`019fdbda-b2c4-7911-90b0-ffef4f03aa5c@local` 对精确 candidate `55e2f6c662416e226dcc79a4576ce0977f45fe9c` 的结论为 blocker=`0`、major=`1`、minor=`0`；candidate Parent 精确为计划 Commit `cfd63ec7cb186ad8d1813867b948fc5f300a7a25`，提交路径精确为 BP00 与本计划。
- Major：candidate 中 BP00 line 30/34 与 PC10 line 27/48 把与被验内容同处自包含导出中的 declared Digest 称为“受信任期望值/受信任 declared Digest”。没有包外信任锚时，该声明只能是 declared expected value；攻击者可以同时修改 canonical content 与声明值。后续“Digest 不证明真实性”否定条款不能反向为同包声明产生信任来源。自引用规避没有单独 finding。
- 修正责任路径精确为 `plans/BP00_MINIMUM_ARCHITECTURE_BASELINE.md` 与本计划。BP00 必须在 Scope、Non-goals、验证、证据、停止条件与剩余风险统一术语和信任边界；本计划必须同步 Scope、Non-goals、语义责任闭合矩阵、验证、证据、停止条件、剩余风险与执行记录。
- 修正验收要求：同包声明统一称为 `declared expected value` 或“声明的期望值”；核心 Git-independent verifier 只证明 recomputed canonical Digest 与 declared expected value 一致，不产生 trust、authenticity、official acceptance 或 release authority。
- 修正验收要求：未来若由包外签名、Attestation、Release Authority 或其他独立信任锚提供 trusted expected Digest，该步骤必须与核心一致性检查分离；其必要性、owner、Schema 和消费阶段继续由未来 accepted Blueprint、Contract、安全与发布治理决定，PC10/BP00 不实现或预判。
- 修正必须保留现有自引用规避、Manifest 可选、identity/Digest 分离、三组 Digest Fixture、可选 Git 反例、历史 Git Hash 和 authority/maturity 边界，不修改其他路径或扩大成熟度声明。
- 本 replan 只修改本计划且不预写自身 Commit SHA；冻结后 corrected candidate 只修改 BP00 与本计划。corrected candidate 必须由同一 reviewer 对精确 Commit 重新独立只读审查并达到 blocker=`0`、major=`0`、minor=`0`、无未关闭 finding，才可作为未来 closeout 输入；本轮禁止自行 closeout 或恢复 BP00=`ready`。

## Scope

### A. Git provenance 与 Blueprint identity 分离

- BP00 必须明确 Repository Git Commit 只保存并锚定 Repository provenance，不得成为 BlueprintRevision identity、canonical Digest 或 Git-independent verifier 的必需输入。
- `plans/` 与 `STATUS.md` 中既有 Git Hash 继续保留为 Repository ProjectControl 历史；PC10 不清理、不替换、不重写这些记录，也不把历史 readiness source 冒充新的 execution baseline。

### B. 不依赖 Git 的 canonical Digest 验证

- BP00 必须要求在完全不含 `.git` 目录和 Git object database 的临时导出目录中执行核心验证。
- 核心 verifier 只能依赖 BP00 最终接受的 canonical members、自包含 revision metadata/member declaration、canonicalization rules/version、declared Digest，以及可执行命令或 Fixture；不得依赖 Commit、tree、blob、index、ref、tag、Git 配置或其他 Git object database 输入。
- 在上述输入下重新计算 canonical Digest，并与自包含元数据提供的 `declared expected value`（声明的期望值）精确匹配；核心 verifier 只证明两者一致，不为同包声明建立信任。机器可读 Manifest 仍是 BP00 可选方案，不得因 PC10 变成强制交付格式。

### C. Revision identity 的读取与绑定

- Revision identity 只要求能从自包含 revision metadata 读取，并按 BP00 最终接受的规则验证其与 canonical Digest 的绑定。
- 除非 BP00 ADR 明确选择 content-addressed identity，否则 verifier 不得要求从 canonical content 重新计算 Revision identity。PC10 不预判 identity 格式、算法或 ADR 结论。

### D. Digest Fixture 不变量

- 同一完整输入至少独立计算两次，结果必须产生相同 canonical Digest。
- 改变任一 canonical member 后，重新计算结果必须与原 `declared expected value` mismatch。
- Fixture 必须明确声明一个合成非成员文件；对该文件分别执行添加、删除或内容修改，均不得改变 canonical Digest。
- 上述非成员 Fixture 只证明 declared membership boundary，不得预判 `spec/blueprint/README.md`、未来翻译文件或任何现有/未来路径是否属于 BlueprintRevision 成员；精确成员集合仍由 BP00 决定。

### E. 可选 Git 反例边界

- 临时 `git init`、以不同 Commit metadata 重新提交相同导出内容等检查只能作为辅助反例，不能成为核心 Fixture 或必需 verifier。
- 可选反例不得修改 global/local Git 配置，不得依赖仓库外持久状态，也不得在 Veronica 仓库留下 `.git` 之外的新 Git repository、脚本、Fixture 或其他资产；临时目录在验证后清理。

### F. Digest 结论与未来治理边界

- canonical Digest 核心一致性检查只证明 recomputed Digest 与同包 `declared expected value` 一致，不单独证明真实性、官方 acceptance、发布授权或供应链可信度；攻击者仍可能同时修改 canonical content 与同包声明值。
- 未来若由包外签名、Attestation、Release Authority 或其他独立信任锚提供 trusted expected Digest，基于该值的真实性或发布信任验证必须与核心一致性检查分离。该步骤及供应链策略、Application build metadata 或 `source_git_commit` 的必要性、owner、Schema 和消费阶段，留给未来 accepted Blueprint、Contract、安全与发布治理决定；PC10/BP00 不预判、不实现。

### G. 状态与历史边界

- PC08、PC09 保持 `accepted` 且计划历史全程只读。PC08 closeout `72c5accce370e9a58af33bf8934adef41f11ffe3` 继续作为历史 readiness source 与 PC10 输入，但不能成为 PC10 execution baseline、BP00 execution baseline 或任何架构 identity。
- corrected candidate 已完成 0/0/0 重新独立只读审查，closeout `09dd85e45d62b666d12c581e93337b5f6fb78ac0` 已冻结并将 PC10 置为 `accepted`；本独立 readiness 以该 closeout 为 source，将 BP00 严格从 `planned` 恢复为 `ready`。readiness 不开始 Blueprint、不锁定 BP00 execution baseline，也不把候选、writer 自检、零关键词差异或 closeout 本身解释为自动 readiness。

## Non-goals

- 不开始、派发或执行 BP00，不创建或修改 Blueprint 内容，不形成 BlueprintRevision 或 ADR Decision Revision。
- 不决定 canonical members、`spec/blueprint/README.md`、未来翻译或 ADR 的成员关系，不决定 identity 是否 content-addressed。
- 不强制机器可读 Manifest，不创建 verifier、脚本、Fixture 实现、Git repository、源码或翻译资产。
- 不把同包 `declared expected value` 自动称为 trusted expected Digest，不实现包外真实性或发布信任验证，也不决定签名、Attestation、Release Authority、其他独立信任锚、供应链、Application build metadata 或 `source_git_commit` 的最终必要性、owner、Schema、消费阶段或验收 Gate。
- 不修改根 `AGENTS.md`、`README.md`、任何 `docs/`、BP01-BP05 或 PC00-PC09；不创建 `spec/`、`blueprint/`、`contract/`、`application/`、`modules/` 或 `release/`。
- 候选阶段不自行 closeout PC10，不恢复 BP00=`ready`，不把 Repository 验证变成平台 Gate/Evidence 或成熟度结论。
- 不执行 push、PR、部署、生产写入、外部发布、Git 配置修改、amend、rebase、reset 或其他历史重写。

## 权威输入与 execution baseline Commit

- 仓库固定为 `/Users/echo/Projects/shell-echo/veronica`，分支必须保持 `main`。
- PC10 启动与 execution baseline 精确为 `ecfba8d37629fffcd907cfc5f5675182e2f34a3f`；第一阶段计划 Commit 的 Parent 必须精确为该 Commit。
- 必读权威按根规则顺序为根 `AGENTS.md`、`README.md`、`docs/README.md`、`docs/TERMINOLOGY.md`、`docs/ROADMAP.md`、`STATUS.md`、`docs/REFERENCES.md`、`plans/README.md`，以及 BP00、PC08、PC09。
- baseline 状态必须精确为 PC01-PC09=`accepted`、BP00=`ready`、BP01-BP05=`planned`；Blueprint、Contract、Application、Module 均未开始，BP00 execution baseline 未锁定。
- PC08 closeout `72c5accce370e9a58af33bf8934adef41f11ffe3` 只作为历史 readiness source 和本切片只读权威输入；PC10 自身 execution baseline 使用上述 `ecfba8d...`，两者不可互换。
- 当前项目级文档和 BP00 只是待加固的 Repository 输入，不是 accepted Blueprint/Contract authority。

## 阶段

1. **启动只读审计**：完整读取必读输入，核验 branch/HEAD、working/staged/untracked、remote/upstream、worktree、Git lock/writer、Git 配置指纹、状态、唯一 AGENTS、禁止路径、权威输入和授权；任一漂移停止。
2. **计划索引与 readiness 撤回**：只创建本计划并更新 `STATUS.md`、`plans/README.md`；PC10=`in_progress`，BP00=`planned`，明确 `readiness withdrawn for verification hardening` 而非 blocked finding。
3. **计划 Commit 冻结**：Parent 精确为 execution baseline，提交路径精确为第一阶段三路径；完成 diff、链接、状态、只读 blob、唯一 AGENTS、禁区、writer/lock、Git 配置和干净现场验证后才进入候选阶段。
4. **最小 BP00 候选**：只修改 BP00 与本计划，把 A-G 逐项闭合到 BP00 的 Scope、Non-goals、验证、证据、停止条件与剩余风险；不修改 STATUS、索引或其他输入。
5. **候选 Commit 冻结与停止**：候选 Parent 精确为计划 Commit，提交路径精确为第二阶段两路径；完成全部冻结验证后停止，等待未参与修改者对精确候选作 findings-first 独立只读审查。
6. **独立审查与后继处理**：只有精确候选获得 blocker=`0`、major=`0`、minor=`0` 且无未关闭 finding，并取得后继明确授权，才可在未来单独 closeout；readiness 恢复必须继续由 closeout 后的独立提交处理。两步完成前 BP00 保持 `planned`。

## 所有权边界

第一阶段计划 Commit 白名单精确为：

- `STATUS.md`
- `plans/README.md`
- `plans/PC10_GIT_INDEPENDENT_BLUEPRINT_VERIFICATION.md`

第二阶段候选 Commit 白名单精确为：

- `plans/BP00_MINIMUM_ARCHITECTURE_BASELINE.md`
- `plans/PC10_GIT_INDEPENDENT_BLUEPRINT_VERIFICATION.md`

baseline 到候选的累计白名单精确为上述四个唯一路径的并集。其他全部路径只读；同一所有权边界只有本 task 可以写。

## 语义责任闭合矩阵

下表要求精确 Parent diff 的逐项语义审查；关键词、正则命中或 writer 自报只能辅助定位，不能构成通过证据。

| ID | BP00 落点 | 候选验收 | 未来关闭证据 | 对应停止条件 |
|---|---|---|---|---|
| `A-B` | Scope、Non-goals、验证、证据、停止条件 | Git 仅为 provenance；无 `.git`/object database 的导出只依赖自包含 canonical 输入重算并匹配同包 `declared expected value`；核心检查只证明一致性且 Manifest 保持可选 | BP00 accepted 规则、导出命令/Fixture、两次结果、独立审查 | Git 成为必需输入、同包声明被自动视为 trusted，或必须强制 Manifest 才能验证 |
| `C` | Scope、验证、证据、停止条件 | identity 可读取并验证 Digest 绑定；仅显式 content-addressed ADR 才要求从内容重算 identity | BP00 identity/binding ADR、正负 Fixture、独立审查 | 未经 ADR 强制重算 identity，或无法验证绑定 |
| `D` | Scope、验证、证据、停止条件 | 重复计算稳定、成员变化 mismatch、明确非成员合成文件的添加/删除/修改不改变 Digest，且不预判真实成员 | BP00 members declaration、三类 Fixture 结果、独立审查 | 任一不变量失败，或 Fixture 预判 README/翻译成员关系 |
| `E` | Scope、Non-goals、验证、证据 | git init/recommit 仅为可选临时反例，无配置修改或残留 | 辅助反例记录或明确不适用、临时目录清理检查 | Git 反例变为核心 verifier，或修改配置/留下资产 |
| `F-G` | Scope、Non-goals、验证、证据、剩余风险 | 核心 Digest 结论不膨胀为 trust/authenticity/acceptance；未来包外 trusted expected Digest 验证与核心检查分离，其必要性、owner、Schema、消费阶段及 build metadata 不被预判；历史与状态边界保持 | BP00 结论与信任边界审查、ProjectControl 历史与状态验证 | 同包声明被自动视为 trusted、分离步骤被合并或预判、成熟度膨胀、历史重写、BP00 提前 ready/in_progress |

## 验证

- 每阶段先核验 branch=`main`、精确 HEAD/Parent、working/staged/untracked、Git lock、可见 writer、remote/upstream、单一 worktree、授权和 Git 配置指纹；任一不一致立即停止。
- 第一阶段计划 Commit Parent 必须精确为 `ecfba8d37629fffcd907cfc5f5675182e2f34a3f`，提交路径必须精确为第一阶段三路径。
- 第二阶段候选 Commit Parent 必须精确为计划 Commit，提交路径必须精确为第二阶段两路径；baseline 到候选的累计路径必须精确为 `STATUS.md`、`plans/README.md`、BP00 与本计划。
- 每次实质修改后分别执行 working、cached、适用 Parent 与 baseline 的 `git diff --check`；每个提交后执行 `git show --check`。
- 检查全部 tracked Markdown 相对链接；URL、页内锚点和代码块中的示例不作为本地相对路径。
- 计划 Commit 冻结时，`STATUS.md` 与 `plans/README.md` 的当前状态矩阵必须精确为 PC01-PC09=`accepted`、PC10=`in_progress`、BP00-BP05=`planned`；第一阶段只读的 BP00 计划正文仍保留 baseline 时的历史 `ready` 文本，并必须在第二阶段候选中同步为 `planned`。候选冻结时三处当前状态必须一致；两个阶段都要求 BP00 execution baseline 未锁定、Blueprint 未开始。
- 检查仓库内只有根 `AGENTS.md`；`spec/`、`blueprint/`、`contract/`、`application/`、`modules/`、`release/`、源码、脚本、Fixture 实现和翻译资产均未创建或恢复。
- 第一阶段检查 BP00、根 AGENTS/README、全部 `docs/`、BP01-BP05、PC00-PC09 相对 baseline blob 未漂移；第二阶段只允许 BP00 与本计划相对计划 Commit 漂移，并确认其他只读输入相对 baseline blob 不变。
- 对 A-G 逐项执行 Scope、Non-goals、验证、证据、停止条件和剩余风险的 Parent diff 语义映射审查，检查 input boundary、否定条件、owner、历史保留与 authority/maturity 边界；不得用关键词数量证明闭合。
- 检查计划与 BP00 将同包值统一表述为 `declared expected value`，核心 verifier 只证明 recomputed Digest 与该值一致；不得把同包声明自动称为 trusted。未来包外签名、Attestation、Release Authority 或其他独立信任锚若提供 trusted expected Digest，其真实性/发布信任验证必须与核心一致性检查分离；计划不得预判该步骤的必要性、owner、Schema、消费阶段，也不得预判真实 canonical members、identity 算法、Manifest 形式、供应链/Application build metadata owner 或把 Git 反例提升为核心 verifier。
- 检查 Git 配置指纹未变化，未执行 push、PR、部署、生产写入、外部发布或历史重写；失败命令不计为通过证据。
- 每次本地提交后确认 working、staged、untracked 全空。

## 证据

- 第一阶段记录 threadId/hostId、启动 baseline、计划 Commit、精确 Parent/三路径、状态矩阵、working/cached/Parent/baseline diff check、`git show --check`、全部 tracked Markdown 相对链接、只读 blob、唯一根 AGENTS、禁止路径、remote/upstream、单一 worktree、Git lock/writer、Git 配置指纹和提交后干净现场。
- 第二阶段记录计划 Commit、原 candidate、独立审查 finding、replan Commit、corrected candidate、各自精确 Parent/路径、baseline 累计四路径、A-G 的 Scope/Non-goals/验证/证据/停止条件/剩余风险语义闭合、核心一致性检查与未来包外信任验证的分离边界、链接、状态、只读 blob、唯一 AGENTS、禁区、Git 配置和干净现场。
- 候选形成后由未参与修改者对精确 baseline、plan Commit、candidate Commit、两阶段 Parent/path、A-G 语义、authority/maturity 边界和验证记录作独立只读审查。0 findings 只作为未来 closeout 输入，不自动 closeout PC10 或恢复 BP00 readiness。
- PC10 的 Repository 验证、候选提交与未来审查不能成为 Blueprint/ADR/Contract/Gate/Evidence 或平台成熟度证据。

## 停止条件

- branch、HEAD/Parent、working/staged/untracked、Git lock、可见 writer、remote/upstream、worktree、权限、状态、Git 配置或权威输入与当前阶段预期不一致。
- 第一阶段 Parent/三路径不精确、计划必要字段缺失、BP00 未严格 `ready -> planned`，或计划 Commit 未冻结就开始修改 BP00。
- 第二阶段需要超出 BP00 与本计划两路径，或需要修改根 AGENTS/README、`docs/`、BP01-BP05、PC00-PC09、STATUS、索引或其他资产才能完成。
- Git Commit、tree、blob、index、ref、tag、Git 配置或 object database 必须成为 BlueprintRevision identity、canonical Digest 或核心 verifier 的输入。
- 无法在不含 `.git`/Git object database 的导出中仅依赖自包含 canonical inputs 重算并匹配同包 `declared expected value`，同包声明必须被自动称为 trusted expected Digest，或必须强制机器可读 Manifest。
- 未经 BP00 ADR 选择 content-addressed identity 就必须从内容重算 Revision identity，或无法从自包含 metadata 读取 identity 并验证其 Digest 绑定。
- 同一输入重复计算不稳定、任一 canonical member 变化不产生 mismatch，或明确非成员合成文件的添加/删除/修改会改变 Digest。
- 必须预判 `spec/blueprint/README.md`、未来翻译或其他真实文件的成员关系，或把交付路径白名单当作 canonical members。
- 可选 git init/recommit 必须成为核心 Fixture、修改 global/local Git 配置、依赖持久 Git 状态或在仓库留下资产。
- recomputed Digest 与同包 `declared expected value` 的一致性必须被解释为信任、真实性、官方 acceptance、Release Authority 或供应链证明，未来包外 trusted expected Digest 验证无法与核心检查分离，或 PC10 必须预判签名、Attestation、其他独立信任锚、Application build metadata/`source_git_commit` 的必要性、owner、Schema 或消费阶段。
- 既有 Git Hash、PC08/PC09 accepted 历史被清理、改写或冒充新 execution baseline，或 BP00 在独立审查/closeout/readiness 完成前变为 `ready`、`in_progress` 或 `blocked`。
- 任一 Parent、路径、diff、链接、状态、只读 blob、唯一 AGENTS、禁区、Git 配置、authority/maturity 或提交后干净现场验证失败。

命中任一条件时立即停止继续写入，保留可审查 diff，记录原因、恢复条件和未证明风险；不得扩大范围或把失败结果计为证据。

## Rollback

- 第一阶段提交前，只撤销本 task 在第一阶段三路径中的未提交修改；任何无法归因变化都保留并停止。
- 计划 Commit 或候选 Commit 形成后，回滚必须使用新的显式本地 Commit，不 amend、reset、rebase 或重写历史。
- 候选进入独立审查或被后继计划引用后，必须先建立并授权新的已索引修订/回滚切片；不得删除验证失败、审查 finding、历史 readiness 或提交链。
- 本切片没有 Blueprint、运行时、数据、部署、生产或外部发布回滚。

## 偏差

- 启动审计、必读、baseline、状态、权限、路径和第一阶段计划编写前无已知偏差。
- `lsof +D .git` 在没有匹配打开句柄时以 exit `1` 返回且无输出；该结果只作为未观察到打开句柄的辅助检查，另以 lock 与进程检查闭合。
- 一次环境变量只读探测把变量名误作为 `env` 的命令参数并以 exit `127` 失败；没有执行仓库写入，该输出不计为验证证据，随后使用 `printenv` 正确取得 threadId。
- 第一版状态矩阵检查器错误假定 PC 与 BP 两张索引表的状态都位于第二列，只解析出 PC01-PC10 并以 exit `1` 失败；该结果不计为证据，修正为按两种表结构分别解析后已完整通过。
- 若 Git 提交时自动推导 committer identity，只记录提示，不修改 Git 配置、不 amend。
- 计划 Commit 由 Git 自动推导 committer identity 为 `Echo <echo@EchoWorkMacBook.local>`；仅记录提示，未修改 Git 配置、未 amend 或重写历史。
- replan、corrected candidate 与 closeout Commit 均由 Git 自动推导 committer identity 为 `Echo <echo@EchoWorkMacBook.local>`；仅记录提示，未修改 Git 配置、未 amend 或重写历史。
- 修正阶段一次只读 Git 配置探测使用了与计划不同的 `--null` 指纹口径，输出不可与既有指纹比较且未计为验证证据；按计划的 `--show-origin --show-scope --list` 口径复核仍精确为 `f80c16602998a4ba3299cff8411e7c3dfb3e50a648443ebfac1d0dbf22c741db`。
- readiness 草稿曾把 PC06 execution baseline 误写为其 closeout SHA；Parent diff 语义审查在暂存前发现并恢复为原值 `12c10d7ee08f1bf869ce2bfd52a8a45c7af8a06f`，错误值未进入 index 或任何 Commit，相关草稿不计为验证证据。
- 任何验证命令失败都记录为非证据，并在修正后完整重跑；不得用部分通过覆盖失败。

## 剩余风险

- PC10 只加固未来 BP00 的 Repository 验收要求；canonical members、canonicalization、Digest、Revision identity 与绑定算法仍须 BP00 Blueprint/ADR 决定并由实际 Fixture 验证。
- Git-independent Digest 能排除 Git object database 依赖，但核心检查只比较 recomputed Digest 与同包 `declared expected value`；攻击者仍可能同时修改内容和声明值，因此不能单独建立 authenticity、official acceptance、Release Authority 或供应链信任。未来是否由包外独立信任锚提供 trusted expected Digest，以及分离验证步骤的必要性、owner、Schema 和消费阶段，仍未决定或实现。
- Manifest 可选意味着 BP00 仍须提供另一种明确、自包含、可执行的 member declaration 与 revision metadata；方案成本和可维护性尚未比较。
- 非成员合成文件 Fixture 只验证声明边界，不能证明未来所有未声明资产都安全或应该排除。
- PC10 closeout `09dd85e45d62b666d12c581e93337b5f6fb78ac0` 是当前 BP00 readiness source；PC08 及更早 closeout 只保留为历史。本独立 readiness 只将 BP00 恢复为 `ready`，execution baseline 继续未锁定，Blueprint 未开始。

## 执行记录

- 启动只读核验确认 writer threadId=`019fdbbc-7a42-78f2-a553-c3b0dc13e048`、hostId=`local`，source ProjectControl threadId=`019fd14b-4b5a-72d3-9a3b-b1d3f46b3743`、hostId=`local` 保持只读；同一所有权边界无第二 writer。
- 启动现场为 `main@ecfba8d37629fffcd907cfc5f5675182e2f34a3f`，working/staged/untracked 全空，无 remote/upstream、Git lock、活跃 Git writer 或第二 worktree；仓库内只有根 `AGENTS.md`。
- 启动状态为 PC01-PC09=`accepted`、BP00=`ready`、BP01-BP05=`planned`；BP00 execution baseline 未锁定，禁止目录、源码和非 Markdown 资产不存在，Blueprint/Contract/Application/Module 未开始。
- 已按根规则顺序完整读取必读文档及 BP00、PC08、PC09；记忆仅用于历史边界提醒，未替代当前 checkout 权威。
- 启动 Git 配置指纹为 `f80c16602998a4ba3299cff8411e7c3dfb3e50a648443ebfac1d0dbf22c741db`；本切片不修改 Git 配置。
- 第一阶段提交前 working 路径精确为 `STATUS.md`、`plans/README.md` 与本计划，staged 为空，baseline 到 HEAD 无 committed 路径，untracked 仅为本计划；working、cached 与 baseline `git diff --check` 均 exit `0`。
- 第一阶段当前状态矩阵已按两种索引表结构验证为 PC01-PC09=`accepted`、PC10=`in_progress`、BP00-BP05=`planned`；第一阶段只读的 BP00 正文仍保持 baseline blob，第二阶段才允许同步其状态。Markdown 检查覆盖 25 个文件、28 个相对链接，missing=`0`。
- 第一阶段确认 BP00、根 AGENTS/README、全部 `docs/`、BP01-BP05 与 PC00-PC09 相对 baseline blob 未漂移；根 AGENTS 唯一，禁止目录、源码、脚本、Fixture 实现、翻译和非 Markdown 资产未创建，Git 配置指纹未变化，无 remote/upstream、第二 worktree、Git lock 或活跃 Git writer。
- 第一阶段计划 Commit 已形成：`cfd63ec7cb186ad8d1813867b948fc5f300a7a25`，Parent 精确为 baseline，提交路径精确为 `STATUS.md`、本计划和 `plans/README.md`。提交后 `git show --check`、working/cached/baseline diff check、25 个 tracked Markdown/28 个相对链接、状态矩阵、只读 blob、唯一根 AGENTS、禁区、Git 配置指纹、Git lock/writer 和干净现场检查均通过。
- 第二阶段开始前确认 `main@cfd63ec7cb186ad8d1813867b948fc5f300a7a25`、working/staged/untracked 全空，计划 Commit 的 Parent/三路径冻结；本阶段只写 BP00 与本计划，PC10=`in_progress`、BP00-BP05=`planned`，不修改 STATUS、索引或其他权威输入。
- 候选暂存前 working 路径精确为 BP00 与本计划两路径，staged/untracked 为空；baseline 到 HEAD/working/staged/untracked 的累计路径精确为 `STATUS.md`、`plans/README.md`、BP00 与本计划四路径。working、cached、计划 Parent 与 baseline `git diff --check` 均 exit `0`。
- 原 candidate 已逐项执行 Parent diff 语义审查：A-B 将 Git 限定为 Repository provenance，并要求在无 `.git`/object database 的自包含导出中重算 canonical Digest、匹配同包声明值；C 将 identity 读取/绑定与显式 content-addressed ADR 才允许的重算分开；D 同时闭合两次稳定计算、成员变化 mismatch、明确非成员合成文件添加/删除/修改不变且不预判真实成员；E 将临时 git init/recommit 限定为可选辅助反例并禁止配置修改与残留；F-G 保持 Digest 不证明真实性/acceptance，未来签名/发布/供应链/build metadata owner 不被预判，历史 Hash 与 PC08/PC09 状态不被改写。独立审查随后指出其中把同包声明值称为“受信任”的 Major；该原 candidate 结果不作为关闭证据，修正与重新审查要求见本计划。
- 候选暂存前状态矩阵在索引、STATUS、BP00 与 PC10 当前视图一致为 PC01-PC09=`accepted`、PC10=`in_progress`、BP00-BP05=`planned`；Markdown 检查覆盖 25 个 tracked 文件、28 个相对链接，missing=`0`。根 AGENTS/README、全部 `docs/`、BP01-BP05 与 PC00-PC09 相对 baseline blob 未漂移；唯一根 AGENTS、禁区、非 Markdown 资产、Git 配置、remote/upstream、单一 worktree、Git lock/writer 检查通过。
- PC10 候选阶段没有执行可选临时 git init/recommit；该反例对 Repository 计划文字加固不适用，未来 BP00 是否执行仍由其 accepted 方案决定。未执行 push、PR、部署、生产写入、外部发布、Git 配置修改或历史重写。
- reviewer `019fdbda-b2c4-7911-90b0-ffef4f03aa5c@local` 对精确原 candidate `55e2f6c662416e226dcc79a4576ce0977f45fe9c` 完成独立只读审查，结论 blocker=`0`、major=`1`、minor=`0`。Major 指出同包 declared Digest 在没有包外信任锚时只能是 declared expected value，后续真实性否定条款不能反向产生信任；自引用规避没有单独 finding。PC10 保持 `in_progress`、BP00 保持 `planned`，未 closeout 或恢复 readiness。
- replan Commit `a5b869af3149015dcff60ea8286880ab12f9a3b3` 的 Parent 精确为原 candidate，提交路径仅为本计划；`git show --check`、working/cached/Parent/baseline diff、25 个 tracked Markdown/28 个相对链接、状态、只读 blob、唯一 AGENTS、禁区、Git 配置、lock/writer 和提交后干净现场验证通过。Git 自动推导 committer identity，未修改配置、amend 或重写历史。
- corrected candidate 修正将同包值统一为 `declared expected value`，核心 verifier 仅证明 recomputed Digest 与该值一致；未来包外 trusted expected Digest 的真实性/发布信任验证保持分离，其必要性、owner、Schema 和消费阶段仍归未来 accepted authority。自引用规避、Manifest 可选、identity/Digest 分离、三组 Fixture、可选 Git 反例、历史 Git Hash 和成熟度边界保持不变；corrected candidate 形成后等待同一 reviewer 对精确 Commit 重新独立只读审查，本轮不 closeout 或恢复 BP00 readiness。
- corrected candidate `31626222ba1344361ada4bbca56a6f69d3b8dab0` 的 Parent 精确为 replan `a5b869af3149015dcff60ea8286880ab12f9a3b3`，提交路径精确为 BP00 与本计划；baseline 累计路径精确为 `STATUS.md`、`plans/README.md`、BP00 与本计划。提交后 working/cached/Parent/baseline diff、`git show --check`、25 个 tracked Markdown/28 个相对链接、状态、只读 blob、唯一 AGENTS、禁区、Git 配置、remote/upstream、单一 worktree、lock/writer 和干净现场检查通过。
- reviewer `019fdbda-b2c4-7911-90b0-ffef4f03aa5c@local` 对精确 corrected candidate 重新独立只读审查为 blocker=`0`、major=`0`、minor=`0`，原 Major=`closed`，无新增 finding；其确认 declared expected value/核心一致性边界、未来包外信任步骤分离、自引用规避、Manifest 可选、identity/Digest 分离、三组 Fixture、可选 Git 反例和成熟度边界均无回归。该结论只作为 closeout 输入。
- source ProjectControl `019fd14b-4b5a-72d3-9a3b-b1d3f46b3743@local` 已只读复核 `main@31626222ba1344361ada4bbca56a6f69d3b8dab0` 的干净现场、replan/corrected Parent/path、baseline 累计四路径、diff checks 与修正语义，无新增 finding，并明确授权本 closeout 与后继独立 readiness。
- closeout 启动复核确认 `main@31626222ba1344361ada4bbca56a6f69d3b8dab0`、working/staged/untracked 全空，Git 配置指纹仍为 `f80c16602998a4ba3299cff8411e7c3dfb3e50a648443ebfac1d0dbf22c741db`，无 remote/upstream、第二 worktree、Git lock 或活跃 writer。closeout Parent 必须精确为 corrected candidate，路径只允许 `STATUS.md`、`plans/README.md` 与本计划；PC10=`accepted`、BP00=`planned`，不预写 closeout SHA，不形成 Blueprint/Contract/Gate/Evidence 或执行外部操作。
- closeout 写入后、暂存前验证确认 working 路径精确为三路径，staged/untracked 为空；baseline 累计仍精确为四路径。working/cached/Parent/baseline diff check、25 个 tracked Markdown/28 个相对链接、PC01-PC10=`accepted`、BP00-BP05=`planned`、只读 blob、唯一根 AGENTS、禁区、Git 配置、remote/upstream、单一 worktree、Git lock/writer 检查均通过。已记录既有只读探测偏差和 Git 自动推导 committer identity 风险；剩余风险继续保留，不把 closeout 提升为 readiness 或平台成熟度。
- closeout Commit `09dd85e45d62b666d12c581e93337b5f6fb78ac0` 的 Parent 精确为 corrected candidate，提交路径精确为 `STATUS.md`、`plans/README.md` 与本计划；Parent/baseline diff、`git show --check`、25 个 tracked Markdown/28 个相对链接、状态、只读 blob、唯一 AGENTS、禁区、Git 配置、remote/upstream、单一 worktree、Git lock/writer 与提交后干净现场检查通过。Git 自动推导 committer identity，未修改配置、amend 或重写历史。
- readiness 启动前确认 `main@09dd85e45d62b666d12c581e93337b5f6fb78ac0`、working/staged/untracked 全空；readiness Parent 必须精确为 closeout，只修改 `STATUS.md`、`plans/README.md`、BP00 与本计划，以 closeout 的真实 SHA 为当前 readiness source。PC01-PC10=`accepted`、BP00=`ready`、BP01-BP05=`planned`；Blueprint 未开始，BP00 execution baseline 未锁定，本 readiness Commit 不预写自身 SHA。
- readiness 写入后、暂存前验证确认 working 路径精确为四路径，staged/untracked 为空，baseline 累计仍精确为同一四路径。working/cached/Parent/baseline diff check、25 个 tracked Markdown/28 个相对链接、状态矩阵、只读 blob、唯一根 AGENTS、禁区、Git 配置、remote/upstream、单一 worktree、Git lock/writer 检查均通过；本 readiness 不形成 Blueprint/Contract/Gate/Evidence 或平台成熟度，不执行外部操作。
