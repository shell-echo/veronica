"""Complete native projection content and DCD data-lineage relations only."""
from dataclasses import dataclass, field
from functools import lru_cache

import classification as q

c = q.c
SELECTION = 'ProjectionContentSelection'
MAX_SOURCES = 2
MAX_TOTAL = (6 + 2 * q.MAX_DECISIONS + 2 * MAX_SOURCES) * 65536
UNPROVEN = q.UNPROVEN


def need(condition, code):
    if not condition:
        raise q.Rejection('projection-source-content', code)


def _kind(value):
    need(type(value) is dict and type(value.get('type')) is str, 'projection-content-kind')
    profiles = {'ExecutionGrantSnapshot': c.commercial.CONTENT, 'ExecutionGrantStatusSnapshot': c.commercial.STATUS_CONTENT}
    need(value['type'] in profiles, 'projection-content-kind')
    return profiles[value['type']]


def decode_content(raw):
    need(type(raw) is bytes and len(raw) <= 65536, 'source-frame-bytes-limit')
    value = c.common.parse_json(raw)
    # Fixed native profiles only. An encoding tag never selects code.
    return c.decode(raw, _kind(value))


@lru_cache(maxsize=1)
def validator():
    paths = [(q.ROOT / 'protocol.schema.json', q.launcher.EXPECTED['schema_sha256']),
             (q.launcher.OPERATION / 'protocol.schema.json', q.b.launcher.EXPECTED['schema_sha256'])]
    paths += [(c.ROOT / name, q.b.launcher.EXPECTED['codec_files_sha256'][name])
              for name in ('protocol.schema.json', 'commercial_projection_read.schema.json')]
    schemas = [c.common.parse_json(q.launcher.checked(path, sha)) for path, sha in paths]
    registry = c.common.Registry(retrieve=c.common.no_retrieve)
    for schema in schemas:
        c.common.Draft202012Validator.check_schema(schema)
        registry = registry.with_resource(schema['$id'], c.common.Resource.from_contents(schema))
    return c.common.Draft202012Validator({'$ref': schemas[0]['$id'] + '#/$defs/' + SELECTION}, registry=registry)


def check_selection(value):
    c.common.json_value(value)
    c._strings(value)
    need(next(validator().iter_errors(value), None) is None, 'source-selection-closed-shape')
    expected = value['expected_content']
    c._check(expected, _kind(expected))
    c.native.declared_sources({'selection': value}, c)
    raw = c.common.canonical_json(expected)
    need(q.reference(expected, raw) == value['expected_ref'], 'source-selection-whole-content-reference')
    return value


def encode_selection(value):
    check_selection(value)
    raw = c.common.canonical_json(value)
    need(len(raw) <= 65536, 'source-selection-frame-limit')
    return raw


def decode_selection(raw):
    need(type(raw) is bytes and len(raw) <= 65536, 'source-selection-frame-bytes-limit')
    value = c.common.parse_json(raw)
    need(encode_selection(value) == raw, 'source-selection-noncanonical-bytes')
    return value


def _original_bindings(contents):
    # The mature commercial joint checker also pairs Grant/status for a spawn
    # chain. These ordinary read targets need not be that pair. Reuse its exact
    # original-source key semantics without inventing the old authorization.
    originals = {}
    for content in contents:
        for field in ('issuer_source', 'status_source'):
            original = content.get(field)
            if original is None or c.native.is_gap(original):
                continue
            key = (*c.identity_key(original['issuer']), *c.identity_key(original['identity']), original['identity']['revision'])
            need(key not in originals or originals[key] == original['payload_digest'], 'projection-original-source-conflict')
            originals[key] = original['payload_digest']


@dataclass(frozen=True)
class SourceContentBinding:
    classification: q.ClassificationContentBinding
    sources: tuple
    declared_gaps: tuple
    remaining_proofs: tuple = field(default=UNPROVEN, init=False)

    @property
    def content_matches(self):
        return not self.declared_gaps


