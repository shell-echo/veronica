# CT192 一次有界监听关联诊断

## 状态与 Scope

`accepted / bounded-correlation-diagnostic-subset`。所有者明确授权先核前置、再执行
一次新的受控诊断。本片仅关联同次预选端口、typed owned/全机选定端口行和
ps/lsof 时间窗口，核自有资源收敛。不是 Java 创建栈调查或认证/服务准入。

## 原边界、适用输入与选择

输入为 [CT191](CT191_LISTENER_OBSERVATION.md)、[恢复前置](contract_foundation/PROVIDER_RECOVERY_PREFLIGHT.md)、
[CT190](CT190_LISTENER_PROVENANCE.md)、[CT189](CT189_PROVIDER_LIFECYCLE.md)、
[运行边界](contract_foundation/PROVIDER_LIFECYCLE.md)及[原工具准入](contract_foundation/AUTH_PROBE_TOOLCHAIN_ADMISSION.md)。
唯一架构保持完整 accepted r31/C1；本片只属 Repository 工具，不修改领域事实。

仍选原 exact Keycloak 26.8.1、Temurin 21.0.13+9 Darwin arm64 与 notice 三包。
不重新选版本、不下载或引入依赖。原 PGP 未验、best-effort 报告、完整传递许可/
安全认证未闭，只接受本机开发工作站、短时、无真实数据/操作员凭据的有限风险。
loopback 不是多用户或 OS 网络隔离，其它本机进程可能访问端点。

