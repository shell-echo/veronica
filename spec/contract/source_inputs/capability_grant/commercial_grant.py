"""Unissued BP03 commercial/status projections; original BA authority stays external."""
CONTENT = 'CommercialGrantContent'
CUT = 'CommercialGrantSourceCut'
EXPECTATION = 'CommercialGrantExpectation'
CUT_ENCODING = 'veronica-commercial-grant-source-cut-jcs-v1'
FINAL = 'commercial-grant-source-authentication-currentness-unproven'
STATUS_CONTENT = 'CommercialGrantStatusContent'
STATUS_CUT = 'CommercialGrantStatusSourceCut'
STATUS_EXPECTATION = 'CommercialGrantStatusExpectation'
STATUS_CUT_ENCODING = 'veronica-commercial-grant-status-source-cut-jcs-v1'
STATUS_FINAL = 'issuer-status-source-authentication-currentness-unproven'
GRANT = dict(content=CONTENT, cut=CUT, expectation=EXPECTATION, slot='commercial_grant',
             fact='ExecutionGrantSnapshot', cut_encoding=CUT_ENCODING, prefix='commercial',
             fields=('lineage', 'issuer_source'), final=FINAL)
STATUS = dict(content=STATUS_CONTENT, cut=STATUS_CUT, expectation=STATUS_EXPECTATION, slot='issuer_status',
              fact='ExecutionGrantStatusSnapshot', cut_encoding=STATUS_CUT_ENCODING, prefix='issuer-status',
              fields=('lineage', 'issuer_source', 'status_source'), final=STATUS_FINAL)
KINDS = tuple(p[k] for p in (GRANT, STATUS) for k in ('content', 'cut', 'expectation'))


def _projection(ref, c, profile):
    c.native._source_ref(ref, c)
    c.need(ref['type'] == profile['fact'], profile['prefix'] + '-projection-reference-kind')


def _issuer(value, c):
    c.need(value['issuer_source']['issuer'] == value['lineage']['business_application'], 'commercial-issuer-lineage')
    status = value.get('status_source')
    if status is not None and not c.native.is_gap(status):
        c.need(status['issuer'] == value['issuer_source']['issuer'], 'issuer-status-original-issuer-binding')
        c.need(status['identity']['space'] not in (*c.spawn_authorization_native.TRANSPORT,
               *c.GRANT_FOR.values(), 'ExecutionGrantSnapshot', 'ExecutionGrantStatusSnapshot',
               'OperationAuthorizationDecision', 'CredentialGrant', 'WorkOrder', 'AgentRun'),
               'issuer-status-original-source-role')


def _inputs(value, c):
    return c.native.declared_sources(dict(inputs=value['applicability_inputs']), c)


def _sources(refs, c):
    for ref in refs:
        c.need(ref['type'] not in (*c.spawn_authorization_native.TRANSPORT,
               *c.GRANT_FOR.values(), 'OperationAuthorizationDecision', 'CredentialGrant',
               'WorkOrder', 'AgentRun'), 'commercial-dependency-role')


def _fields(actual, expected, profile, code, c):
    gap = False
    for field in profile['fields']:
        gap |= c.proposals._compare(actual[field], expected[field], code, c)
    return gap


def check(value, kind, c):
    profile = STATUS if kind in (STATUS_CONTENT, STATUS_CUT, STATUS_EXPECTATION) else GRANT
    _issuer(value, c)
    if kind == profile['cut']:
        _projection(value['source'], c, profile)
        return
    refs = _inputs(value, c)
    _sources(refs, c)
    own = value['identity'] if kind == profile['content'] else value['requested']['identity']
    c.need(all(c.identity_key(r['identity']) != c.identity_key(own) for r in refs), 'commercial-self-source')
    if kind == profile['content']:
        return
    _projection(value['requested'], c, profile)
    c.spawn_authorization_native._oad(value['authorization'], c)
    cut = value['original_cut']
    if not c.native.is_gap(cut):
        check(cut, profile['cut'], c)
        c.need(cut['source'] == value['requested'], 'commercial-expectation-cut-binding')
        _fields(cut, value, profile, 'commercial-expectation-cut-binding', c)


def metadata(raw, query_raw, basis, reads, c, *, profile=GRANT):
    if raw is None:
        return None
    value = c.decode(raw, profile['expectation'])
    c.need(value['grant_request_digest'] == c.digest(query_raw), profile['prefix'] + '-expectation-query-binding')
    if basis is not None:
        c.proposals._compare(value['authorization'], basis['expected_spawn_authorization'],
                             profile['prefix'] + '-expectation-authorization-binding', c)
    for read in reads:
        if read is not None:
            c.need(value['authorization'] == read['requested'], profile['prefix'] + '-expectation-authorization-binding')
    return value


