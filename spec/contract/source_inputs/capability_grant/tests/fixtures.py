"""Synthetic untrusted content/observations; no authenticated Grant, service or credentials."""
import copy
import grant_read as c

AUTH = 'BP03 Authorization Authority'


def identity(space, name, owner='fixture-lineage-owner'):
    return dict(space=space, namespace_owner=owner, local_identity=name)


def grant(kind, name, revision='1'):
    return dict(type=kind, authority=AUTH,
                identity=dict(identity(kind, name, AUTH), revision=revision),
                digest=c.digest(('synthetic-reference:' + kind + name + revision).encode()))


def target(space, name):
    return identity(space, name, 'fixture-execution-owner')


def binding(space, name):
    return dict(target=target(space, name), grant=grant(c.GRANT_FOR[space], 'grant-' + name))


def query(kind='child', client='a'):
    lineage = {k: identity(space, client + '-' + k) for k, space in (
        ('business_application', 'BusinessApplication'), ('client_application', 'ClientApplication'),
        ('tenant', 'Tenant'), ('principal', 'Principal'))}
    wo = binding('WorkOrder', client + '-wo')
    ancestors = [] if kind == 'workorder' else [wo]
    if kind in ('child', 'grandchild'):
        ancestors.append(binding('AgentRun', client + '-root'))
    if kind == 'grandchild':
        ancestors.append(binding('AgentRun', client + '-parent'))
    requested = wo if kind == 'workorder' else binding('AgentRun', client + '-' + kind)
    return dict(encoding='veronica-grant-read-query-jcs-v1',
                key=dict(authority=AUTH, domain='capability-grant.workorder', lineage=lineage, workorder=copy.deepcopy(wo['target'])),
                requested=requested, expected_ancestors=ancestors,
                context=dict(phase='protected_source_read', reader=dict(kind='tenant_principal', lineage=copy.deepcopy(lineage)),
                             purpose='fixture-source-inspection', request_id='fixture-read-1',
                             consumer_request_digest=c.digest(b'fixture-independent-consumer-request')))


def reply(q):
    return dict(encoding='veronica-grant-read-candidate-jcs-v1', issuer=AUTH,
                request_digest=c.digest(c.encode(q, 'GrantReadQuery')), key=copy.deepcopy(q['key']),
                observations=[dict(binding=copy.deepcopy(b), status='reported_current', head=copy.deepcopy(b['grant']))
                              for b in q['expected_ancestors'] + [q['requested']]],
                cut=dict(encoding='veronica-bp03-grant-current-cut-v1', authority=AUTH,
                         key=copy.deepcopy(q['key']), token='fixture-own-committed-cut'),
                read_access='reported_allowed', restrictions=[], gaps=[])


def unknown(q, status='unknown', access='reported_allowed'):
    r = reply(q)
    r['read_access'] = access
    r['cut'] = None
    for observation in r['observations']:
        observation.update(status=status, head=None)
    return r


def assess(q, r):
    return c.assess(c.encode(q, 'GrantReadQuery'), None if r is None else c.encode(r, 'GrantReadCandidate'))


def source(kind, name, authority='fixture-original-owner', revision='1'):
    return dict(type=kind, authority=authority,
                identity=dict(identity(kind, name, 'fixture-source-namespace'), revision=revision),
                digest=c.digest(('fixture-source:' + kind + name + revision).encode()))


def bound(name, value):
    payload = c.common.canonical_json(value)
    return dict(source=source('fixture-original-bound', name), source_encoding='fixture-unselected-bound-jcs',
                payload=payload.decode('utf8'), payload_digest=c.digest(payload))


def recut(value):
    value['source_cuts'] = [dict(source=copy.deepcopy(s), encoding='fixture-unverified-source-cut', locator='fixture-original-cut')
                            for s in c.native.declared_sources(value, c)]
    return value


def content_bundle(kind='child', client='a'):
    """Candidate bytes only, without authenticated issuance/current/closure."""
    q = query(kind, client)
    old_bindings = q['expected_ancestors'] + [q['requested']]
    bindings = []
    bodies = []
    raws = []
    root = target('AgentRun', client + '-root')
    for old in old_bindings:
        space = old['target']['space']
        relation = 'workorder' if space == 'WorkOrder' else 'root_run' if len(bindings) == 1 else 'child_run'
        identity_value = copy.deepcopy(old['grant']['identity'])
        value = dict(encoding='veronica-capability-grant-content-jcs-v1', type=old['grant']['type'], authority=AUTH,
                     identity=identity_value, key=copy.deepcopy(q['key']), target=copy.deepcopy(old['target']),
                     relationship=relation, root=copy.deepcopy(old['target'] if relation == 'root_run' else root),
                     direct_parent=copy.deepcopy(bindings[-1]['target']) if relation == 'child_run' else None,
                     ancestors=copy.deepcopy(bindings), actor=copy.deepcopy(q['context']['reader']),
                     sources={**{n:dict(gap='fixture-unverified-' + n) for n in
                                 ('commercial_grant','issuer_status','proposal','source_command','capability_port','capability_profile','actor_source','admission')},
                              **{n:dict(gap='fixture-unverified-' + n) for n in
                                 ('lineage_inputs','lifecycle_inputs','policy_inputs','authorization_inputs')}},
                     source_cuts=[], bounds={n:bound(client + '-' + n, dict(declared=n, limit='fixture'))
                                             for n in ('capability','target','purpose','operation','source_cut','time','use')},
                     purpose='fixture-grant-purpose', operation_boundary='fixture-operation-boundary',
                     idempotency_identity='fixture-derive-' + old['target']['local_identity'], payload_digest=c.digest(b'fixture-derivation-request'),
                     derivation=dict(comparison='expected_absence', predecessor=None),
                     creation_lineage=dict(kind='planned', creation_grant=None))
        recut(value)
        raw = c.encode(value, 'GrantContent')
        current = dict(target=copy.deepcopy(value['target']), grant=c.content_ref(raw))
        bodies.append(value)
        raws.append(raw)
        bindings.append(current)
    q['requested'] = bindings[-1]
    q['expected_ancestors'] = bindings[:-1]
    return q, reply(q), bodies, raws
