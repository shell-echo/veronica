"""Synthetic untrusted observations, with no Grant content, service or credentials."""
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
