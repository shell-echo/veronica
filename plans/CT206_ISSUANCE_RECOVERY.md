# CT206-R 发行程序修复：新提案与独立发行

## 状态、判断与 Scope

`accepted / issuance-recovery-candidate-subset`。原r32的§8发行P1仍成立，不能
把后来的委托或Repository交付例外追认为先发行后写入。r31同包
ADR-BP00-008-R4 §8规定失败须新提案/审查、已发行被拒候选不可变；选择新提案、
采用r33与ADR-BP03-001-R5，保留r32原包及原P1记录。新提案已获owner本人
另行发行，实际包等同已审预览且候选双审各0/0/0；发行不等于正式接受。本片
不修改通用协议或引入委托发行分支。

有限目标：按原协议完成非权威精确提案/ignored完整预览→独立双审0/0/0→
owner本人另行发行精确身份/既有协议/完整路径→逐字复制实际候选→验证与
双审→提交推送/PR人工合并。未获该独立发行决定时，仅交付已审提案，状态
保持blocked，实际r33路径不激活；不得称P1已闭或将“自行决定”解读成本人发行。

## 权威输入与方案比较

唯一已接受架构输入为[完整r31](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/README.md)
及其完整60条有效ADR、member00/01/04/11、ADR-BP00-008-R4 §8–9；
[C1选择](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)保持r31。
[原P1审查](contract_foundation/CT206_REVIEW.md)和
[原提案](contract_foundation/ORIGINAL_PROVISIONING_BLUEPRINT_PROPOSAL.md)只供纠错/内容对照，
不作为accepted上游或首次发行授权。根及spec/blueprint/AGENTS适用。

原位追认r32不能补足顺序；改§8放行委托会改变上游并扩张范围；删除/改写原包
损坏不可变性。选择沿用成熟的standalone/c14n/SHA-256/标准库验证机制，新提案
从accepted r31声明继承60条，仅以拟R5明确替换其当前R3；不从未接受R4继承，
不按数字推断replacement。包内容与已审r32比较时只允许新revision引用、新ADR
身份/摘要、相应声明与固定helper标识变化，以及下述一处现行规范引用修正；
producer/首次trust语义不扩张。
不引入package/服务/密码协议，不需新增依赖准入。

## Non-goals 与所有权

不改r31/r32、旧接受记录、C1/Contract锁/运行时代码/工具/AGENTS；不创建
AcceptanceRecord或外部trusted tuple，不做正式Blueprint接受、Contract选入、
真实根供给、通用genesis、provider启动或C3关闭。不触发PR合并。

主会话唯一writer，直接负责判断、预览生成、文档/候选与验收。两位未参与设计/
实现的reviewer只读审精确Commit，先列原协议正常/边界/失败预期；不递归、不写入。
执行baseline仅在可见任务上下文；所有scratch限
`plans/contract_foundation/.checks/ct206-issuance-20261102/`，不依赖旧scratch继续项目含义。

提案阶段允许写入的7条Repository路径（现已随精确23路径一并获发行激活）：

- `STATUS.md`
- `plans/README.md`
- `plans/CT206_ISSUANCE_RECOVERY.md`
- `plans/contract_foundation/CT206_ISSUANCE_RECOVERY_PROPOSAL.md`
- `plans/contract_foundation/CT206_ISSUANCE_RECOVERY_REVIEW.md`
- `plans/contract_foundation/ROOT_SOURCE_PREREQUISITES.md`
- `docs/README.md`

拟发行清单另含r33十五有序canonical成员与唯一helper，共23条；完整逐文件
路径须在提案列出并经零问题双审，不能以目录通配符授权。owner另行发行前
禁止写实际r33目录；所有未发行包仅在ignored预览。7条提案阶段与23条发行后集合
分别检查，不允许新增/替换。原CT206包、提案及审查记录不写。

## 验证与验收

