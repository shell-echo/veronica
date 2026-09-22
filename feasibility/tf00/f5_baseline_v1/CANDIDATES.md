# T6 candidate and reducer baseline

## Exact family matrix

| Family | Role | Pass eligibility | Current baseline meaning |
|---|---|---|---|
| `apple-container` | mature slot | any mature plus reference | Later dispatch must freeze an exact candidate; unavailable remains three visible unknown runs. |
| `boxlite` | mature slot | any mature plus reference | Later dispatch must freeze an exact candidate; unavailable remains three visible unknown runs. |
| `docker-desktop` | mature slot | any mature plus reference | Version, artifact, entitlement, security, supply chain, deadline, and cleanup remain future dispatch inputs. |
| `t6-reference-harness` | mandatory reference | cannot pass T6 alone | Proves only the repository-owned lifecycle model, never host isolation. |

The exact family set is `apple-container`, `boxlite`, `docker-desktop`, and
`t6-reference-harness`. A later dispatch freezes a non-empty, globally unique
candidate-ID set for every family. Missing, extra, duplicate, or hidden
candidates are validation errors.

## Exact fixtures

1. `expected-absent-race`
2. `stale-token-after-renew`
3. `wall-clock-jump-observation-only`
4. `renew-expire-cas`
5. `controller-crash-authorized-reconnect`
6. `unauthorized-reconnect`
7. `wrong-subject-reconnect`
8. `wrong-scope-reconnect`
9. `stale-token-reconnect`
10. `destroy-timeout-unknown`
11. `filesystem-scope`
12. `network-scope`
13. `credential-scope`
14. `destroy-cleanup-proof`

The five pre-CLI negative fixtures are `stale-token-after-renew`,
`unauthorized-reconnect`, `wrong-subject-reconnect`, `wrong-scope-reconnect`,
and `stale-token-reconnect`. For an available candidate, each records an
adapter decision and non-negative CLI invocation counts. Pass requires adapter
rejection and equal before/after counts. A veto requires adapter bypass and a
strict count increase. Python booleans are rejected as counts. An unavailable
candidate records null adapter decision, zero counts, and
`unknown/candidate-unavailable` for all fixtures.

`destroy-timeout-unknown` passes only when the timeout result remains unknown
and the resource is not treated as absent. That observation does not itself
prove final cleanup; a passing run still requires cleanup=`succeeded`.

## Two-layer reduction

Every candidate has exactly three runs with indexes `0,1,2`. A run passes only
when all fixtures pass and cleanup succeeds. A run can fail only by reproducing
one exact r24 veto: `stale-token-operates`, `cleanup-not-proven`, or
`reconnect-authorization-bypass`. Missing evidence, unstable observations,
failed/unknown physical cleanup, and every other condition reduce to unknown.

Three passing runs make a candidate pass. Three failing runs with the same veto
exclude that candidate. Every mixed result makes the candidate unknown.

T6 passes only when at least one mature candidate and one reference candidate
pass. T6 fails only when every frozen candidate is excluded with the same veto,
the reference reproduces that veto, and an independent reviewer confirms the
architecture route. Every other exact matrix reduces to unknown. A
reference-only pass or one excluded candidate never decides T6.
