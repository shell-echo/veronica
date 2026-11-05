# Go独立验签与模块声明输入审查

实质独立双审均P1/P2/P3=0/0/0。审查者未参与设计/实施，先按用户原需求、固定Go/
候选原源及兼容/信任政策列正常、边界、失败预期，再审精确candidate。
Git/会话/发布记录仅在执行上下文，不定义Veronica权威。

正常核原Go archive/.asc/公钥未漂移且仅复用；PGPy固定原tag/API源码/
条款、tools固定commit→root→go.mod及.mod/.info一致、九GET/七直接
声明与原go.sum、旧Go archive两份modload原源。没有Go、SDK、GPG、
PGPy、OpenPGP解析、密码或图解析执行，不把静态检查当运行通过。

边界核imghdr在3.13移除与原顶层import；self_verified提前OK、局部
expiry/列举revocation置位与未完成管理检查，拒绝把裸verify成功当
独立根/子钥/current成立；无shim/fork/runtime回退。sqv/GnuPG/gpgv
保留各自前置，不借候选Go自证或从.asc issuer选择根。

图边界核x/mod固定伪版本、tools0.44与较低回引、go1.13/1.18/1.25
不同声明，direct/indirect/注释与真实pruned graph、main module及
包加载区分；readonly缺go.sum分支。失败/停止须覆盖任意换版/来源/
返回module不符、未知当前性/兼容/自签/撤销、图未解析或依赖未供给；
不弱化校验、静默补包/删require或运行探针。

至少十一文档Git/格式/路径/链接、原件大小/SHA/0400、原生Git内容
关系/字段一致、静态AST和原源断言、七保护资产/五false、精确独立
双审。旧CT249原对象、CT248代码/四输入/收据与33+33未变才复用
此前24与50+50/四拒绝，不重跑旧suite/native/密码。必要finding未
关闭不收口；有限accepted不开放安装执行或提高平台成熟度。

十一文档1209本地链接、26原件242390 bytes/0400、两原commit内容
哈希/三tree/八选读blob关系和九GET收据核对通过，七保护资产及
五false保持。旧签名材料/CT249原件、CT248代码/四输入/收据与
current/export各33输入未变；此前24及50+50/四拒绝仅按原范围复用。
