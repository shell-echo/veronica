# 固定历史 registry 输入的薄 Adapter

[bottle认证闭合判断](../sigstore_probe/BOTTLE_AUTH_CLOSURE.md)明确当前
gh/root/current/OS仍无独立已准入起点，不由workflow/API成功状态准入
密码/SDK；38旧项复用、5密码/完整初始化未跑，代码/锁/守卫不改。

[erofs Mac供给与运行前置](../sigstore_probe/EROFS_MAC_SUPPLY_PREFLIGHT.md)
核固定reader/依赖及minos取舍；独立信任/OS资源未闭，原代码/锁/共享
守卫不改，38旧项复用，5密码/完整SDK及候选安装执行继续关闭。

[实际guest源码与静态reader前置](../sigstore_probe/DOCKER_GUEST_SOURCE_READER.md)
新增kernel字面/Ubuntu标签反证及EROFS指纹，成熟reader未准入；本工具
代码/锁/守卫不改，38旧项复用，5密码/完整SDK及候选安装执行关闭。

[Docker完整制品与guest静态清单](../sigstore_probe/DOCKER_DESKTOP_COMPLETE_ARTIFACT.md)
补齐整件SHA和内外Apple认证；完整guest图、源码/维护和实际target/OS
资源仍未闭。本工具代码/锁/SDK守卫不改，38旧项复用，5密码/完整
初始化及安装执行/VM/SDK与五false关闭。

[Docker完整制品取证停点](../sigstore_probe/DOCKER_DESKTOP_ARTIFACT.md)保留
96MiB可复用完整范围；完整DMG/Apple/guest绑定未进入，本工具代码/锁/
守卫不改，38旧项复用，5密码/完整SDK及安装执行保持关闭。

[Docker修复版/guest与专用目标前置](../sigstore_probe/DOCKER_DESKTOP_FIXED_SUPPLY.md)
固定4.98.0候选并细化OS/资源实际验收；完整供给/目标未闭，代码/锁/
SDK关闭守卫不改，38旧项复用，5密码/完整初始化未跑。

[VM/container入口前置](../sigstore_probe/VM_CONTAINER_SUPPLY_PREFLIGHT.md)
仅补静态供给/维护/独立信任与目标声明；不执行Docker/daemon或本工具
SDK阶段。代码/原锁/共享关闭守卫不变，38既有检查复用，5密码测试未跑。

[OS与资源前置核定](../sigstore_probe/NPM_REGISTRY_OS_PREFLIGHT.md)补
loader阶段的精确PID诊断与一次cache读/map假设对照；仍未取得启动/
OS负例或总内存硬界。本工具代码/锁/原环境和共享关闭守卫未改，
5合成密码测试与完整初始化继续关闭，旧38项策略证据复用。

库入口prepare_fixed只做严格准备；verify_fixed绑定成熟SSlibKey公共API，
没有真实文件CLI或current开关。文件存在不代表执行获准。
[本片计划](../../plans/CT259_NPM_REGISTRY_ADAPTER.md)与
[核定](../sigstore_probe/NPM_REGISTRY_ADAPTER.md)限定范围。

唯一生产输入是inputs.lock的openpgp6.3.2旧metadata和独立TUF keys快照，
按size/SHA严格锁定；参考时点2026-11-05T10:08:13.631920Z，拒current模式。
prepare_fixed接收bytes，不读取tarball、网络或自动寻找key。
backend.py只用公开SSlibKey/Signature，不自编ECDSA/ASN.1；SDK延迟到
所有准备守卫成功后才导入。from_dict使用新dict，None/异常按成熟API处理。
测试用private profile/独立字面消息，不在生产入口加放宽flag或测试钥。

当前38项stdlib策略测试通过，真实旧输入准备通过，均未导入SDK；
5项合成真实密码测试尚未执行。OS探针三次启动均SIGABRT/无marker，
隔离/完整新用途初始化未建立，不能无sandbox回退。真实registry、SDK
新用途及候选安装执行仍关闭，五false保持。

在仓库根，policy阶段可用原已准入CPython的纯标准库运行：

```sh
/usr/bin/python3 -I -S -B tools/registry_probe/run_tests.py --phase policy
```

它以原专用Python -S/-I/-B、新prefix及最小env运行本工具测试，无SDK导入，
不声称OS confinement。结果留在本片自有checks的新独占目录。

本片共享require_execution_admission守卫无条件拒绝SDK执行：runner、
显式--crypto fixture、公共verify_fixed及backend初始化都在SDK导入前停止，
无CLI/env解锁；prepare_fixed仍可只做stdlib准备。守卫是可信仓库代码的
流程停点，不是防篡改的Python/OS边界。后继须新计划/OS与独立审查后
修改代码，不能把本片双审或合成收据当执行许可。
sdk阶段待准入代码只处理synthetic fixture，不接收实际metadata路径；它先用同一个deny-default
sandbox运行stdlib负例，只有完整六个布尔检查通过，才可能启动带SDK的
合成测试；启动失败/缺marker/超时/错结果即exit78且SDK不启动。
本片已到三次限额，未执行该阶段，不把旧诊断收据当下次运行许可。

sandbox.sb只列目标Python/runtime/venv/本工具/显式fixture、原六包版本锁
单一literal与系统依赖的
读取，拒网络、fork/其它exec和写入；这些目前是未通过的策略意图。
锁文件literal为静态修正，未重新运行OS profile。组长退出后父控仍检查
并TERM/KILL自有process group，只有组和组长都结束才报ended；对应
纯stdlib模拟测试不等OS证明。父控CPU15秒/墙钟45秒/清理5秒、输出各64KiB及512MiB RSS采样阈值，
采样不是内核硬内存界。-I/-B与新prefix包含完整public signer初始化，
不通过私有import绕开日志、GNUPG读取或Ed25519表预计算。
不改旧六包环境、原锁/许可/seed、系统/TLS/代理/凭据或共享缓存。
