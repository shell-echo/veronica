"""Planned initial Lineage content only; no source proof, claim consumption or write."""
from functools import lru_cache

import mandate as m


@lru_cache(maxsize=1)
def _validator():
    schemas = [m.c.parse_json(m.helper.checked(m.launcher.ROOT / name, m.launcher.EXPECTED[sha]))
               for name, sha in (('mandate.schema.json', 'schema_sha256'),
                                 ('lineage_seed.schema.json', 'lineage_schema_sha256'))]
    registry = m.c.Registry(retrieve=m.c.no_retrieve).with_resources(
        (s['$id'], m.c.Resource.from_contents(s)) for s in schemas)
    m.c.Draft202012Validator.check_schema(schemas[1])
    return m.c.Draft202012Validator(schemas[1], registry=registry)


def encode(value):
    m.c.json_value(value)
    m._text_domain(value)
    m.need(not list(_validator().iter_errors(value)), 'lineage-seed-schema')
    m._reference_bindings(value['binding'])
    return m.c.canonical_json(value)


def decode(raw):
    m.need(type(raw) is bytes, 'lineage-seed-bytes-required')
    value = m.c.parse_json(raw)
    m.need(encode(value) == raw, 'lineage-seed-noncanonical-bytes')
    return value


def _source_inputs(binding):
    # Direct declared closure only: no acquisition, namespace admission or current proof.
    actor = binding['initial_actor']
    required = {m.c.canonical_json(actor[k]) for k in ('namespace_source', 'authentication_source')}
    selected = [s for s in binding['sources'] if m.c.canonical_json(s['source']) in required]
    complete = {m.c.canonical_json(s['source']) for s in selected} == required
    actor_key = tuple(actor['identity'][k] for k in ('space', 'namespace_owner', 'local_identity'))
    future_policy = binding['initial_policy']['planned']
    inputs = [actor[k] for k in ('namespace_source', 'authentication_source')]
    inputs += [s['material'] for s in selected]
    cycle = any(r == future_policy or
                tuple(r['identity'][k] for k in ('space', 'namespace_owner', 'local_identity')) == actor_key
                for r in inputs)
    return selected, complete, cycle


def compare(mandate_raw, *, expectation_raw, lineage_seed, bp03_seed, observed_at):
    """Bind a typed planned seed, while retaining every original unresolved proof."""
    base = m.compare(mandate_raw, expectation_raw=expectation_raw, consumer=m.CONSUMERS[0],
                     lineage_seed=lineage_seed, bp03_seed=bp03_seed, observed_at=observed_at)
    seed = decode(lineage_seed)['binding']
    binding = m.decode('Mandate', mandate_raw)['binding']
    expected = {k: binding[k] for k in ('mandate_identity', 'installation', 'state_allocation', 'environment', 'blueprint', 'initial_actor')}
    expected['writer'] = binding['owners']['lineage']
    claim = binding['claim']
    expected['claim'] = {k: claim[k] for k in ('custody', 'reference', 'idempotency')}
    expected['claim']['substep'] = claim['substeps']['lineage']
    selected, complete, cycle = _source_inputs(binding)
    expected['source_inputs'] = selected
    mismatches = list(base.mismatches)
    for key, value in expected.items():
        if seed[key] != value:
            mismatches.append('lineage_seed.' + key)
    if not complete:
        mismatches.append('lineage_seed.incomplete_source_inputs')
    if cycle:
        mismatches.append('lineage_seed.source_cycle')
    return m.ContentComparison(base.mandate_digest, base.consumer, tuple(mismatches))
