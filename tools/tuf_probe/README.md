# 单一 artifact key 的 Repository TUF 探针

本工具只调用锁定的Python TUF公开Updater验证Sigstore `artifact.pub`；不是
Application依赖锁、Veronica来源provider或领域授权入口。范围和执行前置见
[CT226计划](../../plans/CT226_TUF_ARTIFACT_KEY_VERIFICATION.md)与[核定报告](../../plans/contract_foundation/TUF_ARTIFACT_KEY_VERIFICATION.md)。

新六wheel须先完成实际字节/完整RECORD、原许可/NOTICE、安全与精确执行前
双审。完成前只允许标准库读取和`setup.py --inspect-only`，不能导入新库或
运行安装后探针/测试。setup复用`../contract/setup.py`，不改原环境、无resolver/
构建钩子；原锁runtime/installer制品须仍在原artifacts目录并满足原摘要。
恢复只写本目录被忽略的artifacts/runtime及.venv，不覆盖已有实例。

执行前置关闭后，使用清空环境、`-I -B`及本工具专用venv；只传PATH/LC_ALL/
LANG/自有TMPDIR。若使用既有credential-free `127.0.0.1:7890`代理，显式传该
固定地址；直连则显式禁用代理，不能继承任意proxy/CA/credential变量。不关闭
TLS校验。macOS自动加入的`__CF_USER_TEXT_ENCODING`只接受当前UID与三段
十六进制值；其余未知变量仍拒绝。TMPDIR及私有工作目录必须在`.checks/ct226-20261103/`下，后者须为
尚不存在的新子目录；拒绝其它任务子树。探针限制120秒
墙钟、socket10秒、根轮换32、delegation8及各元数据长度，不重用用户缓存。

静态恢复检查使用宿主标准库Python：

```sh
env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/python3 -I -S -B tools/tuf_probe/setup.py --inspect-only
```

执行前审查通过后才能去掉`--inspect-only`恢复工具，并在相同隔离条件下用
`.venv/bin/python -I -B`运行`tests/test_probe.py`与`probe.py --work-dir <新checks子目录>`。
测试仓库、密钥及签名全为本地合成数据，不供真实来源；真实服务采用当前
UTC和固定官方HTTPS引导seed，必须验证到未过期最终根再核元数据/目标。

seed root 10的原始来源取舍、首次仪式链未证与其过期事实需保留；允许旧
bootstrap按规范更新不等于忽略最终expiry。目标须同时满足已签元数据和
独立177-byte/SHA预期。失败抛错并保留自有缓存供检查，不能fallback旧key、
回拨时钟或skip校验。成功也只证明所选bootstrap下该目标的时间点关系，
不证明trusted_root.json、完整发布信任、Cosign许可/安全或其执行准入。

wheel/runtime/venv保留原许可文件，不进入Git。声明native superset的[伴随许可原文](THIRD_PARTY_LICENSES.md)由锁固定大小/SHA，
setup先核再复制到专用venv，保留原版权/Unicode/LLVM/CC0及文件例外。
失败恢复实例只保留现场，不能当可用环境。升级任何包、父bootstrap输入或seed须重新核定；退出时只
清理本工具自有忽略目录，保留报告/锁/原始seed及无关用户工作。
