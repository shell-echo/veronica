"""Unissued BP01 initial WO/root proposal consistency; no claim, create or auth."""


def check(value, c):
    c.need(value['actor']['lineage'] == value['lineage'], 'proposal-actor-lineage')
    targets = value['targets']
    c.need(targets['workorder']['identity']['space'] == 'WorkOrder'
           and targets['root']['identity']['space'] == 'AgentRun', 'proposal-target-kind')
    for target in targets.values():
        c.native._value_candidates(target, c)
    if not c.native.is_gap(value['admission']):
        c.need(value['admission']['type'] == 'WorkOrderAdmissionDecision', 'proposal-admission-kind')
    command = value['source_command']
    if not c.native.is_gap(command):
        c.need(command['type'] not in (*c.GRANT_FOR.values(), 'WorkOrder', 'AgentRun',
               'ExecutionGrantSnapshot', 'ExecutionGrantStatusSnapshot', 'WorkOrderAdmissionDecision',
               'OperationAuthorizationDecision', 'CredentialGrant'), 'proposal-source-command-kind')
    declared = c.native.declared_sources(value, c)
    planned = {c.identity_key(t['identity']) for t in targets.values()}
    for source in declared:
        c.need(c.identity_key(source['identity']) != c.identity_key(value['identity']), 'proposal-self-source')
        c.need(source['type'] not in c.GRANT_FOR.values(), 'proposal-future-grant-source')
        if source['type'] in ('WorkOrder', 'AgentRun'):
            c.need(c.identity_key(source['identity']) not in planned, 'proposal-future-execution-source')
    c.need([cut['source'] for cut in value['source_cuts']] == declared, 'proposal-source-cut-closure')
    for cut in value['source_cuts']:
        c.need((cut['encoding'] is None) == (cut['locator'] is None), 'proposal-source-cut-pair')


def bind(contents, raw, c):
    # Content map indexes are the independently requested ancestor-prefix order.
    requested = contents[len(contents) - 1]
    if requested['relationship'] == 'child_run':
        return 'spawn-proposal-binding-unproven'
    if requested['creation_lineage']['kind'] != 'planned':
        return 'committed-creation-binding-unproven'
    selected = [contents[0]] if requested['relationship'] == 'workorder' else [contents[0], requested]
    if any(body['derivation']['comparison'] != 'expected_absence' for body in selected):
        return 'successor-proposal-binding-unproven'
    for name in ('proposal', 'source_command', 'admission'):
        known = [body['sources'][name] for body in selected
                 if not c.native.is_gap(body['sources'][name])]
        c.need(not known or all(ref == known[0] for ref in known[1:]),
               'proposal-common-' + name + '-binding')
    if raw is None:
        return 'missing-creation-proposal'
    proposal = c.decode(raw, 'ExecutionCreationProposal')
    reference = c.native.content_reference(proposal, raw, c)
    has_gap = False
    for body in selected:
        source = body['sources']['proposal']
        if c.native.is_gap(source):
            has_gap = True
        else:
            c.need(source == reference, 'proposal-reference-binding')
        c.need(proposal['lineage'] == body['key']['lineage'] and proposal['actor'] == body['actor'], 'proposal-lineage-actor-binding')
        c.need(proposal['targets']['workorder']['identity'] == body['key']['workorder']
               and proposal['targets']['root']['identity'] == body['root'], 'proposal-planned-identities-binding')
        target = proposal['targets']['workorder' if body['relationship'] == 'workorder' else 'root']
        c.need(target['identity'] == body['target'], 'proposal-target-binding')
        for name in ('purpose', 'operation_boundary'):
            c.need(target[name] == body[name], 'proposal-' + name + '-binding')
        for name, proposed in target['bounds'].items():
            actual = body['bounds'][name]
            if c.native.is_gap(actual) or c.native.is_gap(proposed):
                has_gap = True
            else:
                # Finite exact-bound profile; no interpretation of generic subset.
                c.need(proposed == actual, 'proposal-bound-binding')
        for name in ('source_command', 'admission'):
            proposed, actual = proposal[name], body['sources'][name]
            if c.native.is_gap(actual) or c.native.is_gap(proposed):
                has_gap = True
            else:
                c.need(proposed == actual, 'proposal-' + name + '-binding')
    return 'creation-proposal-required-input-gap' if has_gap else None
