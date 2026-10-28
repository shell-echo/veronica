# Current WorkOrder root-result propagation with one closed child

An explicitly selected, unissued CT87 Contract candidate. It extends the unchanged
CT86 entry through a narrow adapter using its same CT58 execution writer, complete
journal, source owner and four fixed state segments. It does not issue a complete
ContractRevision, Application, Gate or production result.

For one same-Principal WorkOrder, root and one required direct child, fully replay
original CT83/CT86 owner inputs through actual child close, parent continuation and
parent-owned result close. The child is succeeded/closed and the root is closed
succeeded or failed; WorkOrder remains closing. No caller snapshot/seal is imported.
A new conformant original parent CT43 consume after root close must match the
original root result's operation/completion/invocation, output and current nonempty
Artifact/content. Its versioned WorkOrder witness includes the whole current tree,
original root close and complete source journal.

The exact results predicate enters original CT58 pure convergence and original
CT06 wo.close. Only native whole-tree comparison writes one WorkOrder terminal
revision/publication and propagates exact root outcome. Both Runs, immutable criteria
and original wait claim remain unchanged. Criteria/failure/handling/effects/cleanup
are independent protected native inputs, not conclusions of semantic completion.
Historical positive replay does not refresh source, create another successor or
restore business permission. Adverse source observations remain retained after
closure without rewriting execution history.

See [encoding](ENCODING.md), [implementation](validate_tree_workorder_result.py),
[tests](tests/test_tree_workorder_result.py) and
[plan](../../../../plans/CT87_TREE_WORKORDER_RESULT_PROPAGATION.md).

```sh
python3 -I -S -B spec/contract/candidates/tree_workorder_result_v1/run.py smoke
python3 -I -S -B spec/contract/candidates/tree_workorder_result_v1/run.py tests
```

The launcher verifies the exact CT86 family, transitive native pins, existing admitted
Darwin arm64 tools and strict accepted r27 tuple. Domain modules run only under the
admitted isolated Python, without setup/install or environment copy. Full suite is
26 unique methods; the three-method smoke is an overlapping subset.

Only this fixed two-Run tree / succeeded-or-failed root with nonempty own result is
selected. Failed/cancelled child, cancelled/no-result root, broader trees, new control/
recovery, further child result use, CT30 delivery and CT80/81 observation remain
separate. Real source authentication/latestness, physical cleanup/durable storage
and persistent dispute services remain protected/unproved. Original CT78/86 entries
and CT56 assembly do not automatically upgrade; full Contract/Application stay open.
