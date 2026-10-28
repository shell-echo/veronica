# TF00 F3B2 successor observation consumption

## 状态

`in_progress`。这是一个独立的 ProjectControl successor plan，用于冻结新的 F3B2
technical candidate 如何显式消费已接受的 F3B1 r4 runtime observation。它不是
Blueprint、Contract、Application dependency lock、Gate/Evidence、technology selection
或 maturity claim。计划正文尚待独立 review；在 review 通过前不得创建 technical
candidate、获取 artifact、启动 service 或运行 F3B2。

当前唯一可消费的 successor runtime fact 是 r4 observation：

- namespace：`feasibility/tf00/f3b1_successor_r4`
- contract identity：`tf00-f3b1-successor-failure-phase-v4`
- observation kind：`tf00-f3b1-runtime-version-inspection-v1`
- observation digest：`sha256:ccc0f305ad16b883c1e8c7cd2ed9467d49ab231d1731fdd98889222df0156531`
- artifact count/bytes：7 / `80194803`
- versions：CLI `1.8.2`、embedded Server `1.31.2`、Python `3.14.7`、Temporal SDK `1.31.0`
- phase events/failures/deviations：51 / 0 / 0

该 observation 的独立 post-run closeout review 为 `0 blocker / 0 major / 0 minor`，但
它只证明 successor runtime/version inspection 事实，不能单独证明 F3B2 server smoke、
T2/T3、feasibility disposition 或任何根因。

## 背景与目标

- legacy F3B2 的 exact tree `feasibility/tf00/f3/` 绑定 legacy F3B1 files 和 legacy
  observation；它不能直接读取或包装 r4 observation。
- r4 observation 已将 helper、failure-phase contract、runtime lock、verifier、tests、
  artifact lock 和 observation 自身 digest 绑定在同一 successor namespace。新的 F3B2
  successor 必须重新计算这些 digest，并以 fail-closed 方式显式消费 exact input。
- 本计划建立新的 F3B2 successor 的消费边界、审查顺序、技术 candidate allowlist、
  smoke 前置、运行后 closeout 和 rollback；它不把 r4 phase label 外推为 DNS、TLS、
  网络、远端、Temporal 或 Veronica 架构原因。

## Scope

1. 冻结新的 technical namespace 为 `feasibility/tf00/f3b2_successor_r1/`。该目录
     不得覆盖、复制或修改 legacy `feasibility/tf00/f3/`，也不得修改 r4
   `feasibility/tf00/f3b1_successor_r4/`。
2. 冻结未来 technical candidate 的初始 exact allowlist：
   - `feasibility/tf00/f3b2_successor_r1/README.md`
   - `feasibility/tf00/f3b2_successor_r1/DEV_SERVER_EXECUTION_LOCK.md`
   - `feasibility/tf00/f3b2_successor_r1/execute_dev_server.py`
   - `feasibility/tf00/f3b2_successor_r1/verify_dev_server_unit.py`
   - `feasibility/tf00/f3b2_successor_r1/tests/test_execute_dev_server.py`
   - `feasibility/tf00/f3b2_successor_r1/DEV_SERVER_OBSERVATION.json`（仅一次完整且
     获得授权的 smoke、teardown、cleanup、final verification 与 post-run closeout 后
     独占生成；technical-candidate review 阶段必须缺失）
3. 冻结 successor consumption binding。新的 verifier 必须在同一 verification pass 中
   读取并比较：
   - r4 `README.md`、`FAILURE_PHASE_CONTRACT.md`、`RUNTIME_LOCK.md`、`acquire_runtime.py`、
     `verify_runtime_unit.py`、两个静态 test 的 SHA-256，以及 r4 observation 自身 digest；
   - r4 observation 中的 `provenance`、`bindings`、`versions`、`artifacts`、`phases` 与
     `cleanup` 字段，并重算 `observation_sha256`（canonical JSON、移除自身 digest 字段）；
   - accepted r24 五字段 tuple：revision、Blueprint Digest、acceptance authority、
     AcceptanceRecord identity 和 AcceptanceRecord Digest；
   - F3A artifact-lock digest 与 legacy F3B2 的受限 server/runtime 参数。任何缺失、
     额外、替换、digest mismatch、namespace/identity mismatch、版本漂移或 schema
     mismatch 均 fail closed。
