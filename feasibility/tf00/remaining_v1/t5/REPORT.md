# T5 provider replacement

Current result: **standalone T5 pass**. Independent result review confirmed the technical evidence;
its stale-plan-wording finding was corrected without changing raw records. All T5 invocations are
consumed and no further T5 execution is needed. This is a bounded synthetic
feasibility observation, not a Contract, PublicExtensionPort qualification, product provider
integration or technology selection.

The two F1 families each completed three exact runs. The HTTP/SSE provider uses the standard library
HTTP handler over one private Unix socket and SQLite state. The subprocess/stdio provider uses
independent NDJSON command handling and process-owned memory. The same Consumer was switched
HTTP → stdio → HTTP with equal id/status/output results and no Consumer implementation change.
Private envelope fields are stripped and private normalized fields/wrong identities are rejected.

There are 54 recorded fixture groups across six runs, plus three same-Consumer replacement results.
Each run includes idempotency, conflicting payload identity, cancel/late invocation, private/wrong-ID
rejection, scheduled duplicate delivery, deliberately discarded response and actual provider
SIGKILL/restart. All six kills report exit -9. Discarded response is a caller omission, not a physical
packet-loss claim; stdio restart uses a fresh identity and makes no durable-state preservation claim.
F1 seed 96/width one schedules duplicate-delivery for each index; both candidate families reduce to
pass under the unchanged F1 reducer. Twenty-one offline tests validate relevant negative branches.

## Evidence and cleanup

Current raw records are attempts/unix-http/{START,OBSERVATION,RESULT}.json. START binds the exact
reviewed candidate and predecessor result. The received RESULT reports no errors, cleanup=true,
six passed runs, six actual provider kills, zero TCP listeners, maximum two simultaneous owned
children including observers, 58,867,712 bytes observed peak RSS and 76,750 bytes peak scratch.
Eighty-nine total children were reaped, including short-lived listener observers; this is not the
concurrent process count. The exclusive scratch directory is absent.

Ten same-policy canary denials passed: two policy variants each reject outside file read/write,
unlisted process execution, wildcard TCP listen and loopback TCP connect. `network=true` in the raw
sandbox_checks field names the HTTP variant for historical fixture labeling; its actual policy has
no TCP grant and allows AF_UNIX only at the exact owned provider.sock path. The socket is removed
only after its process is reaped. No external provider, credential or business data was used.

## Deviations and limits

The original attempt and attempts/listen-probe remain immutable reviewed unknowns. They stopped
before provider runs and cleaned up. The second demonstrated that Seatbelt's inbound localhost
filter did not prevent a wildcard listener. The corrected design removes that grant entirely and
uses HTTP/SSE over AF_UNIX. This preserves T5's two materially different implementations and minimal
normalized boundary; it does not prove TCP routing, Internet compatibility or untrusted plugin safety.

Host Python is the existing 3.9.6. Resource peaks are observations, not hard RSS limits. Real SIGKILL
of the outer controller, machine failure or storage failure can require manual recovery. Initial
and corrected raw records retain their own identity and never become successful retroactively.
The new host-network finding also limits generalization of old TCP sandbox claims; actual earlier
T2/T3 loopback observations remain distinct from an OS guarantee against malicious wildcard binds.
T6/T7 and BP05 eligibility are separate work items.
