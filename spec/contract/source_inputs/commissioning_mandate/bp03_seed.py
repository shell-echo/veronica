"""Planned initial BP03 policy content; never a committed policy or admission."""
import mandate as m
import lineage_seed as lineage


def encode(value):
    return m._encode_seed(value, 'bp03_seed.schema.json')


def decode(raw):
    return m._decode_seed(raw, 'bp03_seed.schema.json')


def compare(mandate_raw, *, expectation_raw, lineage_seed, bp03_seed, observed_at):
    """Compare BP03's proposed content, not the required committed Lineage result."""
    base = m.compare(mandate_raw, expectation_raw=expectation_raw, consumer=m.CONSUMERS[1],
                     lineage_seed=lineage_seed, bp03_seed=bp03_seed, observed_at=observed_at)
    seed = decode(bp03_seed)['binding']
    binding = m.decode('Mandate', mandate_raw)['binding']
    expected = m._seed_binding(binding, 'bp03')
    expected.update(initial_policy=binding['initial_policy'], source_inputs=binding['sources'],
                    disclosures=binding['disclosures'], lineage_payload_digest=m.digest(lineage_seed))
    complete, cycle = m._source_input_checks(binding, binding['sources'])
    return m._seed_result(base, seed, expected, 'bp03_seed', complete, cycle)


def compare_writers(mandate_raw, *, lineage_expectation_raw, bp03_expectation_raw,
                    lineage_seed, bp03_seed, observed_at):
    """One exact mandate, two independent expectations, two typed planned payloads."""
    options = dict(lineage_seed=lineage_seed, bp03_seed=bp03_seed, observed_at=observed_at)
    left = lineage.compare(mandate_raw, expectation_raw=lineage_expectation_raw, **options)
    right = compare(mandate_raw, expectation_raw=bp03_expectation_raw, **options)
    return m.WriterComparison(left, right)