4. 冻结消费语义：r4 phase 只可作为 successor helper 的本地受限控制流事实；不得转换
   为 F3B2 根因、网络健康、Temporal 支持、兼容承诺、平台状态、receipt、usage、
   Contract、selection、Gate/Evidence 或 BP05 输入。新的 F3B2 observation 只记录
   candidate-private、vendor-neutral lifecycle/smoke facts。
5. 冻结继承的 F3B2 smoke envelope：只允许已锁定 CLI `1.8.2`/embedded Server `1.31.2`、
   task-local Python `3.14.7`/Temporal SDK `1.31.0`；只允许明确分配的 loopback bind、
   headless server、关闭 UI/news/HTTP/metrics、绝对 task-local SQLite 路径、单一
   monotonic outer deadline、owned process group、bounded teardown 和完整 cleanup。只
   可复用已接受输入的参数，数值只能收紧，不能改 host、URL、Digest、版本、retry、
   cache、credential 或 service policy。
6. 冻结顺序 gate：
   1. 本 ProjectControl plan 独立 review 为 `0 blocker / 0 major / 0 minor`；
   2. 新 F3B2 technical candidate 的 exact allowlist、lock、runner、verifier 与
      synthetic tests 独立 review 为 `0/0/0`；
   3. candidate verifier 在 no-Git projection 中通过 r4 binding、observation digest、
      artifact-lock、r24 tuple、schema、redaction 和 absence/presence 负向矩阵；
   4. owner 单独授权恰好一次 bounded F3B2 smoke，且运行前再次核对 branch/HEAD、三棵
      树、所有输入 digest、observation 目标不存在和 cleanup root 可用；
   5. smoke/readiness/teardown、process/listener/SQLite/socket/root/global-state cleanup
      和 final verifier 全部通过后，由未参与 technical writer 的 reviewer 对 exact
      observation、所有 binding、phase/lifecycle facts 和 cleanup 做独立 post-run
      closeout，必须为 `0/0/0`；
   6. 只有 F3B2 closeout 发行且通过后，才可另建 F3B3 dispatch plan 并进行其独立 review。
7. 冻结技术 candidate 的 synthetic validation：覆盖 r4 observation 缺失、额外或替换
   文件、digest/identity/namespace/version/artifact-lock mismatch、canonical observation
   digest mismatch、stale/pre-cleanup observation、phase/schema mismatch、secret/raw
   error/path/header/body redaction、no-Git exact-tree、loopback/关闭项、deadline/signal/
   process-group/SQLite/listener/global-state/root cleanup 失败；测试不得访问网络、启动
   service、运行 worker/workflow/T2/T3 或创建持久产物。

## Non-goals

- 不修改、复制、重绑或删除 legacy F3B2、legacy F3B1、r4 successor、F3A artifact lock、
  accepted r24、F1/F2 输入或任何 Blueprint/Contract/Application/Module 路径。
- 不在本计划下创建上述 technical candidate 文件，不下载 artifact，不访问网络，不创建
  scratch，不启动 service/worker/workflow，不绑定 socket，不运行 smoke、T2/T3，不生成
  `DEV_SERVER_OBSERVATION.json`、report、SQLite、disposition、selection 或 Gate/Evidence。
- 不授权 legacy F3B2 retry，不把 r4 observation 当作 legacy F3B2 observation，也不派发
  F3B3。F3B2 在本计划和后继 gates 全部闭合前继续 `blocked`。
- 不改变 Temporal CLI、embedded Server、Python、SDK、artifact URL/Digest、TLS、host、
  deadline、resource cap、retry、cache、package manager、global install、credential 或
  service flags；不引入新依赖或外部服务。

## 适用输入

- 根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、本计划与
  `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`。
- 已接受的 `TF00_F3B1_SUCCESSOR_TECHNICAL_DESIGN_DISPATCH.md`、
  `TF00_F3B1_SUCCESSOR_PROVENANCE_CONTRACT_READINESS.md`、
  `TF00_F3B1_SUCCESSOR_RUNTIME_STATE_COVERAGE_CORRECTION.md` 与其 r4 namespace
  files/observation；均为只读输入。
- 已接受的 `TF00_F3B2_TRANSFER_ATTRIBUTION_CAPABILITY_ASSESSMENT.md`、
  `TF00_F3B2_TIMEOUT_OBSERVABILITY_RECOVERY.md` 与 legacy
  `feasibility/tf00/f3/DEV_SERVER_EXECUTION_LOCK.md`、runner、verifier、tests；均只作为
  受限边界和 failure history 的只读输入。
