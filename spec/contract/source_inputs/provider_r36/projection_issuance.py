"""Bounded issuance and historical recovery of one external-service projection."""

from dataclasses import dataclass, field, replace
import json

import provider
import projection_source_binding
from definition_issuance import AUTHORITY, _check_head, _LocalIssuanceStore, _text


@dataclass(frozen=True)
class LocalCurrent:
    checkpoint: str
    unresolved: bool = field(default=True, init=False)
    usable: bool = field(default=False, init=False)


class ProjectionStore(_LocalIssuanceStore):
    """Use a separately assigned connection for one selected projection key."""

    _kind = 'ExternalProviderServiceRef'
    _profile = 'provider-projection-issuance-local-v1'

    def __init__(self, connection, expected_key, *, expected_origin, create=False):
        provider.need(type(expected_origin) is tuple and len(expected_origin) == 2
                      and all(_text(part) for part in expected_origin)
                      and expected_origin[0] != AUTHORITY, 'projection-source-origin')
        self._origin = expected_origin
        super().__init__(connection, expected_key, create=create)

    def _store_binding(self):
        return provider.canonical({'key': json.loads(self._key), 'source_origin': self._origin})

    @staticmethod
    def _encode_fact(fact):
        raw = provider.encode(fact)
        projection_source_binding._projection(raw)
        return raw

    @staticmethod
    def _check_scope(previous, actual):
        provider.need(previous['lineage'] == actual['lineage']
                      and previous['scope'] == actual['scope']
                      and previous['payload'] == actual['payload'],
                      'projection-lineage-scope-or-source-conflict')

    def _projection_input(self, expected, actual):
        provider.need(type(actual) is projection_source_binding.ProjectionInput, 'typed-projection-input')
        raw = actual.projection
        snapshot = replace(actual, projection=raw)
        result = projection_source_binding.bind(expected, snapshot, expected_key=self._key)
        provider.need(result.state == 'revalidated', result.reason)
        provider.need((snapshot.source.issuer, snapshot.source.source_identity) == self._origin,
                      'projection-source-origin-mismatch')
        return raw, result.checkpoint_digest

    def issue(self, request, *, expected, actual, predecessor):
        """Record an immutable projection and the matching selected source checkpoint."""
        raw, checkpoint = self._projection_input(expected, actual)
        return self._issue(request, checkpoint, raw, predecessor)

    def recover(self, request, *, expected, actual, predecessor, expected_head):
        """Check the original observations and return its historical receipt."""
        raw, checkpoint = self._projection_input(expected, actual)
        return self._recover(request, checkpoint, raw, predecessor, expected_head)

    def compare_local_current(self, *, expected_head, issued, expected, actual):
        """Recheck the issued projection and its original source at the selected cut."""
        _check_head(expected_head)
        provider.need(expected_head is not None, 'projection-current-selection')
        issued_raw, issued_checkpoint = self._projection_input(issued, issued)
        raw, source_checkpoint = self._projection_input(expected, actual)
        provider.need(issued_raw == raw, 'projection-current-content-mismatch')
        provider.need(issued.source == actual.source, 'projection-current-source-drift')

        with self._transaction(write=False):
            head, _, receipts = self._snapshot()
            provider.need(head == expected_head, 'projection-current-head-mismatch')
            current_raw, current_checkpoint, _, receipt = next(reversed(receipts.values()))
            provider.need((issued_raw, issued_checkpoint) == (current_raw, current_checkpoint),
                          'projection-current-issuance-mismatch')
            checkpoint = provider.digest(provider.canonical({
                'profile': 'provider-projection-local-current-v1',
                'event_digest': head.event_digest,
                'fact_digest': receipt.fact_digest,
                'source_checkpoint': source_checkpoint,
            }))
            return LocalCurrent(checkpoint)
