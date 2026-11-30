"""Verify internal references in the bounded r36 synthetic Contract profile."""

import json

from .subject import DIGEST, Result, compare, digest_bytes


PROFILE = 'r36-contract-member-references-fixture-v1'
REFERENCE_ROLES = {
    'schema': (),
    'fixture': ('schema',),
    'conformance': ('schema', 'fixture'),
}


def _decode(payload):
    # All strings in this fixture have identifiers or digests bounded by CT480.
    if len(payload.data) > 1024:
        raise ValueError('fixture document too large')
    document = json.loads(payload.data.decode('ascii'))
    roles = REFERENCE_ROLES[payload.role]
    if type(document) is not dict or document.keys() != {'profile', 'role', 'name', *roles}:
        raise ValueError('fixture document fields')
    if (document['profile'], document['role'], document['name']) != (PROFILE, payload.role, payload.name):
        raise ValueError('fixture document identity')
    if json.dumps(document, sort_keys=True, separators=(',', ':')).encode('ascii') != payload.data:
        raise ValueError('fixture document encoding')
    return document


def _resolve(reference, role, declarations):
    if type(reference) is not dict or reference.keys() != {'role', 'name', 'digest'}:
        return None
    name, digest = reference['name'], reference['digest']
    if reference['role'] != role or type(name) is not str or type(digest) is not str:
        return None
    key = (role, name)
    if DIGEST.fullmatch(digest) and declarations.get(key) == digest:
        return key
    return None


def compare_member_references(expected, observed, payloads, *, root):
    """Compare selected bytes, then check each reference in those same bytes."""
    comparison = compare(expected, observed, payloads, root=root)
    if comparison.state != 'revalidated':
        return comparison

    declarations = {(member.role, member.name): member.digest for member in observed.members}
    references = {}
    for payload in payloads:
        try:
            document = _decode(payload)
        except (ValueError, RecursionError):
            return Result('blocked', 'contract-member-document')
        targets = tuple(_resolve(document[role], role, declarations)
                        for role in REFERENCE_ROLES[payload.role])
        if None in targets:
            return Result('blocked', 'contract-internal-member-reference')
        references[payload.role, payload.name] = targets

    reachable = set()
    for key, targets in references.items():
        if key[0] != 'conformance':
            continue
        schema, fixture = targets
        if references[fixture] != (schema,):
            return Result('blocked', 'contract-conformance-fixture-schema')
        reachable.update((schema, fixture))
    if reachable != {key for key in declarations if key[0] != 'conformance'}:
        return Result('blocked', 'contract-unreferenced-member')

    checkpoint = digest_bytes((PROFILE + '\n' + comparison.checkpoint).encode('ascii'))
    return Result('revalidated', 'contract-member-references-comparison-only', checkpoint)
