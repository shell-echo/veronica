# r36 Blueprint 包外接受预期

[CT311](../CT311_R36_BLUEPRINT_ACCEPTANCE.md)依据owner已批准的独立接受委托
处理生命周期。本页先固定独立预期；实际record在原稿双审通过前不发行。
候选发行与内容检查不提供接受权，C1改选另行索引。

## 精确包外预期

- BlueprintRevision：`veronica-blueprint-kernel-v1-revision-0036`。
- Blueprint Digest：`sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0`。
- 接受authority：`veronica-repository-owner`。
- AcceptanceRecord identity：`fb297f3e-6f05-4ac8-9126-93cd1e49b214`。
- 预期Record Digest：`sha256:30a62cb39f277e1319fd0f5af212981fefc6dec06b89c8263f6948521dc32048`。
- Record版本：`veronica-blueprint-acceptance-v1`。
- Record canonicalization：`veronica-blueprint-acceptance-c14n-v1`；SHA-256。

上述authority和一次新record identity依本次owner委托事先分配；原稿与本页
预期冻结审查，不从待信任记录/helper运行结果自行选择。消费者显式提供
authority、record identity、预期record Digest；缺/错/畸形或不匹配均拒绝。
这只绑定本次架构接受，不是数字签名、真实原issuer认证或领域trust/current。

## 原稿与单独发行

67行原稿可从本页预期和[完整r36](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/README.md)
当前内容重建：前六行为版本、record identity、`decision: accepted`、authority、
精确revision及包Digest；然后同包effective表全部有序60项
`adr_decision_revision: <identity> <Digest>`，末行是预期record Digest。
使用既有record规范的唯一self-reference排除和字节framing，不依赖Git或
私有scratch。五个R1目标不effective，既有BP03-001-R6仍effective。

原稿先只在私有完整17文件投影中验证；本页独立预期及原稿精确双审各
0/0/0后，才单独发行同字节noncanonical record。原稿阶段不预称已接受；原稿双审后实际发行结果见后文。

## 当前边界与后继

原稿投影检查与实际发行检查分别记录，不能互换。原16文件、15/60、包
Digest、旧r34/接受记录及C1/机器输入保持。49架构case全部not_executed。
C1仍r34。正式接受完成后，r36只作为可显式选择的完整架构输入；
C1仍须另做完整差异/责任路由与选择验证，旧表/证据不自动升级。

全域C2/C3、真实原source/current/独立信任/合法读与物理持久化、OS/kernel/
资源硬界、运行/平台Gate未闭；安装执行保持关闭，PR人工合并。

原稿投影与独立仅r36的17文件无Git/旧包导出，各1正例及48拒绝通过，
包含五replacement旧R1绑定。完整包/60ADR/67行record独立framing一致；
原稿阶段实际发行目录仍16文件无record，旧包/C1/机器输入保持。此为原稿阶段
检查，不称已正式接受或实际发行消费；其后精确原稿与包外预期双审各0/0/0。

## 实际记录发行与消费

原稿/预期双审各0/0/0后，依本次owner委托已单独发行同字节67行
[实际接受记录](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/ACCEPTANCE_RECORD)。
实际17文件和独立仅该包的无Git/旧包导出，各1正例及48拒绝通过；完整
包/60ADR/record摘要独立复算相符，原16文件保持，五个R1混用拒绝。
发行后实际绑定独立双审两路P1/P2/P3及blocker/major/minor各0/0/0，
无必要finding。r36已正式接受；C1仍完整r34，全部机器输入未改。

下一步按CT311后继步骤独立改选C1并路由完整新义务，再做受影响C2/C3
迁移；不得回填旧通过或把49文字case当领域执行。当前接受记录和固定
预期不在C1修改白名单内。正式接受与远端发布/人工合并分别核对。
