"""Declared immutable content consistency; no source authenticity or bound semantics."""


def is_gap(value):
    return type(value) is dict and set(value) == {'gap'}


def _source_ref(value, c):
    c.need(value['type'] == value['identity']['space'], 'content-source-kind')
    if value['type'] in c.GRANT_FOR.values():
        c._check(value, 'GrantRef')
    known = {
        'ExecutionGrantSnapshot': 'BP03 Authorization Authority',
        'ExecutionGrantStatusSnapshot': 'BP03 Authorization Authority',
        'WorkOrderAdmissionDecision': 'BP03 Authorization Authority',
        'OperationAuthorizationDecision': 'BP03 Authorization Authority',
    }
    if value['type'] in known:
        c.need(value['authority'] == known[value['type']] and 'revision' in value['identity'], 'content-known-source-owner')


def declared_sources(value, c):
    """All directly declared reference values; source_cuts cannot supply missing facts."""
    found = {}
    def walk(v):
        if type(v) is dict:
            if set(v) == {'type', 'authority', 'identity', 'digest'}:
                _source_ref(v, c)
                version = (*c.identity_key(v['identity']), v['identity'].get('revision'))
                c.need(version not in found or found[version] == v, 'content-source-conflict')
                found[version] = v
            else:
                for item in v.values():
                    walk(item)
        elif type(v) is list:
            for item in v:
                walk(item)
    for key, item in value.items():
        if key != 'source_cuts':
            walk(item)
    return sorted(found.values(), key=c.common.canonical_json)


def _value_candidates(value, c):
    for bound in value['bounds'].values():
        if is_gap(bound):
            continue
        raw = bound['payload'].encode('utf8')
        parsed = c.common.parse_json(raw)
        c._strings(parsed, identity_tokens=False)
        c.need(c.common.canonical_json(parsed) == raw, 'bound-value-canonical')
        c.need(c.digest(raw) == bound['payload_digest'], 'bound-value-digest')


