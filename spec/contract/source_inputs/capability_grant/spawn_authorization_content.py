"""Unissued native OAD/request candidates and caller expectations, never authority."""
BP03 = 'BP03 Authorization Authority'
TRANSPORT = ('GrantRef', 'GrantContent', 'TimeWindow', 'UseLimit', 'GrantValueExpectation',
             'ParentRunContent', 'SpawnAuthorizationRequest', 'SpawnAuthorizationContent',
             'GrantReadQuery', 'GrantReadCandidate', 'SpawnProposalBasis', 'ParentReadQuery',
             'ParentReadCandidate', 'SpawnAuthorizationReadQuery', 'SpawnAuthorizationReadCandidate',
             'SpawnAuthorizationExpectation', 'CommercialGrantContent',
             'CommercialGrantSourceCut', 'CommercialGrantExpectation',
             'CommercialGrantStatusContent', 'CommercialGrantStatusSourceCut', 'CommercialGrantStatusExpectation',
             'CommercialProjectionReadQuery', 'CommercialProjectionReadCandidate', 'ProjectionReadAccessBasis',
             'ProjectionHandlingContent', 'ProjectionHandlingExpectation',
             'ProjectionReadAuthorizationContent', 'ProjectionReadAuthorizationExpectation',
             'ProjectionReadAuthorizationReadQuery', 'ProjectionReadAuthorizationReadCandidate')


def _oad(ref, c):
    c.native._source_ref(ref, c)
    c.need(ref['type'] == 'OperationAuthorizationDecision', 'authorization-native-reference-kind')


def _proposal(ref, c):
    if not c.native.is_gap(ref):
        c.native._source_ref(ref, c)
        c.need(ref['type'] == 'ExecutionCreationProposal' and ref['authority'] == 'BP01 Execution Authority'
               and 'revision' in ref['identity'], 'authorization-native-proposal-kind-owner')


def inventory(value, c):
    cuts = value['source_cuts']
    return c.native.declared_sources(dict(request=value['request'],
            original_cut_sources=[] if c.native.is_gap(cuts) else [x['source'] for x in cuts]), c)


def _request(value, c):
    c.need(value['lineage'] == value['actor']['lineage'], 'authorization-native-actor-lineage')
    c.proposals._parent_ref(value['target'], value['parent'], c)
    _proposal(value['proposal'], c)
    chain = value['parent_grants']
    c._chain({'workorder': value['workorder']}, chain)
    c.need(chain[1]['target'] == value['root'] and chain[-1]['target'] == value['parent'], 'authorization-native-parent-chain')
    c.need(value['child']['identity'] not in [x['target'] for x in chain], 'authorization-native-future-child')
    c.native._value_candidates(value, c)
    c.native._value_candidates(value['child'], c)
    sources = value['sources']
    for name, kind in (('commercial_grant', 'ExecutionGrantSnapshot'), ('issuer_status', 'ExecutionGrantStatusSnapshot')):
        if not c.native.is_gap(sources[name]):
            c.need(sources[name]['type'] == kind, 'authorization-native-source-role')
    forbidden_roles = ('WorkOrder', 'AgentRun', *c.GRANT_FOR.values(), 'ExecutionGrantSnapshot',
                       'ExecutionGrantStatusSnapshot', 'OperationAuthorizationDecision', 'CredentialGrant')
    for name, refs in sources.items():
        if type(refs) is list:
            c._unique_ordered(refs, 'authorization-native-source-order')
        if name in ('capability_port', 'capability_profile', 'actor_source', 'lineage_inputs', 'lifecycle_inputs', 'policy_inputs'):
            for ref in refs if type(refs) is list else [refs]:
                if not c.native.is_gap(ref):
                    c.need(ref['type'] not in forbidden_roles, 'authorization-native-source-role')
    command = value['source_command']
    if not c.native.is_gap(command):
        c.need(command['type'] not in forbidden_roles, 'authorization-native-command-role')


def _sources(refs, request, c):
    allowed = [x['grant'] for x in request['parent_grants']]
    for ref in refs:
        c.need(ref['type'] not in TRANSPORT, 'authorization-native-transport-source')
        if ref['type'] in c.GRANT_FOR.values():
            c.need(ref in allowed, 'authorization-native-future-grant-source')
        if ref['type'] in ('AgentRun', 'WorkOrder'):
            c.need(ref['authority'] == 'BP01 Execution Authority' and 'revision' in ref['identity'],
                   'authorization-native-execution-source-owner-version')
            c.need(c.identity_key(ref['identity']) != c.identity_key(request['child']['identity']), 'authorization-native-future-execution-source')


