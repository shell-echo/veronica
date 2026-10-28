#!/usr/bin/env python3
"""CT52 finite evidence closure, protected authentication and live Gate adapter."""
import copy
import hashlib
import hmac
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
g = launcher.load_checked('_ct52_gate', ROOT.parent / 'gate_v1/validate_gate.py',
    '9df8422aec6940a03790d804ca5963d5e6d88b7f538e8c3cba1ca1a22bfda63e')
launcher.checked(ROOT.parent / 'gate_v1/schemas/gate.schema.json',
    '6a228a7fae8068aecb7136355dce3e10574350384e36e5748b90daaf729a5060')
s, e, c, common, need, Rejection = g.s, g.e, g.c, g.common, g.need, g.Rejection
canonical, digest, ordered, unique, key, slot, source_refs = (
    g.canonical, g.digest, g.ordered, g.unique, g.key, g.slot, g.source_refs)
OWNER = g.TRUST_OWNER
ENCODING = 'veronica-ct52-evidence-jcs-v1'
NO_GRANTS = dict(g.NO_GRANTS)
METHOD = 'hmac-sha256-v1'
SOURCE_SPEC = (
    ('11_ARCHITECTURE_ACCEPTANCE.md', '## Evidence integrity, authenticity and current use',
     '## Closed Gate catalog and directed dependencies'),
    ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', '## Authorization lineage and contraction',
     '## Approval and control boundary'),
    ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', '## Credential identity reference and grant',
     '## Ownership and deferred surface'),
    ('06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md', '## Authority allocation',
     '## Consent, privacy, Conversation, and Memory'),
    ('06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md', '## Retention, hold, and deletion',
     '## Boundary and fixtures'),
    ('DECISIONS.md', '<!-- ADR-CANONICAL-START:ADR-BP05-002-R1 -->',
     '<!-- ADR-CANONICAL-END:ADR-BP05-002-R1 -->'))


def check_source():
    catalog = common.read_json(ROOT / 'catalog.json')
    need(catalog['revision'] == launcher.REVISION and len(catalog['sources']) == len(SOURCE_SPEC), 'source-catalog')
    for row, (name, start, end) in zip(catalog['sources'], SOURCE_SPEC):
        need((row['member'], row['start'], row['end']) == (name, start, end), 'source-selection')
        raw = launcher.checked(launcher.BLUEPRINT / name, row['sha256']).decode()
        need(raw.count(start) == 1 and raw.count(end) == 1, 'source-section')
        need(row['content'] == start + raw.split(start, 1)[1].split(end, 1)[0], 'source-projection')


def inputs():
    hashes = {}
    for name in ('run.py', 'validate_evidence.py', 'policy.py', 'schemas/evidence.schema.json',
                 'schemas/policy.schema.json', 'catalog.json'):
        path = ROOT / name
        need(path.is_file() and not any(p.is_symlink() for p in (path, *path.parents)), 'contract-path')
        data = path.read_bytes(); need(len(data) <= 1048576, 'contract-size')
        hashes[name] = hashlib.sha256(data).hexdigest()
    return dict(blueprint_revision=launcher.REVISION, blueprint_digest=s.BLUEPRINT_DIGEST,
                encoding=ENCODING, contract_digest=digest(hashes))


class Schemas:
    def __init__(self):
        self.validators = []
        for name in ('evidence', 'policy'):
            data = common.read_json(ROOT / ('schemas/' + name + '.schema.json'))
            need(data.get('$schema') == common.DIALECT and data.get('$id') ==
                 'urn:veronica:ct52:unissued:' + name, 'schema-identity')
            def inspect(x, fields=False):
                if type(x) is dict:
                    if not fields:
                        need(not any(k in x for k in ('format', '$dynamicRef', '$dynamicAnchor')), 'schema-feature')
                        if '$ref' in x:
                            need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'], 'schema-reference')
                    for k, value in x.items(): inspect(value, not fields and k in ('properties', '$defs'))
                elif type(x) is list:
                    for value in x: inspect(value)
            inspect(data); c.Draft202012Validator.check_schema(data)
            self.validators.append(c.Draft202012Validator(data, registry=c.Registry(
                retrieve=c.no_retrieve).with_resource(data['$id'], c.Resource.from_contents(data))))
        self.lineage = c.reuse.Schemas()
        self.gate = g.Schemas()

    def check(self, value, name):
        canonical(value)
        found = next((v for v in self.validators if name in v.schema['$defs']), None)
        need(found is not None, 'schema-definition')
        validator = found.evolve(schema={'$ref': found.schema['$id'] + '#/$defs/' + name})
        need(next(validator.iter_errors(value), None) is None, 'schema-' + name)
        def identifiers(x):
            if type(x) is dict:
                for k, val in x.items():
                    if k in ('id', 'owner', 'owner_id', 'revision', 'idempotency', 'issuer', 'producer') and type(val) is str:
                        common.identity_parts(['ct52', k, val]); need(val not in ('*', 'latest', 'current'), 'implicit-identity')
                    identifiers(val)
            elif type(x) is list:
                for val in x: identifiers(val)
        identifiers(value)
        context = value['request'] if name == 'policy_envelope' else value
        if name in ('policy_config', 'policy_request', 'policy_envelope'):
            for field in ('actor', 'scope'): self.lineage.check(field, context[field])
        elif name in ('manifest', 'artifact', 'policy'):
            self.lineage.check('scope', value['scope'])


