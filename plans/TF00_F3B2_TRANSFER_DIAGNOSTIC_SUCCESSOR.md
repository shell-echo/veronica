# TF00 F3B2 transfer-phase diagnostic successor

## Status

`accepted`。计划与只读 capability assessment 已通过独立 `0 blocker / 0 major / 0 minor` review。
它针对 F3B2 successor r4 在首个锁定 artifact 的 `download-transfer` 阶段失败而建立，只冻结后继
technical-dispatch 前置条件，不修改现有 helper、lock、runner 或 observation，也不授权任何新的运行。

## Confirmed facts and unknowns

- 2026-08-30 的唯一 owner-authorized r4 bounded smoke 在通过 pre-smoke verifier 后，首个锁定 artifact
  `temporal-cli-1.8.2-darwin-arm64`、initial host `github.com` 的外层 `download-transfer` 阶段失败。
- 失败发生在 service 启动前；没有 service、worker、workflow、T2/T3 或 observation。lifecycle root 与 caller
  scratch parent 已清理，工作树无漂移。
- 当前 runner 从 immutable helper 的单次 `download_artifact()` 调用外层只能稳定取得 artifact ID、locked
  initial host 与 `phase=download-transfer`；连接、请求/响应、正文读取、DNS、TLS 或远端原因仍是 unknown。
- accepted F3B1 r4 helper 的 `PhaseTrace` 已提供有限、脱敏的本地 phase graph：`download_artifact()` 可选地
  接收 trace，并在 `connect`、`request`、`response-headers`、`redirect-validation`、`response-body` 与
  `artifact-validation` 边界发出事件，在异常时只记录有限 failure code。F3B2 r4 的
  `download_locked_artifact()` 没有传入 trace，因此这些事件没有进入当前 F3B2 runner 的失败边界。
- 该 helper-level trace 是已观察到的现有接口事实；“由新 runner 复用它并发布独立失败诊断记录”是候选方向，
  仍需新的 schema、verifier、digest binding、测试与独立 technical review，不是当前选型或授权。
- “需要新 helper 才能增加阶段信号”是待验证的工程判断，不是本计划的既定结论；不得用 timeout、耗时、错误
  字符串或额外网络探测替代证据。

## Objective

在不改变 accepted r24、F3A artifact lock、F3B1 r4 observation 或 legacy/rejected namespaces 的前提下，
只读评估是否存在一个安全、脱敏、可归一化且可回滚的 transfer-phase diagnostic successor。评估必须：

1. 映射 immutable helper 可暴露的连接、请求/响应和正文读取边界，以及每个边界能否产生不泄露 raw
   exception、URL、header、body、credential 或本地路径的结构化 phase event。
2. 比较新版本 immutable helper instrumentation、外部 transport proxy/interceptor、离线 fault-injection
   harness 三类候选的功能覆盖、权威性、供应链、兼容、运维、退出和重新 acquisition 成本；比较不等于选型。
3. 若存在可行方向，冻结独立 successor namespace、phase schema、helper/lock/observation/verifier/test
   digest binding、一次性 acquisition gate、rollback 与 post-run closeout 的 ProjectControl 前置条件；若
   不可行，保留 `unknown` 边界并停止后继写入。

## Scope

- 只读检查当前 r4 runner、immutable F3B1 acquisition helper、F3A artifact lock、F3B2 execution lock、
  verifier、tests、r4 observation provenance 与已接受的 transfer-attribution assessment。
- 记录候选比较、phase event 最小字段、raw-error/secret/path redaction 要求、failure/cleanup observation
  规则、版本/Digest/来源审查要求和重新执行成本。
- 只在本计划 review 通过后，另行索引 technical candidate dispatch；该 dispatch 仍须独立 technical review
  与 owner authorization，不能由本计划直接创建 helper 或运行 smoke。

## Read-only capability assessment

### Evidence mapping

