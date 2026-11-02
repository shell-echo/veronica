"""Planned initial Lineage content only; no source proof, claim consumption or write."""
import mandate as m


def encode(value):
    return m._encode_seed(value, 'lineage_seed.schema.json')


def decode(raw):
    return m._decode_seed(raw, 'lineage_seed.schema.json')


def _source_inputs(binding):
    actor = binding['initial_actor']
    required = {m.c.canonical_json(actor[k]) for k in ('namespace_source', 'authentication_source')}
    selected = [s for s in binding['sources'] if m.c.canonical_json(s['source']) in required]
    complete, cycle = m._source_input_checks(binding, selected)
    return selected, complete, cycle


def compare(mandate_raw, *, expectation_raw, lineage_seed, bp03_seed, observed_at):
    """Bind a typed planned seed, while retaining every original unresolved proof."""
    base = m.compare(mandate_raw, expectation_raw=expectation_raw, consumer=m.CONSUMERS[0],
                     lineage_seed=lineage_seed, bp03_seed=bp03_seed, observed_at=observed_at)
    seed = decode(lineage_seed)['binding']
    binding = m.decode('Mandate', mandate_raw)['binding']
    expected = m._seed_binding(binding, 'lineage')
    selected, complete, cycle = _source_inputs(binding)
    expected['source_inputs'] = selected
    return m._seed_result(base, seed, expected, 'lineage_seed', complete, cycle)