def bind(payload_raw, decision_raw, consumer_raw, *, selection_raw, handling_raw, handling_selection_raw,
         classification_raws, classification_selection_raws, source_raws, source_selection_raws):
    """Bind provided bytes, never fetch sources, prove currentness or grant use."""
    for raws, selections, maximum in ((classification_raws, classification_selection_raws, q.MAX_DECISIONS),
                                     (source_raws, source_selection_raws, MAX_SOURCES)):
        need(type(raws) in (tuple, list) and type(selections) in (tuple, list), 'source-collections')
        need(len(raws) == len(selections) <= maximum, 'source-collection-count')
    classification_raws, classification_selection_raws = tuple(classification_raws), tuple(classification_selection_raws)
    source_raws, source_selection_raws = tuple(source_raws), tuple(source_selection_raws)
    frames = (payload_raw, decision_raw, consumer_raw, selection_raw, handling_raw, handling_selection_raw,
              *classification_raws, *classification_selection_raws, *source_raws, *source_selection_raws)
    need(all(type(raw) is bytes and len(raw) <= 65536 for raw in frames)
         and sum(map(len, frames)) <= MAX_TOTAL, 'source-input-bytes-limit')
    parent = q.bind(payload_raw, decision_raw, consumer_raw, selection_raw=selection_raw, handling_raw=handling_raw,
                    handling_selection_raw=handling_selection_raw, classification_raws=classification_raws,
                    classification_selection_raws=classification_selection_raws)
    indexed, contents, selections = {}, [], []
    gaps = list(parent.declared_gaps)
    for raw, selected_raw in zip(source_raws, source_selection_raws):
        content = decode_content(raw)
        selected = decode_selection(selected_raw)
        own = q.reference(content, raw)
        need(own == selected['expected_ref'] and content == selected['expected_content'], 'complete-source-content-selection')
        key = c.common.canonical_json(own)
        need(key not in indexed, 'source-duplicate-body')
        indexed[key] = content
        contents.append(content); selections.append(selected)
        gaps.extend(q.b.declared_gaps(content, 'source[' + own['digest'] + ']'))
    payload = q.b.decode(q.b.PAYLOAD, payload_raw)
    handling = q.decode(q.HANDLING, handling_raw)
    selected_handling = q.decode(q.HANDLING_SELECTION, handling_selection_raw)
    decisions = [q.decode(q.CONTENT, raw) for raw in classification_raws]
    expected = [q.decode(q.SELECTION, raw) for raw in classification_selection_raws]
    original = dict(payload=payload, decision=c.decode(decision_raw, q.b.NATIVE),
                    consumer=q.b.decode(q.b.CONSUMER, consumer_raw), selection=q.b.decode(q.b.SELECTION, selection_raw),
                    handling=handling, handling_selection=selected_handling,
                    classifications=decisions, classification_selections=expected)
    c.native.declared_sources(dict(**original, source_contents=contents, source_selections=selections), c)
    _original_bindings(contents + [value['expected_content'] for value in selections])
    required = []
    def require(ref):
        key = c.common.canonical_json(ref)
        if key not in required:
            required.append(key)
        need(key in indexed, 'source-missing-body')
        return indexed[key]
    require(payload['target'])
    for request in (handling['request'], selected_handling['expected_request']):
        coverage = request['coverage']
        for item in [] if c.native.is_gap(coverage) else coverage:
            require(item['source'])
    for request in ([value['request'] for value in decisions] + [value['expected_request'] for value in expected]):
        content = require(request['source'])
        c.handling.compare(content['lineage'], request['lineage'], 'projection-classification-data-lineage', c)
    need(set(required) == set(indexed), 'source-extra-body')
    return SourceContentBinding(parent, tuple(key.decode('utf8') for key in required), tuple(sorted(set(gaps))))
