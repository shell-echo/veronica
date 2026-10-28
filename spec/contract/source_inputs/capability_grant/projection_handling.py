"""Declared Handling candidates only; no classification, currentness or permission."""
CONTENT = 'ProjectionHandlingContent'
EXPECTATION = 'ProjectionHandlingExpectation'
KINDS = (CONTENT, EXPECTATION)
OWNER = 'Data Handling Authority'
FIELDS = ('actor', 'action', 'purpose', 'representation', 'destination', 'environment')


def _handling(ref, c):
    c.native._source_ref(ref, c)
    c.need(ref['type'] == 'DataHandlingDecision' and ref['authority'] == OWNER
           and 'revision' in ref['identity'], 'handling-reference-owner-version')


def _upstream(ref, c):
    c.need(ref['type'] not in (*c.spawn_authorization_native.TRANSPORT, *c.GRANT_FOR.values(),
           'OperationAuthorizationDecision', 'CredentialGrant', 'WorkOrderAdmissionDecision',
           'WorkOrder', 'AgentRun', 'ExecutionGrantSnapshot', 'ExecutionGrantStatusSnapshot',
           'DataHandlingDecision'), 'handling-upstream-role')


def compare(left, right, code, c):
    """Compare every known dimension; a nested Gap cannot hide another conflict."""
    if c.native.is_gap(left) or c.native.is_gap(right):
        return True
    if type(left) is dict and type(right) is dict:
        c.need(left.keys() == right.keys(), code)
        gap = False
        for name in left:
            gap |= compare(left[name], right[name], code, c)
        return gap
    if type(left) is list and type(right) is list:
        c.need(len(left) == len(right), code)
        gap = False
        for a, b in zip(left, right):
            gap |= compare(a, b, code, c)
        return gap
    c.need(left == right, code)
    return False


def _request(value, c):
    c.native.declared_sources(value, c)
    coverage = value['coverage']
    sources = []
    if not c.native.is_gap(coverage):
        for item in coverage:
            source = item['source']
            profile = c.commercial.GRANT if source['type'] == 'ExecutionGrantSnapshot' else c.commercial.STATUS
            c.commercial._projection(source, c, profile)
            c.need(source not in sources, 'handling-duplicate-coverage')
            sources.append(source)
            items = item['classifications']
            decisions = set()
            if c.native.is_gap(items):
                continue
            for classification in items:
                decision = classification['decision']
                if not c.native.is_gap(decision):
                    c.need(decision['type'] == 'DataClassificationDecision'
                           and decision['authority'] == 'Data Classification Authority'
                           and 'revision' in decision['identity'], 'handling-classification-owner-version')
                    key = (decision['authority'], c.identity_key(decision['identity']))
                    c.need(key not in decisions, 'handling-duplicate-classification')
                    decisions.add(key)
                outputs = classification['outputs']
                if not c.native.is_gap(outputs):
                    c.need(all(r['type'] == 'DataClassRef' for r in outputs), 'handling-class-output-role')
                    encoded = [c.common.canonical_json(r) for r in outputs]
                    c.need(len(encoded) == len(set(encoded)), 'handling-duplicate-class-output')
    predecessor = value['expected_current_predecessor']
    if not c.native.is_gap(predecessor):
        _handling(predecessor, c)
    for field in ('policy',):
        if not c.native.is_gap(value[field]):
            _upstream(value[field], c)
            c.need(value[field]['type'] not in ('DataClassificationDecision', 'DataClassRef'), 'handling-policy-role')
    for predicate in value['predicates'].values():
        if c.native.is_gap(predicate):
            continue
        if not c.native.is_gap(predicate['rule']):
            _upstream(predicate['rule'], c)
            c.need(predicate['rule']['type'] not in ('DataClassificationDecision', 'DataClassRef'), 'handling-predicate-rule-role')
        if not c.native.is_gap(predicate['sources']):
            c.need(bool(predicate['sources']) == (predicate['applicability'] == 'required'), 'handling-predicate-applicability')
            encoded = [c.common.canonical_json(r) for r in predicate['sources']]
            c.need(len(encoded) == len(set(encoded)), 'handling-duplicate-predicate')
            for source in predicate['sources']:
                _upstream(source, c)
                c.need(source['type'] not in ('DataClassificationDecision', 'DataClassRef'), 'handling-predicate-source-role')
    _classification_bindings([value], c)


def _classification_bindings(requests, c):
    outputs = {}
    for request in requests:
        coverage = request['coverage']
        for item in [] if c.native.is_gap(coverage) else coverage:
            classifications = item['classifications']
            for bound in [] if c.native.is_gap(classifications) else classifications:
                if c.native.is_gap(bound['decision']):
                    continue
                key = c.common.canonical_json(bound['decision'])
                for known in outputs.get(key, []):
                    compare(known, bound['outputs'], 'handling-classification-output-conflict', c)
                outputs.setdefault(key, []).append(bound['outputs'])


def check(value, kind, c):
    _request(value['request'], c)
    own = value['requested'] if kind == EXPECTATION else c.native.content_reference(value, c.common.canonical_json(value), c)
    _handling(own, c)
    predecessor = value['request']['expected_current_predecessor']
    if not c.native.is_gap(predecessor):
        c.need(c.identity_key(predecessor['identity']) == c.identity_key(own['identity'])
               and predecessor['identity']['revision'] != own['identity']['revision'], 'handling-predecessor-identity')
    for ref in c.native.declared_sources(value['request'], c):
        if c.identity_key(ref['identity']) == c.identity_key(own['identity']):
            c.need(ref == predecessor, 'handling-self-source')


