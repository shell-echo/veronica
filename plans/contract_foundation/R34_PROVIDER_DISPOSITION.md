# r34 Provider 引用、配置与激活有限 C2 处置

按[CT303](../CT303_R34_PROVIDER_DISPOSITION.md)处理原BP02的79父，而非全部996行、
130个原未执行case或Provider全生命周期。输入是[完整accepted r34](BLUEPRINT_INPUT_SCOPE.md)，
不依赖CT301/302候选。全域C2/C3、真实source/current与安装执行继续未闭。

## 当前语义和可派发边界

| 原父（O-02-） | 当前含义与阶段 | 有限后继 |
| --- | --- | --- |
| 0174–0181 | 三原Ref身份和binding完整字段消费；不是consumer初发权 | PV-G01–03：exact引用/内容；三个producer各由G17–19保留阻塞 |
| 0182–0190 | 三身份不混，private对象只作protected Adapter observation | G04：逐种替代拒绝，不把process/SDK/Endpoint当binding |
| 0191–0193 | 新use/revocation须显式BP02-owned lifecycle决定及适用current inputs | G05：exact决定/原输入关系，不从此补原fact初发issuer |
| 0194–0203 | presence/reachability/Credential/cache/prior success等不发binding authority | G06：逐项排除替代，观察保原scope |
| 0204–0211 | unknown与已证负面都阻新use，历史决定不重写 | G07–08：negative/unknown及历史/新用分开 |
| 0212 | BP03/BP04独占各原fact，BP02 seam不选SDK/协议/部署 | G09：实际原owner，不造共同writer/事务 |
| 0497–0510 | Provider Lifecycle Authority明确写四fact，config完整字段且禁secret | G10–11：仅四已名fact，不扩大三原Ref writer |
| 0511–0515 | config四outcomes；package安装或service integration按分支，BP03独立 | G12：配置active不等activation，不强迫两个deployment分支同时成立 |
| 0516–0527 | activation五outcomes、exact内容及BP03/BP04/expected-current | G13：本动作原owner输入；不据fixture角色字串认证issuer |
| 0528 | current activation AND Dispatchability AND final operation authorization | G14：本次work边界合取，active不等dispatch/effect |
| 0529 | drain/revoke先禁新用；inflight和stop/destruction未知保原义务 | G15：BP04继续对账，不称inactive-with-proven-cleanup |
| 0530–0533 | binding/config/scope/admitted purpose变化须新activation，test/formal不搬用 | G16：不原位retarget instance或复用旧active |
| 0759–0761 | 完整r34仍未选定definition/service/initial binding原fact唯一producer | G17–19：逐type新accepted决定后显式迁移，不靠Contract或host推writer |

G20只在列明父上记录member09:13–31的共同请求/本地原子提交/幂等/current重验上下文，
不复制成每字段直接source或把intent当已运输事实。binding早期immutable配置输入与
后续以binding为输入的ProviderConfigurationRevision不同，不能制造相互Digest依赖。

## 三表与原证据

- [disposition](traceability/r34_provider_disposition.csv)保原79父16列及状态，追加当前
  含义、owner/phase、机器覆盖限制、direct/context工作和C3/case状态。
- [sources](traceability/r34_provider_sources.csv)保12源十列（11 mapped+1标题metadata），
  加当前正文/联合ADR定位、所选父及工作反查。obligation_ids是原值，selected_parent_ids
  才是本片选择；metadata保原reason和空父，不推N/A。
- [work](traceability/r34_provider_work.csv)有19项direct与1项共同规则context工作，
  含原父/source反边、五类架构预期、实际适用与后继状态。

source→parent→work不把整段/整项工作条件扇出给每字段。共同规则与BP02R3采用句仅
作为additional_current_context，不伪造字段直接原文或新增父项。

CT10 [validator](../../spec/contract/candidates/provider_v1/validate_provider.py)具有native
身份/Ref/scope/binding与lifecycle history机械，仍是r27 synthetic范围。CT40
[encoding](../../spec/contract/candidates/provider_lifecycle_v1/ENCODING.md)明确protected
synthetic bridge、config/activation分离、命令幂等/本地intent及早期配置输入区别。
这里只静态复用实际入口，未改或重跑机器/fixture，不把issuer字串、current字段或合成cut
当真实认证/原源/全predicate/持久唯一性。CT40所选restricted test、formal unresolved
及更窄清理/fence profile也不自动成为全r34要求。

## 未闭范围

验证与审查见[记录](CT303_REVIEW.md)。三个producer工作仍blueprint_blocked，其余
open；C3全open、case全not_executed。未选917父、原case族、完整ADR fixture逐父迁移
和全域原子穷尽仍需后继。CT302无父source的79行与本片79父是不同集合，本片既不消费
也不关闭它们。真实source/current/合法读取、独立信任/隔离与物理安装执行停止点保持。
