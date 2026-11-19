# CT328 r36 Memory 新消费重验与撤销阻断

## Scope、状态与输入

`accepted有限C3 / r36-memory-use-revalidation`。基于accepted CT326内容与CT327 correction事务
关系，补Memory每次新selection/read/merge/representation/cross-session reuse的重验边界。
输入是精确immutable cut、来源水印、原source current和BP03 predicate当前快照及lawful read
证明；任何 revoked/deleted/expired/unavailable/unknown 或缺少完整当前predicate均 fail closed。
输出只表示有限 synthetic revalidation，不能认证真实issuer/source/current或授予普通读。

## 设计与Non-goals

复用成熟标准库 dataclass/JSON，保持不可变 cut identity/record lineage；不建第二 fact writer。
`revalidate(cut, observations, requested_use)` 检查：cut exact identity/ref、每选中record
source status与watermark、完整 BP03 predicates、lawful read proof、representation binding、
目的/范围/lineage匹配。历史 cut 可重复比较但不继承旧许可；新 purpose/lineage/representation
需再次满足。返回 immutable result：`eligible=False` 或 `unresolved=True`，没有 read/use/grant
标志。unknown 与负状态拒绝；replay 仅返回相同观察结果，不刷新权限。无真实存储、source
service、BP03 authority、普通读取、数据释放、new effect、M1–M7或物理 durability。

## 白名单、验证与审查

tracked：本计划、plans/README.md、STATUS.md；contract_foundation下R36_MEMORY_USE_REVALIDATION.md、
CT328_REVIEW.md、C2_C3_COMPLETION_PATH.md；memory_r36下memory_use.py、tests/test_memory_use.py、
README增补。私有收据.checks/ct328-20261118/。测试覆盖完整/缺失/unknown/revoked/deleted/
expired/unavailable/current drift、predicate缺项/denied、lawful read缺失、purpose/lineage/
representation drift、历史重放及全false flags；current/noGit、AST/JSON/links/UTF8LF/diff check。
两位独立reviewer只读从accepted r36及前两片推场景，最终各0/0/0；修正 malformed、
空白/wildcard、duplicate record 与 typed container 边界后，Memory launcher 64/64、
py_compile、git diff-check通过。结果仍不授 read/use、不产生副作用；真实 source/current、
合法读取、物理 durability、M1–M7及全域 C2/C3 未闭。