比较原 native CLI、容器/新镜像、JFR/attach/DTrace：原 CLI 复用已核字节与现成
采样，无新 daemon/权限/录制产物；其它方案需新前置且未证能给所需创建栈，
本片不引入。按[固定 StartDev 源码](https://raw.githubusercontent.com/keycloak/keycloak/26.8.1/quarkus/runtime/src/main/java/org/keycloak/quarkus/runtime/cli/command/StartDev.java)
只作本地开发/测试，厂商自动内存初始化不产生 Veronica 身份或治理授权。

## 启动前置与一次性执行

先核 branch/三棵树、原保护输入/原包/原工具、旧 native 结果与日志，及旧组/
unknown marker/已知旧端口，不能凭旧 PID 杀进程。确认本机平台、空间、新私有
CT192 根及无软链/覆盖；必要前置审查未闭、残留或清理未知均零启动。

主会话先按精确提交完成独立执行前双审，随后在本片私有 scratch 独占记录本次
调用已消耗，再调用一次受审控制器，使用全新 native 目录。一次指一次 provider
start-dev 启动；厂商 wrapper 的自动 augmentation/re-exec 仍属同组、同预算，不
另行手动 build/retry。无论正常、拒绝、超时或观察失败，本片都不再启动补证。
这是所有者新授权的一次独立关联诊断，不恢复旧 CT189 的运行额度或改写旧结果。
调用前紧邻核对任务上下文锁定的执行前记录摘要，并逐项核 recipe、调用器与
前后验脚本的已审字节；调用器在消耗标记前再次核对，不从可变配方直接执行。

唯一工具行为改动为 owned scratch 根转 CT192 及对应准入测试/说明；原运行参数
与观察/HTTP/清理逻辑保持。新实例重新核 exact 包再展开，保留通知，原 cache/
JDK/旧实例只读。最小 env、私有 home/tmp/error；heap 512MiB、metaspace 256MiB、
2 CPU，禁 attach/perfdata/core/heap dump，日志硬限 8MiB，stdin 关闭。

仍固定 IPv4 127.0.0.1、动态空闲端口 P、hostname 同 origin、dev-mem/local cache、
关闭 health/metrics、management host loopback。原预期记录在 Popen 前独占写入
并 flush/fsync/close，端口竞争不启动、不接触或终止竞争者。只在严格唯一监听/
当前归属与全机 P 核对通过后，发固定 master discovery 匿名 GET；不跟 body URL
或重定向，1s/64KiB，issuer/token 与预选值精确比较，读取后再复核。

启动/观察/GET 共 120s；ps/lsof 单次最多 5s 且受剩余 deadline 限制。异常 owned
行先补同次有界全机 P 观察，再拒绝、零 GET、清理。所有后置退出按原实际自有
PGID TERM、必要 KILL、有界回收，核组空和端口可重绑定；清理预算独立于启动
deadline。不能确认即保留现场/unknown，停止后继，不杀无关进程。实例与日志
停止后仍保留供审查，不打印原服务日志或秘密，不作安全擦除承诺。

## 验证与判定

准入根是唯一功能变化：补旧根/软链/覆盖拒绝、新根接受的定向验证，并补正常
OS 模拟及 unknown 清理回归；原 45 项观察/HTTP/停止证据按实际未变逻辑复用，
不称本次全量重跑。所有测试临时目录只在本片 scratch，不计作额外 provider。

实际后验核 expected 文件与 result 同次一致、独立重算固定 argv 摘要，typed 行
的成员/PGID/FD/地址与查询窗口、固定 GET 是否可达及退出信号、实际组/端口、
新 JDK 与原包/工具完整性；旧两次结果/日志、125/17/56 保护集、26 CSV/binding
保持。至少路径、UTF8/LF/本地链接和 git diff --check。原架构/Contract 逻辑
未变，复用原当前及分别仅包无 Git 接受证据，不新跑旧业务全量。

有限关联完成须有同次独立 expected P、可解释的非空 typed 监听观察与全机 P
结果及完整窗口，清理/组空/端口释放/JDK原包保持均可证。若严格拒绝且这些
证据完整，可以接受关联诊断，不能把 native passed=false 或必要 KILL 改成
正常生命周期通过。若无可用监听、观察缺失/清理未知/保护漂移，则关联不完整，
保留 blocked。即便有限生命周期通过，也不构成领域认证或 C3 准入。

两位未参与设计/实施者先按原规则列场景，再独立核精确执行前提交与实际结果。
最终分别报告关联诊断、真实就绪/正常停机和后继领域缺口，不把测试通过相加
当成熟度。实际结果未出现前只接受前置/模拟结论。

## 所有权、路径、停止与 Rollback

主会话唯一 writer，直接负责前置、实现、一次运行与整体验收；复核者只读、
不递归，不改 AGENTS、模型/代理/权限/凭据或系统配置。

9 个 writer 路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/
PROVIDER_CORRELATION_DIAGNOSTIC.md、CT192_REVIEW.md、PROVIDER_LIFECYCLE.md；tools/auth_probe/
README.md、provider_lifecycle.py、test_provider_lifecycle.py。新 scratch 仅
plans/contract_foundation/.checks/ct192-20261029/；Git 基线只在任务上下文保留。

Non-goals：不扩展监听允许集/超时预算，不引入 tracing/Java agent/新依赖，不
bootstrap admin、导入 realm、登录、发证/introspection，不接真实 IdP/DB/治理，
不开放共享/生产服务，不改 Blueprint/Contract/Application/机器锁/CSV。

前置、范围、必要审查、原包/保护 hash 或实际可达性变化即停受影响步骤，先
更新计划；异常结果不自动再次执行。Rollback 使用新显式提交，不重写共享历史。
不删除旧缓存/实例或用户工作。PID/FD 可复用、观察不原子/可漏短暂 socket，
不同端口只证明采样中的差异，不证明 Java 创建点、无害性或危险来源。

## 偏差与剩余风险

暂无范围偏差；一次实际诊断已完成有限关联，未证明正常生命周期。CT189
readiness/正常停机及真实身份/治理/current、合法 A/B、C3 整体继续开放，
旧缺失预选端口与 FD 不回填。

## 当前实际结果

执行前两路独立复核通过，紧邻调用的已审字节核对及一次性记录生效；仅启动
一个新私有实例，未重试。3 项定向新测、普通/优化模式下 6 项调用器漂移反例
通过；原 45 项控制器证据按未变范围复用。

同次预选 P=55206，32 个 startup 样本中仅最后一项有 owned 行：PID=PGID=29392、
FD=183、127.0.0.1:55240。其观察窗口为启动后 19.381790–19.482509s；全机
可见 P 查询为空。控制器严格拒绝，未进入 discovery/ready，native passed=false；
控制器含清理共 22.641s，整体调用 26.098s。TERM 后需 KILL、exit=-9，不能记
正常停机。实际组空、P/Q 无可见监听且可重绑，新 JDK 459 文件/550 条目与原
归档字节和过滤后模式一致，原工具/三包/旧记录与保护集后验通过。

两位独立复核者按先验核实际结果，各 P1/P2/P3 与 blocker/major/minor 均 0/0/0，
无必要 finding。接受只限同次关联诊断，详见[诊断](contract_foundation/PROVIDER_CORRELATION_DIAGNOSTIC.md)
与[验证](contract_foundation/CT192_REVIEW.md)。本次调用已消耗；后继需独立定位
额外监听的创建来源，再决定运行配置或新观察机制，不以本片再次启动补证。
