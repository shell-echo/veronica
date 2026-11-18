# r36 Memory 新消费重验

[CT328](../CT328_R36_MEMORY_USE_REVALIDATION.md)只补每次新消费重验：精确cut/record refs、
source watermark/current、完整BP03 predicates、lawful read、目的/范围/lineage及representation
逐项绑定。revoked/deleted/expired/unavailable/unknown或缺项拒绝，历史重放不刷新许可。
这是有限内容关系，不是source/current/issuer或普通合法读取证明；物理事务/真实producer/
M1–M7/全域C2C3继续。
