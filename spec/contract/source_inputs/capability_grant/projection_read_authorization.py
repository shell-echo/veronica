"""Single-target read OAD declarations, never lawful current read or authority."""
CONTENT = 'ProjectionReadAuthorizationContent'
EXPECTATION = 'ProjectionReadAuthorizationExpectation'
READ_QUERY = 'ProjectionReadAuthorizationReadQuery'
READ_CANDIDATE = 'ProjectionReadAuthorizationReadCandidate'
KINDS = (CONTENT, EXPECTATION, READ_QUERY, READ_CANDIDATE)
READ_SCOPE = ('operation', 'role', 'requested', 'projection', 'handling',
              'operation_request_digest', 'projection_read_query_digest',
              'grant_request_digest', 'context', 'workorder', 'agent_run', 'grants')


def _projection(ref, c):
    profile = c.commercial.GRANT if ref['type'] == 'ExecutionGrantSnapshot' else c.commercial.STATUS
    c.commercial._projection(ref, c, profile)
    return profile


def _upstream(ref, c):
    c.need(ref['type'] not in (*c.spawn_authorization_native.TRANSPORT, *c.GRANT_FOR.values(),
           'DataHandlingDecision', 'OperationAuthorizationDecision', 'CredentialGrant',
           'WorkOrderAdmissionDecision', 'ExecutionGrantSnapshot', 'ExecutionGrantStatusSnapshot',
           'WorkOrder', 'AgentRun', 'DataClassRef'), 'read-authorization-upstream-role')


def _request(value, c):
    c.need(value['lineage'] == value['actor']['lineage'], 'read-authorization-actor-lineage')
    if not c.native.is_gap(value['target']):
        _projection(value['target'], c)
    if not c.native.is_gap(value['handling']):
        c.handling._handling(value['handling'], c)
    chain = value['grants']
    if not c.native.is_gap(chain):
        c._chain({'workorder': value['workorder']}, chain)
        c.need(chain[-1]['target'] == value['agent_run'], 'read-authorization-grant-target')
    cut = value['source_cut']
    if not c.native.is_gap(cut):
        profile = _projection(cut['source'], c)
        c.proposals._compare(cut['source'], value['target'], 'read-authorization-cut-target', c)
        c.need((cut['encoding'] is None) == (cut['locator'] is None), 'read-authorization-cut-pair')
        if cut['encoding'] is not None:
            c.need(cut['encoding'] == profile['cut_encoding'], 'read-authorization-cut-encoding')
    predecessor = value['expected_current_predecessor']
    if not c.native.is_gap(predecessor):
        c.spawn_authorization_native._oad(predecessor, c)
    for refs in value['sources'].values():
        if c.native.is_gap(refs):
            continue
        refs = refs if type(refs) is list else [refs]
        encoded = [c.common.canonical_json(r) for r in refs]
        c.need(len(encoded) == len(set(encoded)), 'read-authorization-duplicate-source')
        for ref in refs:
            _upstream(ref, c)
    # The finite profile fixes the value codecs; source_encoding never selects code.
    for name, kind in (('time', 'TimeWindow'), ('use', 'UseLimit')):
        bound = value['bounds'][name]
        if not c.native.is_gap(bound):
            _upstream(bound['source'], c)
            raw = bound['payload'].encode('utf8')
            c.decode(raw, kind)
            c.need(c.digest(raw) == bound['payload_digest'], 'read-authorization-bound-digest')
    c.native.declared_sources(value, c)


def check(value, kind, c):
    if kind in (READ_QUERY, READ_CANDIDATE):
        _check_read(value, kind, c)
        return
    request = value['request']
    _request(request, c)
    own = value['requested'] if kind == EXPECTATION else c.native.content_reference(value, c.common.canonical_json(value), c)
    c.spawn_authorization_native._oad(own, c)
    predecessor = request['expected_current_predecessor']
    if not c.native.is_gap(predecessor):
        c.need(c.identity_key(predecessor['identity']) == c.identity_key(own['identity'])
               and predecessor['identity']['revision'] != own['identity']['revision'], 'read-authorization-predecessor-identity')
    for ref in c.native.declared_sources(request, c):
        if c.identity_key(ref['identity']) == c.identity_key(own['identity']):
            c.need(ref == predecessor, 'read-authorization-self-source')


def _view(value):
    return dict(actor=value['actor'], action=value['operation'], purpose=value['purpose'],
                representation=value['representation'], destination=value['destination'], environment=value['environment'])


def _cut_compare(left, right, c, *, code='read-authorization-source-cut-binding'):
    if c.native.is_gap(left) or c.native.is_gap(right):
        return True
    gap = c.handling.compare(left['source'], right['source'], code, c)
    for field in ('encoding', 'locator'):
        if left[field] is None or right[field] is None:
            gap = True
        else:
            c.need(left[field] == right[field], code)
    return gap