def record(kind, owner, identity, payload, revision='1'):
    identity = dict(kind=kind, owner=owner, id=identity, revision=revision)
    return dict(ref=dict(identity, digest=digest(dict(encoding=ENCODING, identity=identity, payload=payload))),
                payload=copy.deepcopy(payload))


def verify_record(row, kind, schemas):
    schemas.check(row, 'record'); r = row['ref']; need(r['kind'] == kind, 'record-kind')
    need(row == record(kind, r['owner'], r['id'], row['payload'], r['revision']), 'record-digest')
    return row['payload']


def auth_request(reference, role, authentication, manifest, policy, now=None):
    """Stable, domain-separated MAC message; freshness is checked outside the MAC."""
    p = manifest['payload']
    return dict(domain=ENCODING + '-producer-auth', artifact=reference, role=role,
        issuer=reference['owner'], method=authentication['method'], key=authentication['key'],
        verification=authentication['verification'], policy=policy['ref'],
        artifact_class='gate-evidence', gate=policy['payload']['gate'], subject=p['subject'],
        execution=p['execution'], scope=p['scope'], purpose=p['purpose'], destination=p['destination'])


class HMACVerifier:
    """Protected runtime adapter, never a domain fact or key store.

    key_provider authenticates current issuer/key custody and BP03 permission for
    the exact request at this tick. It returns ephemeral material only inside this
    boundary. A production provider, secure process isolation and secret erasure
    are outside this finite oracle. No key is retained in the verification result.
    """
    def __init__(self, key_provider):
        need(callable(key_provider), 'protected-key-provider')
        self._provider = key_provider

    def verify(self, request, tag, now):
        canonical(request)
        response = self._provider(copy.deepcopy(request), now)
        need(type(response) is dict and set(response) ==
             {'request_digest', 'observed_at', 'state', 'expires_at', 'key'}, 'key-response')
        need(response['request_digest'] == digest(request) and type(response['observed_at']) is int and response['observed_at'] == now,
             'key-context')
        need(type(response['expires_at']) is int and response['expires_at'] >= 0 and
             response['state'] in ('current', 'revoked', 'unknown'), 'key-disposition')
        trust = 'valid' if response['state'] == 'current' and now < response['expires_at'] else 'unknown'
        authenticity = 'unknown'
        secret = response['key']
        try:
            if trust == 'valid':
                need(type(secret) is bytes and 32 <= len(secret) <= 128, 'protected-key-material')
                expected = hmac.new(secret, canonical(request), hashlib.sha256).hexdigest()
                authenticity = 'valid' if hmac.compare_digest(expected, tag) else 'invalid'
            else:
                need(secret is None, 'unavailable-key-material')
        finally:
            # Remove local references; immutable bytes cannot promise physical zeroization.
            secret = None
        return dict(request_digest=digest(request), observed_at=now, authenticity=authenticity,
                    current_trust=trust, expires_at=response['expires_at'])


class ProtectedAccess:
    """Authenticated BP03 handling/final-authorization and evidence-rule adapters.

    These callbacks are runtime trust boundaries, never artifact-supplied code or
    network locators. They own current decisions; this class issues none of them.
    """
    def __init__(self, authorize, rule_resolver):
        need(callable(authorize) and callable(rule_resolver), 'protected-access-provider')
        self._authorize, self._rule = authorize, rule_resolver

    def check(self, request, now, schemas):
        response = self._authorize(copy.deepcopy(request), now)
        schemas.check(response, 'access_receipt')
        need(response['request_digest'] == digest(request) and response['observed_at'] == now,
             'access-context')
        return response['status'] == 'allowed' and now < response['expires_at']

    def rule(self, reference, request, now, schemas):
        value = self._rule(copy.deepcopy(reference), copy.deepcopy(request), now)
        schemas.check(value, 'rule'); need(value['ref'] == reference, 'evidence-rule-binding')
        need(len(set(value['representations'])) == len(value['representations']), 'rule-representations')
        return value