def check(value, kind, c):
    if kind == 'SpawnAuthorizationExpectation':
        _oad(value['requested'], c)
        return
    if kind == 'SpawnAuthorizationRequest':
        _request(value, c)
        _sources(c.native.declared_sources(value, c), value, c)
        return
    _request(value['request'], c)
    own = c.identity_key(value['identity'])
    predecessor = value['request']['expected_current_predecessor']
    refs = inventory(value, c)
    _sources(refs, value['request'], c)
    for ref in refs:
        if c.identity_key(ref['identity']) == own:
            c.need(ref == predecessor and ref['identity'].get('revision') != value['identity']['revision'], 'authorization-native-self-source')
    cuts = value['source_cuts']
    if not c.native.is_gap(cuts):
        c._unique_ordered([x['source'] for x in cuts], 'authorization-native-cut-order')
        for cut in cuts:
            c.need((cut['encoding'] is None) == (cut['locator'] is None), 'authorization-native-cut-pair')


def _expectation(value, query_raw, body, basis, reads, c):
    if value is None:
        return
    c.need(value['grant_request_digest'] == c.digest(query_raw), 'authorization-expectation-request-binding')
    if basis is not None:
        c.proposals._compare(value['requested'], basis['expected_spawn_authorization'], 'authorization-expectation-reference-binding', c)
    for read in reads:
        if read is not None:
            c.need(value['requested'] == read['requested'], 'authorization-expectation-read-binding')
    c.proposals._membership(body['sources']['authorization_inputs'], [value['requested']], 'authorization-expectation-source-membership', c)


def _child_target(actual, expected, code, c):
    c.need(all(actual[k] == expected[k] for k in ('identity', 'purpose', 'operation_boundary')), code + '-request-binding')
    gap = False
    for k in actual['bounds']:
        gap |= c.proposals._compare(actual['bounds'][k], expected['bounds'][k], code + '-bound-binding', c)
    return gap


def _scope(request, body, proposal, reads, c):
    # A comparison view of the Grant declaration, never reconstructed proposal bytes.
    declared_child = dict(identity=body['target'], purpose=body['purpose'],
                          operation_boundary=body['operation_boundary'], bounds=body['bounds'])
    gap = _child_target(request['child'], declared_child, 'authorization-native-body-child', c)
    for read in reads:
        if read is None:
            continue
        c.need(request['actor'] == read['actor'] and request['lineage'] == read['actor']['lineage'], 'authorization-native-actor-binding')
        c.need(all(request[k] == read[k] for k in ('workorder', 'root', 'parent', 'parent_grants')), 'authorization-native-topology-binding')
        c.need(request['child']['identity'] == read['child'], 'authorization-native-child-binding')
        gap |= c.proposals._compare(request['target'], read['parent_current'], 'authorization-native-parent-binding', c)
        gap |= c.proposals._compare(request['proposal'], read['proposal'], 'authorization-native-proposal-binding', c)
    if proposal is not None:
        gap |= _child_target(request['child'], proposal['targets']['child'], 'authorization-native-child', c)
    return gap


def _gaps(value):
    if type(value) is dict:
        return set(value) == {'gap'} or any(_gaps(v) for v in value.values())
    if type(value) is list:
        return any(_gaps(v) for v in value)
    return False


