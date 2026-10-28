"""Real multi-message native input is rejected without silently dropping a source."""
import copy
import unittest
from unittest.mock import patch
import validate_context_guard as v
import fixtures
import test_context_guard as core


class ProfileBoundary(unittest.TestCase):
    fixtures = core.ContextGuardTests.fixtures
    ready, failed = core.ContextGuardTests.ready, core.ContextGuardTests.failed

    def test_complete_multi_message_projection_fails_closed(self):
        original = fixtures.ct59.ct08.fixture
        def repeated(op):
            native = original(op)
            message = next(r for r in native.records if r['ref']['kind'] == 'message')
            second = v.c.record('message','repeated-message',message['payload'])
            native.records.insert(native.records.index(message)+1,second)
            native.current.append(second['ref'])
            native.edit('turn','turn',lambda p:p['messages'].append(second['ref']))
            native.edit('history','history',lambda p:p['messages'].append(second['ref']))
            native.edit('memory','memory',lambda p:p['history_entries'].append(dict(message=second['ref'],source=message['payload']['content'])))
            return native
        with patch.object(fixtures.ct59.ct08,'fixture',repeated):
            governed = fixtures.ct59.Builder('conversation.read')
        source = governed.event()
        self.assertTrue(governed.m.check_read(source)['fixture_source_consumable'])
        projection = v.f.project_sources(source['envelope']['database'],source['envelope']['request']['history'])
        projected_sources = projection['records'][-1]['payload']['sources']
        self.assertEqual(len(projected_sources),2)
        b = self.ready(); b.governance = governed
        ginput = dict(seed=governed.seed,scope=governed.scope,actor=governed.actor,
            source_history=governed.owner.d.source,authorization_history=governed.owner.d.bootstrap,history=governed.m.history())
        b.m = v.Model(ginput,b.safety_input)
        cb = b.context_builder
        cb.records = [r for r in cb.records if r['ref']['kind'] not in ('source','cut')]
        cb.current = [r for r in cb.current if r['kind'] not in ('source','cut')]
        sources = [r for r in source['envelope']['database']['records'] if r['ref']['kind'] == 'source']
        cb.records = copy.deepcopy(sources + projection['records']) + cb.records
        cb.current = [r['ref'] for r in sources + projection['records']] + cb.current
        entries = [dict(source=ref,selected=[u['id'] for u in projection['records'][idx]['payload']['units']],
                        omitted=[],measured='2',allocated='2') for idx,ref in enumerate(projected_sources)]
        cb.edit('context','ct60-context',lambda p:p.update(cut=projection['cut'],entries=entries))
        b.observe()
        self.assertEqual(self.failed(b)['reason'],'single-source-profile')
