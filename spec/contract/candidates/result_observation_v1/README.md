# Actual root-result WorkOrder publication and reconnect candidate

Unissued, finite CT81 candidate under the accepted r27 Blueprint. The independent
[plan](../../../../plans/CT81_WORKORDER_RESULT_PUBLICATION_AND_RECONNECT.md)
defines its authority inputs, ownership, validation and remaining limits;
[encoding](ENCODING.md) defines this private mapping.

One actual CT78 single-root model supplies the source. Its full baseline history
replays original production, required nonempty result, root close and subsequent
fresh consume. The new entry stages its original WorkOrder close and one exact
CT30 outbox together. Native final consumer receipt/watermark appends the CT79
progress event. Original CT79 reauthorization and snapshot/event reconciliation
then observe the committed WorkOrder. Nothing publishes a fabricated closed source.

The constructor accepts a protected, fully replayed closing baseline; it does not
retroactively publish baseline history. Only the subsequent WorkOrder close is
newly published. Negative source knowledge is retained, including after closure;
observing a terminal fact is not permission to use its result or read Artifact
content. No extra Run, witness or content fields are exposed by the read.

Use existing admitted tools, without setup or dependency changes:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/result_observation_v1/run.py smoke
/usr/bin/python3 -I -S -B spec/contract/candidates/result_observation_v1/run.py tests
```

The locked suite has 32 unique methods; the three smoke methods overlap it.
For a no-Git export, pass `--tool-root` pointing to the existing admitted tool
directory; no environment is copied. No network/service/Kernel-chain invocation.
This is not a generic result observer, CT80 tree join, real durability/authentication
proof, full Contract/Application, platform Gate or production approval.
