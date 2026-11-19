"""Finite composition of Provider source evidence and current revalidation."""
from dataclasses import dataclass

from provider_current import revalidate as revalidate_current
from provider_source import verify as verify_source


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    source_revalidated: bool = False
    current_revalidated: bool = False
    revalidated: bool = False
    unresolved: bool = True
    usable: bool = False
    source_verified: bool = False
    current_verified: bool = False
    read_authorized: bool = False
    use_authorized: bool = False
    activation_authorized: bool = False


def compose(source_expected, source_actual, source_refs, observation, request):
    source = verify_source(source_expected, source_actual, source_refs)
    if source.state != 'revalidated':
        return Result(source.state, 'source-' + source.reason)
    if observation is None or getattr(observation, 'source_refs', None) != source_refs:
        return Result('unresolved', 'source-current-binding', source_revalidated=True)
    request_lineage = getattr(request, 'lineage', None)
    source_lineages = tuple(getattr(item, 'lineage', None) for item in source_expected)
    if (
        not request_lineage
        or any(lineage != request_lineage for lineage in source_lineages)
        or getattr(observation, 'lineage', None) != request_lineage
    ):
        return Result('unresolved', 'source-current-binding', source_revalidated=True)
    current = revalidate_current(observation, request)
    if current.state != 'revalidated':
        return Result(current.state, 'current-' + current.reason,
                      source_revalidated=True)
    return Result(
        'revalidated', 'source-current-checkpoint-only',
        source_revalidated=True, current_revalidated=True, revalidated=True,
    )