def access_request(manifest_ref, bundle_ref, config, subject, execution, target, representation,
                   governance=None, destination=None):
    return dict(action='consume-evidence', manifest=manifest_ref, bundle=bundle_ref,
        actor=config['actor'], scope=config['scope'], purpose=config['purpose'], subject=subject,
        execution=execution, target=target, representation=representation,
        governance=governance, destination=destination)


def evidence_sources(manifest, bundle, artifacts):
    return source_refs(dict(manifest=manifest, bundle=bundle, artifacts=artifacts))


def _parse(raw):
    need(type(raw) is bytes and len(raw) <= 1048576, 'evidence-resource')
    def pairs(items):
        output = {}
        for k, value in items:
            need(k not in output, 'duplicate-json-key'); output[k] = value
        return output
    try:
        value = json.loads(raw.decode('utf-8', 'strict'), object_pairs_hook=pairs,
                           parse_constant=lambda x: need(False, 'json-constant'))
    except (ValueError, UnicodeError, RecursionError):
        need(False, 'evidence-json')
    need(canonical(value) == raw, 'canonical-evidence-bytes')
    return value


def resolve_evidence(path, data, policy_model, policy_receipt, now, verifier, access,
                     protected_resolver=None, schemas=None, inspection_extra=None):
    """Resolve one full evidence closure; malformed/unreadable proof rejects use.

    The returned CT51 check is conditional on authenticated runtime adapters.
    Freshness and physical resolution are rerun at every Gate consumption.
    """
    from policy import PolicyModel, policy_payload
    schemas = schemas or Schemas(); schemas.check(now, 'time')
    need(type(policy_model) is PolicyModel and type(verifier) is HMACVerifier and
         type(access) is ProtectedAccess, 'protected-adapter-types')
    policy = policy_model.current_policy(); need(policy is not None, 'missing-trust-policy')
    pp = policy_payload(policy, schemas); cfg = policy_model.config
    definition = g.definition(data['definition'], schemas.gate)
    need(pp['gate'] == definition['gate'] and pp['scope'] == cfg['scope'] and
         pp['purpose'] == cfg['purpose'], 'policy-context')
    # Authorize the sensitive envelope itself before even opening its files.
    request = access_request(data['manifest'], data['bundle'], cfg, data['subject'],
                             data['execution'], [data['manifest'], data['bundle']], 'metadata')
    need(access.check(request, now, schemas), 'metadata-access')
    tree = s.SafeTree(path)
    try:
        need('provenance.json' not in tree.before, 'undeclared-evidence-provenance')
        manifest = _parse(tree.read('manifest.json', 1048576))
        bundle = _parse(tree.read('bundle.json', 1048576))
        seals = _parse(tree.read('seals.json', 65536)); schemas.check(seals, 'seals')
        mp = verify_record(manifest, 'evidence-manifest', schemas); schemas.check(mp, 'manifest')
        bp = verify_record(bundle, 'evidence-bundle', schemas); schemas.check(bp, 'bundle')
        consumed_bytes = sum(len(canonical(x)) for x in (manifest, bundle, seals))
        need(manifest['ref'] == data['manifest'] and bundle['ref'] == data['bundle'] and
             bp['manifest'] == manifest['ref'] and mp['policy'] == policy['ref'], 'evidence-closure-binding')
        need(bundle['ref']['owner'] == manifest['ref']['owner'], 'bundle-collector')
        need(all(mp[k] == data[k] for k in ('subject', 'execution', 'environment')) and
             mp['definition'] == data['definition']['ref'] and mp['scope'] == cfg['scope'] and
             mp['purpose'] == cfg['purpose'], 'manifest-context')
        need(mp['usage'] == ('deployment' if mp['environment'] is not None else 'none'), 'root-evidence-usage')
        need(mp['valid_from'] < mp['expires_at'], 'manifest-validity')
        unique(mp['items']); unique(mp['gaps']); unique(mp['governance']['classification'])
        need(len({slot(x['evidence']) for x in mp['items']}) == len(mp['items']), 'evidence-logical-duplicate')
        need([x['evidence'] for x in bp['entries']] == [x['evidence'] for x in mp['items']], 'bundle-item-order')
        checks = {name: 'valid' for name in ('integrity', 'authenticity', 'current_trust',
                   'completeness', 'applicability', 'validity', 'handling')}
        expiry = min(mp['expires_at'], pp['expires_at'], definition['expires_at'])
        valid_from = max(mp['valid_from'], pp['valid_from'], definition['valid_from'])
        if mp['gaps']: checks['completeness'] = 'unknown'
        if not valid_from <= now < expiry: checks['validity'] = 'unknown'

        def authenticate(row, role, seal):
            nonlocal expiry
            schemas.check(seal, 'authentication')
            matches = [x for x in pp['issuers'] if x['issuer'] == row['ref']['owner'] and x['role'] == role]
            if len(matches) != 1:
                checks['authenticity'] = checks['current_trust'] = 'unknown'; return
            allowed = matches[0]
            if any(allowed[k] != seal[k] for k in ('method', 'key', 'verification')):
                checks['authenticity'] = checks['current_trust'] = 'unknown'; return
            message = auth_request(row['ref'], role, seal, manifest, policy)
            proof = verifier.verify(message, seal['tag'], now); schemas.check(proof, 'verification_receipt')
            need(proof['request_digest'] == digest(message) and proof['observed_at'] == now, 'verification-context')
            for check in ('authenticity', 'current_trust'):
                if proof[check] != 'valid': checks[check] = proof[check]
            expiry = min(expiry, proof['expires_at'])

        authenticate(manifest, 'collector', seals['manifest'])
        authenticate(bundle, 'collector', seals['bundle'])
        metadata = access_request(manifest['ref'], bundle['ref'], cfg, mp['subject'], mp['execution'],
            [manifest['ref'], bundle['ref']], 'metadata', mp['governance'], mp['destination'])
        need(access.check(metadata, now, schemas), 'manifest-handling')
        loaded = g.documents(data['documents'], data['subject'], schemas.gate)
        original_app = g.verify_record(data['applicability'], 'gate-applicability', schemas.gate)
        schemas.gate.check(original_app, 'applicability')
        app = g.applicability(data['definition'], data['subject'], loaded, data['mapping'],
                              original_app['observed_at'], original_app['inputs_current'], schemas.gate)
        need(app == data['applicability'] and original_app['observed_at'] <= now, 'independent-applicability')
        if app['payload']['status'] == 'unresolved' or now >= app['payload']['expires_at']:
            checks['applicability'] = 'unknown'
        required = [x['id'] for x in app['payload']['obligations'] if x['status'] == 'required']
        obligations = {x['id']: x for x in definition['obligations']}
        evidence = {}; artifacts = []; files = ['manifest.json', 'bundle.json', 'seals.json']
        for item, entry in zip(mp['items'], bp['entries']):
            need(item['obligation'] in obligations, 'unknown-obligation')
            request = access_request(manifest['ref'], bundle['ref'], cfg, mp['subject'], mp['execution'],
                item['evidence'], item['representation'], None, mp['destination'])
            need(access.check(request, now, schemas), 'artifact-access')
            if entry['mode'] == 'local':
                need(entry['path'] is not None and entry['protected'] is None and entry['path'] not in files, 'local-locator')
                files.append(entry['path']); raw = tree.read(entry['path'], 1048576)
            else:
                need(entry['path'] is None and entry['protected'] is not None and callable(protected_resolver), 'protected-locator')
                raw = protected_resolver(copy.deepcopy(entry['protected']), copy.deepcopy(request), now)
                need(type(raw) is bytes and len(raw) <= 1048576, 'protected-resolution')
            consumed_bytes += len(raw); need(consumed_bytes <= 8388608, 'bundle-total-resource')
            need(len(raw) == item['length'] and s.digest_bytes(raw) == item['digest'], 'evidence-bytes')
            artifact = _parse(raw); ap = verify_record(artifact, 'evidence-artifact', schemas); schemas.check(ap, 'artifact')
            need(artifact['ref'] == item['evidence'] and ap['producer'] == artifact['ref']['owner'] and
                 ap['role'] == item['role'] and ap['representation'] == item['representation'], 'artifact-identity')
            need(all(ap[k] == mp[k] for k in ('definition', 'subject', 'execution', 'scope', 'purpose')), 'artifact-context')
            need(ap['obligation']['id'] == item['obligation'], 'artifact-obligation')
            original = obligations[item['obligation']]; proof = ap['obligation']
            need(all(proof[k] == original[k] for k in ('id', 'predicate', 'evaluator', 'fixture', 'environment', 'usage')) and
                 proof['rule'] == original['evidence_rule'], 'obligation-semantic-binding')
            for rows in (ap['sources'], ap['dependencies'], ap['governance']['classification'], ap['gaps']): unique(rows)
            need(ap['valid_from'] < ap['expires_at'], 'artifact-validity')
            valid_from = max(valid_from, ap['valid_from']); expiry = min(expiry, ap['expires_at'])
            if ap['gaps']: checks['completeness'] = 'unknown'
            request['governance'] = ap['governance']
            need(access.check(request, now, schemas), 'artifact-handling')
            rule = access.rule(proof['rule'], request, now, schemas)
            need(all(ap[k] == rule[k] for k in ('sources', 'source_cut', 'collection', 'dependencies', 'producer_execution')),
                 'rule-source-closure')
            need(ap['representation'] in rule['representations'] and
                 ap['projection_rule'] == (None if ap['representation'] == 'full' else rule['projection_rule']) and
                 (ap['representation'] == 'full' or ap['projection_rule'] is not None), 'projection-rule')
            if ap['role'] == 'evaluator':
                need(ap['producer'] == rule['producer'] and item['obligation'] not in evidence, 'evaluator-authority-unique')
                evidence[item['obligation']] = proof
                authenticate(artifact, 'evaluator', entry['authentication'])
            else:
                # Supplemental collection/audit/telemetry never fill a required verdict.
                authenticate(artifact, 'collector', entry['authentication'])
            artifacts.append(artifact)
        tree.finish(files)
        need(set(evidence) == set(required), 'required-evidence-closure')
        extras = evidence_sources(manifest, bundle, artifacts)
        inspected = extras if inspection_extra is None else inspection_extra
        need(type(inspected) is list and all(r in inspected for r in extras), 'inspection-frame-coverage')
        if not policy_model.assessment(policy_receipt, policy['ref'], now, inspected):
            checks['current_trust'] = 'unknown'
        if not valid_from <= now < expiry: checks['validity'] = 'unknown'
        payload = dict(definition=mp['definition'], subject=mp['subject'], execution=mp['execution'],
            manifest=manifest['ref'], bundle=bundle['ref'], environment=mp['environment'], usage=mp['usage'],
            checks=checks, obligations=[evidence[x] for x in required], valid_from=valid_from,
            expires_at=expiry)
        schemas.gate.check(payload, 'evidence')
        return (g.record('gate-evidence-check', OWNER,
            digest([ENCODING, payload]), payload), extras)
    finally:
        tree.close()