def _compare(left, right, c):
    gap = False
    for field in left:
        if field == 'source_cut':
            gap |= _cut_compare(left[field], right[field], c)
        else:
            gap |= c.handling.compare(left[field], right[field], 'read-authorization-request-expectation-binding', c)
    return gap


def _scope(request, scope, source, c):
    gap = c.handling.compare(_view(request), {k: scope[k] for k in c.handling.FIELDS}, 'read-authorization-scope-binding', c)
    gap |= c.proposals._compare(request['target'], source, 'read-authorization-target-binding', c)
    cut = request['source_cut']
    if not c.native.is_gap(cut):
        c.need(cut['source'] == source, 'read-authorization-source-cut-target-binding')
    return gap


def _parent(request, expected, c):
    c.need(all(request[k] == expected[k] for k in ('lineage', 'workorder', 'agent_run')), 'read-authorization-parent-binding')
    return c.proposals._compare(request['grants'], expected['grants'], 'read-authorization-upstream-grants-binding', c)


def metadata(query, body, spawn_basis, spawn_reads, reads, handling, content_raws, expectation_raws, c):
    c.need(content_raws is None or type(content_raws) is dict, 'read-authorization-content-role-map')
    contents = {} if content_raws is None else content_raws
    c.need(set(contents) <= set(c.projection_reader.ROLES), 'read-authorization-content-role-map')
    c.need(all(type(raw) is bytes and len(raw) <= 65536 for raw in contents.values())
           and sum(map(len, contents.values())) <= 131072, 'read-authorization-content-set-limit')
    expectations = c.projection_reader._parse(expectation_raws, EXPECTATION, c)
    parents = [v['requested'] for v in spawn_reads if v is not None]
    if spawn_basis is not None:
        parents.append(spawn_basis['expected_spawn_authorization'])
    requests, reports, bases = reads
    parent_context = dict(lineage=query['key']['lineage'], workorder=query['key']['workorder'],
                  agent_run=body['direct_parent'], grants=body['ancestors'])
    for role, (value, _) in expectations.items():
        request = value['request']
        c.need(request['actor'] == query['context']['reader'] and request['purpose'] == query['context']['purpose'],
               'read-authorization-context-binding')
        _parent(request, parent_context, c)
        for parent in parents:
            if not c.native.is_gap(parent):
                c.need(value['requested'] != parent, 'read-authorization-spawn-substitution')
        if role in bases:
            basis = bases[role][0]
            c.proposals._compare(value['requested'], basis['read_authorization'], 'read-authorization-reference-binding', c)
            c.proposals._compare(request['handling'], basis['handling'], 'read-authorization-handling-binding', c)
            c.need(value['read_query_digest'] == basis['read_query_digest'], 'read-authorization-query-binding')
            _scope(request, basis, basis['source'], c)
        for mapping, digest_field in ((requests, None), (reports, 'request_digest')):
            if role in mapping:
                read, raw = mapping[role]
                c.need(value['read_query_digest'] == (c.digest(raw) if digest_field is None else read[digest_field]),
                       'read-authorization-query-binding')
                scope = dict(actor=read['context']['reader'], purpose=read['context']['purpose'], **read['access'])
                _scope(request, scope, read['requested'], c)
        if role in handling['expectations']:
            expected_handling = handling['expectations'][role][0]
            c.proposals._compare(request['handling'], expected_handling['requested'], 'read-authorization-handling-binding', c)
            source = bases[role][0]['source'] if role in bases else request['target']
            if not c.native.is_gap(source):
                c.handling._scope(expected_handling['request'], _view(request), source, c)
            else:
                for name in c.handling.FIELDS:
                    c.handling.compare(expected_handling['request'][name], _view(request)[name], 'read-authorization-handling-scope-binding', c)
    values = [v for v, _ in expectations.values()]
    for i, left in enumerate(values):
        for right in values[i + 1:]:
            if left['requested'] == right['requested']:
                _compare(left['request'], right['request'], c)
    parsed = dict(contents=contents, expectations=expectations, decoded={}, parent=parent_context,
                  native_cuts={}, spawn_authorizations=parents, source_reads=({}, {}))
    _inventory(parsed, reads, handling, parents, c)
    return parsed


def _inventory(parsed, reads, handling, extra, c):
    c.native.declared_sources(dict(contents=list(parsed['decoded'].values()),
        expectations=[v for v, _ in parsed['expectations'].values()],
        handling_contents=list(handling['decoded'].values()),
        handling_expectations=[v for v, _ in handling['expectations'].values()],
        access_bases=[v for v, _ in reads[2].values()],
        source_reads=[v for m in parsed['source_reads'] for v, _ in m.values()], extra=extra), c)


