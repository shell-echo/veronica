# r36 Memory 完整内容及有序选择

[CT326](../CT326_R36_MEMORY_CONTENT.md)是有限C3私有内容候选；领域输入为
[完整accepted r36](BLUEPRINT_INPUT_SCOPE.md)和[独立接受预期](R36_BLUEPRINT_ACCEPTANCE.md)。
member01第26行、member02 79–145和有效ADR-BP01-004-R2的六维/两key/事务及新消费
规则是依据；member06普通数据链的owner/权限不移给Context。不是Git或旧候选定义架构。

## 当前内容边与剩余

| 原已明要求 | 本片实际编码与断言 | 保留边界 |
|---|---|---|
| 两概念的唯一writer和六维；MM-W01–12 | [record/cut schema](../../spec/contract/source_inputs/memory_r36/memory.schema.json)固定BP01 owner声明、allocation与完整identity；record有lineage、subject/purpose/scope最大及本次bounds、原refs/cuts/lineage/representation、retained material/transformation/loss/omission/uncertainty。cut有独立identity、consumer、有序record refs与representation。 | exact字段是私有Contract候选编码，不是新公共type/authority。source role/lineage真实性不由字符串证明。 |
| exact immutable ref/integrity及source-cut选择；MM-W03/05/09/11 | [内容实现](../../spec/contract/source_inputs/memory_r36/memory.py)对实际和独立expected双方都校canonical schema、完整record、exact source/version/ref与原lineage矛盾；text/plain原UTF8 Digest。cut逐序连接全部record，bounds不超选中record声明并集。 | source自身完整bytes/受保护integrity/真实provenance/适用性尚待；native闭包只到本cut选中record，不是所有original source闭包。 |
| 不扩最大bounds、不reparent、原lineage保留；MM-W13–16/31–34 | 当前声明bounds逐subject/purpose/scope不超max；source原lineage与destination分别保留，不因同Tenant合并；同原fact跨record原lineage不能重绑。 | 不证明创建max正确、后继恒定或import受权；absence/current/CAS、merge target-only及import新identity须后继事务与消费边。 |
| cut不是live/head/current或private projection；MM-W24–30 | exact独立key=kind+owner+allocation+logical identity，Digest/revision不改key；cut无revision/head alias，不可缺多/乱序/duplicate record。projection root拒绝。 | 非current/claim store；拒projection内容不代表源角色已认证。私有cache/index仍需exact source watermark，不获Memory fact writer。 |
| 新消费不继承旧许可；MM-W06/12/32–43 | [完整比较](../../spec/contract/source_inputs/memory_r36/memory.py)要求独立whole bytes/Ref/expected key/actual route；所有返回unresolved、不可usable，七许可flags false，历史重复不刷新许可。 | caller独立选择、原source/current/BP03全部predicate、Handling/finalOAD/合法普通read/逐次use尚待；没有A/B Memory read豁免。 |

输入完整accepted-r36 tuple、codec/helper/schema/bootstrap pins分别固定于
[launcher](../../spec/contract/source_inputs/memory_r36/run.py)及binding，schema不联网
resolve。复用既有成熟JSONSchema/referencing/RFC8785和已准入工具；无新增package/SDK/
自造通用parser。文本payload保原样，结构label/identity独立精确NFC检查；65,536-byte
JSON、32层及2MiB闭包是私有限界，不是production或OS硬界。

## 验证、审查及后继

[独立构造fixtures与断言](../../spec/contract/source_inputs/memory_r36/tests/test_memory.py)
覆盖两kind、完整Ref/两key、原source/ref/cut/lineage/representation、双方全内容、有序
成员缺多/重排/冲突、bounds、loss/omission、UTF8/NFC/payload原样、canonical JSON/
重复key/数字/有限界/false flags/历史重复。36项current合成测试已通过；无Git解析、
路径/链接及独立双审待闭。这不是M1–M7领域case、真实source或完整Conformance。

后继必须继续record authoritative absence/current/CAS、固定lineage/max、target-only
merge disposition、claim/revision/current/request/publication同事务，cut自身claim/
ordered manifest/request/publication同事务；payload冲突/竞争/unknown commit/发布丢失
按原key恢复，不能造current或新许可。随后完整source角色/机制/原bytes、BP03可信
原issuer/current/合法普通读取与新selection/read/merge/representation/reuse逐边重验。
原剩余全域C2/C3与C4–C7不缩减；物理durability/OS/kernel/资源/运行Gate仍未闭，
安装执行关闭。其它旧suite未变scope复用，不把文档或合成结果提升为领域case。
