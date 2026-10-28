"""Independent untrusted projection read observations, never BA issuer-current."""
QUERY = 'CommercialProjectionReadQuery'
CANDIDATE = 'CommercialProjectionReadCandidate'
ACCESS = 'ProjectionReadAccessBasis'
KINDS = (QUERY, CANDIDATE, ACCESS)
ACCESS_FIELDS = ('action', 'representation', 'destination', 'environment')
ROLES = ('commercial_grant', 'issuer_status')
BASE = ('authorization', 'authorization_scope_digest', 'grant_request_digest', 'context', 'selections', 'issuer_source')
SCOPE = (*BASE, 'role', 'requested', 'access')
FRONTIER = ('unresolved', 'commercial-projection-read-content-frontier')


def scope_digest(value, c):
    return c.digest(c.common.canonical_json({k: value[k] for k in SCOPE}))


def check(value, kind, c):
    if kind == ACCESS:
        _check_access_basis(value, c)
        return
    _access_refs(value['access'], c)
    c.spawn_authorization_native._oad(value['authorization'], c)
    for profile in (c.commercial.GRANT, c.commercial.STATUS):
        c.commercial._projection(value['selections'][profile['slot']], c, profile)
    c.need(value['requested'] == value['selections'][value['role']], 'projection-read-requested-role')
    c.need(value['issuer_source']['issuer'] == value['context']['reader']['lineage']['business_application'],
           'projection-read-issuer-lineage')
    if kind == QUERY:
        return
    check_observation(value, scope_digest(value, c), c, prefix='projection-read')


def check_observation(value, expected_scope_digest, c, *, prefix):
    """Shared reported-knowledge shape; never authenticates either source."""
    cut = value['cut']
    if cut is not None:
        c.need(cut['role'] == value['role'] and cut['requested'] == value['requested']
               and cut['scope_digest'] == expected_scope_digest, prefix + '-cut-binding')
    if value['read_access'] != 'reported_allowed':
        c.need(cut is None, prefix + '-cut-without-access')
    if value['currentness'] in c.spawn_authorization_reader.KNOWN:
        c.need(cut is not None and value['read_access'] == 'reported_allowed', prefix + '-current-cut-required')
    c._unique_ordered(value['gaps'], prefix + '-gap-order')


def _access_refs(value, c):
    for field in ('destination', 'environment'):
        if not c.native.is_gap(value[field]):
            c.native._source_ref(value[field], c)


def _check_access_basis(value, c):
    profile = c.commercial.GRANT if value['role'] == 'commercial_grant' else c.commercial.STATUS
    c.commercial._projection(value['source'], c, profile)
    _access_refs(value, c)
    handling = value['handling']
    if not c.native.is_gap(handling):
        c.native._source_ref(handling, c)
        c.need(handling['type'] == 'DataHandlingDecision' and handling['authority'] == 'Data Handling Authority'
               and 'revision' in handling['identity'], 'projection-access-handling-owner-version')
    if not c.native.is_gap(value['read_authorization']):
        c.spawn_authorization_native._oad(value['read_authorization'], c)
    for source in value['authentication_sources'].values():
        if c.native.is_gap(source):
            continue
        c.native._source_ref(source, c)
        c.need(source['type'] not in (*c.spawn_authorization_native.TRANSPORT, *c.GRANT_FOR.values(),
               'DataHandlingDecision', 'OperationAuthorizationDecision', 'CredentialGrant',
               'WorkOrderAdmissionDecision', 'ExecutionGrantSnapshot', 'ExecutionGrantStatusSnapshot',
               'WorkOrder', 'AgentRun'), 'projection-access-authentication-upstream-role')
    c.native.declared_sources(value, c)


def _required_gap(value, c):
    return (c.spawn_authorization_native._gaps(value)
            or any('revision' not in r['identity'] for r in c.native.declared_sources(value, c)))


def _access_metadata(query, requests, reports, bases, expectations, spawn_basis, authorization_reads, c):
    reads = [v for m in (requests, reports) for v, _ in m.values()]
    parents = [r['requested'] for r in authorization_reads if r is not None]
    if spawn_basis is not None:
        parents.append(spawn_basis['expected_spawn_authorization'])
    for value, _ in bases.values():
        role = value['role']
        c.need(value['actor'] == query['context']['reader'] and value['phase'] == query['context']['phase'],
               'projection-access-reader-binding')
        c.need(value['purpose'] == query['context']['purpose'], 'projection-access-purpose-binding')
        for parent in parents:
            if not c.native.is_gap(parent) and not c.native.is_gap(value['read_authorization']):
                c.need(value['read_authorization'] != parent, 'projection-access-spawn-authorization-substitution')
        for profile, expectation in zip((c.commercial.GRANT, c.commercial.STATUS), expectations):
            if profile['slot'] == role and expectation is not None:
                c.need(value['source'] == expectation['requested'], 'projection-access-source-binding')
        for read in reads:
            c.need(value['source'] == read['selections'][role], 'projection-access-source-binding')
        for mapping, field in ((requests, None), (reports, 'request_digest')):
            if role not in mapping:
                continue
            read, raw = mapping[role]
            expected_digest = c.digest(raw) if field is None else read[field]
            c.need(value['read_query_digest'] == expected_digest, 'projection-access-read-query-binding')
            for name in ACCESS_FIELDS:
                c.proposals._compare(value[name], read['access'][name], 'projection-access-intent-binding', c)
    refs = dict(bases=[v for v, _ in bases.values()], read_scopes=reads,
                parent_authorizations=[p for p in parents if not c.native.is_gap(p)])
    c.native.declared_sources(refs, c)


