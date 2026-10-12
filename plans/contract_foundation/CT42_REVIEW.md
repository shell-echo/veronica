# CT42 Offering and deterministic selection review

Implementation and verification are in progress. No final acceptance is claimed.
Independent security/reliability and semantic reviews will inspect the exact combined
candidate, accepted r27 member09/ADR-BP02R3-002-R1, real CT40 consumption, deterministic
complete-candidate selection and protected BP01/BP03/BP04 boundaries. Current/no-Git
validation and relevant upstream regressions remain pending. No push is authorized;
full Contract and Application remain unfinished.

Initial core-only security/reliability review reported 0/0/0; semantic review reported
0 Blocker / 1 Major / 0 Minor. The Major concerns reuse of an old known-not-dispatched
observation after newer possible-dispatch knowledge. Main reproduced an incorrect selected
result after an incomplete known-not-dispatched observation, a possible-dispatch observation,
then reuse of the old observation. A per-selection current observation chain and pending-effect
boundary are implemented; explicit reconciliation references and fresh positive BP04 input
are required to clear known pending effects. Directed regression and exact combined-candidate
re-review remain before closure. No initial review is final acceptance.
