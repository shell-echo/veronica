# CT61 publication and client reconnect review

Implementation and verification are in progress. Independent exact-candidate
initial reviews found one P1 semantic finding and one P2 security finding. Both
were reproduced: a Run delivered before its newly referenced WorkOrder could be
reported current; pending delivery returned gap status before authorization.
The plan was updated before correction. The current correction requires exact
WorkOrder dependency delivery and checks the request/source/current predicates
before reporting any gap. Both delivery orders and refused/malformed requests
during pending delivery are covered. Correction verification and exact-candidate
re-review remain pending; no acceptance claim.
Scope, authority and limits are in the [independent plan](../CT61_EXECUTION_PUBLICATION_AND_CLIENT_RECONNECT.md).