def bind(query, query_raw, body, proposal, basis, reads, read_result, content_raw, expectation_raw, c, *,
         commercial_content_raw=None, commercial_cut_raw=None, commercial_expectation_raw=None,
         status_content_raw=None, status_cut_raw=None, status_expectation_raw=None,
         projection_query_raws=(), projection_read_raws=(), projection_access_raws=(),
         handling_content_raws=None, handling_expectation_raws=(),
         read_authorization_content_raws=None, read_authorization_expectation_raws=(),
         authorization_read_query_raws=(), authorization_read_raws=()):
    applicable = (body['relationship'] == 'child_run' and body['creation_lineage']['kind'] == 'planned'
                  and body['derivation']['comparison'] == 'expected_absence')
    if not applicable:
        c.need(all(x is None for x in (content_raw, expectation_raw, commercial_content_raw,
                   commercial_cut_raw, commercial_expectation_raw, status_content_raw, status_cut_raw, status_expectation_raw))
               and all(type(v) in (tuple, list) and not v for v in (projection_query_raws, projection_read_raws, projection_access_raws, handling_expectation_raws, read_authorization_expectation_raws, authorization_read_query_raws, authorization_read_raws))
               and all(v is None or type(v) is dict and not v for v in (handling_content_raws, read_authorization_content_raws)),
               'unexpected-authorization-native-input')
        return None
    expectation = c.decode(expectation_raw, 'SpawnAuthorizationExpectation') if expectation_raw is not None else None
    _expectation(expectation, query_raw, body, basis, reads, c)
    commercial_expectation = c.commercial.metadata(commercial_expectation_raw, query_raw, basis, reads, c)
    status_expectation = c.commercial.metadata(status_expectation_raw, query_raw, basis, reads, c, profile=c.commercial.STATUS)
    c.commercial.joint(None, [] if commercial_expectation is None else [commercial_expectation],
                       [] if status_expectation is None else [status_expectation], c)
    projection_reads = c.projection_reader.metadata(query, query_raw, basis, reads,
                (commercial_expectation, status_expectation), projection_query_raws, projection_read_raws, c, access_raws=projection_access_raws)
    handling = c.handling.metadata(query, projection_reads, handling_content_raws, handling_expectation_raws, c)
    read_authorization = c.read_authorization.metadata(query, body, basis, reads, projection_reads,
                        handling, read_authorization_content_raws, read_authorization_expectation_raws, c)
    c.read_authorization.read_metadata(read_authorization, query, query_raw, projection_reads, handling,
                                      (commercial_expectation, status_expectation),
                                      authorization_read_query_raws, authorization_read_raws, c)
    # Caller intent is safe to compare before read guards. Protected native payload is not.
    if read_result != ('unresolved', c.spawn_authorization_reader.FRONTIER):
        return None
    if content_raw is None:
        return 'unresolved', 'missing-spawn-authorization-content'
    value = c.decode(content_raw, 'SpawnAuthorizationContent')
    ref = c.native.content_reference(value, content_raw, c)
    for expected in [basis['expected_spawn_authorization'], *[r['requested'] for r in reads if r is not None],
                     *([expectation['requested']] if expectation is not None else [])]:
        c.proposals._compare(ref, expected, 'authorization-native-reference-binding', c)
    c.commercial.selection(commercial_expectation, value, ref, c)
    c.commercial.selection(status_expectation, value, ref, c, profile=c.commercial.STATUS)
    c.projection_reader.native_scope(projection_reads, value, ref, c)
    c.handling.native_scope(handling, value, c)
    c.read_authorization.native_scope(read_authorization, projection_reads, handling, value,
                                     (commercial_expectation, status_expectation), c)
    gap = c.proposals._membership(body['sources']['authorization_inputs'], [ref], 'authorization-native-source-membership', c)
    gap |= _scope(value['request'], body, proposal, reads, c)
    refs = inventory(value, c)
    if expectation is None:
        return 'unresolved', 'missing-spawn-authorization-expectation'
    gap |= c.proposals._compare(c.digest(c.common.canonical_json(value['request'])), expectation['request_digest'], 'authorization-native-request-digest-binding', c)
    gap |= c.proposals._compare(c.digest(c.common.canonical_json(refs)), expectation['source_set_digest'], 'authorization-native-source-set-binding', c)
    gap |= _gaps(value['request']) or c.native.is_gap(value['source_cuts'])
    gap |= any('revision' not in r['identity'] for r in refs)
    if not c.native.is_gap(value['source_cuts']):
        gap |= any(x['encoding'] is None for x in value['source_cuts'])
    if gap:
        return 'unresolved', 'spawn-authorization-native-required-input-gap'
    if value['outcome'] == 'denied':
        return 'blocked', 'declared-spawn-authorization-denied'
    if value['outcome'] == 'unresolved':
        return 'unresolved', 'declared-spawn-authorization-unresolved'
    results, bindings = [], []
    for profile, content, cut, intent in (
            (c.commercial.GRANT, commercial_content_raw, commercial_cut_raw, commercial_expectation),
            (c.commercial.STATUS, status_content_raw, status_cut_raw, status_expectation)):
        gate = c.projection_reader.assessment(projection_reads, profile['slot'], c)
        if gate == c.projection_reader.FRONTIER:
            gate = c.handling.bind(handling, projection_reads, profile['slot'], c)
        if gate == c.projection_reader.FRONTIER:
            gate = c.read_authorization.read_assessment(read_authorization, profile['slot'], c)
        if gate == c.projection_reader.FRONTIER:
            gate = c.read_authorization.bind(read_authorization, projection_reads, handling, profile['slot'], c)
        if gate == c.projection_reader.FRONTIER:
            result, known = c.commercial.bind(value, content, cut, intent, c, profile=profile)
        else:
            result, known = gate, c.commercial.intent_bindings(intent, c)
        results.append(result)
        bindings.append(known)
    c.handling.joint(handling, projection_reads, value, c)
    c.read_authorization.joint(read_authorization, projection_reads, handling, value, c)
    c.commercial.joint(value, *bindings, c)
    c.projection_reader.compare_bindings(projection_reads, [v for group in bindings for v in group], c)
    for result in results:
        if result[0] == 'blocked':
            return result
    return results[1] if results[0] == ('unresolved', c.commercial.FINAL) else results[0]
