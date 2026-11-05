# 三个固定软件目标的 Repository TUF 探针

本工具只调用锁定Python TUF公开Updater核验Sigstore `artifact.pub`或
`trusted_root.json`或`registry.npmjs.org/keys.json`，必须用`--target`显式选择，不能换成任意路径/目标。
npm第三目标/委派与当前执行边界见[CT257计划](../../plans/CT257_NPM_TUF_KEYS.md)及
[核定](../sigstore_probe/NPM_TUF_KEYS.md)，执行前双审均0/0/0，实际读取成功；执行后双审各0/0/0。
两个旧目标原范围见[CT227计划](../../plans/CT227_TRUSTED_ROOT_TUF_VERIFICATION.md)与
[核定](../../plans/contract_foundation/TRUSTED_ROOT_TUF_VERIFICATION.md)；旧公钥时间点
结果见[CT226](../../plans/contract_foundation/TUF_ARTIFACT_KEY_VERIFICATION.md)。
不是Application依赖、Veronica来源provider或授权入口。JSON目标只作opaque
字节，不解析为已准入CA/Rekor/CT key；目标通过不等内含key用途/撤销验证、
完整发布/TLog/SCT/keyless、Cosign许可安全或执行准入。

原六wheel及CPython3.13.16/installer的供给、许可/NOTICE、安全与受控恢复
审查沿用已记录范围。原制品、安装payload/运行时及伴随许可的有效未漂移证据按未受影响范围复用，
相关变化/失败信号出现才补查；本次不重装、不全量重哈希。
不新增包/解析器/构建hook；setup复用`../contract/setup.py`且拒绝覆盖已有
runtime/venv。只需静态检查时，可用宿主标准库：

```sh
env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/python3 -I -S -B tools/tuf_probe/setup.py --inspect-only
```

依赖或原bootstrap/seed漂移先停止并重新核定。新公网执行脚本必须精确双审
关闭finding后再使用；本地合成fixture可先用既已审SDK验证，不供真实来源。
当前执行仅使用`.venv/bin/python -I -B`、清空环境及CT257专属TMPDIR。固定
PATH=/usr/bin:/bin、LC_ALL=C、LANG=C；显式no_proxy=*直连，或仅显式既有无
凭据https_proxy=http://127.0.0.1:7890。拒绝未知proxy/CA/credential环境；
macOS自动CF编码只接受当前UID与三段十六进制。不关闭TLS校验。

TMPDIR及新cache须在`.checks/ct257-20261105/`下，cache必须尚不存在，拒绝
其它任务子树/覆盖；旧CT226/CT227缓存保留只读。本任务先建独占0700 tmp和空pycache目录，
实际执行指定-X pycache_prefix避免读取旧bytecode；以下路径以仓库根为cwd。受控环境下使用：

```sh
tools/tuf_probe/.venv/bin/python -I -B -X pycache_prefix=plans/contract_foundation/.checks/ct257-20261105/pycache tools/tuf_probe/tests/test_probe.py
tools/tuf_probe/.venv/bin/python -I -B -X pycache_prefix=plans/contract_foundation/.checks/ct257-20261105/pycache tools/tuf_probe/probe.py --target registry.npmjs.org/keys.json --work-dir plans/contract_foundation/.checks/ct257-20261105/new-live-cache
```

保留120秒墙钟、10秒socket、32根轮换、8delegations及metadata字节界限。
显式官方HTTPS root10 bootstrap与首次仪式链未证假设保持；过期seed只可
按规范更新，最终根/后续metadata必须在实际UTC更新时有效。所选目标必须
满足已签metadata和锁中该名称对应的独立size/SHA，再核实际下载原字节。
不从当次metadata/下载反选预期，不复用旧成功冒称本次当前，不把不同目标在
不同时刻的结果当整树联合观察。失败抛错保留自有现场，无fallback/skip/
回拨时钟或领域授权。升级/退出先核独立计划，不触碰无关用户工作/旧证据。

wheel/runtime/venv保留原许可文件。声明native superset的[伴随许可](THIRD_PARTY_LICENSES.md)
由锁固定大小/SHA，setup核后复制到venv，保留原版权、Unicode/LLVM/CC0例外。
该库存不等精确编入或完整分发权利；退出仅清理本工具自有忽略目录，保留
锁、seed、许可和当前报告；失败恢复实例不能当可用环境。
