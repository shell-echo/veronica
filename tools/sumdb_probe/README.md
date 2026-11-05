# 固定模块的 h1 与 checkpoint 观察

[后继完整sumdb客户端前置](../sigstore_probe/SUMDB_CLIENT_PREFLIGHT.md)
核单一成熟Client的精确供给/回调和两seed输入映射；Go尚未准入，
实际包含/一致性未执行。本目录有限Hash1/Ed25519用途不扩大成完整
日志客户端，不新增运行入口或依赖。

本目录只供 [CT248](../../plans/CT248_SNAPPY_H1_CHECKPOINT.md) 的受限
Repository 诊断。有限归一化适配只处理已锁 Snappy v1.0.0 ZIP/mod；
成熟 SHA256 生成转录，现有 cryptography50.0.2 公开 Ed25519 API 验证
两个 checkpoint。不是通用 sumdb 客户端，不实现密码或 Merkle 算法。

成熟 Go dirhash/sumdb 客户端优先，但 Go 执行未准入；其它完整客户端
需新增运行栈。该 bootstrap 安全缺口支持此有限例外，未来已准入 Go
客户端可替换它。适配依据固定 Go1.27.3 的 Hash1/HashZip/goModSum、
Note 格式及对应 x/mod 原测试，输入和取舍见[范围报告](../sigstore_probe/SNAPPY_H1_CHECKPOINT.md)。

转录按 UTF8 文件名字节排序，每行是内容 SHA256 小写 hex、两个 ASCII
空格、完整 ZIP 成员名及 LF；mod 只用名称 `go.mod`。再对转录做 SHA256
和标准 base64，前缀 h1:。raw ZIP SHA 与 h1 不同；压缩/时间不参与 h1。
仅此固定 ASCII 成员集合适用；拒绝 CR/LF/重复名称是更窄的读取政策。
原 ZIP 模式/CRC/路径证据复用，顶层始终核 raw SHA，不接受重压缩替代原件。

根在请求外固定为 Go 原 key.go 的 sum.golang.org key。只接受单一
选定签名和规范化树文本，签名覆盖正文结尾 LF。旧 lookup 中记录和
checkpoint 彼此分离：有效签名不证明前面的 record 包含于该树。
树大小有序只作输入守卫，不等一致性。无签名时点/current/发行委任结论。

执行前须对精确 candidate 独立双审，核同六 wheel/281 安装文件/
RECORD/NOTICE/父 runtime 输入、无新启动 hook；仅标准库
`--inspect-backend` 不导入外部包。然后才允许已准入 CPython3.13.16
以 `-I -S -B`、显式允许环境及自有 TMPDIR，核过 site 后导入公开
Ed25519PublicKey.from_public_bytes/verify。既有 TUF 用途不自动授权
本用途；不运行 setup、TUF Updater、签名/私钥或候选软件。

父进程限制工作等待60秒、TERM/KILL各5秒并确认回收；子 CPU30秒、
单文件2MiB、core0。代码无网络调用；这是受限调用，不是 OS 网络或
子进程隔离。输入只读且限 `.checks` 内非链接文件，ZIP8MiB/mod4KiB/
两 note64KiB；输出必须新建于自有 `.checks` 子树，不覆盖旧目录。
测试与真实观察仅按计划使用，不提供无前置的一键安装/执行入口。

测试预期来自原 Hash1/HashZip abc/xyz 转录、goModSum 名称、公开原
checkpoint 与 RFC8032§7.1 验证向量，不用本程序输出或新私钥造预期。
结果中 record_authenticated/inclusion/consistency/current/publisher/
Go_or_Snappy_execution_admitted 始终 false。Go/gh/编译器/Snappy 安装、
运行、构建及解码继续关闭，现有五项全局准入不变。

父进程与CLI子进程读取后分别核固定lookup365 bytes与latest188 bytes
的原件SHA256；CLI只处理这两份精确note，实际结果绑定所读原件SHA。
下层record替换反例只证明签名不认证记录，不扩大CLI可接受输入。

运行前由现有系统/usr/bin/python3父进程以标准库逐一比对既有固定
CPython原archive与现安装1643非pyc普通文件/9原链接、mode和venv解释器/
配置；不执行待核runtime来证明其自身。复用原固定archive/旧安装许可，
此次仅补当前漂移核查，不重取重装。旧生成pyc保留但不信任；子启动
加-X pycache_prefix指向自有空目录，-B阻写入，避开旧cache读取。

原archive还含3个encodings pyc；现有三份不同于原archive，来源不作断言，属于未信任
cache，另有79个生成pyc。保留这些共享已有文件而不消费它们，不对
其内容声明未漂移；新-X前缀使包括启动encodings在内的缓存读取转向
自有空树，-B禁写。前置核对针对所有可消费的原源码/native/数据与链接/
配置，不用版本/路径或子进程自证替代外部原件比较。该边界须执行前
独立复核；不能确保空前缀/原执行文件同字节时停新用途。

缓存重定向行为依据[CPython sys.pycache_prefix](https://docs.python.org/3.13/library/sys.html#sys.pycache_prefix)；
原3.13.16标准库缓存路径实现随固定runtime字节核对，不提升runtime准入用途。
