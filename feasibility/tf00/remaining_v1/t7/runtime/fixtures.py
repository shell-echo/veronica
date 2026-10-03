"""Twelve accepted T7 fixture groups, with independently inspectable raw observations."""
import copy
import json
import boundary

GROUPS = ('execution-model', 'non-model', 'cross-boundary', 'wait-resume-callback-poll',
          'local-intervals', 'sampling', 'redaction', 'no-export', 'export-isolation',
          'one-way-usage', 'invalid-identities', 'adversarial-transport')
SENTINELS = ('T7_SYNTHETIC_SECRET_951d', 'T7_CLASSIFIED_VALUE_a180')


def inputs(run_id):
    trace = boundary.digest(run_id).split(':')[1][:32]
    kinds = ['execution', 'model', 'tool', 'transformation', 'sandbox', 'artifact',
             'wait', 'resume', 'callback', 'poll', 'queued', 'admitted', 'dispatched',
             'provider', 'wait-resume', 'delivery', 'reconciliation']
    events = []
    for i, kind in enumerate(kinds):
        # Different clock domains deliberately overlap/reverse across producers.
        start = 1000000000 + (i % 3) * 10000
        event = dict(id=run_id + '-' + kind, trace=trace, span='%016x' % (i + 1),
                     parent='' if i == 0 else '%016x' % 1,
                     links=[[trace, '%016x' % 7]] if kind in ('resume', 'callback', 'poll') else [],
                     lineage='lineage-' + run_id, digest=boundary.digest([run_id, kind]),
                     heads=['head-' + run_id], policy_revision=1, sequence=i, kind=kind,
                     start=start, end=start + 10,
                     attributes={'boundary': kind, 'clock_domain': 'producer-%d' % (i % 3),
                                 'usage_entry': run_id + '-usage', 'usage_units': 7})
        if kind == 'model':
            event['attributes'].update(secret=SENTINELS[0], classified=SENTINELS[1], prompt='synthetic')
        events.append(event)
    authority = boundary.canonical(dict(authorization='allowed', state='completed', result='success',
                  receipt='final', usage=[{'id': run_id + '-usage', 'units': 7}], audit=['issued'],
                  recording=['canonical'], events=['completed']))
    return events, authority


def check(value, why):
    if not value:
        raise AssertionError(why)


def bad_variants(event):
    mutations = {'trace': 'f' * 32, 'span': 'f' * 16, 'lineage': 'other-lineage',
                 'digest': 'sha256:' + '0' * 64, 'heads': ['wrong-head'],
                 'policy_revision': 0, 'sequence': event['sequence'] + 1}
    for key, value in mutations.items():
        bad = copy.deepcopy(event); bad[key] = value
        yield key, bad
    bad = copy.deepcopy(event); bad['heads'].append('competing-head')
    yield 'multiply-current', bad
    bad = copy.deepcopy(event); bad['attributes']['usage_units'] = 999
    yield 'conflicting-usage', bad
    bad = copy.deepcopy(event); bad['backend_private'] = 'not-authority'
    yield 'unexpected-export', bad


