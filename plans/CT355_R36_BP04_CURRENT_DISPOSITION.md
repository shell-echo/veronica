# CT355 r36 BP04 current parent semantics

`accepted`。CT355 按 C2/C3 原退出标准补齐 BP04 原 818 父的当前源、owner、phase、
适用性与 direct/context 双向关系；范围包括 member08 和全部11有效BP04 ADR。
它不是全 r36 BP04 原子穷尽或其 C3 验收，原 104 ADR-only 父不能被旧714成员父替代。

## Scope and ownership

主会话唯一 writer。白名单：本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP04_DISPOSITION.md,ATOMIC_TRACE.md,C2_C3_COMPLETION_PATH.md,
R36_C2_PARENT_DISPOSITION_INVENTORY.md}、
traceability/{r36_bp04_sources.csv,r36_bp04_disposition.csv,r36_bp04_work.csv,
r36_bp04_guards.csv,r36_parent_disposition_inventory.csv}。
如需新增辅助表须先更新本计划。其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

完整 accepted r36 和独立接受预期见 BLUEPRINT_INPUT_SCOPE.md / R36_BLUEPRINT_ACCEPTANCE.md。
member08 全文、有效 ADR-BP04-001-R1 至 011-R1 为本域权威；涉及其他 owner 的当前
member01/02/03/04/05/06/07/09/10 与有效 ADR 同包按实际消费关系读取。
CONTRACT_CLOSEOUT.md 固定 C2/C3 退出条件。bp04_sources/obligations 原表及
BP04_MEMBER08_REANCHOR.md 只解释原身份/预期和此前有限范围，不是当前领域权威。
R36_PROVIDER_DISPOSITION、R36_OAD_USE_DISPOSITION、R36_MEMORY_DISPOSITION、
R36_SCENARIO_DISPOSITION 与 R36_EXECUTION_IMPACT 为既有有限条件路由，不转移原writer。

## Required behavior and completion criteria

- 保留全部原16列/预期/status，current 字段单列；逐父将当前 requirement/owner/phase、
  source/consumer关系及剩余具体 C3 规范/来源/phase 责任连回当前规范。
- 342原来源按真实member区间和每ADR canonical边界重定位；保存完整原/当前文字。
  只有精确revision identity替换可单列，不能把全DECISIONS统一偏移或关键字搜索当source证明。
- 818原父各有当前工作及正常/单fault/unknown/replay/phase边界，direct/context反向对齐；
  不由原 source.obligation_ids 的域外父扇出伪造direct覆盖。
- publication/inbox/consuming-owner、Accounting应用、Dispatch知识、Resource/cleanup、
  Provider convergence/delivery/migration、Capacity、events/operability、observability、
  ReliabilityProfile及TF00/App非平台职责分phase；无聚合writer、无跨owner原子事务。
- r36 Provider/OAD-use/Memory/Scenario依实际选择/字段/操作作有依据的context约束；
  不给每个BP04字段强加所有域，也不由source字面相同推无传递影响。
- CT349–353仅登记已证明子关系，不把它们的合成测试反标原整项case执行/C3关闭。

## Non-goals and stop conditions

不改Blueprint/原32CSV/Contract源码或部署、运行服务/物理端点/TF00。原真实source/current、
合法读取、可靠事务/producer/fence/endpoint证明、资源硬界与runtime/Gate仍未闭。
原子穷尽、新规范或无法定位的owner/source出现时保留未知并停止受影响结论，不补新owner。
输入/范围/验证改变先更新计划；必要review非零不accepted或向后继传递正面结论。

## Verification and acceptance

原16列逐值保留、818集合恰等原父且唯一；342原source完整，原source→parent反边不丢。
逐current区间与r36实际字节相符，11ADR full canonical payload逐一核身份/边界；
current source/work/parent直接与context双向集合相等。核正常/失败/unknown/replay/phase
的原语义保留和跨owner条件是否实际适用；CSV UTF8/LF/列宽/往返、路径与diff-check。
guard表保精确当前引用、条件/阶段、反向父/work集合及局部边界。CT355接受时盘点为20表，
后继CT356使当前目录统计更新为21表。不以同名guard
证明所有关联行都执行其全部动作。新增逐父表后重算当前盘点（当时20表，r36 7/早期13），
保留CT354已验证的历史范围，不把新增818行当语义闭包或已执行case。
最小无Git读取需要的规范/表/引用资产可从tracked当前树完整取得，不依赖Git历史/私有脚本。
两位未参与写入的reviewer审精确candidate，先从原规范推场景，再核表/断言/边界；
必要finding全部关闭后只接受本片原父迁移，不宣布C2/C3全域完成。

## Acceptance record

作者验证已核对 818 父项与原 16 列逐值保留、342 source range 与当前 r36 字节、
341 `literal_equal` 与 1 个 revision identity-only 关系、11 个 ADR canonical marker、
20 张处置表的当前盘点、CSV UTF-8/LF/列宽/往返、direct/context 反向集合和
`git diff --check`。immutable candidate `93310c6a` 的独立边界审查和独立语义审查
均为 P1/P2/P3=0/0/0。接受范围限于本片 BP04 当前父语义处置，818 行仍保持
`c3_status=open` 与 `case_status=not_executed`。

## Rollback, deviations and residual risk

失败保留可审查diff，已提交变更用新显式Commit回滚，不改原表或共享历史。
不引入依赖、服务、付费或外部副作用。CT355 candidate `93310c6a` 已提交，
独立边界与语义审查均为 P1/P2/P3=0/0/0，已满足本片接受条件；
原子穷尽、跨域全部传递闭包、
全部C3规范边/真实proof和C4–C7分别仍待，不能用case数或文档核查代替。
