"""Unissued BP01 AgentRun payload candidate; never a writer or authenticated source."""
BP01 = 'BP01 Execution Authority'


def sources(value, c):
    """Historical anchors and active-cut sources are distinct declarations."""
    refs = {k: v for k, v in value.items() if k != 'source_cuts'}
    cuts = value['source_cuts']
    refs['active_cut_sources'] = [] if c.native.is_gap(cuts) else [x['source'] for x in cuts]
    return c.native.declared_sources(refs, c)


def check(value, c):
    own = c.identity_key(value['identity'])
    ancestors, children = value['ancestors'], value['children']
    lineage = [c.identity_key(x) for x in ancestors]
    c.need(len(lineage) == len(set(lineage)) and own not in lineage, 'parent-content-ancestor-cycle')
    if ancestors:
        c.need(value['root'] == ancestors[0] and value['direct_parent'] == ancestors[-1], 'parent-content-topology')
    else:
        c.need(c.identity_key(value['root']) == own and value['direct_parent'] is None, 'parent-content-root-topology')
    c._unique_ordered(children, 'parent-content-child-order')
    c.need(all(c.identity_key(x) not in [own, *lineage] for x in children), 'parent-content-child-cycle')
    c.need((value['phase'] == 'closed') == (value['outcome'] is not None), 'parent-content-phase-outcome')
    for key in ('state_generation', 'ownership_generation'):
        c.need(value[key] is None or type(value[key]) is int, 'parent-content-integer-generation')
    if value['phase'] in ('running', 'waiting'):
        c.need(value['ownership_generation'] is not None, 'parent-content-owner-required')
    first, predecessor = value['comparison'] == 'expected_absence', value['predecessor']
    c.need((predecessor is None) == first, 'parent-content-predecessor-required')
    if first:
        c.need(value['phase'] == 'ready' and value['ownership_generation'] is None,
               'parent-content-initial-state')
    else:
        c.proposals._parent_ref(predecessor, value['identity'], c)
        c.need(predecessor['identity']['revision'] != value['identity']['revision'], 'parent-content-predecessor-version')
    decision = value['causal_decision']
    if not c.native.is_gap(decision):
        c.need(decision['authority'] == BP01 and 'revision' in decision['identity'] and
               decision['type'] not in ('AgentRun', 'WorkOrder', *c.GRANT_FOR.values(),
                                       'OperationAuthorizationDecision', 'CredentialGrant'), 'parent-content-causal-decision')
    inputs = value['current_inputs']
    if type(inputs) is list:
        c._unique_ordered(inputs, 'parent-content-input-order')
    # Retain opaque original criteria/publication bytes without inventing their semantics.
    c.native._value_candidates({'bounds': {k: value[k] for k in ('completion_criteria', 'publication_intent')}}, c)
    declared = sources(value, c)
    for source in declared:
        if source['type'] in ('AgentRun', 'WorkOrder'):
            c.need(source['authority'] == BP01 and 'revision' in source['identity'], 'parent-content-execution-source')
        if c.identity_key(source['identity']) == own:
            c.need(source == predecessor, 'parent-content-self-source')
    cuts = value['source_cuts']
    if not c.native.is_gap(cuts):
        c._unique_ordered([x['source'] for x in cuts], 'parent-content-active-cut-order')
        for cut in cuts:
            c.need((cut['encoding'] is None) == (cut['locator'] is None), 'parent-content-source-cut-pair')


def bind(query, child, proposal, basis, request, response, raw, c, *, expected_parents=()):
    if raw is None:
        return 'missing-parent-content'
    value = c.decode(raw, 'ParentRunContent')
    ref = c.native.content_reference(value, raw, c)
    c.need(all(ref == expected for expected in expected_parents), 'parent-content-spawn-authorization-reference-binding')
    key = value['key']
    c.need(key['lineage'] == query['key']['lineage'] and key['workorder'] == query['key']['workorder'], 'parent-content-key-binding')
    c.need(c.identity_key(value['identity']) == c.identity_key(child['direct_parent']) and value['root'] == child['root'], 'parent-content-target-binding')
    # The child's ordered Grant chain ends at this parent; compare only execution topology.
    c.need(value['ancestors'] == [x['target'] for x in child['ancestors'][1:-1]], 'parent-content-ancestor-binding')
    c.need(child['target'] not in value['children'], 'parent-content-future-child-topology')
    # A pre-spawn predecessor cannot depend on the proposed child or this spawn request.
    forbidden = [child['target']]
    p = child['sources']['proposal']
    if not c.native.is_gap(p):
        forbidden.append(p['identity'])
    command = child['sources']['source_command']
    for source in sources(value, c):
        c.need(all(c.identity_key(source['identity']) != c.identity_key(x) for x in forbidden), 'parent-content-future-spawn-source')
        c.need(c.native.is_gap(command) or c.identity_key(source['identity']) != c.identity_key(command['identity']), 'parent-content-future-spawn-command')
        authorizations = child['sources']['authorization_inputs']
        if type(authorizations) is list:
            c.need(source not in authorizations, 'parent-content-future-spawn-authorization')
        if basis is not None and not c.native.is_gap(basis['expected_spawn_authorization']):
            c.need(source != basis['expected_spawn_authorization'], 'parent-content-future-spawn-authorization')
        # This first-issuance child Grant is also downstream of the expected parent.
        c.need(c.identity_key(source['identity']) != c.identity_key(child['identity']), 'parent-content-future-child-grant')
    known = [v['requested'] for v in (request, response) if v is not None]
    known += [v['expected_parent_current'] for v in (proposal, basis) if v is not None]
    for expected in known:
        if not c.native.is_gap(expected):
            c.need(ref == expected, 'parent-content-reference-binding')
    gap = c.proposals._membership(child['sources']['lineage_inputs'], [ref], 'parent-content-source-membership', c)
    if response is not None and response['head'] is not None:
        head = response['head']
        if head['identity']['revision'] == value['identity']['revision']:
            c.need(head == ref, 'parent-content-head-version-conflict')
        if head == ref and response['reported_head_phase'] is not None:
            c.need(response['reported_head_phase'] == value['phase'], 'parent-content-reported-phase-binding')
    gap |= any(c.native.is_gap(value[k]) for k in ('causal_decision', 'current_inputs', 'completion_criteria', 'publication_intent', 'source_cuts'))
    if not c.native.is_gap(value['source_cuts']):
        gap |= any(x['encoding'] is None for x in value['source_cuts'])
    return 'parent-content-required-input-gap' if gap else None
