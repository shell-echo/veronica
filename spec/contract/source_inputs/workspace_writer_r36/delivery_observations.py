"""Verify selected Workspace delivery observations at the journal callbacks."""

from dataclasses import asdict, dataclass
import sqlite3

from . import completion_delivery as delivery
from . import merge_admissions as merge
from .handling_coverage import _digest


KINDS = {
    delivery.PublicationAttempt: 'ProtectedTransportObservation',
    delivery.PublicationAcknowledgement: 'ProtectedPublicationAcknowledgement',
    delivery.InboxAttempt: 'ProtectedDeliveryObservation',
}


@dataclass(frozen=True)
class ProtectedObservation:
    source: merge.Source
    action_digest: str
    payload: bytes


def observation_action_digest(attempt):
    """Bind the observation to the action fields that precede its own reference."""
    fields = asdict(attempt)
    del fields['observation']
    return _digest({'kind': KINDS[type(attempt)], 'action': fields})


def observation_digest(cut, action_digest, payload):
    return _digest({'cut': asdict(cut), 'action': action_digest,
                    'payload_digest': delivery._hash(payload), 'byte_length': len(payload)})


class DeliveryObservationVerifier:
    """Compare a protected snapshot against independent cuts and the exact action."""

    def __init__(self, *, transport_cut, acknowledgement_cut, delivery_cut, read_observation):
        cuts = (transport_cut, acknowledgement_cut, delivery_cut)
        if (not callable(read_observation) or len(KINDS) != len(cuts)
                or any(not merge._ref(item, kind='SourceCut') for item in cuts)):
            raise ValueError('workspace-delivery-observation-selection')
        self._cuts = dict(zip(KINDS, cuts))
        self._read = read_observation

    def verify(self, attempt):
        kind = KINDS.get(type(attempt))
        if kind is None:
            return False
        cut = self._cuts[type(attempt)]
        try:
            if not merge._ref(attempt.observation, cut.issuer, kind):
                return False
            publication = attempt if type(attempt) is delivery.PublicationAttempt else attempt.publication
            if type(publication) is not delivery.PublicationAttempt or type(publication.message) is not delivery.CompletionMessage:
                return False
            message = publication.message
            observed = self._read(attempt.observation)
            if (type(observed) is not ProtectedObservation or not merge._source(observed.source, cut.issuer, kind)
                    or observed.source.subject != attempt.observation or observed.source.cut != cut
                    or type(observed.payload) is not bytes or type(message.byte_length) is not int
                    or len(observed.payload) != message.byte_length
                    or type(observed.action_digest) is not str
                    or observed.action_digest != observation_action_digest(attempt)):
                return False
            return (delivery._hash(observed.payload) == message.payload_digest
                    and observation_digest(cut, observed.action_digest, observed.payload) == attempt.observation.digest)
        except (AttributeError, LookupError, OSError, RecursionError, sqlite3.Error, TypeError, ValueError):
            return False
