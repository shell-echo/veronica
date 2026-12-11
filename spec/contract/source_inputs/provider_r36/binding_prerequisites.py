"""Compare selected Provider Binding inputs at a bounded preparation boundary."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import re

import provider
from definition_issuance import AUTHORITY


DEFINITION = 'ProviderDefinitionRef'
PROJECTION = 'ExternalProviderServiceRef'
PROFILE = 'CapabilityPortProfileRef'
SCOPE = 'CapabilityScopeRef'
CONFIGURATION = 'ProviderConfigurationRevision'
PORT_REVISION = 'CapabilityPortRevision'
GOVERNANCE = 'Capability Governance Authority'


@dataclass(frozen=True)
class Ref:
    kind: str
    space: str
    namespace_owner: str
    local_identity: str
    revision: str
    digest: str
    port_revision: Ref | None = None


@dataclass(frozen=True)
class Observation:
    ref: Ref
    cut_digest: str
    context_digest: str
    status: str
    applicability: str


@dataclass(frozen=True)
class ConfigurationBasis:
    ref: Ref
    role: str
    definition: Ref
    projection: Ref
    profiles: tuple[Ref, ...]
    scope: Ref
    setting_digests: tuple[str, ...]


@dataclass(frozen=True)
class Inputs:
    binding: bytes
    observations: tuple[Observation, ...]
    basis: ConfigurationBasis


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    checkpoint: str | None = None
    unresolved: bool = field(default=True, init=False)
    usable: bool = field(default=False, init=False)
    binding_issued: bool = field(default=False, init=False)


def _digest(value):
    return type(value) is str and re.fullmatch(r'sha256:[0-9a-f]{64}', value) is not None


def _ref(value, kind, *, owner=None):
    return (
        type(value) is Ref and type(value.kind) is str and value.kind == kind and _digest(value.digest)
        and all(provider._text(part) and '\0' not in part for part in (
            value.space, value.namespace_owner, value.local_identity, value.revision,
        ))
        and (owner is None or owner == value.namespace_owner)
        and (_ref(value.port_revision, PORT_REVISION, owner=GOVERNANCE)
             if kind == PROFILE else value.port_revision is None)
    )


def _ref_text(value):
    return provider.canonical(asdict(value)).decode('utf-8')


def _basis_refs(basis):
    provider.need(type(basis) is ConfigurationBasis and type(basis.role) is str
                  and basis.role == 'definition-bound-basis',
                  'definition-bound-basis-required')
    provider.need(_ref(basis.ref, CONFIGURATION, owner=AUTHORITY)
                  and _ref(basis.definition, DEFINITION, owner=AUTHORITY)
                  and _ref(basis.projection, PROJECTION, owner=AUTHORITY)
                  and _ref(basis.scope, SCOPE, owner=GOVERNANCE), 'typed-basis-reference')
    provider.need(type(basis.profiles) is tuple and bool(basis.profiles)
                  and all(_ref(revision, PROFILE, owner=GOVERNANCE) for revision in basis.profiles),
                  'typed-profile-set')
    port_digests = {}
    for profile in basis.profiles:
        port = profile.port_revision
        identity = (port.space, port.namespace_owner, port.local_identity, port.revision)
        provider.need(port_digests.setdefault(identity, port.digest) == port.digest,
                      'conflicting-port-revision')
    provider.need(type(basis.setting_digests) is tuple and bool(basis.setting_digests)
                  and all(_digest(item) for item in basis.setting_digests),
                  'typed-immutable-settings')
    content = asdict(basis)
    del content['ref']['digest']
    provider.need(basis.ref.digest == provider.digest(provider.canonical(content)),
                  'basis-content-digest')
    return (basis.definition, basis.projection, *basis.profiles, basis.scope, basis.ref)


def _binding_body(raw):
    provider.need(type(raw) is bytes and 0 < len(raw) <= 65_536, 'typed-binding-input')
    binding = json.loads(raw)
    provider.need(type(binding) is dict and binding.get('kind') == 'ProviderBindingRef',
                  'binding-kind')
    provider.need(set(binding) == {'kind', 'issuer', 'allocation', 'identity', 'lineage',
                                   'scope', 'payload', 'payload_digest'},
                  'binding-fields')
    provider._fact(binding, legacy_name_check=False)
    provider.need(set(binding['scope']) == {'purpose', 'visibility'}, 'binding-scope-fields')
    provider.need(all(identity['namespace_owner'] == 'Lineage Authority'
                      for identity in binding['lineage'].values()), 'binding-lineage-owner')
    provider.need(provider.canonical(binding) == raw, 'binding-content-or-key')
    return binding


def _check(value, expected_key):
    provider.need(type(value) is Inputs, 'typed-binding-input')
    binding = _binding_body(value.binding)
    provider.need(provider.canonical(provider._fact_key(binding)) == expected_key, 'binding-content-or-key')
    definition, projection, *profiles, scope, basis = _basis_refs(value.basis)
    refs = (definition, projection, *profiles, scope, basis)
    logical_ids = {(ref.kind, ref.space, ref.namespace_owner, ref.local_identity) for ref in refs}
    provider.need(len(logical_ids) == len(refs), 'duplicate-reference')
    provider.need(binding['payload'] == {
        'definition_ref': _ref_text(definition),
        'external_service_ref': _ref_text(projection),
        'port_profiles': [_ref_text(profile) for profile in profiles],
        'scope_ref': _ref_text(scope),
        'configuration_refs': [_ref_text(basis)],
    }, 'binding-basis-reference-mismatch')
    provider.need(type(value.observations) is tuple and len(value.observations) == len(refs),
                  'prerequisite-coverage')
    context = provider.digest(provider.canonical({
        'lineage': binding['lineage'],
        'scope': binding['scope'],
        'scope_ref': asdict(scope),
    }))
    for observed, required in zip(value.observations, refs):
        provider.need(type(observed) is Observation and _ref(observed.ref, required.kind)
                      and observed.ref == required
                      and _digest(observed.cut_digest), 'prerequisite-reference-or-cut')
        provider.need(_digest(observed.context_digest) and observed.context_digest == context,
                      'prerequisite-context-mismatch')
        provider.need(type(observed.status) is str and observed.status == 'current'
                      and type(observed.applicability) is str and observed.applicability == 'applicable',
                      'prerequisite-not-current-applicable')


def compare(expected, actual, *, expected_key):
    """Check both selections without issuing any Binding or verifying an origin."""
    if type(expected_key) is not bytes:
        return Result('unresolved', 'typed-binding-key')
    try:
        _check(expected, expected_key)
        _check(actual, expected_key)
        if expected != actual:
            return Result('blocked', 'binding-prerequisite-drift')
        checkpoint = provider.digest(provider.canonical({
            'binding_digest': provider.digest(actual.binding),
            'basis_digest': actual.basis.ref.digest,
            'observations': tuple(asdict(item) for item in actual.observations),
        }))
    except (KeyError, TypeError, ValueError, RecursionError) as error:
        return Result('unresolved', str(error))
    return Result('revalidated', 'binding-prerequisite-checkpoint-only', checkpoint)