核三棵树、精确7/条件23路径、UTF-8/LF/链接、git diff/show --check；保护r31/
r32全包、C1及原受测代码。重算拟R5摘要和r33完整包摘要，核15成员/60有效/
一处R3→R5替换、其余59载荷/身份/摘要/顺序保持；与原r32内容归一化后逐字
比较，明确member11现行profile依据从旧R3改为本包有效R5这一处例外，证明
没有新架构语义。新身份不能只沿用旧包测试：未发行完整预览及
独立无Git/旧包导出分别运行完整性/self-test；必测旧r32身份/摘要/R4混入、新旧
replacement混合、未知协议、错路径、缺接受记录等拒绝，helper-only不改变
canonical摘要。架构18场景仅语义复核，结构通过不作业务实测。

精确提案双审通过后，把精确revision/ADR/协议/23路径/包摘要交给owner另行决定；
保留实际人类答复，不制造接受证明或声称通用“继续”授权满足发行。若获发行，
实际包复制已审字节后核查顺序、等同性与完整性，再由双审检查精确候选。
只按受测字节和依赖未变复用旧52+52，不重跑无关suite/native。
按本次授权提交推送并维护PR，核本地/实际远端同名分支0/0、clean；人工合并。

## 停止、Rollback、偏差与剩余风险

身份/协议/member/path/语义或输入实变即停、先改计划并重新审提案。提案必要
finding未闭或owner独立发行缺失/仍仅委托时停止实际候选写入。已发行候选
被拒须保持不可变并另立提案/身份，不能重用本片路径/身份修补。初次交付后
最多两轮集中返修；重大反证立即重审。回滚用新显式提交，不重写共享历史。

原r32 P1不会被抹除；只有新候选按完整新顺序合法发行后，才能解除新候选的
对应程序阻塞。候选发行仍不是正式接受或C1切换；真实原身份/治理/current、
通用genesis和CT205/C3继续开放。未获owner决定时本片只能完成准备，不能
报告全部修复完成。当前无新增程序例外。

## 未发行提案的集中返修

首轮独立双审均发现2项P2：提案制作指令把拟R5写作R4；预览member11的
现行finite governance profile仍指向仅作inherited/target、无本地有效payload的
R3。停止发行请求，第一轮集中返修只修这两处及其摘要/等价性/验证记录。
新提案已列出member11具名当前引用R3→R5，其他合法replacement目标R3不变。
重新生成预览与无Git导出，各76+4及缺接受记录拒绝复验通过；精确提案两路
独立复审均0/0/0，两项P2关闭。原r32、原r31与通用§8不改；修正前的未发行
预览保留在本片scratch供争议核对。

## 独立发行决定与当前执行

owner已在精确提案双审0/0/0之后，针对拟r33、BP03 R5、既有协议、全部23条
逐文件路径及包/ADR摘要另行明确答复：“我决定发行该精确新候选，并激活全部
23条路径”。这次是本人发行决定，未采用原r32的委托例外；不创建AcceptanceRecord，
不作正式Blueprint接受或C1改选。精确身份/内容/协议/路径见
[完整提案](contract_foundation/CT206_ISSUANCE_RECOVERY_PROPOSAL.md)。

从此仅将同一已审16文件预览逐字复制到已激活r33路径，不生成/改动规范字节。
验证实际包与独立导出，并审查精确候选后才能标为Repository切片交付完成。
原r32 P1不追认；新r33按新提案→零问题审查→owner另行发行→实际写入的次序
独立判断。实际包/独立无Git导出各76结构负例及缺接受记录拒绝通过；
23路径/863链接与61保护/12受测保持。精确候选两路独立复审各0/0/0，确认
新r33对应发行程序P1闭合；本片accepted只指已提交且经验证/审查的Repository
交付，不是Blueprint正式接受、Gate或C1切换。后续按授权推送/维护PR，人工合并。

实际候选双审发现的非规范当前状态残留已改正，第二轮集中返修限状态与
审查记录，16包文件不改；定向复审确认该项关闭，没有未关闭必要finding。
旧r32仍保留其原缺陷，不供后继消费；新r33后继正式接受须另立独立切片。