def _parse(raws, kind, c):
    c.need(type(raws) in (tuple, list) and len(raws) <= 2, 'projection-read-set-limit')
    c.need(all(type(raw) is bytes for raw in raws), 'projection-read-bytes-required')
    c.need(sum(map(len, raws)) <= 131072, 'projection-read-set-limit')
    found = {}
    for raw in raws:
        value = c.decode(raw, kind)
        c.need(value['role'] not in found, 'duplicate-projection-read-role')
        found[value['role']] = (value, raw)
    return found


def metadata(query, query_raw, basis, authorization_reads, expectations, query_raws, read_raws, c, *, access_raws=()):
    requests = _parse(query_raws, QUERY, c)
    reports = _parse(read_raws, CANDIDATE, c)
    values = [v for mapping in (requests, reports) for v, _ in mapping.values()]
    for value in values:
        c.need(value['grant_request_digest'] == c.digest(query_raw), 'projection-read-grant-request-binding')
        c.need(value['context'] == query['context'], 'projection-read-context-binding')
        if basis is not None:
            c.proposals._compare(value['authorization'], basis['expected_spawn_authorization'],
                                 'projection-read-authorization-binding', c)
        for read in authorization_reads:
            if read is not None:
                c.need(value['authorization'] == read['requested'], 'projection-read-authorization-binding')
                c.need(value['authorization_scope_digest'] == c.spawn_authorization_reader.scope_digest(read, c),
                       'projection-read-authorization-scope-binding')
        for profile, expectation in zip((c.commercial.GRANT, c.commercial.STATUS), expectations):
            if expectation is not None:
                c.need(value['context']['reader']['lineage'] == expectation['lineage'],
                       profile['prefix'] + '-expectation-lineage-binding')
                c.need(value['selections'][profile['slot']] == expectation['requested'],
                       profile['prefix'] + '-expectation-source-binding')
                code = ('commercial-source-expectation-binding' if profile is c.commercial.GRANT
                        else 'issuer-status-commercial-source-binding')
                c.need(value['issuer_source'] == expectation['issuer_source'], code)
    for value in values[1:]:
        c.need(all(value[k] == values[0][k] for k in BASE), 'projection-read-joint-scope-binding')
    for role in ROLES:
        if role in requests and role in reports:
            request, raw = requests[role]
            response, _ = reports[role]
            c.need(response['request_digest'] == c.digest(raw), 'projection-read-request-binding')
            c.need(all(response[k] == request[k] for k in SCOPE), 'projection-read-scope-binding')
    bases = _parse(access_raws, ACCESS, c)
    _access_metadata(query, requests, reports, bases, expectations, basis, authorization_reads, c)
    return requests, reports, bases


def native_scope(parsed, authorization, authorization_ref, c):
    for mapping in parsed[:2]:
        for value, _ in mapping.values():
            c.need(value['authorization'] == authorization_ref, 'projection-read-native-authorization-binding')
            for role in ROLES:
                c.proposals._compare(value['selections'][role], authorization['request']['sources'][role],
                                     'projection-read-native-source-binding', c)
    for value, _ in parsed[2].values():
        c.proposals._compare(value['source'], authorization['request']['sources'][value['role']],
                             'projection-access-native-source-binding', c)
    c.native.declared_sources(dict(access_bases=[v for v, _ in parsed[2].values()],
                                   native_sources=c.spawn_authorization_native.inventory(authorization, c)), c)


def assessment(parsed, role, c):
    requests, reports, bases = parsed
    label = 'commercial-grant' if role == 'commercial_grant' else 'issuer-status'
    if role not in requests:
        return 'unresolved', 'missing-' + label + '-projection-read-query'
    if role not in reports:
        return 'unresolved', 'missing-' + label + '-projection-current-read'
    if _required_gap(requests[role][0]['access'], c):
        return 'unresolved', label + '-projection-read-context-incomplete'
    value = reports[role][0]
    if value['read_access'] == 'denied':
        return 'blocked', 'reported-' + label + '-projection-read-denied'
    if value['currentness'] == 'reported_noncurrent':
        return 'blocked', 'reported-' + label + '-projection-noncurrent'
    if value['read_access'] == 'unknown':
        return 'unresolved', label + '-projection-read-access-unknown'
    if value['currentness'] != 'reported_current':
        return 'unresolved', label + '-projection-current-knowledge-incomplete'
    if value['gaps']:
        return 'unresolved', label + '-projection-read-source-gap'
    if role not in bases:
        return 'unresolved', 'missing-' + label + '-projection-read-access-basis'
    if _required_gap(bases[role][0], c):
        return 'unresolved', label + '-projection-read-access-input-gap'
    return FRONTIER


def compare_bindings(parsed, bindings, c):
    for mapping in parsed[:2]:
        for value, _ in mapping.values():
            view = dict(lineage=value['context']['reader']['lineage'], issuer_source=value['issuer_source'])
            for binding in bindings:
                c.commercial._fields(view, binding, c.commercial.GRANT, 'projection-read-source-content-binding', c)
