# CT230 单一 Sigstore 候选的目标 wheel 供给核定

## 状态、Scope 与输入

`accepted / sigstore-wheel-supply-static-subset`。已核三棵树、当前状态与
上游输入；精确baseline只在执行上下文锁定。主会话负责关键选择、实际
采集/核对及整合，独立topic写入，双reviewer独立只读。

输入为[CT229比较与前置](contract_foundation/SIGSTORE_VERIFIER_COMPARISON.md)、
[原工具供给边界](contract_foundation/TOOLCHAIN_ADMISSION.md)、
[既有TUF工具](../tools/tuf_probe/README.md)与
[r34完整C1输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。本片为Repository
软件供给，不改变领域source/current、Blueprint或Contract权威。

目标固定sigstore4.5.1、CPython3.13.16 traditional GIL、Darwin arm64。比较
新增pip/uv解析与复用publisher已解析图：本地venv明确不含pip；原版本
install/requirements.in和.txt仍锁4.5.0，禁止改版本后冒充4.5.1闭包。
选固定原源uv.lock的4.5.1运行依赖图作**候选清单输入**，不运行resolver，
不声称重新解析或最新解。只选择该目标实际适用边/extra及wheel；未知marker/
分支、不可满足的真实METADATA或无匹配wheel则停止相应闭包结论，不自造通用
PEP508/版本解析器，不引入source build/开发依赖或任意额外包。

所选切片交付目标候选采集表：逐wheel独立PyPI/原lock URL、size/SHA、实际
METADATA/RECORD、依赖边与marker决定、许可/notice、原生payload和安全来源
观察。核独立发布认证的可读材料/缺口，未完成的认证不可由HTTPS/hash代替。
原wheel只作为隔离数据；完整供给核查不意味着安装或验证器执行准入。

## Non-goals、所有权与白名单

主会话唯一tracked writer，以下10路径：

- `STATUS.md`
- `plans/README.md`
- `plans/CT230_SIGSTORE_WHEEL_SUPPLY.md`
- `plans/contract_foundation/SIGSTORE_WHEEL_SUPPLY.md`
- `plans/contract_foundation/CT230_REVIEW.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `tools/sigstore_probe/README.md`
- `tools/sigstore_probe/requirements.lock`
- `tools/sigstore_probe/THIRD_PARTY_LICENSES.md`

临时调查/下载只在本片`.checks/ct230-20261103/`，不覆盖旧文件或venv。
仅读官方来源、JSON/TOML/ZIP/文本，允许已按原归档核过字节的CPython以
`-I -S -B`运行标准库；不加载site或候选包。可复用Repository静态wheel检查，
宿主原`/usr/bin/python3 -I -S -B`亦只作同类有界下载/ZIP核查，不从宿主
版本推断目标marker；目标始终显式3.13.16/CPython/Darwin arm64。仅显式
直连或既有无凭据127.0.0.1:7890代理、默认TLS，不读取任意凭据/代理设置。
标准库传输超时时可改用现有`/usr/bin/curl`只读取同一精确公开URL：禁读
curlrc/继承环境、禁重定向、仅HTTPS、保TLS验证与大小/墙钟上界；不安装新工具。
既有系统otool可只读隔离原生payload的Mach-O header/动态依赖，不加载库。
不调用setup安装、installer、ensurepip、pip/uv/Go/新SDK/Cosign/OpenBao/
PoC/help/version/server/KV。不给新制品执行位，不加载原生库或运行构建hook。
不修改原锁/八资产/根/signers/准入false、上游/机器/C1/32CSV或旧证据。
不作验证器Adapter、通用resolver/密码验证器或多套运行实现。

## 验证、独立审查与停止条件

原uv.lock及相关输入核固定源blob；只投影已解析图，并逐实际METADATA核对
适用直接/传递要求与选定版本，明确marker/extras及不适用边。原scope不等
发布认证；原native wheel需单列许可证/通知/动态依赖观察，未证不准入。
下载默认TLS、无凭据显式网络、限时限长，先核原预期再只读ZIP；保唯一成员、
路径/类型/解压上界、全RECORD hash/size、dist-info身份与原许可。缺包、
hash不符、错误目标/版本/extra/来源或未核表达式必须能被核查拒绝，不用
仅“下载成功”证明闭包。安全查询区分主包、全选版本、原生内含与实际可达性；
零返回/数据库缺项不是安全通过。升级、退出及余项必须明确，不回填未知。

至少核白名单/实际路径/UTF8-LF/本地链接/protected与git diff/show --check。
以原publisher输入、实际wheel metadata/许可和原安全主源作独立预期；不以
本次生成表自行证明正确。静态数据无运行消费者，不写镜像实现的产品测试。
旧50+50/4按两树各33输入及依赖配置未变复用，不重跑无关suite。
未参与设计实施的两reviewer先列正常/边界/失败预期，再审精确candidate；
沿用实际模型元数据不可见的已确认限制，无子代理/共享写入；最多两轮集中返修。

版本/范围/方法实变先更新计划；真实闭包/许可/认证/安全语义未知则停止相应
安装/执行及安全通过结论，可交付有界缺口核定。必要finding未闭不收口。
Rollback用新提交，不重写共享历史、不清用户/旧数据或覆盖旧环境。
沿用提交/push/PR授权；核精确head、实际远端、干净0/0，新head自动审查
空值/服务失败不计通过。PR按当前协作规则待人工合并，不改保护/额度或启用自动合并。
一轮修复纠正仅扫dist-info造成的vendor许可遗漏，无范围或权限扩大。

## 当前验证与独立审查

有限静态交付已提交，精确实质双审各0/0/0。29实际wheel/1342RECORD/
37适用边、4原生payload/38许可成员35原文已核；10路径/1104本地链接/
2576保护/32CSV与Git检查通过，6静态清单反例拒绝。旧两树各50及4负例仅
按各33未变输入复用，未重跑suite；未进行SDK/真实验证器或隔离测试。
原wheel、源/安全快照和准入false保持；最终管理组合按已审字节复用。
新head自动审查及实际推送同步按Git/PR现场另核，不提前记通过；accepted
只支持Repository静态供给核定，不关闭已知安全、完整许可、认证或领域义务。
