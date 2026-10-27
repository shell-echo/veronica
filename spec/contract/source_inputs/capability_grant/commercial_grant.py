"""Unissued BP03 projection and original declared cut candidates; never BA authority."""
CONTENT = 'CommercialGrantContent'
CUT = 'CommercialGrantSourceCut'
EXPECTATION = 'CommercialGrantExpectation'
CUT_ENCODING = 'veronica-commercial-grant-source-cut-jcs-v1'
FINAL = 'commercial-grant-source-authentication-currentness-unproven'
KINDS = (CONTENT, CUT, EXPECTATION)


def _projection(ref, c):
    c.native._source_ref(ref, c)
    c.need(ref['type'] == 'ExecutionGrantSnapshot', 'commercial-projection-reference-kind')


def _issuer(value, c):
    c.need(value['issuer_source']['issuer'] == value['lineage']['business_application'],
           'commercial-issuer-lineage')


def _inputs(value, c):
    return c.native.declared_sources(dict(inputs=value['applicability_inputs']), c)


def _sources(refs, c):
    for ref in refs:
        c.need(ref['type'] not in (*c.spawn_authorization_native.TRANSPORT,
               *c.GRANT_FOR.values(), 'OperationAuthorizationDecision', 'CredentialGrant',
               'WorkOrder', 'AgentRun'), 'commercial-dependency-role')


def check(value, kind, c):
    _issuer(value, c)
    if kind == CUT:
        _projection(value['source'], c)
        return
    refs = _inputs(value, c)
    _sources(refs, c)
    if kind == CONTENT:
        c.need(all(c.identity_key(r['identity']) != c.identity_key(value['identity']) for r in refs),
               'commercial-self-source')
        return
    _projection(value['requested'], c)
    c.need(all(c.identity_key(r['identity']) != c.identity_key(value['requested']['identity']) for r in refs),
           'commercial-self-source')
    c.spawn_authorization_native._oad(value['authorization'], c)
    cut = value['original_cut']
    if not c.native.is_gap(cut):
        check(cut, CUT, c)
        c.need(cut['source'] == value['requested'] and
               all(cut[k] == value[k] for k in ('lineage', 'issuer_source')), 'commercial-expectation-cut-binding')


def metadata(raw, query_raw, basis, reads, c):
    if raw is None:
        return None
    value = c.decode(raw, EXPECTATION)
    c.need(value['grant_request_digest'] == c.digest(query_raw), 'commercial-expectation-query-binding')
    if basis is not None:
        c.proposals._compare(value['authorization'], basis['expected_spawn_authorization'],
                             'commercial-expectation-authorization-binding', c)
    for read in reads:
        if read is not None:
            c.need(value['authorization'] == read['requested'], 'commercial-expectation-authorization-binding')
    return value


def selection(expectation, authorization, authorization_ref, c):
    if expectation is not None:
        c.need(expectation['authorization'] == authorization_ref, 'commercial-expectation-authorization-binding')
        c.proposals._compare(expectation['requested'], authorization['request']['sources']['commercial_grant'],
                             'commercial-expectation-source-binding', c)
        c.need(expectation['lineage'] == authorization['request']['lineage'], 'commercial-expectation-lineage-binding')


def _cut_binding(cut, authorization, c):
    c.need(cut['source'] == authorization['request']['sources']['commercial_grant'], 'commercial-cut-source-binding')
    c.need(cut['lineage'] == authorization['request']['lineage'], 'commercial-cut-lineage-binding')
    declared = [x for x in authorization['source_cuts'] if x['source'] == cut['source']]
    if not declared or declared[0]['encoding'] is None:
        return True
    c.need(declared[0]['encoding'] == CUT_ENCODING and
           declared[0]['locator'] == c.digest(c.common.canonical_json(cut)), 'commercial-original-cut-binding')
    return False


def bind(authorization, content_raw, cut_raw, expectation, c):
    # Only reached after the original native OAD's complete authorized-candidate frontier.
    content = c.decode(content_raw, CONTENT) if content_raw is not None else None
    cut = c.decode(cut_raw, CUT) if cut_raw is not None else None
    selected = authorization['request']['sources']['commercial_grant']
    gap = False
    if content is not None:
        ref = c.native.content_reference(content, content_raw, c)
        c.need(ref == selected, 'commercial-content-reference-binding')
        c.need(content['lineage'] == authorization['request']['lineage'], 'commercial-content-lineage-binding')
    for candidate in (cut, None if expectation is None or c.native.is_gap(expectation['original_cut']) else expectation['original_cut']):
        if candidate is not None:
            gap |= _cut_binding(candidate, authorization, c)
            if content is not None:
                c.need(all(candidate[k] == content[k] for k in ('lineage', 'issuer_source')), 'commercial-cut-content-binding')
    if cut is not None and expectation is not None:
        c.need(all(cut[k] == expectation[k] for k in ('lineage', 'issuer_source')),
               'commercial-cut-source-expectation-binding')
        gap |= c.proposals._compare(cut, expectation['original_cut'], 'commercial-cut-expectation-binding', c)
    if content is not None and expectation is not None:
        c.need(ref == expectation['requested'], 'commercial-content-expectation-binding')
        c.need(all(content[k] == expectation[k] for k in ('lineage', 'issuer_source')), 'commercial-source-expectation-binding')
        for role in content['applicability_inputs']:
            gap |= c.proposals._compare(content['applicability_inputs'][role], expectation['applicability_inputs'][role],
                                       'commercial-applicability-binding', c)
    # Cross-carrier forks remain visible even when a different input is missing/Gap.
    refs = [selected]
    if content is not None:
        refs += _inputs(content, c)
    if expectation is not None:
        refs += [expectation['requested'], *_inputs(expectation, c)]
    c.native.declared_sources(dict(refs=refs + c.spawn_authorization_native.inventory(authorization, c)), c)
    if content is None:
        return 'unresolved', 'missing-commercial-grant-content'
    if cut is None:
        return 'unresolved', 'missing-commercial-grant-original-cut'
    if expectation is None:
        return 'unresolved', 'missing-commercial-grant-expectation'
    gap |= c.spawn_authorization_native._gaps(content) or c.spawn_authorization_native._gaps(expectation)
    gap |= any('revision' not in r['identity'] for r in refs)
    if gap:
        return 'unresolved', 'commercial-grant-required-input-gap'
    return 'unresolved', FINAL
