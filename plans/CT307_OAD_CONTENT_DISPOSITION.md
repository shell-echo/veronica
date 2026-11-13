# CT307 完整 OAD 内容与 owner-local 当前处置连接

## 状态、Scope 与原输入

`accepted / oad-content-disposition`。Root 是唯一 writer，从实际 main 建独立分支；
execution baseline 临时锁定于会话。完整 accepted r34 是唯一架构输入：member04
119–141、470–505 的 native outcome、exact Ref、own committed cut、cut 后重新验证与
合法 B 读取 denied/unresolved 的区别；有效 ADR-BP03-001-R6 的对应规则。
[OA-G37–40/42–45/48](contract_foundation/R34_OAD_DISPOSITION.md) 与
[AT-W07–11](contract_foundation/R34_AUTHORIZATION_TRANSACTION_DISPOSITION.md) 仅作缺项导航。

有限 profile 仅两商业投影普通 read 的 ProjectionReadAuthorizationContent；其它操作/
OAD 编码需后继显式接入，本组件不支持不等领域非法。
现有 CT293 把原 payload、完整 OAD、consumer 和独立 selection 连接；CT184/185 的
LocalStore 只核 caller Ref 与真实 SQLite 本地历史，未消费该完整内容链。本片补其组合：
先完成原四帧内容验证，再以 whole OAD Ref 查询同 owner 已有本地 store 的真实 snapshot。
native outcome 与 unknown/restricted/superseded/no-local-restriction 分开返回；原内容 gap
不填、未证项不删。独立 expected_context 不从收到的 OAD 或 store 推导，不选 Grant key。

## 成熟候选比较与实现边界

复用固定 CT293 codec/Schema/完整选择关系和 SQLite LocalStore/read_current；不另造
parser、journal、current Boolean 或 source proof wrapper。直接裸 Ref 读不能验证原内容；
全量 journal 对外披露违反最小表示边界，故只做 owner-internal 薄 Adapter。旧 r31
launcher 的 binding/check/load helper 可复用，其 accepted_inputs/main 不调用；新入口
独立核完整 r34 acceptance，不能把旧领域输入重标。无新增 package、工具或服务。

接口输入为实际 owner-assigned LocalStore、原四 bytes 帧及独立 expected_context。
所有类型/资源/内容/context 拒绝在 store read 前；只读使用已有真实事务、完整历史与
committed anchor。返回原 content result 与 LocalDisposition，不输出 journal 或 SQL。
每帧64KiB、四帧256KiB；local 原64事件/64KiB界保持；只选择本地可表示的 namespace。

## Non-goals、停止条件与剩余风险

不发行/register OAD，不生成独立真实 actor/source 信任，不提供 A/B endpoint、合法最小
披露证明、外部 current/expiry/revocation proof、业务 consumer/effect/fence 或跨 owner
事务。no-local-restriction 仅指一个真实本地 snapshot 内无该负面知识；不等 native
authorized、原 input current 或稍后仍可用。unknown 不当 expected absence；old bytes
重读必须取得新 cut；历史 register replay 不恢复当前。denied/unresolved 的内部检查可行，
不强加 authorized 前置或第二 OAD。安装、密码、SDK、VM、真实 source/current、平台 Gate
保持关闭，C2/C3 全域及 Memory/Provider/approval-use owner/key 不关闭。

若发现需新增 authority/key/首次发行规则、旧 adapter 不能按 r34 忠实复用、锁/依赖漂移、
必要 finding 未关闭或外部副作用未收敛，停止受影响后继，先改计划。上游原文、C1、
旧 CSV、机器/工具锁、原组件字节均不改。不把 Repository review 当源认证。

## 所有权与白名单

Root 独占：STATUS.md、plans/README.md、本计划；contract_foundation 下
OAD_CONTENT_DISPOSITION.md、CT307_REVIEW.md、SOURCE_INPUTS.md、ATOMIC_TRACE.md、
C2_C3_COMPLETION_PATH.md、CONTRACT_CLOSEOUT.md；新 spec/contract/source_inputs/
oad_content_disposition/ 下 README.md、run.py、source_binding.json、adapter.py、
tests/test_adapter.py。必要私有收据仅 plans/contract_foundation/.checks/ct307-20261113。
其它文件只读。未参与设计/实现者独立双审精确 candidate；显式 default/gpt-6-astra/high，
fork_turns=none，只读文件/证据，不运行作者代码、写文件、联网或派生子代理。

## 验证、发布与 Rollback

固定原始需求场景：三种 native outcome × 四种 local disposition；同输入 after-restrict/
successor/历史 replay；不同 bytes 同版本、独立选择/context 错绑、unknown 不授权；完整
raw 四方错绑/部分 gap、canonical/资源界、原 namespace 与 producer 区别；损坏无关历史
不能被过滤；真实 read-only/两连接 WAL 后继需新读，验证不产生 domain writes。

先一条正向及便宜拒例，再集中当前与精确无 Git 导出新 suite；不重跑原重链或无关 suite。
复用 CT281 已准入私有 tool root，入口完整 tools/r34 前后准入；不 setup/安装。核路径、
新增链接、UTF8/LF、AST、git diff --check、原组件保持与导出字节。保存失败/退出码及
最终双审结论，必要 finding 闭合后提交、推送、核实际远端、创建 PR 并附加；人工合并。
当前及56文件无Git/无旧Blueprint导出各19项新组合测试通过，完整工具与r34接受前后准入；
14路径/UTF8LF/AST/链接/Git与导出字节核对通过。两位未参与设计/实现者完成实体候选
独立只读审查，各P1/P2/P3=0/0/0，无必要finding；现接受为有限内部C3子边。
偏差：先集中跑新suite，正常fixture的namespace/predecessor和重复导入问题先后修正，
保留两份失败日志，不计负例证据；未改生产或上游规则。已发布回滚用新显式提交，不重写共享历史。
