# CT328 correction：BP03 predicate snapshot 唯一性

前候选 `2d956ae6efc3bbabb010c9b023c38f1ea5dba119` 保持 immutable rejected history；
语义审查发现 `dict` 折叠重复 predicate key，可能将不完整/重复快照误认完整九类。
本 correction 只增加 predicate tuple 长度=9、key 集合唯一且精确覆盖九类的 fail-closed
检查，并补重复 key、非bool lawful-read、非tuple/非字符串 manifest 反例；其它 scope/未验证边界保持；精确增量双审最终各0/0/0；原两项finding闭合，旧候选保持immutable rejected。
