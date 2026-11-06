# Docker完整制品获取与Apple/guest核定停点

后继[完整对象与Apple/guest静态清单](DOCKER_DESKTOP_COMPLETE_ARTIFACT.md)
已复用本片96MiB补全同一固定DMG并核整件SHA、内外Apple认证和所选
封印文件；完整guest源码/维护与执行前置仍未闭。以下保留本片原范围
及受阻证据，不作为当前仍缺完整对象的结论。

当前**blocked**：固定4.98.0/245422 Mac arm64，只取得96MiB不重叠完整
范围，未取得572651785-byte完整DMG。未进入Apple认证、image检查或
挂载，因此本版VM/guest清单、对应源码/补丁和维护绑定仍未知。
安装执行、SDK、5密码/完整初始化与原五false保持关闭。
见[独立计划](../../plans/CT263_DOCKER_ARTIFACT_INTAKE.md)、
[审查](../../plans/contract_foundation/CT263_REVIEW.md)、
[固定候选/专用目标前置](DOCKER_DESKTOP_FIXED_SUPPLY.md)。

## 固定输入与成熟获取入口

复用前片[官方Mac arm64 URL](https://desktop.docker.com/mac/main/arm64/245422/Docker.dmg)、
[checksum](https://desktop.docker.com/mac/main/arm64/245422/checksums.txt)与
[原厂发行选择](https://docs.docker.com/desktop/release-notes/#4980)。预期
SHA256仍为`9c6f13ce4edda2abf20d801552b6acb96acd3d64b3e91b50c4484353802758b5`，
期望大小572651785 bytes，强ETag观察值为`"47e3b5425a213e094b8198897f657b72"`。
ETag仅作条件请求/响应比较，不是SHA、独立发布者身份或current认证。
官方发行页本次仍列该版本；没有把“仍可下载”当全部当前维护通过。

固定本地候选$HOME/Downloads/Docker.dmg不存在，未扫描用户目录。
原180秒完整GET失败证据直接复用，没有原样重跑。比较后继续使用已有
系统curl的成熟Range/If-Match能力；原完整GET不提供分段完整性和复用，
引入其它下载器又增加未审供给，无已证必须自制下载协议/密码的缺口。
控制脚本只编排固定请求、检查响应并记录对象，不是通用下载器或信任根。

请求禁用curlrc自动配置，固定HTTP/1.1、HTTPS、identity编码及If-Match，
无自动retry/重定向/完整GET回退。每段要求exit0、206、精确Content-Range/
总长/Content-Length/ETag、实际字节完整、无重复关键头及自有组结束。
观察的是所发条件和返回绑定，没有独立错误ETag对照，不宣称已证明
所有中间缓存的条件执行行为。即使所有分段通过，也须最终完整SHA。

## 实际获取：新方法成立，持续传输仍受阻

| 阶段 | 实际结果 | 结论 |
|---|---|---|
| 首尾探针 | 各65536 bytes，均206/范围/ETag完整，约5.29/10.00秒 | 支持此固定对象的范围读取，不等完整文件 |
| 4MiB探针 | 4194304 bytes约2.28秒，完整206且满足计划吞吐门槛 | 允许后续有界批次，不能外推持续吞吐保证 |
| 8MiB批次 | 一个8388608-byte段完整约24.87秒；其它约30秒截断，首失败停止新请求并回收 | 4MiB探针不能代表持续传输；一个完整段保留，不接纳截断前缀 |
| 唯一自适应续取 | 事前改计划为4MiB/4并发、单段60秒/整体1800秒；复用完整4MiB及8MiB，新增21个完整4MiB段 | 共23个不重叠piece、100663296 bytes即96MiB，不是完整DMG |
| 续取停止 | 一个新段curl35，约18.81秒，HTTP=0、body=0、无证书/响应头；整体约54.41秒停止，其它请求取消，所有组结束 | 未耗尽60/1800秒预算；不是curl28或完整摘要不匹配，不继续同义改参 |

curl35的原文为Recv failure: Operation timed out；time_appconnect为0，
没有形成HTTP请求/响应证据。只能定位到建立HTTPS连接阶段未完成，
不解释为官方HTTP拒绝、证书撤销、DMG改变、签名失败或已知网络根因。
协议/配置/范围/并发均有变化，这不是严格单变量因果实验，不能归因
原GET失败必由HTTP/2或某一缓存造成。没有改代理/CA/TLS/Keychain求通过。

96MiB覆盖存在缺口，未拼接成候选DMG、未得到完整SHA。分段来自同一
官方URL且响应ETag/版本头一致，只说明本次所核字节和头；每段摘要是
私有完整性收据，不提供独立发行认证、完整producer或guest维护结论。
完整段及其范围/摘要/头和控制源是近期续办资产，不随临时清理丢弃；
失败/取消的片段仅保留必要诊断收据，不当已完成数据复用。

## Apple静态认证和guest核定的未进入边界

| 条件 | 当前状态及后续所需证明 |
|---|---|
| 完整对象 | 缺完整DMG和最终SHA；不以96MiB、ETag、下载通路或旧app替代 |
| 独立Apple认证 | 本版未跑codesign/spctl，未抽取证书或宣称Team身份/公证通过；旧4.96.3 Apple观察只限原对象 |
| 系统策略范围 | [Apple TN2206](https://developer.apple.com/library/archive/technotes/tn2206/_index.html)区分完整性与策略，给DMG的open/primary-signature检查；系统当前适用性仍须实际工具/策略结果，不从历史文档直接推通过 |
| 静态mount | 完整SHA及外层独立Apple条件未成立，不执行imageinfo/verify或mount，不换其它提取器；无device/mount需回收 |
| 本版清单 | 未读取包内Info/CodeResources/components/boot/kernel/initrd/rootfs或native，不能从旧组件表/跨版release列表补成4.98.0清单 |
| 源码/维护 | 未取得本版producer到guest实际字节、源码/补丁/config/许可和适用维护的绑定；旧GPL入口HTTP观察仅复用，不重做同义调查或当当前源证明 |
| 执行边界 | 专用实际target、Linux workload闭包、host/VM预算及OS/资源实证继续按前片停点；不准入安装、VM/SDK或真实registry执行 |

所有已有38项policy和旧签名/失败/来源检查按未影响范围复用；没有SDK/
密码/OS或旧全量测试。本片只增加取证/停止记录，不改代码、原锁、profile、
环境、共享关闭守卫或C1/机器；不把Repository审查/局部获取当平台成熟度。

恢复优先复用完整piece，在新的可完成传输条件或完整固定对象到位后
以独立计划补齐同一对象并核最终SHA，再进入Apple静态认证；通过后
才允许受限只读清单提取及逐项guest/源码/维护核定。没有新依据时不
再次启动同一批次，也不放宽TLS、许可、独立信任或执行前置。

十文档/12新增本地链接、UTF8-LF、Git diff --check与新范围/头/收据及
控制源绑定通过。两份独立实质审查各P1/P2/P3=0/0/0，无必要finding，
只证明本片核定与停止记录准确；完整制品/Apple/guest绑定仍未完成，
状态blocked，安装执行、SDK及五false保持关闭。
