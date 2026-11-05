# 固定 Snappy h1、日志签名与发行认证边界

[完整模块供给](SNAPPY_MODULE_SUPPLY.md)保持唯一 v1.0.0：Git 修订
43d5d4cd4e0e3390b0b645d5c3ef1187642403d8，ZIP79,639 bytes/
d712fef567e361d17e879f80ea53ebfdf529185a6bc74a2aa1996133ddd0a930，
mod32 bytes/f56debc9765b8492979fefa31209b67c9627d90e2469c6159c940daf6d249905。
所有目标安装、Go/编译器/Snappy 执行、构建和解码继续关闭，五false。
本报告不提供 Veronica source/current/授权，不补原 builder 证据。

## 规范输入与有限适配

规则来自 Go1.27.3 原修订2aae1000ea1d4b28923b96db28acf4e3b99d6aff 的
[dirhash/hash.go](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/src/cmd/vendor/golang.org/x/mod/sumdb/dirhash/hash.go)、
[goModSum](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/src/cmd/go/internal/modfetch/fetch.go)、
[note.go](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/src/cmd/vendor/golang.org/x/mod/sumdb/note/note.go)和
[key.go](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/src/cmd/go/internal/modfetch/key.go)。
其 vendored x/mod 为 v0.36.1-0.20260813213634-8569e2639ca1，
对应[原测试](https://github.com/golang/mod/blob/8569e2639ca10cf2c77d73ec4eb87a6b8e15ed69/sumdb/dirhash/hash_test.go)
取自完整修订8569e2639ca10cf2c77d73ec4eb87a6b8e15ed69；原 BSD LICENSE
随原资料保留。Go 原源只读，不安装或执行；适配独立按规则写成，
不是复制整套 Go 客户端。公开验证向量取自
[RFC8032§7.1](https://datatracker.ietf.org/doc/html/rfc8032#section-7.1)，
只用公开 key/signature/message，不生成私钥或签名。

[薄适配](../sumdb_probe/README.md)按名字 UTF8 字节排序，以每个内容的
SHA256 hex、两个空格、完整成员名、LF 形成转录，再求 SHA256/base64。
mod 转录只用 go.mod 名称。仅固定ZIP23成员/212025实际展开字节适用。
成熟 Go dirhash/sumdb 是优先替换入口，但 Go 执行未准入；未有其它已
准入完整客户端。此有限例外只跨两个归一化输入，不自制密码/Merkle。

## key、checkpoint 与新用途前置

预先由候选外 Go 原源选择：
`sum.golang.org+033de0ae+Ac4zctda0e5eza+HJyk9SxEdh+s3Ux18htTTAD8OuAn8`。
名称/keyhash/算法/公钥固定，不从响应反选根。keyhash 为 name+LF+
算法及公钥字节 SHA256 的前四字节，Note 签名含四字节 keyhash 与
64字节 Ed25519 签名。只接受单一选定签名；签名文本含结尾 LF。
官方 HTTPS 默认 key 选择仍有 bootstrap/轮换假设，不证明根仪式或
当前未撤销。固定
[cryptography50.0.2公开API](https://github.com/pyca/cryptography/blob/50.0.2/docs/hazmat/primitives/asymmetric/ed25519.rst)
负责密码原语，无自制 Ed25519。

新的公开 API 用途须独立执行前双审。静态核现有同字节六 wheel、
281 安装文件、RECORD、伴随 NOTICE 与父 CPython 输入后才能导入；
现有系统Python父进程另核runtime全部1643非pyc文件与9原链接/
venv配置，子启动强制空pycache前缀避开三份不同于原archive的pyc
及79个旧生成cache；不信任/删除共享旧cache。
不借 TUF 两 target 的原授权直接运行、不安装/恢复/升级，不执行
Updater。六包版本/来源/许可/安全审查只按既有固定字节与受限环境复用；
既有 Rust/OpenSSL 权利清单仍是保守声明 superset，非完整生产安全。
CPython3.13.16/-I/-S/-B、显式允许环境/自有目录、资源和回收限制见
[独立计划](../../plans/CT248_SNAPPY_H1_CHECKPOINT.md)。调用本身无网络，
不冒称 OS 网络或子进程隔离；TUF/目标的其它用途不获扩大。

旧 lookup 原件365 bytes/SHA256
b41f07b132957d13bea0899ff53de81acb464156eb5bae794b3303e1609cbe04，
record35106684，携带 tree70777543/root
jMjGyAq6LyXWVT5RA66IlqIfJp3GKVuWm4B+NIEshB0=。
一次[latest](https://sum.golang.org/latest)观察为188 bytes/SHA256
f5ff235d76c33447ad992e583abffd556707f72857b606fb344b6e26a1348677，
tree70782496/root T9S+/ka4/fO/xrzuBcK/0fokoSn0UauzrpwJQfKxTZo=。
HTTP 取回成功只证明当次资料取得，不证明签名/新鲜度/current。

执行前独立双审均P1/P2/P3=0/0/0后，受限父进程启动的24项定向
测试全部通过；正常向量、签名/文本篡改、输入/后端/运行时漂移、空
cache前缀、路径/超限和旧输出拒绝按原预期验证。实际观察如下：

| 固定输入 | 计算或验证结果 |
|---|---|
| ZIP h1 | h1:Oy607GVXHs7RtbggtPBnr2RmDArIsAefDwvrdWvRhGs= |
| mod h1 | h1:/XxbfmMg8lxefKM7IXC3fBNl/7bRcc72aCRzEWrmP2Q= |
| lookup checkpoint / tree70777543 | 预选固定默认key下Ed25519签名通过 |
| latest checkpoint / tree70782496 | 同一预选key下Ed25519签名通过 |

两h1与原lookup声明一致，但记录仍未认证。替换record号而保留同一
有效checkpoint的反例通过：下层仍只报告树签名，所有认证字段false；
CLI对该替换原件在Crypto/输出前拒绝。两个签名不覆盖记录包含性、
树间一致性、时间或发行委任。record/count有序只是守卫，所有
record_authenticated/inclusion/consistency/publisher/current/目标执行
准入保持false。两个真实子进程exit0、无超时且已回收，无Go/编译器/
Snappy/候选verifier/TUF Updater执行，无安装/环境恢复或私钥生成。
执行后实质独立双审均P1/P2/P3=0/0/0；有限结果不提升模块或平台成熟度。

## 独立发行认证的实际覆盖

[固定 tag](https://api.github.com/repos/golang/snappy/git/ref/tags/v1.0.0)
为轻量 ref，直接指向既定 commit43d5d4cd4e0e3390b0b645d5c3ef1187642403d8，
没有独立 annotated tag 对象可据此验签。不能推断仓库全无签名。
[该 commit](https://api.github.com/repos/golang/snappy/git/commits/43d5d4cd4e0e3390b0b645d5c3ef1187642403d8)
的 GitHub verification 为 verified=true/reason=valid，并有 PGP 签名/
payload。它是双 parent 的 merge commit，author Nigel Tao、committer
GitHub web-flow；这是服务对该 commit 签名的判断，未做本地 OpenPGP，
不等 v1.0.0 发布委任、module ZIP 签署或可信发布政策。

[release204283082](https://api.github.com/repos/golang/snappy/releases/tags/v1.0.0)
实际存在，author nigeltao、tag_name=v1.0.0、target_commitish=master、
draft=false/prerelease=false/immutable=false、assets=[]。其 created_at
2023-12-25T22:57:46Z，而 published_at/updated_at 为2025-03-07T05:42:29Z，
body 声明 as of March2025 的 latest stable。`.info.Time` 与 published_at
不同；release API 是可变服务元数据，不是附签的发行声明/维护者授权。
空 assets 不证明其它渠道无签名；master 也不替代固定 tag/source。

仍缺候选外可独立验证的 Snappy 本版发布权/签署政策及其绑定，未建立
从允许根到确切 ZIP/tag/release 的发行授权链。sumdb 即使完成记录
包含/一致性，也不自动补 publisher authorization；GitHub verified
和 release 存在也不补该缺口。完整安全/current/许可及 Go 首运行前置
继续阻断目标安装执行。下一独立切片须先核成熟完整 sumdb 客户端的
可用运行前置，或本版独立发行权/认证政策；不得扩自制 Merkle 客户端。
