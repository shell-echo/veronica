# CT327 验证与独立审查

前候选 `0431c46` 因 merge bounds、复合 allocation key、cut manifest 与幂等上下文缺口
immutable rejected。当前 correction 只修这些精确不变量：record/cut/request/outbox 复合
key，merge bounds/source-cut disposition，cut duplicate/order，operation-context fingerprint。
修正candidate双独立审查已完成，最终各0/0/0；原三项finding闭合，旧候选保持immutable rejected。审查者先从accepted r36 member01/02、ADR-BP01-004-R2及CT326内容
推正常/边界/失败，再看SQLite事务代码与43项合成测试；不把内存SQLite提升物理durability。

作者测试与审查者独立静态结论分开；复用default/gpt-6-astra/high/fork_turns=none，
只读，不执行作者代码/tests、联网、改refs、再委派。实际backend metadata不可见。输入/
范围变化、未知被当成功、source/current/read/use或durability误提升时停止。全域C2/C3、
M1–M7、真实运行保持in_progress/closed边界。
