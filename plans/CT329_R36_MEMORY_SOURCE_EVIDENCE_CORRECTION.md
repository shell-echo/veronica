# CT329 correction：来源证据完整覆盖与类型绑定

前候选 `6280dcab707a9e602672d0878d3410bac32c48c4` 保持 immutable rejected；边界审查发现
只检查 evidence ref 属于 refs，未要求全部覆盖/顺序对齐，且 issuer/role/mechanism/integrity/ref
缺少精确类型与 Digest 格式。correction 要求 `record_refs+cut_refs` 为 exact tuple[str]，
expected/actual Evidence 长度和 ref 序列逐项完全一致；role/issuer/mechanism/ref 为非空
字符串，integrity 为 `sha256:` 64位小写 Digest，status/lawful 保持精确枚举/布尔。补对应反例，
其它scope与未认证边界不变。
