"""Actual CT58, CT30, CT08 and CT07 inputs for the finite CT61 profile."""
import copy
import sys
from unittest.mock import patch

import validate_execution_publication as v


def _checked_fixture(name, loader, path, digest, alias, module):
    prior = sys.modules.get(alias)
    sys.modules[alias] = module
    try:
        return loader.load_checked(name, path, digest)
    finally:
        if prior is None:
            sys.modules.pop(alias, None)
        else:
            sys.modules[alias] = prior


h, p, f, c = v.h, v.p, v.f, v.c
ct58 = _checked_fixture('_ct61_execution_fixture', h.launcher,
    h.ROOT / 'tests/fixtures.py',
    '39b3455860196db4e58279f3b1b1f754a7c91199e6fa80d50842f016a2d88cf1',
    'validate_consumption', h)
ct30 = _checked_fixture('_ct61_publication_fixture', p.launcher,
    p.ROOT / 'tests/test_publication_contract.py',
    '5caa8c8062d296baef2b7e3b16799061a09ee6351f3f531963438cc2aa91f74a',
    'validate_publication', p)
ct07 = _checked_fixture('_ct61_context_fixture', c.launcher,
    c.ROOT / 'tests/test_context_contract.py',
    '984e4a3c5038356ab102b5cb89b0e04cc0c6fabf19467ff488a361b9f4780ce9',
    'validate_context', c)


def projection_database(scope):
    """One exact CT08 bundle for the old protected CT06 baseline and new facts."""
    lineage = dict(zip(('business', 'client', 'tenant', 'principal'),
        (c.digest(scope[name]) for name in
         ('business_application', 'client_application', 'tenant', 'principal'))))
    effects = c.record('effects', 'ct61.effects', {'pending': [], 'reconciled': []})
    leases = [dict(fencing=ct58.t.ext('fencing', label),
                   lease=ct58.t.ext('lease', label)) for label in ('old', 'new')]
    bundle = c.record('source-bundle', 'ct61.bundle',
        dict(lineage=lineage, context=None, history=None, workspace=None,
             effects=effects['ref'], provider=None, provider_checkpoint=None,
             plan=None, step=None, leases=leases))
    return (dict(records=[effects, bundle], current=[effects['ref'], bundle['ref']]),
            f.bundle_cut(bundle['ref']))


def config_for(execution):
    """Declare routes for precisely the native slots present before this slice."""
    state = execution.m.snapshot()['execution']
    streams = p.ordered([dict(id='execution', owner='BP01-Execution'),
                         dict(id='projection', owner='BP01-ClientProjection')])
    routes = p.ordered([dict(id=v.route(ref), source='execution',
                             destination='projection', purpose='observe execution',
                             external_idempotency=None)
                        for ref in state['current'].values()])
    return dict(lineage=ct58.t.lineage(), scope=ct58.t.scope(),
                actor=ct58.t.actor(), streams=streams, routes=routes)


