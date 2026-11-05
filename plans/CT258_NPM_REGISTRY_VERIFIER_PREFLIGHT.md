# CT258 成熟 npm registry 验签入口与复用供给前置

## Scope、状态与适用输入

accepted / npm-registry-verifier-static-preflight。
主会话独占九文档；两位未参与实施者只读精确候选独立复核。
输入为[实际包/原成熟调用](../tools/sigstore_probe/OPENPGP_NPM_SUPPLY.md)、
[keys时点结果](../tools/sigstore_probe/NPM_TUF_KEYS.md)、
[原TUF工具准入](contract_foundation/TUF_ARTIFACT_KEY_VERIFICATION.md)、
[reader准入](contract_foundation/TOOLCHAIN_ADMISSION.md)与
[r34/C1](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。
外部源码/协议只定义候选能力，不形成Veronica领域权威。

比较既定pacote22.0.1公开manifest、已锁securesystemslib1.6.0公开
SSlibKey/Signature验证API、直接cryptography原语与自制机制，选择
SSlibKey.verify_signature为单一静态后继。原TUF用途准入不自动扩展到
registry；只核新的公开调用、同包初始化及精确供给/运行前置，不实现
可执行adapter。新范围不重查MacGPG或刷新OpenPGP版本。

固定securesystemslib原v1.6.0 annotated tag
8e3bc7938e131e37e2db87f313ec35bbca5dc3aa → commit
040b9a93d50ebfb20aa2780035b9081950e06114，root
5390aa49cb2d5c7e49c63bdb1efad5122ce25ea5。最多80份Git文本/metadata，
每份2MiB/总16MiB；只取必要同包初始化/选定调用源、README/docs/声明，
不取新包或遍历无关历史。旧相同原件复用；原tag/commit/API verified
仅定位/内容关系，非独立签署者/current认证。

现有完整环境六wheel/CPython/installer/许可与native声明按未受影响范围
复用；只补新API与选定源码/旧wheel/已安装内容的关联，未有漂移信号
不重跑全量RECORD/runtime或旧测试。区分新调用实际依赖四包与完整六包
环境，不删/换原依赖或把普通SDK源码等同native重现构建。

## 白名单、所有权与 Non-goals

九路径：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/CT258_REVIEW.md、
plans/contract_foundation/SOURCE_INPUTS.md、
plans/contract_foundation/CONTRACT_CLOSEOUT.md、tools/sigstore_probe/README.md、
tools/sigstore_probe/NPM_TUF_KEYS.md、tools/sigstore_probe/NPM_REGISTRY_VERIFIER_PREFLIGHT.md。
私有原件/关联/审查/恢复限.checks/ct258-20261105，原文0400；
主会话唯一writer，reviewer不联网/下载/写入、执行作者脚本或候选/密码、
再委派。精确执行对象只在可见任务/私有检查记录，不进长期指导文档。

不安装/导入/执行新的registry用途，不运行Node/npm/pacote/OpenPGP/Go/
新SSlib API、ECDSA/PGP验证或合成密码测试，不重做公开TUF refresh。
不取runtime/installer/npm包/新wheel，不修改旧环境、工具/测试/七保护资产/
五false、AGENTS/系统代理/TLS/信任/凭据/权限/共享缓存。
不自制ECDSA/ASN.1/canonical JSON/registry协议库；不从待验输入反选
根、算法、keyid、时间或修改私有状态求通过；不联系厂商。
只用标准库把固定文本作为数据读取/AST辅助盘点，静态盘点不是运行图/
副作用隔离证明。不把SDK可import、签名存在或旧TUF成功当新运行准入。

## 验证、停止条件与后继

核公开API/异常、实际P256/SHA256/曲线/输入/编码路径与原npm规范；
核同包初始化、可选KMS/GPG等导入与构造/调用边界，不伪称只导入一个
类就不加载其它模块。新同包源对原Git blob/tree与旧wheel/安装内容；
精确供给表及许可证/安全/升级边界引用旧有效证据并列剩余限制。

核未来用途固定host、name/version/SRI、npm:signatures、公钥全字节、
非空完整签名集合、strict编码、字节/时间/进程/写入/网络政策；
声明supplied metadata、包实际SRI、密码真假、签署时点/当前授权、producer、
Node和Google角色分别验收。不能把2015 fallback、未给end或旧时点结果当
当前委任；未知继续关闭，不做实际密码调用补“通过”。

验证至少Git diff --check、九路径/实际链接/UTF8-LF、原生内容关系、
新API与供给/初始化/失败边界定向文档检查、精确独立双审。
原29与24/50+50/四拒绝及七保护/五false只按未影响范围复用，不跑全量。
来源/依赖/API关联漂移、有效证据不足、必要finding或副作用未收敛时
停止受影响后继。输入/Scope/限额变化先停更新计划。

## Rollback、偏差与剩余风险

用新显式提交回滚，不重写共享历史/用户工作；当前无已知偏差。
有限accepted只可指静态入口/供给关联与前置清单，不等新的registry
执行准入、独立完整current或源码/构建/发行认证；原C1/builder/
Veronica来源/current/授权、完整许可安全和目标运行缺口保持。
未来实际adapter/测试/运行须独立计划，先验收精确输入/时点政策和
适用OS隔离及精确执行前双审，不隐含批准。

确认命令/审查停写后只清本片归属明确且无用途的partial/空临时数据；
保留必要新源码/关联、失败与恢复/审查证据，不清旧/共享缓存。

## 当前结果与后继

已选SSlibKey公开typed验证，固定42份新源/metadata共299239 bytes，
25tree/38blob原生内容关系、33同包模块212262 bytes与原wheel/安装同。
latest版本观察不等维护期；初始化有日志/GNUPG环境读取和vendored
Ed25519模级预计算，不可只按P256方法估计。四项crypto依赖/原六包
环境保持，新用途策略/隔离/独立时点验收未闭，实际执行继续关闭。
详见[当前核定](../tools/sigstore_probe/NPM_REGISTRY_VERIFIER_PREFLIGHT.md)。
九文档/18新增本地链接、42源/metadata及25tree/38blob/33模块新关联
定向核对通过；实质独立双审各P1/P2/P3=0/0/0，无未关闭必要finding。
旧测试/完整性/许可按未影响范围复用；本次未导入候选/SDK或执行密码。
有限accepted仅静态入口/供给关联/前置清单，registry新用途、完整current
及候选安装执行未准入，五false保持，不提高Contract/Gate成熟度。
