"""Bind one finite external-service projection to selected source and read observations."""

from dataclasses import asdict, dataclass, field
import json

import provider
import provider_source
import source_trust_read


MAX_PROJECTION_BYTES = 65_536


@dataclass(frozen=True)
class ProjectionInput:
    projection: bytes
    source: provider_source.SourceEvidence
    read: source_trust_read.TrustReadInput


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    checkpoint_digest: str | None = None
    unresolved: bool = field(default=True, init=False)
    usable: bool = field(default=False, init=False)
    source_authenticated: bool = field(default=False, init=False)
    source_current: bool = field(default=False, init=False)
    read_authorized: bool = field(default=False, init=False)
    projection_issued: bool = field(default=False, init=False)


def _projection(raw):
    provider.need(type(raw) is bytes and 0 < len(raw) <= MAX_PROJECTION_BYTES,
                  'projection-bytes')
    value = json.loads(raw)
    provider.need(type(value) is dict and value.get('kind') == 'ExternalProviderServiceRef',
                  'projection-kind')
    provider.need(set(value) == {'kind', 'issuer', 'allocation', 'identity', 'lineage',
                                'scope', 'payload', 'payload_digest'}, 'projection-fields')
    provider.need(provider.encode(value) == raw, 'projection-canonical-content')
    provider.need(set(value['scope']) == {'purpose', 'visibility'}
                  and all(provider._text(item) for item in value['payload'].values()),
                  'projection-finite-profile')
    return value


def bind(expected, actual, *, expected_key):
    """Check exact content and cross-layer premises at the candidate projection boundary."""
    for candidate in (expected, actual):
        if (type(candidate) is not ProjectionInput
                or type(candidate.source) is not provider_source.SourceEvidence
                or type(candidate.read) is not source_trust_read.TrustReadInput):
            return Result('unresolved', 'typed-projection-input')
    if type(expected_key) is not bytes:
        return Result('unresolved', 'typed-projection-key')
    if type(expected.projection) is not bytes or type(actual.projection) is not bytes:
        return Result('unresolved', 'typed-projection-bytes')
    if expected.projection != actual.projection:
        return Result('blocked', 'projection-content-drift')

    try:
        projection = _projection(actual.projection)
        if provider.canonical(provider.key(projection)) != expected_key:
            return Result('blocked', 'projection-key-drift')
    except (TypeError, ValueError, RecursionError):
        return Result('unresolved', 'malformed-projection-content')

    source_ref = projection['payload']['source']
    source_result = provider_source.verify((expected.source,), (actual.source,), (source_ref,))
    if source_result.state != 'revalidated':
        return Result(source_result.state, 'source-' + source_result.reason)
    if actual.source.lawful_disclosure is not True:
        return Result('unresolved', 'source-lawful-disclosure-missing')
    read_result = source_trust_read.bind(expected.read, actual.read)
    if read_result.state != 'revalidated':
        return Result(read_result.state, 'read-' + read_result.reason)

    source, read = actual.source, actual.read
    if source.issuer == projection['issuer']:
        return Result('blocked', 'original-source-owner-required')
    if (source.ref, source.issuer, source.source_identity, source.source_revision, source.integrity) != (
            read.source_ref, read.source_owner, read.source_identity, read.source_revision, read.source_integrity):
        return Result('blocked', 'projection-source-read-mismatch')
    # Encode the full typed identity, including space and namespace owner.
    lineage = tuple(
        (name, provider.canonical(projection['lineage'][name]).decode('utf-8'))
        for name in provider_source.LINEAGE
    )
    if source.lineage != lineage or read.lineage != lineage:
        return Result('blocked', 'projection-lineage-mismatch')

    if (read.target_ref != source_ref or read.action != 'read'
            or read.purpose != projection['scope']['purpose']
            or read.scope != (projection['scope']['visibility'], dict(lineage)['tenant'])):
        return Result('blocked', 'projection-read-boundary-mismatch')
    try:
        checkpoint = provider.digest(provider.canonical({
            'projection_digest': provider.digest(actual.projection),
            'source_observation': asdict(source),
            'trust_read_observation': asdict(read),
        }))
    except UnicodeEncodeError:
        return Result('unresolved', 'unencodable-projection-observation')
    return Result('revalidated', 'projection-source-checkpoint-only', checkpoint)
