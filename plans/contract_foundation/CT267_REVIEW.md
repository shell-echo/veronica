# 三bottle独立认证闭合路径审查

独立双审各 P1/P2/P3 = 0/0/0，无必要 finding。两位未参与本片设计或
写入的 reviewer 先从用户要求推导正常、边界及失败场景，再审精确
candidate；主会话保持唯一 writer。

## 正常、边界及失败覆盖

正常：核对候选外正式 current/历史 workflow、三原 run 的 repo/owner/
ID/path/head/ref/attempt 与已存未验签声明关系，以及固定三制品 SHA/
大小/subject。逐对象精确 SAN 只选未来要求，不是 executable allowlist、
已认证证书或原 artifact→producer 的独立绑定，未将 resolvedDependencies
误作 certificate source/signer digest。

边界：原 run 编号只作未验签声明中的查找定位；API 返回不认证制品。
XZ 整体 cancelled 与 4/4 jobs 中 upload/provenance success 分开，未推
全 run/native build 成功，也未因总取消抹掉局部步骤报告。

失败：gh 自认证、root/TUF 旧目标相等、格式、角色/time/current、完整
初始化/native/许可/source 与 OS 专用 target/总资源仍未闭。条件等待环
只限未准入 Docker 作唯一目标，不泛化为所有方案不可能。当前路径
停止，恢复需要新独立输入，不继续同义工具链调查或旧 OCI404 重试。
kernel 反证、CT265 记录更正、minos 拒绝/替代、五 false、安装执行
关闭和人工亲自合并边界保持；未升级任何平台成熟度。

## 验证与限制

十一条白名单、UTF8/LF、新本地链接和 git diff --check 通过。十份新
官方小文本/JSON 共 168455B，收据/组结束及 source/run/jobs/旧声明
关系通过；JSON 往返通过。八项私有 metadata 精确断言控制覆盖正常、
repo/path 后缀、ref 前缀、attempt 零/boolean、缺失/额外字段；它们是
静态核对控制，**不是实际成熟 verifier 的正常/拒绝或密码测试**。

旧38项 policy/既有供给与 OS 停点证据复用，五项密码/完整 SDK 未跑。
实际密码、root/current、完整 producer/source/native/license 与首运行
仍未知且阻塞。两 reviewer 只读现有原源/收据/声明和文档，不联网、
不运行作者 driver/候选、不重哈旧大制品，无写入或遗留后台进程。
沿用明确 default / gpt-6-astra / high / fork none 请求配置；请求值不
等后端证明，独立运行型号元数据不可见的既有披露继续适用。

本结果只支持[有限判断](../../tools/sigstore_probe/BOTTLE_AUTH_CLOSURE.md)
及其停止/恢复条件，不替代独立发行认证、完整供给或执行准入。