- `feasibility/tf00/f3b1_successor_r4/acquire_runtime.py` 的 `PhaseTrace`、`sanitized_failure_code()`、
  `open_response()`、`stream_verified_body()` 与 `download_artifact()` 证明：helper 能在本地控制流边界
  产生有限事件，并将异常压缩为 `deadline`、`io-error`、`protocol-error`、`validation-error`、
  `resource-limit`、`cleanup-error` 或 `unknown-phase`。这些是本地阶段事实，不是 DNS、TLS、远端或网络根因。
- `feasibility/tf00/f3b2_successor_r4/execute_dev_server.py` 的 `download_locked_artifact()` 只传入
  `item`、`destination`、`context`、deadline 与 scratch baseline；它把 helper 异常包装为 artifact ID、
  initial host 与 `phase=download-transfer`，因此当前 runner 无法消费 helper 的可选 phase trace。
- `feasibility/tf00/f3b2_successor_r4/DEV_SERVER_EXECUTION_LOCK.md` 与 F3B1 r4 `RUNTIME_LOCK.md` 禁止
  inherited proxy、credential、cookie、keylog、global cache 和 environment-selected endpoint，并将 HTTPS
  acquisition 限定在 locked URLs；额外 transport observer 会改变当前 network/security boundary。
- 当前 F3B2 observation contract 只允许成功 smoke 后的 success observation；failed/partial/cleanup-incomplete
  execution 不得留下可消费的 `DEV_SERVER_OBSERVATION.json`。因此失败诊断若要存在，必须是新的、独立的、脱敏的
  candidate-private record，不能伪装成成功 observation 或被 legacy F3B2 消费。

### Candidate comparison

| Candidate | What it can prove | Boundary/cost | Assessment |
|---|---|---|---|
| New runner reusing the immutable helper's optional `PhaseTrace` | Local phase reached before failure, finite failure code, ordered trace and redaction behavior | Requires a distinct runner/schema/verifier/test binding and a separate failure-record publication rule; still cannot prove the remote/DNS/TLS cause or retroactively explain the existing timeout | `candidate direction`; lowest-cost path to evaluate next, not selected |
| New helper instrumentation/version | Could add explicit callbacks or narrower phase boundaries where the current optional trace is insufficient | Requires new helper source/version/Digest, supply-chain and license review, lock/provenance update, compatibility review, full synthetic matrix and another authorized acquisition | `unknown` until a technical candidate proves the added signal is necessary and safe |
| External transport proxy/interceptor | May observe request/response activity outside the caller | Violates the current no-proxy/locked-URL transport boundary, risks headers/body/credential exposure, adds listener/TLS/proxy lifecycle and cleanup obligations, and cannot be introduced without a new lock and security review | `excluded` under current constraints |
| Offline fault-injection harness | Can validate phase ordering, redaction, failure-code normalization, cleanup and no-observation behavior without network | Cannot attribute the already observed timeout or establish a real remote/DNS/TLS fact; it is validation support, not production transport evidence | `viable supplement`, not an attribution result |

### Assessment result

The static evidence supports one bounded next direction: a distinct technical successor may reuse the existing
immutable helper's optional `PhaseTrace`, connect it to a new runner, and publish only a separate redacted failure
diagnostic record after cleanup/final verification. This is not a technology selection, does not change the locked
transport boundary, and cannot retroactively classify the 2026-08-30 timeout beyond the local phase emitted by that
future helper invocation. A new helper version is not yet shown necessary; an external proxy is excluded under the
current lock; offline fault injection remains necessary test support but is insufficient for real attribution.

Before any technical file is created, a successor dispatch must freeze the exact failure-record schema, helper/runner/
verifier/test Digests, publication and cleanup ordering, no-observation-on-unproven-cleanup rule, source/license/
security/upgrade/exit review, one-time acquisition gate and rollback. The present assessment itself authorizes none of
those actions.

## Non-goals

- 不修改 `feasibility/tf00/f3b2_successor_r4/`、`feasibility/tf00/f3b1_successor_r4/`、legacy F3B2、
  F3A、r24 或任何 rejected namespace 的文件、Digest、版本、URL、deadline、limit、TLS、host、retry、
  cache、package manager、credential 或 service flags。
