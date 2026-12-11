"""Verify owner observations for one pending Workspace merge at an endpoint."""

from contextvars import ContextVar
from dataclasses import asdict, dataclass
import hashlib
import secrets
from typing import Callable

from . import endpoint_order as endpoint
from . import merge_admissions as merge
from . import safety_source_access as reads


_checking_endpoint = ContextVar('workspace_checking_endpoint', default=False)


@dataclass(frozen=True)
class AssignmentAuthorityObservation:
    assignment: merge.AssignmentObservation
    authentication_policy: merge.Ref


@dataclass(frozen=True)
class HolderBindingObservation:
    source: merge.Source
    lease: merge.LeaseBinding
    scope: endpoint.EndpointScope
    originating_run: merge.Ref
    ownership_generation: int
    authentication_policy: merge.Ref
    state: str


@dataclass(frozen=True)
class EndpointObservation:
    action: endpoint.ActionObservation
    installation: endpoint.Installation
    authenticated_holder: merge.Ref
    holder_binding: merge.Source
    authentication_policy: merge.Ref
    state: str


@dataclass(frozen=True)
class AuthorityCheck:
    action: endpoint.ActionObservation
    role: str
    source: merge.Source
    trust: reads.Trust
    challenge: str


@dataclass(frozen=True)
class AuthorityProof:
    payload_digest: str
    proof: bytes


@dataclass(frozen=True)
class EndpointAccess:
    binding: merge.Source
    authentication_policy: merge.Ref
    endpoint: merge.Ref
    endpoint_material: merge.Ref
    observed_at: int
    read_trust: Callable
    observe: Callable[[AuthorityCheck], AuthorityProof]
    verify: Callable


def observation_digest(observation):
    encoded = reads._encode('workspace-endpoint-authority-observation', asdict(observation))
    return 'sha256:' + hashlib.sha256(encoded).hexdigest()


def authority_message(check, digest):
    return reads._encode('workspace-endpoint-authority-proof', {
        'check': asdict(check), 'payload_digest': digest,
    })


def _trust_snapshot(entries, action, access):
    observations = tuple(access.read_trust(source.subject.issuer, action) for _, source, _ in entries)
    if not all(reads._trust(trust, source.subject.issuer, access.observed_at)
               and (role != 'endpoint' or trust.material == access.endpoint_material)
               for (role, source, _), trust in zip(entries, observations)):
        return None
    return observations


def compare_authorities(action, assignment, work, lease_use, installation, access):
    """Compare authentic observations after the prerequisites and endpoint order match."""
    request, lease = action.merge.request, action.merge.lease
    if (type(access) is not EndpointAccess or _checking_endpoint.get()
            or not merge._source(access.binding, merge.RESOURCE, 'ResourceHolderBinding')
            or access.binding.subject != lease.holder_binding
            or not merge._ref(access.authentication_policy, merge.AUTHORIZATION, 'HolderAuthenticationPolicy')
            or not merge._ref(access.endpoint, kind='ProtectedMutationEndpoint') or access.endpoint != action.endpoint
            or not merge._ref(access.endpoint_material, action.endpoint.issuer, 'SourceVerificationMaterial')
            or type(access.observed_at) is not int or not 0 <= access.observed_at < 2**63):
        return False

    binding = HolderBindingObservation(access.binding, lease, action.scope, request.originating_run,
                                       request.ownership_generation, access.authentication_policy, 'current')
    authenticated = EndpointObservation(action, installation, lease.holder, access.binding,
                                         access.authentication_policy, 'authenticated')
    entries = (
        ('assignment', action.merge.assignment, AssignmentAuthorityObservation(assignment, access.authentication_policy)),
        ('work-admission', action.merge.work, work),
        ('lease-use', action.merge.lease_use, lease_use),
        ('holder-binding', access.binding, binding),
        ('endpoint', action.source, authenticated),
    )
    checking = _checking_endpoint.set(True)
    try:
        trusts = _trust_snapshot(entries, action, access)
        if trusts is None:
            return False
        for (role, source, observation), trust in zip(entries, trusts):
            if _trust_snapshot(entries, action, access) != trusts:
                return False
            digest = observation_digest(observation)
            check = AuthorityCheck(action, role, source, trust, secrets.token_hex(32))
            attestation = access.observe(check)
            if (type(attestation) is not AuthorityProof
                    or type(attestation.payload_digest) is not str or attestation.payload_digest != digest
                    or type(attestation.proof) is not bytes or not attestation.proof
                    or access.verify(trust.material, authority_message(check, digest), attestation.proof) is not True):
                return False
        return _trust_snapshot(entries, action, access) == trusts
    except (LookupError, OSError, TypeError, ValueError):
        return False
    finally:
        _checking_endpoint.reset(checking)
