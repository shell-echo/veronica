# Go发行身份与覆盖的验证及审查

主会话负责本片调查/设计/实施；两位未参与者先依原任务及材料独立列出
正常、边界、失败场景，再审精确candidate。必要独立双审尚未完成。

原预期：固定Go1.27.3实际archive/driver与既有字节一致；候选外身份材料
应直接支持Google团队关系，不能从Go自报TeamID/DR反选，不能把Chrome
产品范围提升为Go本版发行授权。官方.asc可达和签名有效/独立根分别核。

正常：独立固定文本/blob支持预设Apple锚/Developer ID类型/Google团队
要求；原driver应通过，错误团队及旧单字节篡改应拒绝。otool只读取原件
load commands，不执行目标，不将声明依赖当实际解析或系统认证。

边界/失败：原字节或材料不符、身份不独立、requirement/反例失效即停止
正向结论；Go公开签名接口不是实际任务回执；.asc keyID不定义信任根。
原版本handler与命令前初始化分别核，workspace Stat不夸大为内容消费，
GOTOOLCHAIN=local不当完整隔离。Google团队/整版认证/current/安全/执行
分别处理；许可/安全/初始化未知时五false保持。

只核九路径/Git/UTF8-LF/非软链/本地链接、五保护资产与原材料关系。
旧两树各33输入未变才复用50+50/四拒绝回执，不重跑suite/整归档/全仓。
三新系统静态正反例与两次load-command读取不计Go/SDK或产品运行测试。
定向验证已通过：九页1130本地链接、UTF8-LF/非软链，五保护资产同字节
与五false；十四原文本bytes/SHA/blob及.asc字节已核。三静态签名例分别
exit0/3/1，两次otool读取均exit0，未运行候选。原archive仅重算SHA，未
重新TAR扫描；旧各33输入未变，50+50/四反例只复用。必要双审待完成，
无未记录范围偏差；完整发行/current、许可/安全及运行隔离仍未证。
远端/自动审查不预报通过。