- accepted r24 tuple、F1/F2/F3A/F3B1 已接受输入，以及 r4 observation 中的 exact
  provenance/digest/version/cleanup facts；均不可由本计划改写或重新解释。

## 所有权边界与阶段

### ProjectControl consumption-plan writer

本阶段 writer allowlist 恰为：

- 本计划
- `plans/README.md`
- `STATUS.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`

同一 ownership boundary 同时只允许一个 writer。当前阶段只建立并审查计划；上述文件
之外不得修改任何 technical、Blueprint、Contract、Application 或 Module 路径。

### 后继 technical candidate writer

只有本计划独立 review 通过后，才能派发新的 technical writer。后继 writer 只能写入
Scope 中列出的 `f3b2_successor_r1` exact allowlist；`DEV_SERVER_OBSERVATION.json` 只能由
审查过的 runner 在一次实际 smoke 完整成功后独占生成。技术 candidate review 期间该
observation 必须缺失，且不能以复制 r4 observation 或 legacy observation 代替。

## 验证

ProjectControl 阶段至少执行：

- `git status --short --branch`、execution baseline 与三棵树核对；
- `git diff --check`、实际路径/链接核对、regular UTF-8/LF、secret 检查；
- 计划索引与本计划状态、Scope、Non-goals、所有权和停止条件一致性检查；
- 只读重算 r4 observation 的 canonical digest，并运行 r4 verifier；
- 确认 legacy `feasibility/tf00/f3/**`、r4 technical files、r24 与其他 protected inputs
  没有漂移；确认当前没有 7233 listener、`.pyc`、`__pycache__` 或 task-local residue。

Technical candidate 阶段另需通过其 exact verifier、synthetic tests、内存编译、no-Git
projection、digest/observation negative matrix、artifact-lock byte equality、side-effect/
residue checks 和未参与修改者独立 review。上述验证均不等于 F3B2 技术可行性、F3B2
closeout、F3B3 dispatch 或 BP05 authorization。

## 停止条件

- 本计划或后继 candidate 的 independent review 不是 `0 blocker / 0 major / 0 minor`，或
  reviewer 身份/范围不独立；立即停止并保留可审查 diff。
- r4 observation、helper/contract/lock/verifier/tests、artifact-lock、r24 tuple、版本、
  namespace、identity 或任何 protected input 漂移、缺失、替换或 digest mismatch；不得
  通过复制、手工重算或放宽 verifier 继续。
- technical path 超出 exact allowlist，出现 secret/raw exception/path/header/body、
  public/non-loopback listener、UI/news/HTTP/metrics 未关闭、SQLite 非绝对 task-local、
  新依赖、提权、外部 credential/service、worker/workflow/T2/T3 或其他未授权副作用。
- 任一 deadline、signal、process-group、PID/PGID、socket/SQLite、listener、scratch/root、
  global-state、observation publication 或 final verifier 无法证明；不得发行 observation
  或 F3B2 closeout。
- smoke timeout/failure/interrupt 或 post-run closeout 失败时，F3B2 保持 `blocked`，不得
  retry、手工补写 observation、复用失败产物或派发 F3B3。

## Rollback

未提交 diff 只撤销本计划四路径 allowlist；已提交错误 ProjectControl 使用新的显式
successor 修正，不重写共享历史。后继 technical candidate 失败时保留 immutable rejected
history，并另建 distinct successor；不得原位修改 legacy F3B2、r4 observation 或任何
accepted upstream input。实际运行失败时只允许 runner 清理其独占 task-local resources；
不得删除其他 actor 的替换文件或目录，也不得以 rollback 方式重试。

## 偏差与剩余风险

- r4 observation 的成功只表示受限 runtime/version inspection 完成；它没有证明 F3B2
  server readiness、Temporal workflow、T2/T3 或任何 feasibility outcome。
- 新 namespace 会增加一套 runner/verifier/test 的维护、供应链审查和再次执行成本；这些
  成本必须在后继 technical candidate 的 scope、review 和 owner authorization 中显式承担。
- 主机 `pgrep/ps` 可能继续受 Darwin `sysmond` 不可用影响；该限制只能作为环境风险记录，
  不能替代 helper 内部的 process-group、listener、root 和 global-state cleanup proof。
- 即使 successor smoke 成功，candidate-private phase/lifecycle labels 仍不能成为
  Blueprint/Contract/Application 事实、兼容承诺、平台 Gate/Evidence 或 BP05 输入。
