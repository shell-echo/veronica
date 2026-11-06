# CT268 BP00 member00 到当前 r34 的有限来源定位

## Scope、输入、状态与所有权

accepted / bp00-member00-source-locators。主会话唯一 writer，独立双审只读
精确 candidate；execution baseline 仅保任务上下文，不写入长期指导。
当前 C1 仍以[完整独立选择](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)及
[包外预期](contract_foundation/R34_BLUEPRINT_ACCEPTANCE.md)为准。旧来源仅按
[原r29锚点](contract_foundation/ATOMIC_TRACE.md)选择，不成为 r34 base/fallback。
原32 CSV、Blueprint 包、机器/Schema/loader/锁与 C3 关闭守卫保持。

有限交付：从既有 bp00_sources.csv 的 member00 全151单位逐项定位到当前
r34 的同名成员，不全局替换路径/加 offset，不改标原 source ID/义务/case。
显式区分逐字相同定位、revision 身份声明重选、r34 新增 commissioning 段。
新增段直接关联[CT215](contract_foundation/R34_INITIAL_INSTALLATION_TRACE.md)
的 IN34-S001 和既有 IN34-S028 接口，不重复派发逐叶追溯。行范围/覆盖和
上下文关联只证明可定位，不证明旧义务已适用新语义、来源/current/许可、
Conformance 或 Gate。C2/U2 整体未闭，C3认证路线继续等待新独立输入。

## 白名单与 Non-goals

最多11路径：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/{BP00_MEMBER00_REANCHOR.md,bp00-member00-r34-reanchor.json,
ATOMIC_TRACE.md,CONTRACT_CLOSEOUT.md,CT268_REVIEW.md}、
tools/source_trace_probe/{README.md,member00_map.py,test_member00_map.py}。
本任务证据只保私有 .checks/ct268-20261106/；旧证据只读复用。
不改任何 Blueprint/Contract/机器/原CSV/AGENTS/系统配置，不执行外部候选、
密码/SDK/VM、不重复下载/哈希旧制品、不调查新工具，不产生正向授权或成熟度。
不改变原 owner、case 预期、C1选择或把完整151单位当151唯一原子义务。

## 成熟方案比较与 Adapter 边界

手工复制旧表或统一 offset 无法检出新增段/重复文字/缺行，不能作为新版本
证明；新通用 Markdown parser/追溯框架没有已证必要性。复用成熟 stdlib
csv/json/hashlib，薄 Adapter 仅检查固定两版 member00、原151记录、已有
CT215绑定和本片显式行范围；不推导平台事实或实现语义自动迁移。
读取本地固定输入，拒绝缺项/重复/未知字段、错误revision/行界/摘要/覆盖；
不联网/写文件/动态导入原包helper/解析外部URI，不把 bool 当行号。

## 验证、停止条件与 Rollback

先以原需求固定预期：151旧单位不丢不重，精确旧内容可在新源对应范围
找到；唯一revision声明变化须显式表示，新段不能被旧行复用吞掉，原
actor接口与新增委任身份分开。正常/缺项/重复/错位/边界/数据漂移及
JSON往返用少量独立用例核对；测试校验器真实拒绝，不是领域case执行。
Git diff --check、白名单/UTF8-LF/新增链接及实际只读入口检查；原证据只
复用，不全量重跑或重验C1包，不新造全工作区hash清单。独立双审先从
这些要求推场景，再审精确candidate和断言；收口仅补受影响增量验证。

若发现多义定位、源字段不完整、必须改变原义务/owner或超出member00，
停止受影响映射，先修计划/归属，不能自动合并或称当前全域闭包。回滚
用新显式提交，不重写共享历史。保持安装执行、SDK/VM与五false关闭。
完成后提交并推送、创建/更新本片PR，最终人工亲自合并，不自动合并。
进程/reviewer结束后清理本片明确无用途临时物，保留必要源关系、验证与
审查和一份当前入口。偏差/剩余风险随实际结果登记。

## 交付、偏差与剩余风险

151来源单位已定位，150逐字相同、1显式身份声明变化；新增段/原actor
接口沿CT215分别关联。十五个校验器测试方法通过，当前/六文件最小
无Git实际读取一致；十一条白名单/二十新增本地链接/UTF8-LF/diff检查
通过，不宣称完整包或全项目无Git验收。初审独立两路各0/1/0，同一P2
尾部非对象漏验已复现，改为精确行数及全体对象检查后，两路复核均
0/0/0；见[审查](contract_foundation/CT268_REVIEW.md)。无范围/输入偏差。
来源定位交付接受不等语义迁移、全域C2/U2退出或真实C3认证，全部原
未证明状态及安装执行关闭保持。其余成员/ADR必须另据原源核定位与
适用性，不能以本片行数、hash或测试数自动推广。