def verify_evidence(*args, **kwargs):
    return resolve_evidence(*args, **kwargs)[0]


class GateAdapter:
    """CT51 integration: a historical check record alone is never fresh proof."""
    def __init__(self, model):
        need(type(model) is g.Model, 'gate-model'); self.model = model

    def _verify(self, data, now, sources):
        need(type(sources) is dict and len(sources) <= 32, 'evidence-runtime-sources')
        visited = set(); groups = {}
        def visit(frame):
            identity = frame['manifest']['digest']
            need(identity in sources, 'missing-live-evidence')
            source_config = sources[identity]['policy_model'].config
            need(all(source_config[k] == self.model.config[k] for k in ('actor', 'scope', 'purpose')),
                 'evidence-consumer-context')
            source = sources[identity]
            expected, own = resolve_evidence(data=frame, now=now, **source)
            declared = source.get('inspection_extra')
            if declared is None: declared = own
            group_id = digest({k: source_config[k] for k in ('gate', 'scope', 'purpose')})
            if group_id not in groups:
                groups[group_id] = dict(model=source['policy_model'], receipt=source['policy_receipt'],
                                        declared=declared, frames=[])
            group = groups[group_id]
            need(group['model'] is source['policy_model'] and group['receipt'] == source['policy_receipt'] and
                 group['declared'] == declared, 'aggregate-policy-inspection')
            group['frames'].append(own)
            need(expected == frame['evidence'], 'fresh-evidence-check')
            visited.add(identity)
            for predecessor in frame['predecessors']: visit(predecessor['assessment'])
        visit(data); need(visited == set(sources), 'extra-live-evidence')
        for group in groups.values():
            need(group['declared'] == source_refs(dict(frames=group['frames'])), 'aggregate-evidence-closure')

    def apply(self, envelope, sources, **kwargs):
        self.model._integrity()
        self.model.schemas.check(envelope, 'envelope')
        q = envelope['request']
        if q['idempotency'] not in self.model._replays and q['action'] in ('issue', 'replace', 'inspect'):
            data = self.model._data if q['action'] == 'inspect' else envelope['data']
            self._verify(data, q['now'], sources)
        return self.model.apply(envelope, **kwargs)

    def consume(self, receipt, now, sources, **kwargs):
        self.model._integrity(); self._verify(self.model._data, now, sources)
        return self.model.consume(receipt, now, **kwargs)


if __name__ == '__main__':
    import sys, json
    sys.path.insert(0, str(ROOT / 'tests'))
    from test_evidence_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
