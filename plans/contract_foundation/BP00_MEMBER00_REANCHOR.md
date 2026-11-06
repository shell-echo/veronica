# BP00 member00 的当前 r34 有限来源定位

原r29 member00的151来源单位已逐项定位到当前完整C1所选r34的同名成员：
150项原文逐字相同，1项为显式revision身份声明变化。新增160–167行的
commissioning说明沿用CT215的IN34-S001及六条已有叶/对应case要求；
原158行actor接口单列IN34-S028，保留其dependency_open边界。
见[映射JSON](bp00-member00-r34-reanchor.json)、[独立计划](../CT268_BP00_MEMBER00_SOURCE_REANCHOR.md)、
[校验入口](../../tools/source_trace_probe/README.md)及[审查](CT268_REVIEW.md)。

## 输入与映射含义

当前选择直接沿[完整C1输入](BLUEPRINT_INPUT_SCOPE.md)及
[包外预期](R34_BLUEPRINT_ACCEPTANCE.md)，未从JSON请求或路径自选revision。
旧r29输入只解释[原BP00来源表](traceability/bp00_sources.csv)及旧义务ID；
它不供给r34任何成员、接受记录或base。两版原文和原32表均保持。

映射逐行保留原unit、kind、section和义务引用，再列精确旧/新闭区间。
逐字定位按原section核对，不能全局替换路径、统一加offset、模糊匹配
或把相同文字移入另一上下文。唯一身份声明为M00-U0003的第5行，明确
记录revision替换，没有规范化领域语句。原负例表等后续源虽发生行位移，
仍逐项对实际文本核对。每个旧单位恰一次、无重叠且有序；旧/新成员的
非空行均有明确定位或新增段关联。**这是来源导航覆盖，不是原子义务
穷尽、旧义务在新上下文的语义迁移或151项功能完成。**

新增段直接关联[CT215原交付](R34_INITIAL_INSTALLATION_TRACE.md)的既有
source/leaf/case ID，不复制出第二套规则。外部commissioning principal
不成为OperationActorRef的新分支；只有Lineage按既有governed service
actor分支发行初始身份，原actor认证不授初始发行或操作许可。该上下文
补充不能被旧158行字节相同掩盖；原IN34-S028仍dependency_open。

## 校验范围及剩余义务

薄Adapter复用stdlib csv/json/hashlib，只检查固定输入和显式关联；不实现
通用Markdown parser、平台codec或信任/current服务。四个精确输入pin
阻止源码、原表或CT215表漂移后由映射自行改摘要求通过；C1五项匹配
只守既定选择，不重新证明完整包接受或独立发行认证。

正常/缺项/重复、旧行号误用、revision隐式升级、身份变化隐去、越界/
bool行号、旧义务/section重标、新段吞并、CT215边界丢失、来源漂移、
proof提升、非对象记录插入/替换、重复JSON键及往返均属于Repository检查。15个测试方法的
结果只反映校验器，不是原领域case执行。实际入口及六文件最小无Git输入读取一致，十一条白名单/20新链接/
UTF8-LF和diff检查通过；不称完整包或全项目无Git验收。独立双审初审同一P2已复现修复，最终各0/0/0。
修复先固定151项且全体对象，再比较未经筛选的完整ID；12个新增插入/
替换反例补齐前/中/尾null、scalar、array边界。原14测试不覆盖该遗漏，
不回填为初审全绿。

所有语义迁移、domain case执行、真实source/current认证、安装执行准入
及C2/C3整体关闭标志均为false。原32 CSV/旧已测范围、机器/Schema/
loader/锁与上游接受包不变；其它成员/ADR和跨域源适用性、C2/U2原owner
退出仍需后继逐源核定。CT267的认证停止点、kernel反证与五false保持，
本片没有候选/密码/SDK/VM执行、联网调查或旧制品重哈。
