# CT246 成熟 Snappy 块解码器静态前置

## 状态、Scope、适用输入与所有权

`accepted / snappy-decoder-static-preflight`。主writer独占九路径；
两位未参与设计/实施者按正常、边界、失败预期独立只读审查。
执行baseline、会话配置、candidate及PR状态仅在执行上下文。

输入：[唯一压缩原件与既有格式](../tools/sigstore_probe/GH_BUNDLE_SUPPLY.md)、
[既有Go供给与未闭执行前置](../tools/sigstore_probe/GO_TOOLCHAIN_INTAKE.md)、
[reader用途](contract_foundation/TOOLCHAIN_ADMISSION.md)、
[r34/C1边界](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。既定13,613-byte
压缩原件SHA256为a4d262a995b260c11eecf7af0097c0f77fcdac06a1c9a1eeba26391e69412e9b，
声明长度13,987继续只作元数据，不刷新索引或临时授权、不重取blob。

比较固定compress1.20.3 Snappy wrapper/S2、golang/snappy1.0.0、
纯JS路线及自定义codec。只对后续单一golang/snappy v1.0.0候选做静态
前置，锁原tag到43d5d4cd4e0e3390b0b645d5c3ef1187642403d8；不从
待解码数据反选实现。核Decode/DecodedLen、noasm目标源码选择、完整
该包所选Go文件/直接import/包级初始化、源许可与格式限制。特别核S2
扩展、零offset、重叠copy、长度/截断/尾部及分配前限制；源条件不冒称
实际构建或兼容测试。形成单一后继候选及未闭供给/信任/执行前置。

## 白名单与Non-goals

仅`STATUS.md`、`plans/README.md`、本计划、
`plans/contract_foundation/CT246_REVIEW.md`、
`plans/contract_foundation/SOURCE_INPUTS.md`、
`plans/contract_foundation/CONTRACT_CLOSEOUT.md`、
`tools/sigstore_probe/README.md`、`tools/sigstore_probe/GH_BUNDLE_SUPPLY.md`、
`tools/sigstore_probe/SNAPPY_DECODER_PREFLIGHT.md`。
先索引计划再写实质。必要原材料/派生核对与唯一恢复记录仅在本片
`.checks/ct246-20261104/`，连接器固定UTF8文本最多24对象，每对象1MiB、
合计8MiB；注明不是独立wire观测。原件0400，无执行位，不取新制品或
其它bundle；只读已有相关原件/收据，不输出含SAS原API或URL。

不执行gh/Go/compiler/package manager/候选codec（含version探针），
不import/安装/修改PATH或全局缓存，不转译或另写codec/密码验证器，
不解压body或解析bundle。只复用既有解释器标准库核原件大小/hash、
固定源事实/格式、文件选择与现有证据覆盖，不运行Contract validator
或恢复runtime。不宣称完整模块供给、源码
发行认证、current/安全或运行准入；五项准入false保持。不改五保护资产/
TUF和bao两锁、机器/CSV/C1/Blueprint/Contract/AGENTS，不刷新TUF。

## 验证、停止条件与Rollback

以固定Google Snappy格式和固定上游原源码为预期依据。正常核块入口/
所选文件/分配及完成条件；边界核block与framing、S2扩展与Snappy、
头部声明与实际结果、函数可达与包级初始化/构建链；失败核过长varint、
uint32/分配上限、零/越界offset、截断literal/copy、目标长度不足或
尾部多余输入的源分支。没有运行codec的场景必须明确未执行，不用
自行模拟的返回值或源码断言宣称候选测试通过。

至少Git diff/show --check、九路径/UTF8-LF/非软链/本地链接、原件大小/
SHA/0400、tag/固定文件内容关系、noasm选择及直接import/初始化清单，
五保护资产/两锁/五false。相关旧原件与各33个current/export实际输入
摘要未变才复用旧50+50/四拒绝回执及未变守卫证据；不重跑旧suite/
归档/native/网络或全仓。独立双审核精确candidate及断言来源，必要
finding未闭不accepted。

输入/范围实变先停并更新计划；source/current、完整供给或执行前置未知
时只交付静态前置，不开始安装/编译/解码。若单候选不能覆盖格式或
边界，保留具体反证与恢复条件，不自动换实现/放宽资源限制。Rollback
用新显式提交/独立切片，不重写共享历史。确认停用后按核实清单清理
本片无用途重复中转；必要原件/验证资料保留，流水仅在执行上下文。

## 偏差与剩余风险

九页1170本地链接、二十原对象138,032 bytes/十五Git blob身份、五保护
资产/两锁/五false定向核对通过；五个所选Go文件31,376 bytes、四个
直接标准库import及包级初始化已核，三十原TestDecode预期只作静态
依据未执行。旧八原对象/守卫输入与current/export各33实际输入未变，
旧50+50/四拒绝及九项守卫证据仅复用，实质独立双审均P1/P2/P3=0/0/0。
审查先按原格式/用途列正常、边界、失败预期，再对照固定原件与断言；
有限accepted只覆盖候选选择及源码/许可条件，不开放任何执行前置。
管理文档增量按覆盖定向核对，未变技术输入继续复用有效证据。

当前没有偏离上述静态范围。候选依赖的Go/构建链尚未准入；固定Git
源码/许可证不证明完整原制品、签名/current或安全结论。实际body/
bundle语法、subject/证书/根/签名及Veronica来源授权继续未证。
