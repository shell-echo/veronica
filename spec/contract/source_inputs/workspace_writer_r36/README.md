# r36 Workspace merge admission references

`compare_admissions` compares a selected merge and three independently observed
premises. Every exact subject and cut must come from its corresponding owner.
Context supplies the active assignment and selected Lease binding. Execution
supplies an admitted work record for that assignment, merge and execution cut.
Resource Lifecycle supplies the admitted use for that work record, the original
assignment and the exact resource key, allocation, Lease and holder binding.
Each causal reference includes the selected subject and its original source cut.
Each observation binds the same merge, full lineage, actor, purpose, ownership,
current head expectation, contribution cuts, policy and request identity.
The fixture's identity spaces match the typed reference and lineage slots and
require canonical UTF-8 NFC text.

A failed comparison returns blocked or unresolved. Each owner's historical
admission and outstanding obligation are available to that owner's reconciliation.
The comparison returns no mutation grant. It accepts source state as a normalized
fixture premise. Actual issuer authentication, source resolution and action-time
checks of current assignment, applicable predicates and physical ordering require
the corresponding implementations and evidence.

`compare_history` checks a separately selected, exact historical read request
against an allowed fixture admission before calling the receipt reader. It
compares the returned Context source and cut, original merge and idempotency
identity, and the fixture digest of the result and its three causal references.
Replay returns the original committed receipt as historical knowledge. The
caller supplies the observation of current lawful read eligibility for each call.

Run the finite tests from the repository root using the existing CPython 3.13
environment and default assertion mode.

```sh
mise exec python@3.13.16 -- python3.13 -I -S -B -c 'import sys, unittest; sys.path.insert(0,"spec/contract/source_inputs"); suite=unittest.defaultTestLoader.loadTestsFromName("workspace_writer_r36.test_merge_admissions"); raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())'
```

[CT536](../../../../plans/CT536_R36_WORKSPACE_MERGE_ADMISSIONS.md)