class Builder:
    """No authority is inferred by this helper; each owner model still validates."""
    def __init__(self, operation='run.activate', phase='ready', mode=None,
                 children=False, run='root', peer=None, approval=False, data=None,
                 preceding=None):
        scope = ct58.t.scope()
        self.database, bundle_cut = projection_database(scope)
        original_normalize = ct58.normalize

        def normalize(request):
            original_normalize(request)
            values = request['data']
            if 'cuts' in values:
                values['cuts'] = [copy.deepcopy(bundle_cut)]
            if 'fencing' in values:
                label = 'new' if request['operation'] in ('run.handoff', 'run.resume') else 'old'
                values['fencing'] = ct58.t.ext('fencing', label)
            return request

        with patch.object(ct58, 'normalize', side_effect=normalize):
            self.execution = ct58.Builder(operation=operation, phase=phase,
                mode=mode, children=children, run=run, peer=peer,
                approval=approval, data=data, preceding=preceding)
        self.config = config_for(self.execution)
        self.execution_input = dict(execution_history=copy.deepcopy(self.execution.execution_history),
            scope=scope, actor=ct58.t.actor(), source_history=copy.deepcopy(self.execution.source),
            history=self.execution.m.history())
        self.m = v.Model(copy.deepcopy(self.execution_input), copy.deepcopy(self.database),
                         copy.deepcopy(self.config))
        self.publication = ct30.Builder(copy.deepcopy(self.config))
        self._authorized = False

    def authorize(self):
        """Carry every issued CT58 authority event into the same CT61 journal."""
        if self._authorized:
            return None
        self._authorized = True
        if not (h.MANAGED & set(h.e.required_roles(self.execution.request))):
            return None
        before = len(self.execution.m.history())
        result = self.execution.authorize()
        for event in self.execution.m.history()[before:]:
            self.m.apply(dict(kind='authority', event=event))
        return result

    def source_event(self, event=None):
        """Build each exact CT30 source command against a disposable CT30 state."""
        if event is None:
            self.authorize()
            event = self.execution.transition()
        preview = self.m.preview(event)
        actual = self.m._publication
        shadow = copy.deepcopy(actual, {id(actual.schemas): actual.schemas})
        self.publication.m = shadow
        publications = []
        try:
            for pair in preview:
                native, projection = pair['native'], pair['projection']
                content = dict(profile='ct61.execution', native=native,
                               projection=projection)
                source = native['ref']
                envelope = self.publication.envelope('commit',
                    issuer='BP01-Execution', stream='execution',
                    route=v.route(source), expected=shadow.head('execution'),
                    value=c.digest(content),
                    content_hex=c.common.canonical_json(v.publication_content(content)).hex(),
                    idempotency='ct61.source:' + c.digest(
                        [event['execution']['request']['idempotency'], source]),
                    now=event['now'])
                shadow.apply(envelope)
                publications.append(envelope)
        finally:
            self.publication.m = self.m._publication
        return dict(kind='transition', event=copy.deepcopy(event), publications=publications)

    def attempt(self, event=None, fail_at=None):
        """Apply a native transition and its source publications once."""
        outer = self.source_event(event)
        result = self.m.apply(outer, fail_at=fail_at)
        native_result = self.execution.m.apply(outer['event'])
        assert native_result['path'] == result['path'], 'fixture native disposition drift'
        if result.get('path') == 'A':
            self.execution.refresh_projections()
        return result

    def apply_publication(self, operation, fail_at=None, **fields):
        """Use CT30's original protected guard and observation fixture builder."""
        self.publication.m = self.m._publication
        fields.setdefault('now', self.execution.b.now)
        envelope = self.publication.envelope(operation, **fields)
        return self.m.apply(dict(kind='publication', envelope=envelope), fail_at=fail_at)

    def receive(self, entry, **fields):
        return self.apply_publication('receive', entry=entry, **fields)['attempt']

    def consume(self, entry_or_attempt, **fields):
        if entry_or_attempt['kind'] == 'outbox':
            entry = entry_or_attempt
            attempt = self.receive(entry)
        else:
            attempt = entry_or_attempt
            entry = self.m._publication.resolve(
                attempt, 'inbox-attempt')['entry']
        fields.setdefault('value', self.m.consumer_value(entry))
        fields.setdefault('forward', None)
        return self.apply_publication('consume', attempt=attempt, **fields)

    def reconnect_event(self, runid='root', cursor=None):
        view = self.m.view(runid)
        builder = ct07.Builder()
        builder.records = copy.deepcopy(view['database']['records'])
        builder.current = copy.deepcopy(view['database']['current'])
        builder.request = copy.deepcopy(view['request'])
        if cursor is not None:
            builder.request['cursor'] = copy.deepcopy(cursor)
        envelope = builder.envelope()
        return v.bind_reconnect(envelope, self.m, runid)

    def recover(self):
        recovered = copy.deepcopy(self)
        recovered.m = v.Model(copy.deepcopy(self.execution_input),
            copy.deepcopy(self.database), copy.deepcopy(self.config), self.m.history())
        recovered.publication.m = recovered.m._publication
        return recovered

    def fork(self):
        return copy.deepcopy(self)
