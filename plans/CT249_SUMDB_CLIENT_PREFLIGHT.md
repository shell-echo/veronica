# CT249 成熟 sumdb 客户端的精确供给与执行前置

## Scope、输入、状态和所有权

`accepted / sumdb-client-static-preflight`。主writer独占本片十份文档；
两位未参与实施者只读独立审查精确candidate，必要finding未闭不收口。
输入为[固定h1/checkpoint结果](../tools/sigstore_probe/SNAPPY_H1_CHECKPOINT.md)、
[Go执行前置](../tools/sigstore_probe/GO_BUILD_EXECUTION_PREFLIGHT.md)、
[r34/C1边界](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)与固定Go1.27.3/
x/mod8569e2639ca10cf2c77d73ec4eb87a6b8e15ed69原源及原条款。

比较官方Go命令、官方sumdb.Client/ClientOps、低层tlog公开API与自定义
客户端。选官方完整Client作为后继单候选，核实际公开入口、记录认证/
历史检查顺序、外部回调/同包初始化和精确module供给；不以搜索未命中
推断不存在其它实现。Go执行尚未准入，后继调用仍须独立信任和运行
前置；不能用待验证Go自行证明Go，亦不扩大薄适配或自制Merkle算法。

保持已锁x/mod版本v0.36.1-0.20260813213634-8569e2639ca1，完整模块
供给按固定Git树/原go.mod/LICENSE核，不跟随latest或更新Go。原
go.mod声明go1.25.0及x/tools v0.44.0；实际import闭包与模块图分开核，
不因所选源未直接import x/tools就声称解析器离线闭包完整。

## Non-goals和写入边界

不安装/执行Go、gh、编译器、x/mod/客户端/候选verifier，含version/
go list/build -n探针；不构建、解码Snappy或解析bundle，不运行旧SDK/
密码/Merkle验证、TUF刷新、签名/私钥生成。仅阅读源码/元数据、标准库
归档与SHA/Git blob关系；不把静态调用映射当真实包含/一致性通过。
不取tile或新lookup/latest来代旧精确输入；不改根、时钟、凭据、环境、
AGENTS、五保护资产/两锁/五false、Blueprint/Contract/机器/CSV/C1。

十路径白名单：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/CT249_REVIEW.md、
plans/contract_foundation/SOURCE_INPUTS.md、
plans/contract_foundation/CONTRACT_CLOSEOUT.md、
tools/sigstore_probe/README.md、tools/sigstore_probe/SUMDB_CLIENT_PREFLIGHT.md、
tools/sigstore_probe/GO_BUILD_EXECUTION_PREFLIGHT.md、tools/sumdb_probe/README.md。
唯一恢复/取证位置为本片.checks/ct249-20261105；Git/会话/发布流水不
回填tracked项目文档。只读原资料不成为Veronica架构权威。

## 供给、资源与验证

优先连接器固定GitHub原源/树/原测试。系统curl仅公开HTTPS固定proxy
x/mod的.zip/.mod/.info，无凭据/跳转/内容自动解压，首项-q，干净
PATH/LC_ALL环境；连接10秒/总30秒，父等待35秒后TERM/KILL各5秒
并确认回收。ZIP单体8MiB，文本/JSON单体1MiB，新原件最多24对象/
合计16MiB，结果只写新自有目录/0400数据；RLIMIT_FSIZE按单对象
上限、core0。超限/非200/输入不符停止，不换版本/源求成功。

完整ZIP只用既有系统Python标准库读取，拒危险/重复/大小写冲突/
链接/加密/未知方法/过大及CRC错误，最多4096普通成员，单文件
4MiB/实际合计16MiB；不extractall/创建module cache。固定树先选
预期，核所有实际成员/源Blob关系及Go vendor相关源复用，记录具体
差异，不把内容相等提升为独立发行授权。模块图/构建/运行未闭继续
阻断。按需增量读取旧Go archive所选源，不全量重跑旧归档/native。

至少git diff/show --check、十路径UTF8-LF/非软链/本地链接、原资料
大小/SHA/0400、模块元数据/完整ZIP/Git树/实际import与同包源核对、
原测试正常/边界/失败断言静态核查、七保护资产/五false、精确candidate
独立双审。CT248代码/测试/四输入/运行收据未变才复用24项与两h1/
两树签名；旧current/export各33输入未变才复用50+50/四拒绝，明确
此前通过与本片新静态验证，不重跑任何旧全套或密码调用。

## 停止条件、Rollback、偏差与剩余风险

固定输入/所有权漂移、未知来源或必要finding停止受影响后继；缺SDK
运行前置、独立发行权/current、完整许可安全或隔离时，目标安装执行
继续关闭。SDK将记录/历史认证返回成功也不自动证明publisher或current。
不能通过自制Merkle/复制通用算法、裁剪源码或解除校验跨过缺口。
Rollback用新显式提交或独立切片，不重写共享历史或改用户工作。
命令停用后清理本片核实无用中转/调试产物，保留必要原件/收据/恢复。
当前无未记录范围偏差；有限供给/静态前置不提高平台成熟度，未闭
原builder、Veronica source/current/授权与Go信任问题继续单独保留。

## 当前验证状态

十路径1196本地链接、22原件378791 bytes、完整133成员/成熟Git
交叉核与旧archive14所选源核对通过，七保护资产/五false保持。
CT248代码/测试/四输入/收据未变，24测试/两h1/两树签名仅复用；
旧33+33未变，50+50/四拒绝仅复用，无新SDK/Go/密码运行。
实质独立双审均P1/P2/P3=0/0/0，有限交付已提交，必要finding已关闭；只接受本文限定的静态结果。
