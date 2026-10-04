# CT07 Context, Workspace and observation candidate

Unissued partial Contract candidate consuming accepted r27. See the
[plan](../../../../plans/CT07_CONTEXT_WORKSPACE_AND_OBSERVATION.md) and
[encoding boundaries](ENCODING.md). No real authorization, state dispatch, Artifact
eligibility, Contract acceptance or platform Gate is produced.

Run with the existing admitted tool tree; no installation is needed:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/context_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/context_v1/run.py tests
```

The launcher checks r27 acceptance and the exact admitted runtime/archive tree
before and after isolated execution. The same checks work in a no-Git export with
r27, this candidate, pinned CT01/CT02 helper files and the admitted tool tree.
`catalog.json` preserves exact bounded source sections; it is a checked projection,
not authority. Test factories materialize synthetic immutable records for the
independent expected outcomes in `fixtures/boundaries.json`.

Delivered boundaries: recursive immutable content/provenance cuts; declared roles,
precedence and governed-open modes; exact target/representation and capacity;
explicit coverage/loss/depth; read/fork/append-preserving merge CAS and replay;
complete checkpoint correspondence and migration/fresh-ownership inputs; client
snapshot/event relationships and explicit gaps. The fixture oracle binds all
source ancestors and owner predicates to the exact action and dependency closure.

Remaining work includes full BP02/BP03/BP04 decision schemas, actual CT06/domain
composition, Conversation/Memory owning records, all other Contract groups and
complete package/conformance/acceptance. This candidate does not establish a durable
recovery claim or real revocation/stream reliability. CT06 separately models the
single checkpoint continuation and execution transitions; CT07 does not apply them.
