# r36 独立候选与后继接受边界

[CT310](../CT310_R36_BLUEPRINT_ISSUANCE.md)按owner已批准的四项方向独立发行
[完整r36候选](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/README.md)。
候选内容精确等于原已审提案预览；不要求发行r35，不修改r34。

- Revision：`veronica-blueprint-kernel-v1-revision-0036`。
- Blueprint Digest：`sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0`。
- 15 canonical成员、60 effective ADR，五个显式原位replacement、55原载荷不变。
- Memory归Context，Provider原事实归Provider Lifecycle并拆无环配置角色；
  approval-use与OAD同Authorization context/key原子提交；Scenario按精确不可变
  版本选择，作者不具单独撤销已发行版本能力。各原predicate/来源/当前授权保持。

当前仓库的完整r34与两份tracked提案可按精确recipe恢复此候选。旧目录
preview仅作缓存比对：从当前源构造的16文件与原预览逐字相同，包摘要与五
新ADR独立framing一致。新消费者只读选定r36，不读旧目录、Git或r34/r35。
原helper算法保留，仅改变批准的六组参数/展示/负例；没有新依赖。

私有preview与仅16文件无Git/旧包导出candidate通过，均缺record拒绝accepted；
导出helper正负自检通过。实际发行候选candidate通过，发行文件与preview
逐字一致。49架构case只是规范预期，全部not_executed；这些是内容一致性检查，
不是领域运行、来源认证、C2/C3完成或平台Gate。

[精确独立双审](CT310_REVIEW.md)两路各0/0/0，无必要finding；本片已完成
候选交付。正式接受须
后继独立计划冻结包外预期、审查原稿后另行发行noncanonical record，再核实际
accepted消费及拒绝矩阵；C1改选又是独立切片。候选发行阶段架构/C1仍完整accepted r34；后继
[CT311正式接受](R36_BLUEPRINT_ACCEPTANCE.md)已独立闭合，r36正式接受，C1仍r34。
来源/current/独立信任、OS/kernel/资源硬界、运行和Gate前置未闭，安装执行关闭。
