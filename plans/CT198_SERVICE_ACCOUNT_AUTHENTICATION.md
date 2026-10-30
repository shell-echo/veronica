# CT198 单一临时 service-account 认证机制

## 状态与有限目标

`blocked / initial-client-error-mapping`。唯一原生调用在错误凭据的错误码断言处
失败，正常TERM/组端口/完整性已收敛；后续正例/查询/过期未执行。本片只验证自有短时 loopback、内存数据库中一个
测试 realm/client 的认证机制，不发行 Veronica 身份、权限或治理事实。

CT197 已证明无本项目诊断类配置的有限启动/公开 discovery/正常退出。真实主体、
Lineage mapping、治理操作授权及独立 current 仍缺；本片不等待或编造这些领域输入。
当前可达范围是新测试 realm 的原生导入、client_credentials、受保护 introspection
和失败场景；临时主体只属于本次机制试验。

## Scope 与 Non-goals

- 新根展开原精确 Keycloak/JDK，复用原生 UUID 配置及严格单 loopback 监听。
- 原启动 `--import-realm` 从私有文件导入一个随机命名 realm、一个 confidential
  service-account client，关闭交互/密码/隐式流程、注册及非必要作用域；无管理员
  账号、管理 API、SDK、新包、外部网络目标或共享数据库。
- 在同一存活实例内验证错误凭据不发 token、正确凭据取得短期 bearer token、
  错误 introspection 凭据被拒、正确查询返回绑定预选 issuer/client/audience 的
  active、无效 token 与自然过期 token 返回 inactive。失效只指这些已测情形，
  不声称撤销/轮换、TLS、JWT 离线验签或通用认证 Adapter 完成。
- 复用受控启动/清理；仅增加可选 ready 回调，在操作前后重新核自有组/唯一
  监听和全机可见端口归属，原无回调调用行为保持。启动最多120秒，操作最多30秒，
  每次 HTTP 最多2秒/64KiB，无重试/代理/重定向，正常 TERM 宽限5秒。
- 随机临时 client secret 只在私有导入文件和内存，HTTP form 通过 curl stdin；
  不进入 argv、env、tracked 文件或结果。token/响应正文只在内存；日志核秘密
  不泄露，组确认停止后删除导入文件。HTTP loopback 不是多用户/OS网络隔离。
- 一次原 kc.sh 调用；无 javac、额外 JVM、诊断 class/JAR 或旧片重跑。原生失败
  保留结果、关闭本片额度，不能自动换新根再试。

## 适用权威输入与成熟方案

- [accepted r31 member04](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#independent-trust-and-reader-admission)：认证不授权，原治理/current 不由本测试供给。
- [独立供给缺口](contract_foundation/GOVERNANCE_BOOTSTRAP_INPUTS.md)、
  [工具选择与许可/安全限制](contract_foundation/AUTH_PROBE_TOOLCHAIN_ADMISSION.md)、
  [CT197 有限结果](contract_foundation/NATIVE_UUID_CONFIGURATION.md)。
- [精确制品锁](../tools/auth_probe/artifacts.lock.json)、原脚本/六JAR锁只提供字节来源，
  不升级为 Application lock 或正式 provider 准入。完整保留原 LICENSE/NOTICE/legal。
- [Keycloak 原生导入](https://www.keycloak.org/server/importExport)、
  [26.8.1 安全修复](https://www.keycloak.org/2026/10/keycloak-2681-released)、
  [RFC6749 §4.4](https://www.rfc-editor.org/rfc/rfc6749#section-4.4)、
  [RFC7662 §2](https://www.rfc-editor.org/rfc/rfc7662#section-2)及同tag原实现核预期。

复用 Keycloak 原生导入/认证/状态查询；管理API需要额外管理员凭据和写操作，本片
不用；自写JWT/签名/current服务器增加通用安全机制且不补领域输入，不采用。
OS curl 已有的有界请求复用，不引入SDK。原二进制固定26.8.1/JDK21.0.13+9，
既有源/许可/供应链核验复用并检查当前公告；未验证PGP/完整传递漏洞扫描仍开放。
只准开发机短时随机试验材料，不接真实凭据/身份/数据，不形成生产安全承诺。

## 所有权与白名单

主会话唯一writer，负责实现、整合与验收；两名未参与设计/实现的 reviewer 只读，
先按原需求/协议和原实现列正常、边界、失败场景，再审精确 candidate、测试及raw。
取证代理只查官方源，不写代码、不参与最终独立审查，不递归。

允许修改：本计划、plans/README.md、STATUS.md；tools/auth_probe/README.md、
provider_lifecycle.py、test_provider_lifecycle.py、service_account_probe.py、
test_service_account_probe.py；plans/contract_foundation/SERVICE_ACCOUNT_AUTHENTICATION.md、
CT198_REVIEW.md。scratch仅plans/contract_foundation/.checks/ct198-20261030/及已有
离线测试各自临时目录。其他资产、旧现场、架构/契约/锁/AGENTS均不改。
execution baseline 临时锁定于会话；tracked 文档不保存 Git candidate 或命令流水。

## 验证、停止、Rollback 与风险

执行前：git diff --check、白名单/链接/编码；有意义的正常/拒绝/超时/泄漏及清理
测试，当前与无Git/缓存/旧现场源树新测试，受影响45项控制器及原12/13项离线
套件；原生 stock/providers/无诊断类、三包、原六JAR/脚本、JDK、accepted输入、
原raw前后核验。新测试不以本机旧缓存为前提。
双审精确代码/命令/环境/期限/限额、源依据、stdin保护/无重试及失败清理后才启动。
原生后单独核每场景及归属观测、正常TERM/组空/端口可绑、临时导入删除、日志
无秘密、原包/JDK和保护输入未变；实际结果独立双审后才接受。

锁/输入/字节漂移、必要finding、未知副作用/清理、非自有监听、时间/大小超限、
需新依赖/权限、额外启动或真实治理缺口即停受影响路径。范围或验证实质变化
先修计划。Rollback 用新的显式提交或后继计划，不改共享历史、不终止竞争者。
只接受已测机制范围；无TLS/主机多用户隔离、无正式认证/治理/current/合法A/B，
C3整体和所有后继成熟度仍开放。初次交付后最多两轮集中返修。

历史PID/PGID数字可被复用，前置不能把数字相等直接当旧进程存活。若发生碰撞，
只读核对当前完整成员及可执行身份，已识别无关工具进程不被发信号；任何未知
成员或身份变化仍停止。此调整只作用本片临时前后检查，不修改产品控制器，
且须重新双审精确执行束。启动前检查失败不等于已执行原kc.sh；唯一原生额度
只在调用记录写入后消费，不自动重试已启动实例。

原调用返回401/unauthorized_client，不等于凭据被接受；错误文案和invalid_client
预期须修正。原响应正文不留存、失败时条件短路，因此不能从selected记录重证
access_token完全缺席。原调用保持失败、额度耗尽；后继仅按
[独立恢复计划](CT198_SERVICE_ACCOUNT_RECOVERY.md)核原版本映射和新的有界调用。
