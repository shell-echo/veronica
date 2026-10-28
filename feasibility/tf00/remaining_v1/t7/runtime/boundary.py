"""Synthetic one-way observation boundary. No authoritative write interface."""
import copy
import hashlib
import json


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def digest(value):
    return 'sha256:' + hashlib.sha256(canonical(value)).hexdigest()


IDENTITY = ('id', 'trace', 'span', 'parent', 'links', 'lineage', 'digest',
            'heads', 'policy_revision', 'sequence', 'kind', 'start', 'end')
SAFE_ATTRIBUTES = {'boundary', 'usage_units', 'usage_entry', 'clock_domain'}
SENSITIVE = {'secret', 'classified', 'prompt'}


class Projection:
    def __init__(self, expected, exporter):
        # Serialized immutable oracles; caller mutations cannot change validation.
        self.expected = {e['id']: canonical(e) for e in expected}
        self.exporter = exporter
        self.invocations = 0
        self.rejected = 0

    def project(self, event):
        try:
            expected = json.loads(self.expected[event['id']])
            if set(event) != set(expected):
                raise ValueError('unexpected observation fields')
            if any(event[k] != expected[k] for k in IDENTITY):
                raise ValueError('observation identity or boundary mismatch')
            if len(event['heads']) != 1 or event['end'] < event['start']:
                raise ValueError('head/interval mismatch')
            attrs = event['attributes']
            if set(attrs) - SAFE_ATTRIBUTES - SENSITIVE:
                raise ValueError('private attribute')
            # Only fixture-issued values may enter the projection, including usage.
            if attrs != expected['attributes']:
                raise ValueError('conflicting observation payload')
        except (KeyError, TypeError, ValueError) as exc:
            self.rejected += 1
            raise ValueError('rejected observation') from exc
        safe = {k: v for k, v in attrs.items() if k in SAFE_ATTRIBUTES}
        return {
            'traceId': event['trace'], 'spanId': event['span'],
            'parentSpanId': event['parent'], 'name': event['kind'], 'kind': 1,
            'startTimeUnixNano': str(event['start']), 'endTimeUnixNano': str(event['end']),
            'links': [{'traceId': t, 'spanId': s} for t, s in event['links']],
            'attributes': [{'key': k, 'value': {'intValue': str(v)} if type(v) is int
                            else {'stringValue': v}} for k, v in sorted(safe.items())],
        }

    def emit(self, events, sampling='full', no_export=False):
        if sampling not in ('full', 'partial', 'zero'):
            raise ValueError('sampling policy')
        spans = [self.project(e) for e in events]  # policy/identity before transport
        if no_export or sampling == 'zero':
            return {'status': 'suppressed', 'selected': 0}
        if sampling == 'partial':
            spans = [s for s in spans if int(s['spanId'], 16) % 2 == 0]
        if not spans:
            return {'status': 'suppressed', 'selected': 0}
        payload = {'resourceSpans': [{'scopeSpans': [{'scope': {'name': 'veronica-t7-fixture'},
                                                    'spans': spans}]}]}
        self.invocations += 1
        # Export failures are observations only. No authority reference is available.
        try:
            self.exporter.send(payload)
            return {'status': 'delivered', 'selected': len(spans)}
        except (OSError, RuntimeError, ValueError) as exc:
            return {'status': 'export-failed', 'error': type(exc).__name__, 'selected': len(spans)}


def flatten(payload):
    """Compare semantic spans; tolerate protocol-default empty containers only."""
    result = []
    for resource in payload['resourceSpans']:
        if resource.get('resource', {}).get('attributes'):
            raise ValueError('unexpected resource attributes')
        for scope in resource['scopeSpans']:
            if scope.get('scope', {}).get('name') != 'veronica-t7-fixture':
                raise ValueError('unexpected scope')
            for span in scope['spans']:
                if span.get('events') or span.get('droppedAttributesCount', 0) or span.get('droppedLinksCount', 0):
                    raise ValueError('unexpected extra/lost span data')
                item = {k: span.get(k, '' if k == 'parentSpanId' else None)
                        for k in ('traceId', 'spanId', 'parentSpanId', 'name',
                                  'startTimeUnixNano', 'endTimeUnixNano')}
                item['links'] = sorted((x['traceId'], x['spanId']) for x in span.get('links', []))
                attrs = span.get('attributes', [])
                if len({a['key'] for a in attrs}) != len(attrs):
                    raise ValueError('duplicate attribute')
                item['attributes'] = sorted((a['key'], canonical(a['value']).decode()) for a in attrs)
                result.append(item)
    return result


def expected_spans(events):
    p = Projection(events, None)
    return flatten({'resourceSpans': [{'scopeSpans': [{'scope': {'name': 'veronica-t7-fixture'},
                         'spans': [p.project(e) for e in events]}]}]})


class MemoryExporter:
    """Reference transport; does not emulate or claim to run Collector."""
    def __init__(self):
        self.records = []
        self.mode = 'ok'
        self.calls = 0
        self.available = True

    def send(self, payload):
        self.calls += 1
        if not self.available:
            raise RuntimeError('reference unavailable')
        self.records.append({'mode': self.mode, 'payload': copy.deepcopy(payload)})
        if self.mode != 'ok':
            raise RuntimeError('reference export failure')

    def malformed(self):
        try:
            json.loads(b'{malformed')
        except ValueError:
            return True
        return False

    def unavailable(self):
        self.available = False