def native_scope(parsed, reads, handling, authorization, projection_expectations, c):
    _inventory(parsed, reads, handling, c.spawn_authorization_native.inventory(authorization, c), c)
    for role in c.projection_reader.ROLES:
        parsed['native_cuts'][role] = [v for v in authorization['source_cuts']
                if v['source'] == authorization['request']['sources'][role]] if not c.native.is_gap(authorization['source_cuts']) else []
    for role, expected in zip(c.projection_reader.ROLES, projection_expectations):
        if expected is not None and not c.native.is_gap(expected['original_cut']):
            cut = expected['original_cut']
            declared = dict(source=cut['source'], encoding=cut['encoding'], locator=c.digest(c.common.canonical_json(cut)))
            profile = c.commercial.GRANT if role == 'commercial_grant' else c.commercial.STATUS
            for actual in parsed['native_cuts'][role]:
                _cut_compare(declared, actual, c, code=profile['prefix'] + '-original-cut-binding')
    for role, (value, _) in parsed['expectations'].items():
        request = value['request']
        c.proposals._compare(request['target'], authorization['request']['sources'][role], 'read-authorization-native-target-binding', c)
        for cut in parsed['native_cuts'][role]:
            _cut_compare(request['source_cut'], cut, c)
    for mapping in parsed['source_reads']:
        for role, (value, _) in mapping.items():
            c.proposals._compare(value['projection'], authorization['request']['sources'][role],
                                 'read-authorization-read-native-target-binding', c)


def _gap(request, c):
    return (c.projection_reader._required_gap(request, c) or c.native.is_gap(request['source_cut'])
            or request['source_cut']['encoding'] is None or request['source_cut']['locator'] is None)


def bind(parsed, reads, handling, role, c):
    basis = reads[2][role][0]
    expected = parsed['expectations'].get(role)
    expected = None if expected is None else expected[0]
    raw = parsed['contents'].get(role)
    label = 'commercial-grant' if role == 'commercial_grant' else 'issuer-status'
    if raw is None:
        return 'unresolved', 'missing-' + label + '-read-authorization-content'
    if raw not in parsed['decoded']:
        parsed['decoded'][raw] = c.decode(raw, CONTENT)
    value = parsed['decoded'][raw]
    ref = c.native.content_reference(value, raw, c)
    c.need(ref == basis['read_authorization'], 'read-authorization-content-reference-binding')
    gap = _scope(value['request'], basis, basis['source'], c)
    gap |= _parent(value['request'], parsed['parent'], c)
    for cut in parsed['native_cuts'][role]:
        gap |= _cut_compare(value['request']['source_cut'], cut, c)
    gap |= c.proposals._compare(value['request']['handling'], basis['handling'], 'read-authorization-handling-binding', c)
    handling_value = handling['decoded'][handling['contents'][role]]
    gap |= c.handling._scope(handling_value['request'], _view(value['request']), basis['source'], c)
    if expected is not None:
        c.need(ref == expected['requested'], 'read-authorization-content-expectation-binding')
        gap |= _compare(value['request'], expected['request'], c)
    for mapping in parsed['source_reads']:
        if role in mapping:
            c.need(c.digest(c.common.canonical_json(value['request'])) == mapping[role][0]['operation_request_digest'],
                   'read-authorization-read-native-request-binding')
    if expected is None:
        return 'unresolved', 'missing-' + label + '-read-authorization-expectation'
    if gap or _gap(value['request'], c) or _gap(expected['request'], c):
        return 'unresolved', label + '-read-authorization-required-input-gap'
    if value['outcome'] == 'denied':
        return 'blocked', 'declared-' + label + '-read-authorization-denied'
    if value['outcome'] == 'unresolved':
        return 'unresolved', 'declared-' + label + '-read-authorization-unresolved'
    return c.projection_reader.FRONTIER


def joint(parsed, reads, handling, authorization, c):
    _inventory(parsed, reads, handling, c.spawn_authorization_native.inventory(authorization, c), c)


def read_scope_digest(value, c):
    return c.digest(c.common.canonical_json({k: value[k] for k in READ_SCOPE}))


def _check_read(value, kind, c):
    c.spawn_authorization_native._oad(value['requested'], c)
    c.need('revision' in value['requested']['identity'], 'read-authorization-read-requested-version')
    _projection(value['projection'], c)
    c.need(value['projection']['type'] == ('ExecutionGrantSnapshot' if value['role'] == 'commercial_grant'
           else 'ExecutionGrantStatusSnapshot'), 'read-authorization-read-projection-role')
    if not c.native.is_gap(value['handling']):
        c.handling._handling(value['handling'], c)
    c._chain({'workorder': value['workorder']}, value['grants'])
    c.need(value['grants'][-1]['target'] == value['agent_run'], 'read-authorization-read-parent-chain')
    c.native.declared_sources(value, c)
    if kind == READ_CANDIDATE:
        c.projection_reader.check_observation(value, read_scope_digest(value, c), c, prefix='read-authorization-read')


