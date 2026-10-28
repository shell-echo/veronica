"""Unissued BP01 creation/spawn request consistency, never state or authorization."""


def _parent_ref(ref, parent, c):
    if c.native.is_gap(ref):
        return
    c.native._source_ref(ref, c)
    c.need(ref['type'] == 'AgentRun' and ref['authority'] == 'BP01 Execution Authority'
           and 'revision' in ref['identity'], 'spawn-parent-reference-kind-owner')
    if parent is not None:
        c.need(c.identity_key(ref['identity']) == c.identity_key(parent), 'spawn-parent-reference-target')


def check_basis(value, c):
    _parent_ref(value['expected_parent_current'], None, c)
    ref = value['expected_spawn_authorization']
    if not c.native.is_gap(ref):
        c.native._source_ref(ref, c)
        c.need(ref['type'] == 'OperationAuthorizationDecision', 'spawn-authorization-reference-kind')


def check(value, c):
    c.need(value['actor']['lineage'] == value['lineage'], 'proposal-actor-lineage')
    targets = value['targets']
    allowed_grants = []
    if value['mode'] == 'workorder_root':
        c.need(targets['workorder']['identity']['space'] == 'WorkOrder'
               and targets['root']['identity']['space'] == 'AgentRun', 'proposal-target-kind')
        if not c.native.is_gap(value['admission']):
            c.need(value['admission']['type'] == 'WorkOrderAdmissionDecision', 'proposal-admission-kind')
    else:
        child = targets['child']['identity']
        c.need(child['space'] == 'AgentRun', 'proposal-target-kind')
        chain = value['ancestors']
        c._chain({'workorder': value['workorder']}, chain)
        c.need(chain[1]['target'] == value['root'] and chain[-1]['target'] == value['parent'], 'spawn-root-parent-chain')
        c.need(child not in [b['target'] for b in chain], 'spawn-child-reuses-existing-target')
        _parent_ref(value['expected_parent_current'], value['parent'], c)
        allowed_grants = [b['grant'] for b in chain]
    for target in targets.values():
        c.native._value_candidates(target, c)
    command = value['source_command']
    if not c.native.is_gap(command):
        c.need(command['type'] not in (*c.GRANT_FOR.values(), 'WorkOrder', 'AgentRun',
               'ExecutionGrantSnapshot', 'ExecutionGrantStatusSnapshot', 'WorkOrderAdmissionDecision',
               'OperationAuthorizationDecision', 'CredentialGrant'), 'proposal-source-command-kind')
    declared = c.native.declared_sources(value, c)
    planned = {c.identity_key(t['identity']) for t in targets.values()}
    for source in declared:
        c.need(c.identity_key(source['identity']) != c.identity_key(value['identity']), 'proposal-self-source')
        if source['type'] in c.GRANT_FOR.values():
            c.need(source in allowed_grants, 'proposal-future-grant-source')
        if value['mode'] == 'spawn':
            c.need(source['type'] not in ('OperationAuthorizationDecision', 'CredentialGrant'),
                   'spawn-authorization-outside-proposal')
        if source['type'] in ('WorkOrder', 'AgentRun'):
            c.need(c.identity_key(source['identity']) not in planned, 'proposal-future-execution-source')
    c.need([cut['source'] for cut in value['source_cuts']] == declared, 'proposal-source-cut-closure')
    for cut in value['source_cuts']:
        c.need((cut['encoding'] is None) == (cut['locator'] is None), 'proposal-source-cut-pair')


def _compare(left, right, code, c):
    if c.native.is_gap(left) or c.native.is_gap(right):
        return True
    c.need(left == right, code)
    return False


def _target(proposal, body, name, c):
    c.need(proposal['lineage'] == body['key']['lineage'] and proposal['actor'] == body['actor'], 'proposal-lineage-actor-binding')
    target = proposal['targets'][name]
    c.need(target['identity'] == body['target'], 'proposal-target-binding')
    for field in ('purpose', 'operation_boundary'):
        c.need(target[field] == body[field], 'proposal-' + field + '-binding')
    gap = False
    for field, proposed in target['bounds'].items():
        gap |= _compare(proposed, body['bounds'][field], 'proposal-bound-binding', c)
    return gap


def _membership(slot, refs, code, c):
    if c.native.is_gap(slot):
        return True
    for ref in refs:
        if not c.native.is_gap(ref):
            c.need(ref in slot, code)
    return False


