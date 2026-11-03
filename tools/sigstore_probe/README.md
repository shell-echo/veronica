# 单一 Sigstore 候选的静态采集表

本目录没有installer、验证器或运行入口。[采集表](requirements.lock)是JSON，
不是pip输入、Application lock或执行授权；当前以固定原publisher图为seed，
显式替换DNS单叶并核实际wheel。[计划](../../plans/CT231_DNS_LEAF_REMEDIATION.md)与
[核定](../../plans/contract_foundation/SIGSTORE_WHEEL_SUPPLY.md)界定范围。

目标为sigstore4.5.1、CPython3.13.16 traditional GIL、Darwin arm64。
29个wheel/37条适用运行边，显式保留pydantic[email]及其email-validator/
dnspython；不含开发组，不采用原install清单的4.5.0，不执行pip/uv或build。
dnspython由seed的2.8.0换为2.9.1，其余28wheel/运行边不变；实际consumer
允许>=2.0.0，当前未启用DNS extras且无新增必需依赖。2.9.0实际wheel缺
许可文件被拒，2.9.1保原ISC全文；不是publisher新发行的uv.lock或fresh
resolution，未证明SDK运行兼容。
root在原uv.lock中是editable源码，本表另用已锁PyPI4.5.1 wheel，并核原
依赖声明；不能将editable节点当已认证二进制来源。

全部实际大小/SHA、METADATA/RECORD和许可成员已核；四个原生payload以
系统otool静态见ARM64/系统动态库，未加载或运行。原生SBOM仅是声明，尚有
通告匹配、许可总闭包及来源认证缺口，不构成ABI功能/运行可达性或安全通过。
`admission`中的安装、验证器执行、完整许可、安全及独立发布认证均为false。
无需安装本候选即可读取表和文档；不得手改布尔或删依赖来获得准入。

[许可库存](THIRD_PARTY_LICENSES.md)保存原wheel的38个许可/通知成员；相同
原文按SHA引用既有TUF工具文本，未重复复制。表中`text_reference`的本地
fragment以该库存页为基址；跨文件引用仍须保留全部原文。未来安装/分发前
还须补全原生依赖的通知/条件，不由主包LICENSE代替。

只复用既有解释器标准库作静态读取，未恢复新runtime/venv，未导入候选或
其依赖。现有TUF/Contract工具锁、环境和用途保持；此表不是它们的升级。
下载/临时源码/wheel/native证据留在受限忽略目录，不以Git传输执行制品。
升级/修复须新独立计划、原始预期、全图/制品/安全差异和必要双审；若退出
候选，保留核定及未关闭原因，不清理用户或无关旧环境。
