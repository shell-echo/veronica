"""Independently selected trust bindings for the two dispatch fixture sources."""

from dataclasses import dataclass

import allocation as a
from consumer import HANDLING_AUTHORITY


SOURCE_ROLES = (('applicability', a.AUTHORIZATION), ('handling', HANDLING_AUTHORITY))
TRUST_BINDING = 'dispatch-fixture-trust-binding'
VERIFICATION_MATERIAL = 'dispatch-fixture-verification-material'
TRUST_CHECKPOINT = 'dispatch-fixture-trust-checkpoint'


@dataclass(frozen=True)
class TrustBinding:
    reference: a.Ref
    material: a.Ref
    boundary: a.Boundary
    valid_from: int
    expires_at: int


@dataclass(frozen=True)
class TrustCut:
    binding: TrustBinding
    checkpoint: a.Ref
    observed_at: int
    disposition: str


def _valid_binding(binding, boundary, owner):
    return (
        type(binding) is TrustBinding and a._ref(binding.reference, a.AUTHORIZATION, TRUST_BINDING)
        and a._ref(binding.material, owner, VERIFICATION_MATERIAL)
        and a._boundary(binding.boundary) and binding.boundary == boundary
        and type(binding.valid_from) is int and type(binding.expires_at) is int
        and 0 <= binding.valid_from < binding.expires_at
    )


def valid_selection(bindings, boundary):
    return valid_bindings(bindings, boundary, tuple(owner for _, owner in SOURCE_ROLES))


def valid_bindings(bindings, boundary, owners):
    if type(bindings) is not tuple or len(bindings) != len(owners):
        return False
    return (all(_valid_binding(binding, boundary, owner) for binding, owner in zip(bindings, owners))
            and len({binding.reference.identity for binding in bindings}) == len(bindings))


def read_current(binding, now, read_trust):
    if not binding.valid_from <= now < binding.expires_at:
        return None
    cut = read_trust(binding, now)
    if (type(cut) is not TrustCut
            or not _valid_binding(cut.binding, binding.boundary, binding.material.issuer)
            or cut.binding != binding
            or not a._ref(cut.checkpoint, a.AUTHORIZATION, TRUST_CHECKPOINT)
            or type(cut.observed_at) is not int or cut.observed_at != now
            or type(cut.disposition) is not str or cut.disposition != 'current'):
        return None
    return cut
