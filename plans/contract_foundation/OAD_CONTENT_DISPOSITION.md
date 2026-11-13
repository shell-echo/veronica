# 完整内容与 OAD 本地 snapshot 的有限 C3 连接

[CT307](../CT307_OAD_CONTENT_DISPOSITION.md) 将原四方内容验证接到真实 owner-local
restriction/successor snapshot。架构仍是完整 accepted r34，不把 r31 存储实现的原输入
重标当前。原 [OA-G37–40、42–45、48](R34_OAD_DISPOSITION.md) 与
[AT-W07–11](R34_AUTHORIZATION_TRANSACTION_DISPOSITION.md) 只获下表列出的子覆盖；
完整 source response、认证、合法 A/B、actual boundary 及父义务仍未关闭。

有限内容 profile 仍仅两商业投影普通 read 的 ProjectionReadAuthorizationContent，
不是全域任意 OAD；其它操作/编码的接入仍待，不由组件不支持推领域非法。

| 原要求 | 新组合的具体行为 | 必须继续补的规范/真实前置 |
|---|---|---|
| exact OAD Ref/immutable revision/Digest、原 request/consumer 绑定 | 完整原 payload/OAD/consumer/独立完整 selection 先经 CT293；whole OAD Ref 再查原 LocalStore | 原内容/选择 provenance、真实 native OAD 发行和 commit、trusted reader/service selection |
| BP03 自有完整 restriction/successor knowledge 与 cut | 实际 SQLite read_current 校验全部 ordered history、expected predecessor、intent/audit obligation 与 committed anchor；不接受 caller current flag/cut | 独立认证的原服务/存储、合法 selective proof 和跨边界 response；完整恶意重写数据库与 anchor 仍不由摘要防止 |
| native outcome 与 source disposition 独立 | 三 native outcome 与四 local disposition 分开；unknown 不证明 absence，no-local-restriction 不转换 authorized | OAD 自身完整 Handling/current read policy/source trust 与每个原 input/current proof |
| 历史重放不恢复新 use | 每次调用读取新 snapshot；限制/后继生效后，旧 bytes 或 register 历史 receipt 不恢复本地知识 | cut 后每实际 disclosure/业务 action 独立重验；此读没有 lease、one-use、fence 或跨 owner atomicity |
| 缺项/冲突 fail closed，不反向授权 | 内容 gap 保原路径；known conflict 即拒。原上下文/type/资源/四方 bytes 错绑在 SQL 前拒 | 内容一致不等合法获取，local current 不等 BusinessApplication/Grant/BP01/BP02/Handling/policy/time-use current |

实现为[内部 Adapter](../../spec/contract/source_inputs/oad_content_disposition/README.md)。
store/连接由原 owner 指派，expected_context 独立供给，不从 native request、WO/Run 或
Grant 分配 authorization key；两个相同 context 的独立数据库不因内容相同成为同一个
可信来源。仅接受原本地 schema 可表示的 BP03 namespace，未知版本保持 unknown。
不把有限本地 namespace 变成全域命名规则，不对其它合法类型推拒绝语义。

结果不输出 journal 或其它 OAD；但 result/cut/存在性本身仍可能敏感，不能当作合法
最小 A response 对外释放。本片没有源读取的 A/B 服务或权限；B 的合法 denied/unresolved
与业务 native authorized 不混同。没有 register、OAD issuer、Audit append、真实 protected
read、effect、密码、SDK、VM 或平台 Gate。安装执行与全域 C2/C3 原退出条件保持。

原 CT184/185 本地事务、原 CT293 内容 codec/Schema/fixture 的字节不改；新入口独立做
完整工具与 r34 accepted 前后准入，保现有资源界，不运行旧 suite 或真实源。新组合的
验证及独立审查结果见 [CT307 review](CT307_REVIEW.md)，不能由本说明自行推定通过。
