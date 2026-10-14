# CT59 Conversation and Memory governance consumption

This unissued finite candidate connects actual CT23 privacy and CT24 retention /
hold decisions to the actual CT08 Conversation / Memory model. It explicitly
selects accepted r27 and the unchanged owner implementations pinned in `pins.py`.
It does not change the original candidates or the CT56 immutable assembly.

The independent [plan](../../../../plans/CT59_CONVERSATION_MEMORY_PRIVACY_RETENTION_CONSUMPTION.md)
sets scope and ownership; [encoding](ENCODING.md) defines this finite adapter;
[trace](TRACE.md) connects source obligations, checks and tests.

From the repository root, with the already admitted local tool environment:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/conversation_governance_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/conversation_governance_v1/run.py tests
```

Both commands verify the accepted r27 package, exact owner files and admitted
runtime. `--tool-root /absolute/path/to/tools/contract` before the mode selects an
existing exact tool root for a no-Git export. No installation or network is used.

`Model` exposes owner issuance, explicit protected source observation and guarded
BP01 consumption. `check_read` is a read-only current query and always rechecks
privacy/lifecycle, including when the original BP01 operation is in history.
It requires a CT59 event; the old CT08 `compose_f01.py` does not automatically
acquire this new boundary. A future Context consumer must explicitly use the
guarded result and require `fixture_source_consumable`.

Ten actions are covered in a same-Principal fixture profile: Conversation read,
append, branch, share, revoke; Memory store, retrieve, merge, reuse, export.
Shared labels or membership do not grant access. Retention, hold and deletion
intent remain separate from privacy, handling, final authorization and BP04
physical facts. Every real-world permission flag remains false.

Protected authenticated and complete external inputs, original CT08 handling /
authorization / export / safety predicates and serial model ownership remain
premises. There is no live data access, physical deletion, distributed commit,
durable runtime, full Contract or Application qualification here.