- 不进行任何新的 artifact acquisition、网络访问、DNS/TLS 探测、proxy/interceptor 实际部署、credential 注入、
  scratch 创建、service/worker/workflow 启动、socket 绑定、T2/T3、observation publication、disposition、
  report 或 F3B3 dispatch。
- 不把当前 transfer failure 归因到公网、远端、DNS、TLS、Temporal、本地网络、artifact 内容或 Veronica 架构，
  也不把 helper 的潜在控制流当作本次实际失败阶段。
- 不把本计划、候选比较或 review 提升为 feasibility result、technology selection、Gate/Evidence、BP05 输入、
  compatibility promise 或 production maturity。

## Applicable inputs

- 根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、本计划与
  `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`。
- accepted r24 tuple、F3A artifact lock、F3B1 successor r4 helper/contract/runtime lock/verifier/tests/
  observation，以及 F3B2 successor r4 execution lock/runner/verifier/tests；全部只读。
- `plans/TF00_F3B2_TRANSFER_ATTRIBUTION_CAPABILITY_ASSESSMENT.md` 与本次 r4 bounded smoke outcome；两者只提供
  已记录的事实、边界和 finding source，不授权修改或重试。

## Ownership and staged gates

本 ProjectControl writer allowlist 恰为：

- 本计划
- `plans/README.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- `STATUS.md`

同一 ownership boundary 同时只允许一个 writer。计划与 assessment candidate 均已完成独立
`0 blocker / 0 major / 0 minor` review；本切片至此闭合。阶段顺序固定为：

1. 计划独立 review 必须达到 `0 blocker / 0 major / 0 minor`。
2. 只读完成证据映射、候选比较、redaction/schema/供应链/兼容/退出成本和 stop conditions。
3. 若仍有可证明方向，建立 distinct technical namespace 与 exact allowlist；technical candidate 必须独立
   review `0 blocker / 0 major / 0 minor`。
4. 只有单独 owner authorization 才可考虑一次 bounded acquisition；任何 post-run closeout、observation
   publication 和 successor consumption 仍按独立 gate 顺序执行。

## Validation

- 核对 branch/HEAD、三棵树、实际 changed paths、exact allowlist、regular UTF-8/LF、无 secret、链接/路径与
  `git diff --check`。
- 只读复验：当前外层 wrapper 的观测边界；helper 内部阶段与异常是否有稳定、脱敏、可序列化的契约；现有
  execution lock 的禁止项；r24/F3A/F3B1/F3B2 输入 Digest 未漂移。
- 对每个候选记录官方来源、精确版本/Digest、许可证、安全、升级/退出、兼容和重新 acquisition 成本；不下载、
  安装或运行候选。
- 验证计划文本在移除 `.git` 后仍自包含；不把命令流水、temporary path、process enumeration 或单次
  timeout 当作唯一语义事实。

## Stop conditions

- 受保护输入、现有技术 namespace、lock、observation、Digest、retry policy 或本计划 allowlist 漂移。
- 候选需要 raw exception、URL/header/body、credential、绝对路径或额外网络证据才能形成标签，或不能证明
  redaction、provenance、rollback、cleanup 和 failure-on-no-observation。
- 需要任何新的 retry、改变 immutable helper in place、扩大 network boundary、引入全局安装/服务/代理或产生不可
  回收外部副作用。
- 本计划或任何后继 candidate 的 independent review 非精确 `0/0/0`；命中后保留可审查 diff，停止 technical
  writer、acquisition、service、observation、disposition 与 F3B3。

## Rollback, deviation and remaining risk

未提交的 ProjectControl diff 只可从本计划 allowlist 撤销；已提交的错误记录必须用新的显式 successor 修正，
不得重写历史或删除现有 blocked/accepted 输入。允许的偏差只有把某候选记录为 `unknown` 或 `excluded`，不得
把它改写为 pass。即使后继增加了 phase event，也只能解释该 successor 自身可观测边界，不能回溯证明本次已发生
的 timeout 原因；真实 acquisition、observation 和 F3B2 closeout 仍需独立重新授权。
