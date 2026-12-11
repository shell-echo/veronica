# CT330 correction：Provider role/ref 与 future-bound 约束

前候选 `9a919b6219faf1d1a994952877fac91453ae53e6` 保持 immutable rejected。语义审查发现
basis/runtime role 未强制对应 ProviderDefinitionRef/ProviderBindingRef/definition/basis
引用，且 payload future 检查过窄。correction 固定：basis refs 必须包含 definition、
runtime refs 必须包含 binding、definition、basis 三类 exact kind；所有 role/fact payload
递归拒绝 activation/binding/definition/future 的未绑定控制引用，并补反例。其它有限
content、unresolved/不可用和真实source/current/activation边界保持。
