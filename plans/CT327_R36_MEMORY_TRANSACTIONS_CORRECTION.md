# CT327 correction：Memory 事务 key、merge bounds 与 cut manifest

## 状态与前置

`in_progress / correction`。前一候选 `0431c46db1b0b1515be5eb4bf9ff56d4ae7f1333`
因独立语义审查发现三项事务不变量缺口而 immutable rejected，不原位修复、不接受。
本 successor 只修正 exact allocation+identity key、merge bounds 与 ordered manifest，
并将 request/outbox 幂等命名空间绑定 allocation；merge disposition 将 exact expected revision、bounds、source cuts 纳入请求指纹和结果；其余 CT327 scope、合成SQLite和未验证
物理durability边界保持。

## 发现、修正与验收

- record/cut/request/outbox 使用复合 `(allocation, logical identity/request)` 主键；
  所有 lookup/CAS/replay/publication 查询带 exact allocation，跨 allocation 同名不冲突。
- merge 接收 declared bounds，读取目标 max bounds并拒绝 widened/changed bounds；source
  cuts只验证存在并保持 target-only。
- cut manifest 要求有限有序 `(allocation, record identity, revision)` 成员且无重复；
  每成员以完整 exact tuple 验证，顺序按输入保存。
- 新反例覆盖跨 allocation、merge widen、duplicate/reordered manifest、changed request
  payload；43项旧测试与新增测试均通过，current/noGit和白名单路径核对通过。

## Non-goals与审查

不实现物理durability、崩溃竞态证明、真实source/current/BP03/read/use或M1–M7。新
candidate 冻结后两位独立 reviewer 只读静态复核 exact increment；finding未闭不接受。