def read_metadata(parsed, query, query_raw, reads, handling, projection_expectations, query_raws, report_raws, c):
    """Compare independent inspection metadata before any protected OAD bytes."""
    requests = c.projection_reader._parse(query_raws, READ_QUERY, c)
    reports = c.projection_reader._parse(report_raws, READ_CANDIDATE, c)
    parsed['source_reads'] = requests, reports
    for mapping in (requests, reports):
        for role, (value, _) in mapping.items():
            c.need(value['grant_request_digest'] == c.digest(query_raw), 'read-authorization-read-grant-query-binding')
            c.need(value['context'] == query['context'], 'read-authorization-read-context-binding')
            c.need(all(value[k] == parsed['parent'][k] for k in ('workorder', 'agent_run', 'grants')),
                   'read-authorization-read-parent-binding')
            for parent in parsed['spawn_authorizations']:
                if not c.native.is_gap(parent):
                    c.need(value['requested'] != parent, 'read-authorization-read-spawn-substitution')
            original_projection = projection_expectations[c.projection_reader.ROLES.index(role)]
            if original_projection is not None:
                c.need(value['projection'] == original_projection['requested'], 'read-authorization-read-original-projection-binding')
            if role in handling['expectations']:
                c.proposals._compare(value['handling'], handling['expectations'][role][0]['requested'],
                                     'read-authorization-read-handling-binding', c)
            for projection_mapping, field in ((reads[0], None), (reads[1], 'request_digest'), (reads[2], 'read_query_digest')):
                if role in projection_mapping:
                    projection, raw = projection_mapping[role]
                    c.need(value['projection_read_query_digest'] == (c.digest(raw) if field is None else projection[field]),
                           'read-authorization-read-projection-query-binding')
                    c.need(value['projection'] == projection.get('source', projection.get('requested')),
                           'read-authorization-read-projection-binding')
            if role in reads[2]:
                basis = reads[2][role][0]
                c.proposals._compare(value['requested'], basis['read_authorization'], 'read-authorization-read-reference-binding', c)
                c.proposals._compare(value['handling'], basis['handling'], 'read-authorization-read-handling-binding', c)
            if role in parsed['expectations']:
                expected = parsed['expectations'][role][0]
                c.need(value['requested'] == expected['requested'], 'read-authorization-read-expectation-reference-binding')
                if not _gap(expected['request'], c):
                    c.need(value['operation_request_digest'] == c.digest(c.common.canonical_json(expected['request'])),
                           'read-authorization-read-expectation-request-binding')
                c.proposals._compare(value['projection'], expected['request']['target'], 'read-authorization-read-expectation-target-binding', c)
                c.proposals._compare(value['handling'], expected['request']['handling'], 'read-authorization-read-handling-binding', c)
    for role in c.projection_reader.ROLES:
        if role in requests and role in reports:
            request, raw = requests[role]
            response = reports[role][0]
            c.need(response['request_digest'] == c.digest(raw), 'read-authorization-read-request-binding')
            c.need(all(response[k] == request[k] for k in READ_SCOPE), 'read-authorization-read-scope-binding')
    values = [v for m in (requests, reports) for v, _ in m.values()]
    for i, left in enumerate(values):
        for right in values[i + 1:]:
            if left['requested'] == right['requested']:
                c.need(left['operation_request_digest'] == right['operation_request_digest'],
                       'read-authorization-read-shared-request-binding')
    _inventory(parsed, reads, handling, parsed['spawn_authorizations'], c)


def read_assessment(parsed, role, c):
    requests, reports = parsed['source_reads']
    label = 'commercial-grant' if role == 'commercial_grant' else 'issuer-status'
    if role not in requests:
        return 'unresolved', 'missing-' + label + '-read-authorization-read-query'
    if role not in reports:
        return 'unresolved', 'missing-' + label + '-read-authorization-current-read'
    value = reports[role][0]
    if value['read_access'] == 'denied':
        return 'blocked', 'reported-' + label + '-read-authorization-read-denied'
    if value['currentness'] == 'reported_noncurrent':
        return 'blocked', 'reported-' + label + '-read-authorization-noncurrent'
    if value['read_access'] == 'unknown':
        return 'unresolved', label + '-read-authorization-read-access-unknown'
    if value['currentness'] != 'reported_current':
        return 'unresolved', label + '-read-authorization-current-knowledge-incomplete'
    if value['gaps'] or any(c.projection_reader._required_gap(m[role][0]['handling'], c) for m in (requests, reports)):
        return 'unresolved', label + '-read-authorization-read-source-gap'
    return c.projection_reader.FRONTIER