def _scope(request, scope, source, c):
    gap = False
    for field in FIELDS:
        gap |= compare(request[field], scope[field], 'handling-scope-binding', c)
    coverage = request['coverage']
    if c.native.is_gap(coverage):
        return True
    c.need(any(x['source'] == source for x in coverage), 'handling-source-coverage-binding')
    return gap


def metadata(query, parsed, content_raws, expectation_raws, c):
    c.need(content_raws is None or type(content_raws) is dict, 'handling-content-role-map')
    contents = {} if content_raws is None else content_raws
    c.need(set(contents) <= set(c.projection_reader.ROLES), 'handling-content-role-map')
    c.need(all(type(raw) is bytes and len(raw) <= 65536 for raw in contents.values())
           and sum(map(len, contents.values())) <= 131072, 'handling-content-set-limit')
    expectations = c.projection_reader._parse(expectation_raws, EXPECTATION, c)
    requests, reports, bases = parsed
    for role, (value, _) in expectations.items():
        req = value['request']
        c.need(req['actor'] == query['context']['reader'] and req['purpose'] == query['context']['purpose'],
               'handling-expectation-context-binding')
        if role in bases:
            basis = bases[role][0]
            c.proposals._compare(value['requested'], basis['handling'], 'handling-expectation-reference-binding', c)
            c.need(value['read_query_digest'] == basis['read_query_digest'], 'handling-expectation-query-binding')
            _scope(req, basis, basis['source'], c)
        for mapping, digest_field in ((requests, None), (reports, 'request_digest')):
            if role not in mapping:
                continue
            read, raw = mapping[role]
            c.need(value['read_query_digest'] == (c.digest(raw) if digest_field is None else read[digest_field]),
                   'handling-expectation-query-binding')
            scope = dict(actor=read['context']['reader'], purpose=read['context']['purpose'], **read['access'])
            _scope(req, scope, read['requested'], c)
    values = [v for v, _ in expectations.values()]
    for i, left in enumerate(values):
        for right in values[i + 1:]:
            if left['requested'] == right['requested']:
                compare(left['request'], right['request'], 'handling-shared-expectation-binding', c)
    c.native.declared_sources(dict(expectations=values,
                                   access_bases=[v for v, _ in bases.values()]), c)
    _classification_bindings([v['request'] for v, _ in expectations.values()], c)
    return dict(contents=contents, expectations=expectations, decoded={})


def bind(parsed, reads, role, c):
    basis = reads[2][role][0]
    expectation = parsed['expectations'].get(role)
    expected = None if expectation is None else expectation[0]
    raw = parsed['contents'].get(role)
    label = 'commercial-grant' if role == 'commercial_grant' else 'issuer-status'
    if raw is None:
        return 'unresolved', 'missing-' + label + '-handling-content'
    # Transient exact-bytes reuse supports one native Handling covering both roles.
    if raw not in parsed['decoded']:
        parsed['decoded'][raw] = c.decode(raw, CONTENT)
    value = parsed['decoded'][raw]
    ref = c.native.content_reference(value, raw, c)
    c.need(ref == basis['handling'], 'handling-content-reference-binding')
    gap = _scope(value['request'], basis, basis['source'], c)
    if expected is not None:
        c.need(ref == expected['requested'], 'handling-content-expectation-binding')
        gap |= compare(value['request'], expected['request'], 'handling-request-expectation-binding', c)
    if expected is None:
        return 'unresolved', 'missing-' + label + '-handling-expectation'
    gap |= c.projection_reader._required_gap(value['request'], c)
    gap |= c.projection_reader._required_gap(expected['request'], c)
    if gap:
        return 'unresolved', label + '-handling-required-input-gap'
    if value['outcome'] == 'denied':
        return 'blocked', 'declared-' + label + '-handling-denied'
    if value['outcome'] == 'unresolved':
        return 'unresolved', 'declared-' + label + '-handling-unresolved'
    return c.projection_reader.FRONTIER


def native_scope(parsed, authorization, c):
    c.native.declared_sources(dict(expectations=[v for v, _ in parsed['expectations'].values()],
                                   native_sources=c.spawn_authorization_native.inventory(authorization, c)), c)
    for role, (value, _) in parsed['expectations'].items():
        selected = authorization['request']['sources'][role]
        coverage = value['request']['coverage']
        if not c.native.is_gap(selected) and not c.native.is_gap(coverage):
            c.need(any(x['source'] == selected for x in coverage), 'handling-native-source-binding')


def joint(parsed, reads, authorization, c):
    _classification_bindings([v['request'] for v in parsed['decoded'].values()]
                            + [v['request'] for v, _ in parsed['expectations'].values()], c)
    c.native.declared_sources(dict(contents=list(parsed['decoded'].values()),
        expectations=[v for v, _ in parsed['expectations'].values()],
        access_bases=[v for v, _ in reads[2].values()],
        native_sources=c.spawn_authorization_native.inventory(authorization, c)), c)
