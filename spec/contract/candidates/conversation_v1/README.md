# CT08 Conversation, Memory and F01 composition

Unissued partial Contract candidate under accepted r27. This finite offline model
adds Conversation/branch/turn/message/history and Memory records, current action
predicates, expected-current successors and source correspondence to CT06/CT07.
It does not issue real owner decisions, establish a platform Gate or run an agent.

Use the admitted local tool directory. From the repository root:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/conversation_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/conversation_v1/run.py tests
```

The launcher verifies accepted r27 and the complete admitted interpreter/package
bytes before and after execution. It performs no acquisition, installation or
network access and works without Git. [Encoding](ENCODING.md) states the exact
finite profile, ownership limits and composition APIs. [Plan](../../../../plans/CT08_CONVERSATION_MEMORY_AND_F01_COMPOSITION.md)
records inputs, verification and remaining scope.

Ten action scenarios cover Conversation read/append/branch/share/revoke and Memory
store/retrieve/merge/reuse/export. Adversarial tests cover proofs, ancestry, privacy,
reference drift, replay, current-head races and exact execution/checkpoint mapping.
The fixture oracle can deliberately assert permit; it is not a live trust verifier.
