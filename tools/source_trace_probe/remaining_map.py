"""Fixed r34 source/text reconciliation; never semantic, trust or Gate proof."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re

_spec = importlib.util.spec_from_file_location('source_trace_base', Path(__file__).with_name('member00_map.py'))
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)
require, keys, span = base.require, base.keys, base.span
ROOT = base.ROOT
OLD, CURRENT = base.OLD, base.CURRENT
MAP = ROOT / 'plans/contract_foundation/r34-remaining-source-frames.json'
MEMBERS = (
    '00_ARCHITECTURE_BASELINE.md', '01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md',
    '02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md',
    '03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', '04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md',
    '05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md', '06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md',
    '07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md', '08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md',
    '09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '10_KERNEL_WITNESS_AND_EVALUATION.md',
    '11_ARCHITECTURE_ACCEPTANCE.md', '12_EXTENSION_AND_KERNEL_FREEZE.md', 'DECISIONS.md', 'README.md',
)
DOMAINS = ('bp00', 'bp01', 'bp02', 'bp03_core', 'bp03r1', 'bp03r2', 'bp03r3', 'bp04', 'bp05')
PROFILES = {'grant': ('r30_grant_sources.csv', '0030'), 'oad': ('r31_oad_sources.csv', '0031'),
            'provisioning': ('r33_provisioning_sources.csv', '0033'), 'installation': ('r34_installation_sources.csv', '0034')}
PRIOR_MAPS = (
    'bp00-member00-r34-reanchor.json', 'bp00-member01-r34-reanchor.json', 'bp01-member02-r34-reanchor.json',
    'bp02-member03-r34-reanchor.json', 'bp03-member04-r34-reanchor.json', 'bp03r1-member05-r34-reanchor.json',
    'bp03r2-member06-r34-reanchor.json', 'bp03r3-member07-r34-reanchor.json',
    'bp04-member08-r34-reanchor.json', 'bp02r3-member09-r34-reanchor.json',
)
FIXED_PATHS = {}
for _member in (*MEMBERS[10:13], 'DECISIONS.md', 'README.md'):
    FIXED_PATHS['old:' + _member] = f'spec/blueprint/revisions/{OLD}/{_member}'
for _member in MEMBERS:
    FIXED_PATHS['current:' + _member] = f'spec/blueprint/revisions/{CURRENT}/{_member}'
for _domain in DOMAINS:
    for _kind in ('sources', 'obligations'):
        FIXED_PATHS[_domain + ':' + _kind] = f'plans/contract_foundation/traceability/{_domain}_{_kind}.csv'
for _profile, (_filename, _revision) in PROFILES.items():
    FIXED_PATHS['profile:' + _profile] = 'plans/contract_foundation/traceability/' + _filename
    if _revision != '0034':
        for _member in ('DECISIONS.md', MEMBERS[11]):
            FIXED_PATHS[_profile + ':' + _member] = f'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-{_revision}/{_member}'
for _number, _name in enumerate(PRIOR_MAPS):
    FIXED_PATHS['prior:' + str(_number)] = 'plans/contract_foundation/' + _name

# These are local reader input expectations, not a repository-wide manifest.
INPUT_PINS = {
    "old:10_KERNEL_WITNESS_AND_EVALUATION.md": "29af5e73c5b7c2cba866aa4f069414090c08e5eef353954e3e65bcedf3a3b803",
    "old:11_ARCHITECTURE_ACCEPTANCE.md": "8a17f6f16cb6c8c2a85c9ac3d9e868c927a82289e29c7ec5487c61139197668f",
    "old:12_EXTENSION_AND_KERNEL_FREEZE.md": "e9ee3c4ee353b1325493dc35939773d41c6d7c20be49682b805ced1ddfc6b8cb",
    "old:DECISIONS.md": "6ca91096f77ee7ade2b14053ca06a4b7566c6649018de310b4ba6aae469246eb",
    "old:README.md": "20fc22fad4782578064dc79f45fa067b24c92da3e7b3f6d2804849ecbd1b49bd",
    "current:00_ARCHITECTURE_BASELINE.md": "528d0f8b38cd6419a1aecd302eeebcf502efd989ef2981ef006cf60048c24bd9",
    "current:01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md": "853e230f59bd36af7a62f8dd9d926f8e8b58b5d36f4ce88de0919435eee6d007",
    "current:02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md": "0a2117a910d4053ff284d95e7404f3024ac83b29f042504c32f44493e5f4585e",
    "current:03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md": "8b907eb16c7add822e297096fde6aa4ce9f3d20f19d62f702b807892bc78debf",
    "current:04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md": "31fdf07e8dc158af2f412a186889fb6ad7cb4cb59dd6e0c958a16d2f16688fec",
    "current:05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md": "d73ccde52db50952d8ddb32b08fc7b012c8ecb8da6130c65d70775a6edc8c1da",
    "current:06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md": "cbfb438b5107102fb8e319b2cc1b70351115a2370433cd84543f67e739331446",
    "current:07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md": "9e3a7c5bf20eb001c00012f2f4353c9b4c640383f695556be3193a1852b48b56",
    "current:08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md": "c834efbcc1fb98c541281c8502621d3fc65ac0085df61652c50107df8dcf000b",
    "current:09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md": "2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83",
    "current:10_KERNEL_WITNESS_AND_EVALUATION.md": "29af5e73c5b7c2cba866aa4f069414090c08e5eef353954e3e65bcedf3a3b803",
    "current:11_ARCHITECTURE_ACCEPTANCE.md": "f513ad8c3c7c6a025794bb5f4fd913b97f86b9f70046251fac6f1144770a0610",
    "current:12_EXTENSION_AND_KERNEL_FREEZE.md": "e9ee3c4ee353b1325493dc35939773d41c6d7c20be49682b805ced1ddfc6b8cb",
    "current:DECISIONS.md": "672bacde498a15ddf94ef56e54c7b4842abfe5632e4e143928c1ca21898842cf",
    "current:README.md": "0b4da95770cf5b05a68625df9881e743f27166ab48f686cb002e60345c7b3221",
    "bp00:sources": "37a95a57ece8369a129818383d5124a031dd517c2b057489b2e59e2bc7bf775b",
    "bp00:obligations": "e39b46d21fe7c335a2298411898ab36e9b3caa33e4786fde8d78dd27e4614a8f",
    "bp01:sources": "87a6707892d4d447ce7f043d52050cda35b57a1955fb0084f56ec3450323187e",
    "bp01:obligations": "70f66b06002cebabafa5b24deaed802a7a4dd9b62e2d8b14287f941049d73e6b",
    "bp02:sources": "30407e38093c621f877e4b4ed7c130236b47eeb899e49613a5e0163a275118f6",
    "bp02:obligations": "868d26e32a8808fb1b134f68fe03657ee669c3b7d1f57682fa2ebaae25c20dd4",
    "bp03_core:sources": "9d40519789ffb511329ce8ab4c0736b8c78e0007d12528431f04830e6686c2cf",
    "bp03_core:obligations": "fa7e2f1c61c3eaf70f45c14e51ee79ac7e2df877a5f383ee9fb42bee745f8425",
    "bp03r1:sources": "8d370d45bc3d6dbffd59d30e918f315141ef01ca22f444c372c8e90e75b2eac9",
    "bp03r1:obligations": "5854846a459879ab15afd376a87c836a2a861d4f7cf2dd4651b44278bdc888f6",
    "bp03r2:sources": "7787dc1bea4ae23c5a7301752a66ac9beef78f746ada7a8abfb94f865587d450",
    "bp03r2:obligations": "72ac807dedb933229ad8c6de27af6e6c1b00204b5fe1e8d1dda0a26ef8e8e8e7",
    "bp03r3:sources": "9e4b1f9a7f48a35c7827ec31405a052a23b91c64b6f31d37542e51780742e298",
    "bp03r3:obligations": "f01bb0688c1e0ade6b46304be34564869fd221fbd2de8bc79d934cd8ca72cd9d",
    "bp04:sources": "0a8df83091a09ea2dfaaffedbacfdcdfcce83e943b15c01502942ed9a172c73c",
    "bp04:obligations": "519bafcf60d9421984865701d5c13b842bf1bad8845bf184ac76a96c4a1177a2",
    "bp05:sources": "f4a1b0f5f14c0459dbdcb001b8d12f708ea6a62697a9af0031e4140671ab78b9",
    "bp05:obligations": "f1959ebfcd9a4404807365924fac1898020662689366303ad439a8bd898848be",
    "profile:grant": "a3d325f03e95c990b1dacd76feb60cf9755a4b6d708a56c1b0f8ae9e291a3208",
    "grant:DECISIONS.md": "ee055a0e977dc8eb78b099126c7a14bf4a257842e96e56022b1ed19c9c1b0b83",
    "grant:11_ARCHITECTURE_ACCEPTANCE.md": "d66a8f86b3477787ed34b78b8f88868aefa731aa665466ea83b506e9eead0113",
    "profile:oad": "c2744a15fc50e7651c34dedc17afed4241cba8327b9bfb2a271c138afbb84411",
    "oad:DECISIONS.md": "66892c06670c6dfbe3dbcdbea8c940c84fd9530d88dd7363879a69d87bd54330",
    "oad:11_ARCHITECTURE_ACCEPTANCE.md": "f740b60373e1944b13ee6de9010443bf63d30050cee6faec5726bc90e75e3f8f",
    "profile:provisioning": "a5d8d01d6dee396078115e3c938ed23eead3fb4fce959d160f09b4c6b034b044",
    "provisioning:DECISIONS.md": "96aae91aeaaaaa1d37fea135a1db24cf5ee8bbb846936e860169ee372ab0579f",
    "provisioning:11_ARCHITECTURE_ACCEPTANCE.md": "7ea037a917ab8cd896ed35d215291407162c93e89ab72488b84047555fd96975",
    "profile:installation": "96a3a96bec8af8337bed13d9b77e500579bf9a65e840ebf4f63eec413fbc011a",
    "prior:0": "6ce6af185c73a1fce162505528e7d1cca4217217e96738651735d602b5361353",
    "prior:1": "cad13af008fe5603e059648fe3b87fd96c88bb4bbab4a2ff3f5536d606e2de08",
    "prior:2": "ccee99f1d3c53d3a90135bc0b9ed1d2056bad1bfe27ba984434d044f27f567ac",
    "prior:3": "8f08ade62ed1d63f76e27003b2fccebeff97fd9225ff6951a8244548c917b7ed",
    "prior:4": "7870907db3185c317602c085a0865e143f7df8714f6174b64df0275c5a574fef",
    "prior:5": "5acf61bd8686f842b4936af3a4569f8b245bca376184ef6eefc6e57a70db5aaf",
    "prior:6": "6756cf19a5450a03385a09f134b72c9bf6b717dc4dd16ab03822a6792cc38952",
    "prior:7": "bddc5c0064fc2fedb431d006747d3c242da563494bc24edd73ca893f29870b0a",
    "prior:8": "97cb605599bf0291ef32057fd63b776f3fffeb54952244619aa71db8ba4c44d5",
    "prior:9": "aad982aa788f701eec4944036a8c6a35be395692f376d7d8d2b493fd4b234ee7"
}

REPLACED = {'ADR-BP03-001-R1': 'ADR-BP03-001-R6', 'ADR-BP03R2-001-R1': 'ADR-BP03R2-001-R2'}
README_CHANGED = {'MR-U0001': [1, 1], 'MR-U0002': [3, 6], 'MR-U0003': [8, 12],
                  'MR-U0023': [38, 62], 'MR-U0041': [147, 154], 'MR-U0043': [158, 165]}
MEMBER_SEGMENTS = [
    {'member': MEMBERS[10], 'segments': [{'old_lines': [1, 155], 'current_lines': [1, 155]}]},
    {'member': MEMBERS[11], 'segments': [{'old_lines': [1, 218], 'current_lines': [1, 218]},
                                      {'old_lines': [219, 314], 'current_lines': [280, 375]},
                                      {'old_lines': [315, 327], 'current_lines': [406, 418]}]},
    {'member': MEMBERS[12], 'segments': [{'old_lines': [1, 141], 'current_lines': [1, 141]}]},
]
PROFILE_EXCEPTIONS = {
    'G30-S068': ([1358, 1359], 'identity_revision_change'), 'G30-S069': ([1361, 1362], 'identity_revision_change'),
    'G30-S102': ([1624, 1624], 'identity_revision_change'),
    'OR31-S053': ([378, 382], 'text_changed'), 'OR31-S054': ([384, 384], 'literal_equal'),
    'OR31-S055': ([385, 385], 'literal_equal'), 'OR31-S075': ([1358, 1358], 'identity_revision_change'),
    'OR31-S077': ([1361, 1361], 'identity_revision_change'), 'OR31-S125': ([1624, 1624], 'identity_revision_change'),
    'OP33-S067': ([1358, 1358], 'identity_revision_change'), 'OP33-S069': ([1361, 1361], 'identity_revision_change'),
    'OP33-S088': ([1522, 1532], 'text_changed'), 'OP33-S119': ([1624, 1624], 'identity_revision_change'),
}


def inputs():
    return {name: (ROOT / path).read_bytes() for name, path in FIXED_PATHS.items()}


def lines(raw):
    require(type(raw) is bytes and b'\r' not in raw and raw.endswith(b'\n'), 'UTF8/LF source')
    return raw.decode('utf-8').splitlines()


def objects(value, identities, field, label):
    require(type(value) is list and len(value) == len(identities) and all(type(v) is dict for v in value), label + ' exact object list')
    require([v.get(field) for v in value] == identities, label + ' complete ordered identities')


def adr_frames(text_lines):
    """Locate exact markers in these pinned texts, not canonical verification."""
    result, start = {}, None
    for n, text in enumerate(text_lines, 1):
        m = re.fullmatch(r'<!-- ADR-CANONICAL-(START|END):([^ >]+) -->', text)
        if m is None:
            continue
        if m[1] == 'START':
            require(start is None and m[2] not in result, 'unique ADR frame start')
            start = (m[2], n)
        else:
            require(start is not None and start[0] == m[2], 'paired ADR frame')
            result[m[2]] = [start[1], n]
            start = None
    require(start is None and len(result) == 60, 'complete sixty local frames')
    return result


def declarations(text_lines, end):
    by_key, by_line, role = {}, {}, None
    for n, text in enumerate(text_lines[:end], 1):
        m = re.fullmatch(r'<!-- ADR-(INHERITED-EFFECTIVE|EFFECTIVE|REPLACEMENTS)-(START|END) -->', text)
        if m:
            if m[2] == 'START':
                require(role is None, 'declaration start')
                role = m[1]
            require(role == m[1], 'declaration role')
            key = (role, m[2], '')
            if m[2] == 'END':
                role = None
        else:
            require(role is not None, 'known declaration region')
            row = re.fullmatch(r'\| `([^`]+)` \| `veronica-adr-c14n-v2` \| `sha256:[0-9a-f]{64}` \|', text)
            replacement = re.fullmatch(r'\| `([^`]+)` \| `sha256:[0-9a-f]{64}` \| `([^`]+)` \| `sha256:[0-9a-f]{64}` \|', text)
            if row:
                key = (role, 'row', row[1])
            elif replacement:
                require(role == 'REPLACEMENTS', 'replacement role')
                key = (role, 'replacement', replacement[1])
            else:
                require(text in ('| Decision Revision identity | Canonicalization | Declared Digest |', '|---|---|---|',
                                 '| Replacement identity | Replacement Digest | Target identity | Target Digest |', '|---|---|---|---|'), 'fixed declaration structural line')
                key = (role, 'structure', text)
        require(key not in by_key, 'unique declaration role/key')
        by_key[key], by_line[n] = n, key
    require(role is None, 'closed declarations')
    return by_key, by_line


def current_declaration_key(key):
    role, kind, identity = key
    if kind == 'row':
        if identity == 'ADR-BP03-001-R1':
            identity = 'ADR-BP03-001-R5' if role == 'INHERITED-EFFECTIVE' else 'ADR-BP03-001-R6'
        elif identity == 'ADR-BP03R2-001-R1':
            identity = 'ADR-BP03R2-001-R2'
    return role, kind, identity


def profile_sources(raw):
    return [(name, row) for name in PROFILES for row in base.rows(raw['profile:' + name])
            if row['member'] in ('DECISIONS.md', MEMBERS[11])]


def original_graph(raw):
    sources = [r for name in DOMAINS for r in base.rows(raw[name + ':sources'])]
    obligations = [r for name in DOMAINS for r in base.rows(raw[name + ':obligations'])]
    source_ids, obligation_ids = [r['unit_id'] for r in sources], [r['obligation_id'] for r in obligations]
    require(len(source_ids) == len(set(source_ids)) == 2813, 'original global source set')
    require(len(obligation_ids) == len(set(obligation_ids)) == 7549, 'original global obligation set')
    forward = {(r['obligation_id'], s) for r in obligations for s in r['source_units'].split('|') if s}
    reverse = {(o, r['unit_id']) for r in sources for o in r['obligation_ids'].split('|') if o}
    require(forward == reverse and len(forward) == 13479, 'original exact forward/reverse edges')
    require({s for _, s in forward} <= set(source_ids) and {o for o, _ in reverse} <= set(obligation_ids), 'original no dangling edges')
    statuses = {status: sum(r['implementation_status'] == status for r in obligations)
                for status in ('definition_gap', 'reference_only', 'migration_required', 'blueprint_blocked')}
    require(statuses == {'definition_gap': 6484, 'reference_only': 134, 'migration_required': 918, 'blueprint_blocked': 13}, 'original statuses preserved')
    return sources, obligations, forward, statuses


def validate(data, raw=None):
    raw = inputs() if raw is None else raw
    require(set(raw) == set(FIXED_PATHS) == set(INPUT_PINS), 'complete fixed reader input set')
    for name, digest in INPUT_PINS.items():
        require(type(raw[name]) is bytes and hashlib.sha256(raw[name]).hexdigest() == digest, 'fixed input drift: ' + name)
    keys(data, ['purpose', 'legacy_revision', 'current_choice', 'member_segments', 'readme_rows', 'literal_adrs',
                'superseded_adrs', 'declaration_rows', 'declaration_additions', 'profile_rows', 'proof_flags'], 'map')
    require(data['purpose'] == 'Repository fixed-r34 text/source reconciliation only', 'purpose')
    require(data['legacy_revision'] == OLD and data['current_choice'] == base.CHOICE, 'fixed r34 C1 selection')
    require(data['proof_flags'] == base.FLAGS and all(type(v) is bool for v in data['proof_flags'].values()), 'six false proof flags')
    sources, obligations, forward, statuses = original_graph(raw)
    old = {m: lines(raw['old:' + m]) for m in (*MEMBERS[10:13], 'DECISIONS.md', 'README.md')}
    current = {m: lines(raw['current:' + m]) for m in MEMBERS}
    covered = {m: set() for m in MEMBERS}
    located, affected, context_changes = {}, set(), set()

    def cover(member, bounds):
        span(current[member], bounds)
        covered[member].update(range(bounds[0], bounds[1] + 1))

    def record(row, bounds, relation):
        identity, member = row['unit_id'], row['source_member']
        require(identity not in located, 'one disposition per remaining legacy source')
        located[identity] = (bounds, relation)
        if relation != 'literal_equal':
            affected.add(identity)
        if bounds is not None:
            cover(member, bounds)
            # CSV represents absence of a heading as an empty string.
            if (base.section_at(current[member], bounds[0]) or '') != row['section']:
                context_changes.add(identity)
                affected.add(identity)

    # Prior records have already been independently reviewed on these exact
    # pinned bytes. Read their explicit r34 ranges without rerunning old tools.
    for index in range(10):
        prior = base.decode(raw['prior:' + str(index)])
        require(prior['proof_flags'] == base.FLAGS, 'prior scope remains unproved')
        choice = prior.get('current_choice', prior.get('current_input'))
        require(all(choice[k] == v for k, v in base.CHOICE.items()), 'prior selected tuple')
        member = MEMBERS[index]

        def prior_ranges(value):
            if type(value) is dict:
                for key, child in value.items():
                    if key == 'current_lines':
                        cover(member, child)
                    else:
                        prior_ranges(child)
            elif type(value) is list:
                for child in value:
                    prior_ranges(child)

        prior_ranges(prior)
        for region in prior.get('added_regions', []):
            cover(member, region['lines'])

    require(data['member_segments'] == MEMBER_SEGMENTS, 'exact BP05 member segments')
    for item in data['member_segments']:
        member = item['member']
        for segment in item['segments']:
            require(span(old[member], segment['old_lines']) == span(current[member], segment['current_lines']), 'BP05 literal segment')
        for row in (r for r in sources if r['source_member'] == member):
            before = [int(row['start_line']), int(row['end_line'])]
            candidates = [s for s in item['segments'] if s['old_lines'][0] <= before[0] <= before[1] <= s['old_lines'][1]]
            require(len(candidates) == 1, 'source fits one BP05 segment')
            shift = candidates[0]['current_lines'][0] - candidates[0]['old_lines'][0]
            target = [n + shift for n in before]
            require(span(old[member], before) == span(current[member], target), 'BP05 source binding')
            record(row, target, 'literal_equal')

    selected = [r for r in sources if r['source_member'] == 'README.md']
    objects(data['readme_rows'], [r['unit_id'] for r in selected], 'source_id', 'README rows')
    for entry, row in zip(data['readme_rows'], selected):
        keys(entry, ['source_id', 'original_lines', 'current_lines', 'relation'], 'README row')
        before = [int(row['start_line']), int(row['end_line'])]
        require(entry['original_lines'] == before, 'README original bounds')
        previous, target = span(old['README.md'], entry['original_lines']), span(current['README.md'], entry['current_lines'])
        if row['unit_id'] in README_CHANGED:
            require(entry['current_lines'] == README_CHANGED[row['unit_id']] and entry['relation'] == 'text_changed' and previous != target, 'six explicit README changes')
        else:
            require(entry['relation'] == 'literal_equal' and previous == target, 'literal README binding')
        record(row, entry['current_lines'], entry['relation'])

    previous_frames, current_frames = adr_frames(old['DECISIONS.md']), adr_frames(current['DECISIONS.md'])
    literal_ids = [i for i in previous_frames if i not in REPLACED]
    require(len(literal_ids) == 58 and set(previous_frames) - set(current_frames) == set(REPLACED)
            and set(current_frames) - set(previous_frames) == set(REPLACED.values()), 'fifty-eight unchanged and two replaced ADR identities')
    objects(data['literal_adrs'], literal_ids, 'adr_id', 'literal frames')
    for entry in data['literal_adrs']:
        keys(entry, ['adr_id', 'old_lines', 'current_lines'], 'literal ADR frame')
        identity = entry['adr_id']
        require(entry['old_lines'] == previous_frames[identity] and entry['current_lines'] == current_frames[identity], 'exact ADR frame bounds')
        require(span(old['DECISIONS.md'], entry['old_lines']) == span(current['DECISIONS.md'], entry['current_lines']), 'whole unchanged ADR frame')
        shift = entry['current_lines'][0] - entry['old_lines'][0]
        for row in (r for r in sources if r['source_member'] == 'DECISIONS.md' and r['adr_id'] == identity):
            before = [int(row['start_line']), int(row['end_line'])]
            require(entry['old_lines'][0] <= before[0] <= before[1] <= entry['old_lines'][1], 'legacy source in its ADR')
            target = [n + shift for n in before]
            require(span(old['DECISIONS.md'], before) == span(current['DECISIONS.md'], target), 'literal ADR source binding')
            record(row, target, 'literal_equal')

    objects(data['superseded_adrs'], list(REPLACED), 'old_adr', 'superseded frames')
    retired = []
    for entry in data['superseded_adrs']:
        keys(entry, ['old_adr', 'current_adr', 'old_lines', 'current_context_lines', 'legacy_leaf_mapping'], 'superseded ADR context')
        identity, replacement = entry['old_adr'], entry['current_adr']
        require(replacement == REPLACED[identity] and entry['legacy_leaf_mapping'] == 'not_transferred', 'no superseded per-leaf rebind')
        require(entry['old_lines'] == previous_frames[identity] and entry['current_context_lines'] == current_frames[replacement], 'replacement context only')
        span(old['DECISIONS.md'], entry['old_lines'])
        span(current['DECISIONS.md'], entry['current_context_lines'])
        for row in (r for r in sources if r['source_member'] == 'DECISIONS.md' and r['adr_id'] == identity):
            record(row, None, 'historical_superseded_adr')
            retired.append(row['unit_id'])
    require(len(retired) == 53, 'two old ADR source groups retained historically')

    old_decl, old_line_keys = declarations(old['DECISIONS.md'], min(v[0] for v in previous_frames.values()) - 1)
    new_decl, _ = declarations(current['DECISIONS.md'], min(v[0] for v in current_frames.values()) - 1)
    selected = [r for r in sources if r['source_member'] == 'DECISIONS.md' and not r['adr_id']]
    require(len(selected) == len(old_decl) == 130 and len(new_decl) == 133, 'declaration regions')
    objects(data['declaration_rows'], [r['unit_id'] for r in selected], 'source_id', 'declaration rows')
    reached = set()
    declaration_changes = []
    for entry, row in zip(data['declaration_rows'], selected):
        keys(entry, ['source_id', 'original_lines', 'current_lines', 'relation'], 'declaration row')
        before = [int(row['start_line']), int(row['end_line'])]
        require(before[0] == before[1] and entry['original_lines'] == before, 'one exact old declaration line')
        key = current_declaration_key(old_line_keys[before[0]])
        require(key in new_decl and entry['current_lines'] == [new_decl[key], new_decl[key]], 'declaration role/identity binding')
        previous, target = span(old['DECISIONS.md'], entry['original_lines']), span(current['DECISIONS.md'], entry['current_lines'])
        relation = 'literal_equal' if previous == target else 'declaration_value_change'
        require(entry['relation'] == relation, 'explicit declaration value change')
        if relation != 'literal_equal':
            declaration_changes.append(row['unit_id'])
        reached.add(key)
        record(row, entry['current_lines'], relation)
    added_keys = [k for k in new_decl if k not in reached]
    require(added_keys == [('INHERITED-EFFECTIVE', 'row', 'ADR-BP03-004-R1'),
                           ('INHERITED-EFFECTIVE', 'row', 'ADR-BP04-011-R1'),
                           ('REPLACEMENTS', 'replacement', 'ADR-BP03-001-R6')], 'three current declaration-only additions')
    objects(data['declaration_additions'], [k[2] for k in added_keys], 'identity', 'declaration additions')
    for entry, key in zip(data['declaration_additions'], added_keys):
        keys(entry, ['identity', 'declaration_role', 'current_lines', 'meaning'], 'declaration addition')
        require(entry['declaration_role'] == key[0] and entry['current_lines'] == [new_decl[key], new_decl[key]], 'added declaration location')
        require(entry['meaning'] == 'local comparison/binding metadata only; not a new effective payload or semantic proof', 'metadata is not semantic coverage')
        cover('DECISIONS.md', entry['current_lines'])

    selected = profile_sources(raw)
    require(len(selected) == 279, 'remaining profile record set')
    require(type(data['profile_rows']) is list and len(data['profile_rows']) == 279 and all(type(e) is dict for e in data['profile_rows']), 'profile exact object rows')
    require([(e.get('profile'), e.get('source_id')) for e in data['profile_rows']] == [(p, r['source_id']) for p, r in selected], 'complete ordered profile identities')
    profile_relations, changed_profiles = {}, []
    for entry, (profile, row) in zip(data['profile_rows'], selected):
        keys(entry, ['profile', 'source_id', 'original_lines', 'current_lines', 'relation'], 'profile row')
        member = row['member']
        previous_lines = current[member] if profile == 'installation' else lines(raw[profile + ':' + member])
        before = [int(row['start_line']), int(row['end_line'])]
        require(entry['original_lines'] == before, 'original profile binding')
        previous, target = span(previous_lines, entry['original_lines']), span(current[member], entry['current_lines'])
        if member == 'DECISIONS.md':
            identity = 'ADR-BP03R2-001-R2' if row['adr_id'].startswith('ADR-BP03R2') else 'ADR-BP03-001-R6'
            region = current_frames[identity]
            require(region[0] <= entry['current_lines'][0] <= entry['current_lines'][1] <= region[1], 'profile stays in exact current ADR')
        identity = row['source_id']
        if identity in PROFILE_EXCEPTIONS:
            bounds, relation = PROFILE_EXCEPTIONS[identity]
            require(entry['current_lines'] == bounds and entry['relation'] == relation, 'fixed changed/ambiguous profile binding')
            if relation == 'identity_revision_change':
                require(target == [s.replace(row['adr_id'], 'ADR-BP03-001-R6') for s in previous] and previous != target, 'identity metadata substitution only')
            elif relation == 'text_changed':
                require(previous != target, 'profile semantic/reference change retained')
                changed_profiles.append({'profile': profile, 'source_id': identity, 'original_obligation_ids': row['obligation_ids'].split('|') if row['obligation_ids'] else [], 'original_case_ids': row['case_ids'].split('|') if row['case_ids'] else [], 'original_disposition': row['disposition']})
            else:
                require(previous == target, 'ordered repeated table line')
        else:
            require(entry['relation'] == 'literal_equal' and previous == target, 'profile literal binding')
        profile_relations[entry['relation']] = profile_relations.get(entry['relation'], 0) + 1
        cover(member, entry['current_lines'])

    remaining = {r['unit_id'] for r in sources if r['source_member'] in old}
    require(len(remaining) == len(located) == 1720 and set(located) == remaining, 'all remaining old sources accounted')
    coverage = {}
    for member, content in current.items():
        required = {n for n, s in enumerate(content, 1) if s.strip()}
        require(required <= covered[member], 'unlocated current nonempty text: ' + member)
        coverage[member] = len(required)
    direct = sorted({o for o, s in forward if s in affected})
    return {'scope': 'fixed r34 source/text and original r29 trace only; no current semantic/authority closure',
            'remaining_original_units': 1720, 'current_located_original_units': 1667, 'historical_superseded_units': 53,
            'literal_adr_frames': 58, 'changed_readme_units': 6, 'declaration_value_changed_units': declaration_changes,
            'current_metadata_additions': 3, 'profile_rows': 279, 'profile_relations': profile_relations,
            'profile_changed_source_scope': changed_profiles, 'context_changed_original_units': sorted(context_changes),
            'direct_legacy_obligations_requiring_semantic_review': direct,
            'direct_impact_is_not_transitive_closure': True,
            'legacy_graph': {'revision': OLD, 'sources': 2813, 'obligations': 7549, 'forward_and_reverse_edges': 13479, 'implementation_status_counts': statuses},
            'current_nonempty_text_located_by_member': coverage,
            'current_unique_atomic_obligation_total': None, 'proof_flags': base.FLAGS}


if __name__ == '__main__':
    report = validate(base.decode(MAP.read_bytes()))
    report['direct_legacy_obligations_requiring_semantic_review_count'] = len(report.pop('direct_legacy_obligations_requiring_semantic_review'))
    report['context_changed_original_units_count'] = len(report.pop('context_changed_original_units'))
    print(json.dumps(report, ensure_ascii=False))
