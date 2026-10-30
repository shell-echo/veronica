# CT190 监听静态来源与启动前预期记录

## 状态与 Scope

`accepted / listener-provenance-recording-subset`。当前真实 provider 仍被严格监听
规则拒绝，来源及被拒端口与预选 HTTP 端口的关系未知。本片只核对原精确发行包
内的有限候选及其官方源码条件，并补齐未来启动前的预期端口、固定 URL 和实际
argv 摘要记录，保证拒绝或未知清理返回也带同次预期。本片不启动实例。

## Non-goals 与适用输入

不执行 Keycloak/JVM/JAR，不扩大监听允许集，不改变原启动参数、目录准入、观察、
GET、deadline 或停止策略，不回填旧实例缺失的预选端口。没有运行调用栈即不把
静态引用或相邻日志认作真实 TCP 原因。不修改 Blueprint/Contract/Application、
机器锁、26 CSV、工具 catalog 或治理供给，不补真实身份/权限/current/A/B。

唯一架构保持完整 accepted r31/C1；本片 Repository tooling 不引入领域事实。
原边界见 [CT189](CT189_PROVIDER_LIFECYCLE.md)、[生命周期](contract_foundation/PROVIDER_LIFECYCLE.md)
与 [工具准入](contract_foundation/AUTH_PROBE_TOOLCHAIN_ADMISSION.md)。原 catalog 的
Keycloak 26.8.1/Temurin 21.0.13+9 只提供原字节来源；本片只读 ZIP/JAR，不执行
或引入新包。官方固定版本源码仅作技术实现参考，不成为 Veronica 权威。

## 选择与验收

先比对原包 class/service/POM/manifest 与官方固定版本的条件分支；不引入 JVM
分析器或以新运行试错代替静态证据。原 ps/lsof 只有进程/socket 采样，不能给出
Java 创建栈。有限报告分别列出已证、候选和未知，保留后继恢复所需证据。

预期从调用前选定的整数端口独立计算：固定 IPv4 loopback、master discovery/
issuer/token 路径及唯一允许 listener。对实际传入 Popen 的 argv 进行确定性摘要；
不记录 argv 明文、环境或秘密，不把摘要当认证。使用标准库独占创建私有记录，
关闭文件成功后才检查端口并启动；已有记录/符号链接、写入失败或非法端口均不
启动、不覆盖。端口占用仍保留预期，拒绝样本及未知清理结果关联同次预期。

## 所有权和路径

主会话为唯一 writer，负责原输入核对、设计、实现、整合与验收。两位未参与
设计/实现者只读：先从原要求列正常/边界/失败场景，再检查精确提交及断言。
静态 DBus 子问题只读取证者不评审自身成果；不递归委派。

9 个 writer 路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/
PROVIDER_LISTENER_PROVENANCE.md、CT190_REVIEW.md、PROVIDER_LIFECYCLE.md；tools/auth_probe/
README.md、provider_lifecycle.py、test_provider_lifecycle.py。忽略的任务记录仅在
plans/contract_foundation/.checks/ct190-20261029/；测试使用其独占临时子目录。
旧实例原记录只读，不改 CT189 的运行/恢复结论。

## 验证、停止与 Rollback

验证独占记录在 Popen 前可读且精确对应调用端口/argv；非法端口、已占端口、
现有文件/符号链接和写入错误均零启动；拒绝监听与未知清理保留预期，记录不
含 argv/环境明文。模拟控制器不执行真实 provider。按实际 diff 复用未变观察、
响应和停机分支的既有 23 项及末次 1 项证据，补测受影响调用路径；不称新跑旧
全量或真实生命周期。检查 git diff --check、路径/编码/本地链接、125/17/56
保护输入、旧原生记录与原三包 hash。原工具/架构消费代码未变，复用原后验。

必要双审未闭、输入/hash 漂移、来源无法支撑结论、发现需新服务/依赖或需修改
监听策略时停止受影响写入，先更新独立范围。旧原生运行返修边界继续生效，
本片不作为重试或重置额度。Rollback 使用显式新提交，不重写共享历史。

## 偏差与剩余风险

暂无范围偏差。历史实例未记录预选端口，不能重建或补造；静态报告可能只能
排除直接路径或列候选，不能证明真实根因。来源定位和记录交付即使通过，也
不证明 provider readiness、正常停机、认证/治理准入或 C3 整体。

## 当前交付

[有限静态来源](contract_foundation/PROVIDER_LISTENER_PROVENANCE.md)明确 DBus 直接
UNIX 路径与 Quarkus/JGroups/H2 条件候选，不把它们归因真实 TCP。启动前记录与
同次结果关联已实现，8 项新模拟+3 项受影响控制器/OS 路径通过，原 23+1 未变
范围复用；原包/保护输入/旧原生记录保持。两路独立审查按先验场景核对，各
P1/P2/P3 与 blocker/major/minor 均 0/0/0，无必要 finding，详见[验证](contract_foundation/CT190_REVIEW.md)。
本片未执行原生服务；CT189 仍 blocked，后继恢复需独立计划和运行前置核查。