def selection(expectation, authorization, authorization_ref, c, *, profile=GRANT):
    if expectation is not None:
        c.need(expectation['authorization'] == authorization_ref, profile['prefix'] + '-expectation-authorization-binding')
        c.proposals._compare(expectation['requested'], authorization['request']['sources'][profile['slot']],
                             profile['prefix'] + '-expectation-source-binding', c)
        c.need(expectation['lineage'] == authorization['request']['lineage'], profile['prefix'] + '-expectation-lineage-binding')


def _cut_binding(cut, authorization, c, profile):
    prefix = profile['prefix']
    c.need(cut['source'] == authorization['request']['sources'][profile['slot']], prefix + '-cut-source-binding')
    c.need(cut['lineage'] == authorization['request']['lineage'], prefix + '-cut-lineage-binding')
    declared = [x for x in authorization['source_cuts'] if x['source'] == cut['source']]
    if not declared or declared[0]['encoding'] is None:
        return True
    c.need(declared[0]['encoding'] == profile['cut_encoding'] and
           declared[0]['locator'] == c.digest(c.common.canonical_json(cut)), prefix + '-original-cut-binding')
    return False


def intent_bindings(expectation, c):
    if expectation is None:
        return []
    cut = expectation['original_cut']
    return [expectation] if c.native.is_gap(cut) else [expectation, cut]


def bind(authorization, content_raw, cut_raw, expectation, c, *, profile=GRANT):
    # Each offline source candidate is reached only after the native OAD guards.
    content = c.decode(content_raw, profile['content']) if content_raw is not None else None
    cut = c.decode(cut_raw, profile['cut']) if cut_raw is not None else None
    intent = intent_bindings(expectation, c)
    expected_cut = intent[1] if len(intent) == 2 else None
    bindings = [x for x in (content, cut) if x is not None] + intent
    selected = authorization['request']['sources'][profile['slot']]
    prefix = profile['prefix']
    gap = False
    if content is not None:
        ref = c.native.content_reference(content, content_raw, c)
        c.need(ref == selected, prefix + '-content-reference-binding')
        c.need(content['lineage'] == authorization['request']['lineage'], prefix + '-content-lineage-binding')
    for candidate in (cut, expected_cut):
        if candidate is not None:
            gap |= _cut_binding(candidate, authorization, c, profile)
            if content is not None:
                gap |= _fields(candidate, content, profile, prefix + '-cut-content-binding', c)
    if cut is not None and expectation is not None:
        gap |= _fields(cut, expectation, profile, prefix + '-cut-source-expectation-binding', c)
        if expected_cut is None:
            gap = True
        else:
            c.need(all(cut[k] == expected_cut[k] for k in ('encoding', 'source', 'position')), prefix + '-cut-expectation-binding')
            gap |= _fields(cut, expected_cut, profile, prefix + '-cut-expectation-binding', c)
    if content is not None and expectation is not None:
        c.need(ref == expectation['requested'], prefix + '-content-expectation-binding')
        gap |= _fields(content, expectation, profile, prefix + '-source-expectation-binding', c)
        for role in content['applicability_inputs']:
            gap |= c.proposals._compare(content['applicability_inputs'][role], expectation['applicability_inputs'][role],
                                       prefix + '-applicability-binding', c)
    refs = [selected]
    for value in (content, expectation):
        if value is not None:
            refs += _inputs(value, c)
    c.native.declared_sources(dict(refs=refs + c.spawn_authorization_native.inventory(authorization, c)), c)
    label = 'commercial-grant' if profile is GRANT else 'issuer-status'
    if content is None:
        reason = 'missing-' + label + '-content'
    elif cut is None:
        reason = 'missing-' + label + '-original-cut'
    elif expectation is None:
        reason = 'missing-' + label + '-expectation'
    else:
        gap |= any(c.spawn_authorization_native._gaps(x) for x in bindings)
        gap |= any('revision' not in r['identity'] for r in refs)
        reason = label + '-required-input-gap' if gap else profile['final']
    return ('unresolved', reason), bindings


def joint(authorization, grant_bindings, status_bindings, c):
    # No missing partner or unrelated Gap hides any other known carrier pair.
    for grant in grant_bindings:
        for status in status_bindings:
            _fields(grant, status, GRANT, 'issuer-status-commercial-source-binding', c)
    refs = [] if authorization is None else c.spawn_authorization_native.inventory(authorization, c)
    original = {}
    for value in [*grant_bindings, *status_bindings]:
        if 'applicability_inputs' in value:
            refs += _inputs(value, c)
        for field in ('issuer_source', 'status_source'):
            source = value.get(field)
            if source is None or c.native.is_gap(source):
                continue
            key = (*c.identity_key(source['issuer']), *c.identity_key(source['identity']), source['identity']['revision'])
            c.need(key not in original or original[key] == source['payload_digest'], 'issuer-status-original-source-conflict')
            original[key] = source['payload_digest']
    c.native.declared_sources(dict(refs=refs), c)
