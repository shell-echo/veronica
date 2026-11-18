# CT329 r36 Memory 来源证据绑定

`in_progress / r36-memory-source-evidence`。范围是有限C3内容关系：对每个原始source ref
绑定独立issuer/role/mechanism/integrity/current observation/lawful disclosure proof，要求
expected evidence 与 actual evidence 全集、顺序、Digest、record/cut reference 完全一致。
未知、缺失、revoked、stale、unavailable、机制未声明或重复 ref fail-closed。输出仍
unresolved/不可usable，不认证真实issuer/source/current或普通读取。

复用 CT326 memory schema/codec 与 CT328 revalidation；不新增服务、密钥、网络、密码执行、
BP03 authority、物理 durability、M1–M7或Gate。tracked白名单为本计划、索引、STATUS、
contract_foundation对应计划/review/path和memory_r36 source_evidence.py/tests；精确候选双审待闭。
