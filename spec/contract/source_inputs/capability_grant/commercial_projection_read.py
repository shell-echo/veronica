"""Independent untrusted projection read observations, never BA issuer-current."""
QUERY = 'CommercialProjectionReadQuery'
CANDIDATE = 'CommercialProjectionReadCandidate'
KINDS = (QUERY, CANDIDATE)
ROLES = ('commercial_grant', 'issuer_status')
BASE = ('authorization', 'authorization_scope_digest', 'grant_request_digest', 'context', 'selections', 'issuer_source')
SCOPE = (*BASE, 'role', 'requested')
FRONTIER = ('unresolved', 'commercial-projection-read-content-frontier')


def scope_digest(value, c):
    return c.digest(c.common.canonical_json({k: value[k] for k in SCOPE}))


def check(value, kind, c):
    c.spawn_authorization_native._oad(value['authorization'], c)
    for profile in (c.commercial.GRANT, c.commercial.STATUS):
        c.commercial._projection(value['selections'][profile['slot']], c, profile)
    c.need(value['requested'] == value['selections'][value['role']], 'projection-read-requested-role')
    c.need(value['issuer_source']['issuer'] == value['context']['reader']['lineage']['business_application'],
           'projection-read-issuer-lineage')
    if kind == QUERY:
        return
    cut = value['cut']
    if cut is not None:
        c.need(cut['role'] == value['role'] and cut['requested'] == value['requested']
               and cut['scope_digest'] == scope_digest(value, c), 'projection-read-cut-binding')
    if value['read_access'] != 'reported_allowed':
        c.need(cut is None, 'projection-read-cut-without-access')
    if value['currentness'] in c.spawn_authorization_reader.KNOWN:
        c.need(cut is not None and value['read_access'] == 'reported_allowed', 'projection-read-current-cut-required')
    c._unique_ordered(value['gaps'], 'projection-read-gap-order')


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


def metadata(query, query_raw, basis, authorization_reads, expectations, query_raws, read_raws, c):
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
    return requests, reports


def native_scope(parsed, authorization, authorization_ref, c):
    for mapping in parsed:
        for value, _ in mapping.values():
            c.need(value['authorization'] == authorization_ref, 'projection-read-native-authorization-binding')
            for role in ROLES:
                c.proposals._compare(value['selections'][role], authorization['request']['sources'][role],
                                     'projection-read-native-source-binding', c)


def assessment(parsed, role):
    requests, reports = parsed
    label = 'commercial-grant' if role == 'commercial_grant' else 'issuer-status'
    if role not in requests:
        return 'unresolved', 'missing-' + label + '-projection-read-query'
    if role not in reports:
        return 'unresolved', 'missing-' + label + '-projection-current-read'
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
    return FRONTIER


def compare_bindings(parsed, bindings, c):
    for mapping in parsed:
        for value, _ in mapping.values():
            view = dict(lineage=value['context']['reader']['lineage'], issuer_source=value['issuer_source'])
            for binding in bindings:
                c.commercial._fields(view, binding, c.commercial.GRANT, 'projection-read-source-content-binding', c)
