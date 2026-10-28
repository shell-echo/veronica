"""Static, caller-selected time/use candidates; no clock, source authority or use."""
from datetime import datetime

CODECS = {'veronica-time-window-jcs-v1': 'TimeWindow',
          'veronica-use-limit-jcs-v1': 'UseLimit'}


def check(value, kind, c):
    if kind == 'TimeWindow':
        try:
            start, end = (datetime.fromisoformat(value[k][:-1] + '+00:00')
                          for k in ('not_before', 'not_after'))
        except ValueError:
            c.need(False, 'time-window-calendar')
        c.need(start < end, 'time-window-order')
    elif kind == 'UseLimit':
        # JSON Schema's integer also accepts integral floats; this wire requires int.
        c.need(type(value['maximum_uses']) is int, 'use-limit-integer')
    else:
        c._grant_ref(value['grant'])
        c.native._source_ref(value['source'], c)
        c._check(value['value'], CODECS[value['value_codec']])


def bind(query, query_raw, contents, raws, c):
    """Only selected dimensions; no inference that expectations or sources are true."""
    c.need(type(raws) in (tuple, list) and len(raws) <= 34, 'value-expectation-set-limit')
    c.need(all(type(raw) is bytes for raw in raws), 'value-expectation-bytes-required')
    c.need(sum(map(len, raws)) <= 262144, 'value-expectation-set-limit')
    if not raws:
        return 'missing-value-expectation'
    expected = query['expected_ancestors'] + [query['requested']]
    by_ref = {c.common.canonical_json(x['grant']): i for i, x in enumerate(expected)}
    seen = set()
    has_gap = False
    for raw in raws:
        value = c.decode(raw, 'GrantValueExpectation')
        c.need(value['request_digest'] == c.digest(query_raw), 'value-request-binding')
        key = c.common.canonical_json(value['grant'])
        c.need(key in by_ref, 'value-grant-binding')
        slot = (key, value['dimension'])
        c.need(slot not in seen, 'duplicate-value-expectation')
        seen.add(slot)
        bound = contents[by_ref[key]]['bounds'][value['dimension']]
        if c.native.is_gap(bound):
            has_gap = True
            continue
        c.need(bound['source'] == value['source'], 'value-source-binding')
        c.need(bound['source_encoding'] == value['source_encoding'], 'value-encoding-binding')
        # Never dispatch from the content's self-reported source_encoding tag.
        actual = c.decode(bound['payload'].encode('utf8'), CODECS[value['value_codec']])
        c.need(actual == value['value'], 'value-expected-binding')
    return 'bound-value-gap' if has_gap else None