def check_content(value, c):
    c._grant_ref(value)
    own = dict(target=value['target'], grant=content_reference(value, c.common.canonical_json(value), c))
    c._chain(value['key'], value['ancestors'] + [own])
    c.need(value['actor']['lineage'] == value['key']['lineage'], 'content-actor-lineage')
    relation = value['relationship']
    if value['type'] == 'WorkOrderCapabilityGrant':
        c.need(relation == 'workorder' and value['direct_parent'] is None, 'content-workorder-relation')
    elif relation == 'root_run':
        c.need(len(value['ancestors']) == 1 and value['root'] == value['target']
               and value['direct_parent'] is None, 'content-root-relation')
    else:
        c.need(relation == 'child_run' and len(value['ancestors']) >= 2, 'content-child-relation')
        c.need(value['root'] == value['ancestors'][1]['target']
               and value['direct_parent'] == value['ancestors'][-1]['target'], 'content-parent-relation')
    predecessor = value['derivation']['predecessor']
    initial = value['derivation']['comparison'] == 'expected_absence'
    c.need((predecessor is None) == initial, 'content-predecessor-required')
    if predecessor is not None:
        c.need(c.identity_key(predecessor['identity']) == c.identity_key(value['identity'])
               and predecessor['identity']['revision'] != value['identity']['revision'], 'content-predecessor-identity')
    creation = value['creation_lineage']
    if creation['kind'] == 'planned':
        c.need(creation['creation_grant'] is None, 'planned-creation-reference')
    else:
        c.need(not initial and creation['creation_grant'] is not None, 'existing-creation-lineage')
        if not is_gap(creation['creation_grant']):
            ref = creation['creation_grant']
            c.need(c.identity_key(ref['identity']) == c.identity_key(value['identity'])
                   and ref['identity']['revision'] != value['identity']['revision'], 'creation-grant-identity')
    sources = value['sources']
    for name, kind in (('commercial_grant', 'ExecutionGrantSnapshot'), ('issuer_status', 'ExecutionGrantStatusSnapshot'),
                       ('admission', 'WorkOrderAdmissionDecision')):
        if not is_gap(sources[name]):
            c.need(sources[name]['type'] == kind, 'content-source-role')
    if not is_gap(sources['proposal']):
        proposal = sources['proposal']
        c.need(proposal['authority'] == 'BP01 Execution Authority', 'content-proposal-owner')
        c.need(proposal['type'] not in (*c.GRANT_FOR.values(), 'WorkOrder', 'AgentRun',
                                      'OperationAuthorizationDecision', 'CredentialGrant'), 'content-proposal-not-execution')
    # None of these roles is a substitute location for a Grant or self-derived OAD.
    for name, source in sources.items():
        if type(source) is list:
            encoded = [c.common.canonical_json(x) for x in source]
            c.need(len(encoded) == len(set(encoded)), 'duplicate-content-source')
        for ref in source if type(source) is list else [source]:
            if is_gap(ref):
                continue
            c.need(ref['type'] not in c.GRANT_FOR.values(), 'content-source-role')
            if name in ('capability_port', 'capability_profile', 'actor_source', 'policy_inputs', 'lifecycle_inputs'):
                c.need(ref['type'] not in ('WorkOrder', 'AgentRun', 'ExecutionGrantSnapshot',
                       'ExecutionGrantStatusSnapshot', 'WorkOrderAdmissionDecision',
                       'OperationAuthorizationDecision', 'CredentialGrant'), 'content-source-role')
    _value_candidates(value, c)
    declared = declared_sources(value, c)
    self_identity = c.identity_key(value['identity'])
    allowed_history = [ref for ref in (predecessor, creation['creation_grant'])
                       if ref is not None and not is_gap(ref)]
    planned_targets = set()
    if creation['kind'] == 'planned':
        planned_targets.add(c.identity_key(value['target']))
        if relation in ('workorder', 'root_run'):
            planned_targets.update((c.identity_key(value['key']['workorder']), c.identity_key(value['root'])))
    for source in declared:
        identity = c.identity_key(source['identity'])
        if identity == self_identity:
            # Finite history support, no inference from revision spelling/order.
            c.need(not initial and source in allowed_history, 'content-self-source')
        if source['type'] in ('WorkOrder', 'AgentRun'):
            c.need(identity not in planned_targets, 'content-future-execution-source')
    cuts = value['source_cuts']
    c.need([x['source'] for x in cuts] == declared, 'content-source-cut-closure')
    for cut in cuts:
        c.need((cut['encoding'] is None) == (cut['locator'] is None), 'content-source-cut-pair')


def content_reference(value, raw, c):
    return dict(type=value['type'], authority=value['authority'], identity=value['identity'], digest=c.digest(raw))


def bind_contents(query, raws, c):
    c.need(type(raws) in (tuple, list) and len(raws) <= 17, 'content-set-limit')
    c.need(all(type(raw) is bytes for raw in raws), 'content-bytes-required')
    c.need(sum(map(len, raws)) <= 1048576, 'content-set-limit')
    expected = query['expected_ancestors'] + [query['requested']]
    by_ref = {c.common.canonical_json(x['grant']): i for i, x in enumerate(expected)}
    found = {}
    roots = []
    for raw in raws:
        value = c.decode(raw, 'GrantContent')
        key = c.common.canonical_json(content_reference(value, raw, c))
        c.need(key in by_ref, 'content-reference-binding')
        i = by_ref[key]
        c.need(i not in found, 'duplicate-grant-content')
        c.need(value['key'] == query['key'] and value['target'] == expected[i]['target'], 'content-target-key-binding')
        c.need(value['ancestors'] == expected[:i], 'content-ancestor-binding')
        roots.append(value['root'])
        found[i] = value
    c.need(not roots or all(x == roots[0] for x in roots), 'content-root-binding')
    return found if len(found) == len(expected) else None
