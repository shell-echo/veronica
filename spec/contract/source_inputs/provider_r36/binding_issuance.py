"""Finite owner-local Provider Binding issuance using the selected prerequisites."""

from dataclasses import dataclass, field, replace
import json

import binding_prerequisites as prerequisites
from definition_issuance import AUTHORITY, _check_head, _digest, _LocalIssuanceStore
import provider


BINDING = 'ProviderBindingRef'


@dataclass(frozen=True)
class LocalCurrent:
    checkpoint: str
    unresolved: bool = field(default=True, init=False)
    usable: bool = field(default=False, init=False)


def _read_ref(text, kind, owner):
    content = json.loads(text)
    provider.need(type(content) is dict, 'binding-stored-reference')
    port = content.get('port_revision')
    if kind == prerequisites.PROFILE and type(port) is dict:
        content['port_revision'] = prerequisites.Ref(**port)
    ref = prerequisites.Ref(**content)
    provider.need(prerequisites._ref(ref, kind, owner=owner)
                  and prerequisites._ref_text(ref) == text, 'binding-stored-reference')
    return ref


def _logical_identity(ref):
    return (ref.kind, ref.space, ref.namespace_owner, ref.local_identity)


def _payload_refs(payload):
    provider.need(len(payload['configuration_refs']) == 1, 'binding-basis-reference-count')
    governance = prerequisites.GOVERNANCE
    return (
        _read_ref(payload['definition_ref'], prerequisites.DEFINITION, AUTHORITY),
        _read_ref(payload['external_service_ref'], prerequisites.PROJECTION, AUTHORITY),
        _read_ref(payload['configuration_refs'][0], prerequisites.CONFIGURATION, AUTHORITY),
        _read_ref(payload['scope_ref'], prerequisites.SCOPE, governance),
        *(_read_ref(item, prerequisites.PROFILE, governance) for item in payload['port_profiles']),
    )


class BindingStore(_LocalIssuanceStore):
    """Commit one bounded Binding profile under a separately assigned key."""

    _kind = BINDING
    _profile = 'provider-binding-issuance-local-v1'

    @staticmethod
    def _encode_fact(fact):
        raw = provider.canonical(fact)
        prerequisites._binding_body(raw)
        _payload_refs(fact['payload'])
        return raw

    @staticmethod
    def _check_scope(previous, actual):
        old = _payload_refs(previous['payload'])
        new = _payload_refs(actual['payload'])
        provider.need(previous['lineage'] == actual['lineage'] and previous['scope'] == actual['scope']
                      and old[3:] == new[3:], 'binding-lineage-scope-or-profiles-conflict')
        provider.need(tuple(_logical_identity(ref) for ref in old[:3])
                      == tuple(_logical_identity(ref) for ref in new[:3]),
                      'binding-prerequisite-identity-conflict')

    def _snapshot(self):
        head, previous_fact, receipts = super()._snapshot()
        digests = {}
        for raw, _, _, _ in receipts.values():
            refs = _payload_refs(json.loads(raw)['payload'])
            port_revisions = tuple(ref.port_revision for ref in refs if ref.port_revision is not None)
            for ref in (*refs, *port_revisions):
                identity = (*_logical_identity(ref), ref.revision)
                provider.need(digests.setdefault(identity, ref.digest) == ref.digest,
                              'binding-prerequisite-digest-conflict')
        return head, previous_fact, receipts

    def _inputs(self, expected, actual):
        provider.need(type(actual) is prerequisites.Inputs, 'typed-binding-input')
        raw = actual.binding
        snapshot = replace(actual, binding=raw)
        checked = prerequisites.compare(expected, snapshot, expected_key=self._key)
        provider.need(checked.state == 'revalidated', checked.reason)
        return raw, checked.checkpoint

    def issue(self, request, *, expected, actual, predecessor):
        """Commit a new revision or replay a matching historical request."""
        raw, checkpoint = self._inputs(expected, actual)
        return self._issue(request, checkpoint, raw, predecessor)

    def recover(self, request, *, expected, actual, predecessor, expected_head):
        """Return a historical receipt from the selected local journal head."""
        raw, checkpoint = self._inputs(expected, actual)
        return self._recover(request, checkpoint, raw, predecessor, expected_head)

    def compare_local_current(self, *, expected_head, expected_fact_digest):
        """Compare one exact selection against the current owner-local snapshot."""
        _check_head(expected_head)
        provider.need(expected_head is not None, 'binding-current-selection')
        provider.need(_digest(expected_fact_digest), 'binding-current-fact-digest')
        with self._transaction(write=False):
            head, fact, _ = self._snapshot()
            provider.need(head == expected_head, 'binding-current-head-mismatch')
            fact_digest = provider.digest(provider.canonical(fact))
            provider.need(fact_digest == expected_fact_digest, 'binding-current-fact-mismatch')
            checkpoint = provider.digest(provider.canonical({
                'profile': 'provider-binding-local-current-v1',
                'key': json.loads(self._key),
                'revision': head.revision,
                'event_digest': head.event_digest,
                'fact_digest': fact_digest,
            }))
            return LocalCurrent(checkpoint)
