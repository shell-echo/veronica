# Execution completion settlement profile

CT127 is an unissued r28 finite serial reference profile. It inherits the exact
CT121 Execution owner and reconstructs complete CT126 Context publication/Inbox
source. Execution alone owns a completed work-obligation revision/current slot,
final Inbox receipt, exact source watermark and unsent local publication intent;
all commit atomically. CT126 generic consume remains refused. No synthetic
owner-state is used as the domain successor. Native Run/WorkOrder phases are
unchanged by settlement; original terminal predicates remain mandatory.

`Model(source, contract_inputs(), history=())` accepts complete raw CT126 source,
config, bridge, inputs and admitted command history. `settle(event, read)` requires
independent settlement authorization, current read permission and native destination
authorization/handling/technical Lease guards. `apply` is the original bounded
native restriction/progress path. `history()` is the ordered successor tail;
`work_history()` exposes inherited admission/native history. Recovery accepts no
snapshot or caller receipt. Returned data is detached; hidden state is typed-sealed.

Settlement is allowed after restrictions under the original ownership. Exact or
same-effect duplicate delivery returns one historical final receipt under fresh
read authority and cannot repeat a Workspace merge or admit work again. Only the
Execution work-specific outstanding barrier is removed. BP04 use and allocation
orphan obligations remain outstanding. Source publication knowledge remains
independent, including unknown or conflicting acknowledgements.

Run using admitted Python with `-I -S -B`, through this directory's run.py tests.
The launcher checks accepted r28, original pinned primitives and tools before and
after child tests. No dependencies, production transport, physical authentication/
fencing, concurrent durability, ownership-transfer settlement, Resource completion,
full-tree pause/close or higher maturity is delivered. See
[encoding](ENCODING.md) and [plan](../../../../plans/CT127_EXECUTION_COMPLETION_SETTLEMENT.md).

Work obligation current is obligation_current inside the original workspace_work
slot. The native current map and its closed WorkOrder/Run Schema stay unchanged.
