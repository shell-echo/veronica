# r36 Provider convergence observation composition

This finite model encodes BP04 callback/poll convergence knowledge after a
protected CT350 attempt. It binds the exact operation, attempt, Provider
binding/configuration, protected Provider identity, callback endpoint or poll
cursor, authentication, payload Digest, source sequence, Lease fencing, and
observed time.

Duplicate observations replay; same source identity and sequence with different
content conflicts; terminal disagreement remains `unknown`. Cancel/revoke/
disconnect controls are retained separately, and late success never restores
permission or semantic completion. Reconciliation requires the exact current
unknown head and complete observation/control cut.

No network, Provider callback, delivery receipt, migration, artifact eligibility,
BP02 completion, BP01 recovery, or runtime/Gate action is performed.

`observed_at` 只作为受保护观察字段保存；模型不把它当作全局排序或 current
watermark，也不由本地时间推导 outcome。

```sh
/usr/bin/python3 -I -S -B spec/contract/source_inputs/provider_convergence_r36/run.py --suite all
```

Late observation/control retains the immutable historical head but marks pending_evidence. The next explicit reconciliation must include every accepted observation and control.