def matrix(exporter, run_id, schedule):
    events, authority = inputs(run_id)
    authority_before = boundary.digest(json.loads(authority))
    p = boundary.Projection(events, exporter)
    observed = []

    def note(group, data):
        check(boundary.digest(json.loads(authority)) == authority_before, 'authority changed')
        observed.append({'fixture': group, 'data': data, 'authority_digest': authority_before})

    def positive(selected, sampling='full'):
        start = len(exporter.records)
        result = p.emit(selected, sampling=sampling)
        check(result['status'] == 'delivered', 'positive export not delivered')
        captured = exporter.records[start:]
        check(len(captured) == 1 and captured[0]['mode'] == 'ok', 'missing/extra export')
        expected = selected if sampling == 'full' else [e for e in selected if int(e['span'], 16) % 2 == 0]
        actual = boundary.flatten(captured[0]['payload'])
        check(actual == boundary.expected_spans(expected), 'correlation/projection differs')
        return {'result': result, 'captured': captured, 'expected_digest': boundary.digest(actual)}

    note(GROUPS[0], positive(events[:2]))
    check(not set(events[2]['attributes']) & {'prompt', 'token', 'role', 'offering'}, 'model prerequisite')
    note(GROUPS[1], positive(events[2:3]))
    note(GROUPS[2], positive(events[3:6]))
    note(GROUPS[3], positive(events[6:10]))
    note(GROUPS[4], positive(events[10:]))
    full = positive(events)
    partial = positive(events, 'partial')
    before = p.invocations
    zero = p.emit(events, sampling='zero')
    check(p.invocations == before and 0 < partial['result']['selected'] < full['result']['selected'], 'sampling')
    note(GROUPS[5], {'full': full, 'partial': partial, 'zero': zero, 'invocations_unchanged': True})
    captured_bytes = boundary.canonical(exporter.records)
    check(not any(s.encode() in captured_bytes for s in SENTINELS), 'redaction failed')
    note(GROUPS[6], {'synthetic_secrets_absent': True, 'scanned_bytes': len(captured_bytes)})
    before = (p.invocations, exporter.calls, len(exporter.records))
    result = p.emit(events, no_export=True)
    check(before == (p.invocations, exporter.calls, len(exporter.records)), 'no-export transport call')
    note(GROUPS[7], {'result': result, 'export_invocations': 0, 'before': before, 'after': before})
    failures = []
    for mode in ('reject', 'unavailable', 'backpressure', 'timeout', 'connection-loss'):
        exporter.mode = mode
        before = len(exporter.records)
        result = p.emit(events[2:3])
        check(result['status'] == 'export-failed', 'backend failure silently succeeded')
        check(len(exporter.records) == before + 1, 'failure not observed downstream or retry occurred')
        failures.append({'mode': mode, 'result': result, 'capture': exporter.records[-1]})
    exporter.mode = 'ok'
    note(GROUPS[8], failures)
    check(schedule == ['duplicate-delivery'], 'unsupported fault schedule')
    # Missing observation, duplicate delivery and delayed/reversed observation order.
    dropped = p.emit(events, sampling='zero')
    duplicated = [positive(events[2:3]), positive(events[2:3])]
    reordered = positive(list(reversed(events[6:10])))
    note(GROUPS[9], {'dropped': dropped, 'duplicate-delivery': duplicated, 'delayed-reordered': reordered,
                     'authoritative_usage': json.loads(authority)['usage'], 'writeback_interface': False})
    rejected = []
    for event in events:
        for name, bad in bad_variants(event):
            before = (p.invocations, exporter.calls, len(exporter.records))
            try:
                p.emit([bad])
            except ValueError:
                pass
            else:
                raise AssertionError('invalid identity accepted')
            check(before == (p.invocations, exporter.calls, len(exporter.records)), 'rejected event exported')
            rejected.append({'event': event['id'], 'variant': name, 'rejected_before_export': True})
    note(GROUPS[10], rejected)
    before = len(exporter.records)
    check(exporter.malformed(), 'malformed input accepted')
    check(len(exporter.records) == before, 'malformed input exported')
    duplicate_callback = [positive(events[8:9]), positive(events[8:9])]
    forged = copy.deepcopy(exporter.records[-1]['payload'])
    forged['resourceSpans'][0]['scopeSpans'][0]['spans'].append(copy.deepcopy(
        forged['resourceSpans'][0]['scopeSpans'][0]['spans'][0]))
    check(boundary.flatten(forged) != boundary.expected_spans(events[8:9]), 'extra output not detected')
    try:
        boundary.flatten({'malformed': 'output'})
    except (ValueError, KeyError, TypeError):
        pass
    else:
        raise AssertionError('malformed output accepted')
    exporter.unavailable()
    down = p.emit(events[2:3])
    check(down['status'] == 'export-failed', 'unavailable transport accepted')
    note(GROUPS[11], {'malformed_rejected': True, 'extra_output_rejected': True,
                       'duplicate_callback': duplicate_callback, 'unavailable': down})
    check([x['fixture'] for x in observed] == list(GROUPS), 'fixture coverage')
    return observed