def _initial(contents, raw, c):
    requested = contents[len(contents) - 1]
    selected = [contents[0]] if requested['relationship'] == 'workorder' else [contents[0], requested]
    if any(body['derivation']['comparison'] != 'expected_absence' for body in selected):
        return 'successor-proposal-binding-unproven'
    for name in ('proposal', 'source_command', 'admission'):
        known = [body['sources'][name] for body in selected if not c.native.is_gap(body['sources'][name])]
        c.need(not known or all(ref == known[0] for ref in known[1:]), 'proposal-common-' + name + '-binding')
    if raw is None:
        return 'missing-creation-proposal'
    proposal = c.decode(raw, 'ExecutionCreationProposal')
    c.need(proposal['mode'] == 'workorder_root', 'proposal-mode-binding')
    reference = c.native.content_reference(proposal, raw, c)
    gap = False
    for body in selected:
        gap |= _compare(body['sources']['proposal'], reference, 'proposal-reference-binding', c)
        c.need(proposal['targets']['workorder']['identity'] == body['key']['workorder']
               and proposal['targets']['root']['identity'] == body['root'], 'proposal-planned-identities-binding')
        gap |= _target(proposal, body, 'workorder' if body['relationship'] == 'workorder' else 'root', c)
        for name in ('source_command', 'admission'):
            gap |= _compare(proposal[name], body['sources'][name], 'proposal-' + name + '-binding', c)
    return 'creation-proposal-required-input-gap' if gap else None


def _spawn(query_raw, body, raw, basis_raw, c):
    basis = None
    proposal = None
    gap = False
    if basis_raw is not None:
        basis = c.decode(basis_raw, 'SpawnProposalBasis')
        c.need(basis['request_digest'] == c.digest(query_raw), 'spawn-basis-request-binding')
        parent = basis['expected_parent_current']
        authorization = basis['expected_spawn_authorization']
        _parent_ref(parent, body['direct_parent'], c)
        gap |= c.native.is_gap(parent) or c.native.is_gap(authorization)
        gap |= _membership(body['sources']['lineage_inputs'], [parent], 'spawn-parent-source-membership', c)
        gap |= _membership(body['sources']['authorization_inputs'], [authorization], 'spawn-authorization-source-membership', c)
    if raw is not None:
        proposal = c.decode(raw, 'ExecutionCreationProposal')
        c.need(proposal['mode'] == 'spawn', 'proposal-mode-binding')
        gap |= _compare(body['sources']['proposal'], c.native.content_reference(proposal, raw, c), 'proposal-reference-binding', c)
        c.need(proposal['workorder'] == body['key']['workorder'] and proposal['root'] == body['root']
               and proposal['parent'] == body['direct_parent'], 'spawn-target-relations-binding')
        c.need(proposal['ancestors'] == body['ancestors'], 'spawn-ancestor-binding')
        gap |= _target(proposal, body, 'child', c)
        gap |= _compare(proposal['source_command'], body['sources']['source_command'], 'proposal-source_command-binding', c)
        proposed_parent = proposal['expected_parent_current']
        gap |= c.native.is_gap(proposed_parent)
        gap |= _membership(body['sources']['lineage_inputs'], [proposed_parent], 'spawn-parent-source-membership', c)
    # Missing another input cannot hide a contradiction in either supplied carrier.
    if basis is None:
        return 'missing-spawn-basis', proposal, basis
    if proposal is None:
        return 'missing-creation-proposal', proposal, basis
    gap |= _compare(proposal['expected_parent_current'], basis['expected_parent_current'], 'spawn-parent-comparison-binding', c)
    return ('spawn-proposal-required-input-gap' if gap else None), proposal, basis


def bind(query_raw, contents, raw, basis_raw, c):
    # Content map indexes are the independently requested ancestor-prefix order.
    requested = contents[len(contents) - 1]
    if requested['creation_lineage']['kind'] != 'planned':
        return 'committed-creation-binding-unproven', None, None
    if requested['derivation']['comparison'] != 'expected_absence':
        return 'successor-proposal-binding-unproven', None, None
    if requested['relationship'] == 'child_run':
        return _spawn(query_raw, requested, raw, basis_raw, c)
    c.need(basis_raw is None, 'unexpected-spawn-basis')
    return _initial(contents, raw, c), None, None
