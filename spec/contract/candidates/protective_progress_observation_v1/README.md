# Minimal consumed protective progress observation candidate

The [plan](../../../../plans/CT102_PROTECTIVE_PROGRESS_CLIENT_OBSERVATION.md)
governs this private unissued snapshot profile. Complete raw CT101 replay must
prove final receipt, destination state and watermark. Only then derive minimal
progress from the exact native suspending parent: lineage/source ref, phase/null
outcome/ownership and original row digest/bytes/transaction. Unknown full Run fields
are omitted. Earlier source, publication and consuming transactions remain distinct.

Every client reconnect independently validates all eleven original CT07 predicates
and exact source/current/request/cut bindings. The single seq1 snapshot has an
explicitly verified event anchor. Requests contain no event replay range. Matching
cursor converges; absent/known event with stale or future sequence detects a gap
and converges from snapshot. Foreign stream, unknown/rebound event or nonempty
event request rejects. Reads and retries append no event or permission; responses
are detached and contain only the minimal progress/snapshot/anchor after predicates.

Twenty-six complete segments retain twenty raw source components, full material/
mapping/final, whole mutable CT30 owner, derived presentation and own inputs.
Aggregate16MiB plus equal seals; original64KiB client documents/128-record and
upstream bounds stay unchanged. Source owners are transient full validators.
Restore always replays raw source; a resolver or cache cannot substitute for it.

Run `python3 -I -S -B spec/contract/candidates/protective_progress_observation_v1/run.py tests`
with existing admitted tools. See [encoding](ENCODING.md). This observes only the
protected closed source cut; it is not full CT08/61/90 Run observation, global
latestness, actual client transport, physical fencing, completed suspension,
original transaction repair, durable storage, issued Contract or Application/Gate.
