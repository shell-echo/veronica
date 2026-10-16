#!/usr/bin/env python3
"""CT69 finite Formal Admission owner; no operation or production permission."""
import copy
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import threading
from collections import OrderedDict
import jsonschema.validators as schema_validators
from referencing._core import Anchor, Specification
from referencing.jsonschema import DynamicAnchor
import run as launcher
import pins

ROOT = Path(__file__).resolve().parent
for name, sha in pins.UPSTREAM.items():
    launcher.checked(ROOT.parent / name, sha)
l = launcher.load_checked('_ct69_lifecycle', ROOT.parent / 'formal_lifecycle_consumption_v1/validate_formal_lifecycle.py', pins.UPSTREAM['formal_lifecycle_consumption_v1/validate_formal_lifecycle.py'])
f, m, p, c, need, digest = l.a.f, l.m, l.p, l.c, l.need, l.digest
Rejection, ERRORS = l.Rejection, l.ERRORS
PROFILE = 'ct69.formal-activation-set-v1'
NO_GRANTS = dict(l.NO_GRANTS, fixture_current=False, historical_replay=False)

# Process-private construction work, never currentness or a domain decision.
# Every return is detached, including the first one. Full owner integrity and
# current formal/source reads still execute at each original boundary.
_TEMPLATE_CACHE_ENABLED = True
_TEMPLATES = []
_TEMPLATE_LIMIT = 8
_TEMPLATE_BYTES = 16 * 1024 * 1024

# A CLI-scoped adapter for successful schema-definition checks only. This adds
# no separate arbitrary data-result or current-owner verdict cache.
_DRAFT = c.Draft202012Validator
_META_DESCRIPTOR = _DRAFT.__dict__['check_schema']
_SCHEMA_CACHE_ENABLED = True
_SCHEMA_CACHE = OrderedDict()
_SCHEMA_LIMIT = 64
_SCHEMA_BYTES = 4 * 1024 * 1024
_SCHEMA_DEPTH = 0
_SCHEMA_SEMANTICS = None
_SCHEMA_LOCK = threading.RLock()
_SCHEMA_STATS = dict(calls=0, cold=0, hits=0)
_GATE_CANONICAL = l.a.g.canonical
_CANONICAL_MODULES = (l.a.g, l.a.k.v, l.a.k)
_CANONICAL_CACHE_ENABLED = True
_CANONICAL_CACHE = OrderedDict()
_CANONICAL_LIMIT = 1024
_CANONICAL_BYTES = 8 * 1024 * 1024
_CANONICAL_DEPTH = 0
_CANONICAL_BINDING = None
_CANONICAL_STATS = dict(calls=0, cold=0, hits=0)


def _canonical_binding():
    return (l.a.g.MAX_FRAME_BYTES, l.a.g.common.LIMIT,
            l.a.g.common.json_value, l.a.g.common.rfc8785.dumps)


def _cached_canonical(value):
    with _SCHEMA_LOCK:
        _CANONICAL_STATS['calls'] += 1
        eligible = (_CANONICAL_CACHE_ENABLED and _CANONICAL_DEPTH
                    and _canonical_binding() == _CANONICAL_BINDING
                    and threading.current_thread() is threading.main_thread())
        key = _schema_bytes(value) if eligible else None
        if key is not None and key in _CANONICAL_CACHE:
            _CANONICAL_CACHE.move_to_end(key)
            _CANONICAL_STATS['hits'] += 1
            return _CANONICAL_CACHE[key]
        _CANONICAL_STATS['cold'] += 1
        result = _GATE_CANONICAL(value)
        if key is not None and len(key) + len(result) <= _CANONICAL_BYTES:
            while _CANONICAL_CACHE and (len(_CANONICAL_CACHE) >= _CANONICAL_LIMIT
                    or sum(len(k) + len(v) for k, v in _CANONICAL_CACHE.items())
                    + len(key) + len(result) > _CANONICAL_BYTES):
                _CANONICAL_CACHE.popitem(last=False)
            _CANONICAL_CACHE[key] = result
        return result


@contextmanager
def validation_construction_cache():
    """Explicit isolated-CLI scope; no current/data/domain verdict is memoized."""
    global _CANONICAL_DEPTH, _CANONICAL_BINDING
    with schema_construction_cache():
        with _SCHEMA_LOCK:
            if _CANONICAL_DEPTH == 0:
                need(all(module.canonical is _GATE_CANONICAL for module in _CANONICAL_MODULES), 'canonical-adapter-drift')
                _CANONICAL_BINDING = _canonical_binding()
                _CANONICAL_CACHE.clear()
                _CANONICAL_STATS.update(calls=0, cold=0, hits=0)
                for module in _CANONICAL_MODULES:
                    module.canonical = _cached_canonical
            _CANONICAL_DEPTH += 1
        try:
            yield
        finally:
            with _SCHEMA_LOCK:
                _CANONICAL_DEPTH -= 1
                if _CANONICAL_DEPTH == 0:
                    drift = any(module.canonical is not _cached_canonical for module in _CANONICAL_MODULES)
                    for module in _CANONICAL_MODULES:
                        module.canonical = _GATE_CANONICAL
                    _CANONICAL_CACHE.clear()
                    _CANONICAL_BINDING = None
                    need(not drift, 'canonical-adapter-drift')


def _registry_context(registry):
    """Snapshot the admitted immutable containers and mutable resource contents."""
    if type(registry) is not c.Registry or len(registry) > 64 or len(registry._anchors) > 128:
        return None
    size = 0
    def resource_context(resource):
        nonlocal size
        if type(resource) is not c.Resource or type(resource._specification) is not Specification:
            return None
        raw = _schema_bytes(resource.contents)
        if raw is None:
            return None
        size += len(raw)
        if size > 4 * 1024 * 1024:
            return None
        spec = resource._specification
        return (type(resource), spec.name, spec.id_of, spec.subresources_of,
                spec.maybe_in_subresource, spec._anchors_in, raw)
    resources, anchors = [], []
    if any(type(uri) is not str for uri in registry._resources):
        return None
    for uri, resource in sorted(registry._resources.items()):
        context = resource_context(resource)
        if context is None:
            return None
        resources.append((uri, context))
    for key, anchor in registry._anchors.items():
        if (type(key) is not tuple or len(key) != 2 or any(type(k) is not str for k in key)
                or type(anchor) not in (Anchor, DynamicAnchor) or type(anchor.name) is not str):
            return None
        context = resource_context(anchor.resource)
        if context is None:
            return None
        anchors.append((key, type(anchor), anchor.name, context))
    if any(type(uri) is not str for uri in registry._uncrawled):
        return None
    return (id(registry), tuple(resources), tuple(sorted(anchors)),
            tuple(sorted(registry._uncrawled)), registry._retrieve)


def _schema_semantics():
    default = next(field.default for field in _DRAFT.__attrs_attrs__ if field.name == '_registry')
    registries = tuple(_registry_context(registry) for registry in
                       (default, schema_validators._REMOTE_WARNING_REGISTRY,
                        schema_validators.SPECIFICATIONS))
    if None in registries:
        return None
    return (registries, schema_validators.validator_for,
            tuple(sorted(schema_validators._META_SCHEMAS.items())),
            _DRAFT.FORMAT_CHECKER,
            tuple(sorted(_DRAFT.FORMAT_CHECKER.checkers.items())),
            _DRAFT.TYPE_CHECKER, _DRAFT.ID_OF, _DRAFT._APPLICABLE_VALIDATORS,
            tuple(sorted(_DRAFT.VALIDATORS.items())))


def _schema_bytes(value):
    budget = [0, 0]
    def plain(item, depth=0):
        budget[0] += 1
        if budget[0] > 50000 or depth > 96:
            return False
        if type(item) is dict:
            return all(type(k) is str and plain(k, depth + 1) and plain(v, depth + 1)
                       for k, v in item.items())
        if type(item) is list:
            return all(plain(v, depth + 1) for v in item)
        if type(item) is str:
            if len(item) > 1024 * 1024 - budget[1]:
                return False
            budget[1] += len(item.encode('utf-8'))
            return budget[1] <= 1024 * 1024
        if type(item) is int:
            return abs(item) <= 9007199254740991
        return item is None or type(item) in (bool, float)
    try:
        if not plain(value):
            return None
        raw = json.dumps(value, sort_keys=True, ensure_ascii=True,
                         separators=(',', ':'), allow_nan=False).encode('ascii')
        return raw if len(raw) <= 1024 * 1024 else None
    except (TypeError, ValueError, RecursionError, OverflowError):
        return None


def _schema_context():
    semantics, meta = _schema_semantics(), _schema_bytes(_DRAFT.META_SCHEMA)
    if (semantics is None or meta is None or
            schema_validators.validator_for(_DRAFT.META_SCHEMA, default=_DRAFT) is not _DRAFT):
        return None
    return semantics, meta


def _default_meta_is_local():
    """Conservative closure proof for the pinned original Draft2020 meta graph."""
    try:
        default = next(field.default for field in _DRAFT.__attrs_attrs__ if field.name == '_registry')
        registry = (default if default is schema_validators._REMOTE_WARNING_REGISTRY
                    else schema_validators.SPECIFICATIONS.combine(default))
        local = c.Registry(resources=registry._resources, anchors=registry._anchors,
                           uncrawled=registry._uncrawled, retrieve=c.no_retrieve)
        root = c.Resource.from_contents(_DRAFT.META_SCHEMA)
        local = local.with_resource(root.id(), root).crawl()
        pending = [(root, local.resolver_with_root(root))]
        seen, size = set(), 0
        while pending:
            if len(pending) > 512:
                return False
            resource, resolver = pending.pop()
            if (type(resource) is not c.Resource or
                    resource._specification != root._specification):
                return False
            raw = _schema_bytes(resource.contents)
            if raw is None:
                return False
            key = (resolver._base_uri, raw)
            if key in seen:
                continue
            seen.add(key)
            size += len(raw)
            if len(seen) > 512 or size > 4 * 1024 * 1024:
                return False
            value = resource.contents
            if type(value) is dict:
                if '$recursiveRef' in value:
                    return False
                for keyword in ('$ref', '$dynamicRef'):
                    if keyword not in value:
                        continue
                    ref = value[keyword]
                    if type(ref) is not str:
                        return False
                    resolved = resolver.lookup(ref)
                    target = c.Resource.from_contents(resolved.contents,
                                                       default_specification=root._specification)
                    pending.append((target, resolved.resolver))
                    if keyword == '$dynamicRef':
                        # The original graph uses only #meta. Enumerating all
                        # local targets covers every possible dynamic scope;
                        # this is not a general dynamic-reference interpreter.
                        if ref != '#meta':
                            return False
                        for (uri, name), anchor in local._anchors.items():
                            if name == 'meta':
                                if type(anchor) is not DynamicAnchor:
                                    return False
                                pending.append((anchor.resource, local.resolver(uri)))
            pending.extend((sub, resolver.in_subresource(sub))
                           for sub in resource.subresources())
        return True
    except Exception:
        return False  # Unknown closure must never enable either cache.


def _initial_schema_context():
    context = _schema_context()
    if context is None or not _default_meta_is_local():
        return None
    return context if _schema_context() == context else None


_DEFAULT_SCHEMA_CONTEXT = _initial_schema_context()


def _admitted_schema_context():
    expected = _CACHED_META_DESCRIPTOR if _SCHEMA_DEPTH else _META_DESCRIPTOR
    if _DRAFT.__dict__['check_schema'] is not expected:
        return None
    context = _schema_context()
    return context if _DEFAULT_SCHEMA_CONTEXT is not None and context == _DEFAULT_SCHEMA_CONTEXT else None


def _meta_check(cls, schema, *args, **kwargs):
    return _META_DESCRIPTOR.__get__(None, cls)(schema, *args, **kwargs)


def _cached_meta_check(cls, schema, *args, **kwargs):
    with _SCHEMA_LOCK:
        _SCHEMA_STATS['calls'] += 1
        eligible = (_SCHEMA_CACHE_ENABLED and _SCHEMA_DEPTH and cls is _DRAFT
                    and not args and not kwargs
                    and threading.current_thread() is threading.main_thread()
                    and _SCHEMA_SEMANTICS is not None
                    and _admitted_schema_context() == _SCHEMA_SEMANTICS)
        key = (_schema_bytes(schema), _schema_bytes(cls.META_SCHEMA)) if eligible else None
        if key is not None and None not in key:
            if key in _SCHEMA_CACHE:
                _SCHEMA_CACHE.move_to_end(key)
                _SCHEMA_STATS['hits'] += 1
                return None
        else:
            key = None
        _SCHEMA_STATS['cold'] += 1
        result = _meta_check(cls, schema, *args, **kwargs)
        if key is not None:
            size = sum(map(len, key))
            while _SCHEMA_CACHE and (len(_SCHEMA_CACHE) >= _SCHEMA_LIMIT
                    or sum(_SCHEMA_CACHE.values()) + size > _SCHEMA_BYTES):
                _SCHEMA_CACHE.popitem(last=False)
            if size <= _SCHEMA_BYTES:
                _SCHEMA_CACHE[key] = size
        return result


_CACHED_META_DESCRIPTOR = classmethod(_cached_meta_check)


@contextmanager
def schema_construction_cache():
    """Only the isolated CLI opts in; never persist or import cache contents."""
    global _SCHEMA_DEPTH, _SCHEMA_SEMANTICS
    need(threading.current_thread() is threading.main_thread(), 'schema-cache-thread')
    with _SCHEMA_LOCK:
        if _SCHEMA_DEPTH == 0:
            need(_DRAFT.__dict__['check_schema'] is _META_DESCRIPTOR, 'schema-adapter-drift')
            _SCHEMA_SEMANTICS = _admitted_schema_context()
            _SCHEMA_CACHE.clear()
            _SCHEMA_STATS.update(calls=0, cold=0, hits=0)
            _DRAFT.check_schema = _CACHED_META_DESCRIPTOR
        _SCHEMA_DEPTH += 1
    try:
        yield
    finally:
        with _SCHEMA_LOCK:
            _SCHEMA_DEPTH -= 1
            if _SCHEMA_DEPTH == 0:
                drift = _DRAFT.__dict__['check_schema'] is not _CACHED_META_DESCRIPTOR
                _DRAFT.check_schema = _META_DESCRIPTOR
                _SCHEMA_CACHE.clear()
                _SCHEMA_SEMANTICS = None
                need(not drift, 'schema-adapter-drift')


def _construction_inputs():
    for name, sha in pins.UPSTREAM.items():
        launcher.checked(ROOT.parent / name, sha)
    for name, sha in m.CAP_PINS.items():
        launcher.checked(m.cap.ROOT / name, sha)
    lineage_root = c.reuse.ROOT / 'schemas'
    need(not any(path.is_symlink() for path in (lineage_root, *lineage_root.parents))
         and lineage_root.is_dir(), 'construction-lineage-path')
    need({path.name for path in lineage_root.iterdir()} ==
         {name + '.schema.json' for name in c.reuse.IDS}, 'construction-lineage-closure')
    for name, sha in m.cap.LINEAGE_PINS.items():
        launcher.checked(lineage_root / (name + '.schema.json'), sha)
    return [inputs(), l.inputs(), l.a.inputs(), f.contract_inputs(),
            m.contract_inputs(), p.contract_inputs()]


def _constructed(family, arguments, factory):
    """Reuse only a successful exact constructor; replay/current reads stay live."""
    if not _TEMPLATE_CACHE_ENABLED:
        return factory()
    binding = _construction_inputs()
    schema_context = _admitted_schema_context()
    if schema_context is None:
        return factory()
    constructor = f.Model if family == 'ct45-empty' else l.Model
    native_type = f.Model if family == 'ct45-empty' else l._Module
    for index, entry in enumerate(_TEMPLATES):
        if (entry['family'] == family and entry['constructor'] is constructor
                and entry['native_type'] is native_type and m.same(entry['binding'], binding)
                and m.same(entry['schema_context'], schema_context)
                and m.same(entry['arguments'], arguments)):
            _TEMPLATES.append(_TEMPLATES.pop(index))
            return copy.deepcopy(entry['value'])
    value = factory()  # No failed/partial construction is retained.
    need(type(value) is constructor and
         (family == 'ct45-empty' or type(value._owner) is native_type), 'construction-type')
    schema = value.schemas if family == 'ct45-empty' else value._owner.schemas
    size = len(repr((arguments, value._view(), schema.validator.schema)).encode('utf-8'))
    if size <= _TEMPLATE_BYTES:
        while _TEMPLATES and (len(_TEMPLATES) >= _TEMPLATE_LIMIT
                or sum(x['size'] for x in _TEMPLATES) + size > _TEMPLATE_BYTES):
            _TEMPLATES.pop(0)
        _TEMPLATES.append(dict(family=family, constructor=constructor, native_type=native_type,
                               binding=copy.deepcopy(binding),
                               schema_context=schema_context,
                               arguments=copy.deepcopy(arguments),
                               value=copy.deepcopy(value), size=size))
    return value


def _module_replay(config, seed=(), history=()):
    args = dict(role='module', config=config, seed=list(seed), history=list(history))
    return _constructed('ct68-module', args,
                        lambda: l.Model('module', config, seed, history))


def inputs():
    files = {}
    for name in ('run.py', 'pins.py', 'validate_formal_set.py'):
        path = ROOT / name
        need(path.is_file() and not any(x.is_symlink() for x in (path, *path.parents)), 'runtime-path')
        files[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return dict(profile=PROFILE, files=files)


def owner_id(label): return 'ct69:' + digest(inputs())[7:] + ':' + label
def environment(source):
    """Encoding alias retaining the exact lifecycle environment; no new authority."""
    return c.record('environment-revision', 'ct69:' + digest(source), dict(profile=PROFILE, lifecycle_environment=source))['ref']
def context(config, envelope): return digest([inputs(), config, envelope])
def formal_probe(module, now):
    need(type(module) is l.Model and module.config['role'] == 'module', 'module-owner-type')
    module._integrity()
    commands = [x for x in module._owner._history if x['request']['action'] == 'consume']
    need(commands, 'module-consume-required')
    result = copy.deepcopy(commands[-1]); result['request']['now'] = now
    return result


def inspection(owner, role, source, outcome, config, envelope, now, expires_at=100):
    """Explicit protected source inspection, not an issuer authentication API."""
    owner_role = owner.config['role']; api = m if owner_role == 'module' else p
    need(role in api.ROLE_OWNER and role not in ('admission', 'module'), 'inspection-role')
    auth = api.authority(role, 'formal')
    body = dict(owner_role=owner_role, owner_config=digest(owner.config), role=role,
                authority=auth, issuer=auth['id'], source=source, outcome=outcome,
                actor=config['actor'], scope=config['scope'], purpose='formal',
                context=context(config, envelope), observed_at=now, expires_at=expires_at)
    return c.record('ct69-lifecycle-inspection', digest([PROFILE, body]), body)


def _record(owner, ref, kind):
    body = copy.deepcopy(owner._resolve(ref, kind))
    row = c.record(kind, ref['id'], body, ref['revision'])
    need(row['ref'] == ref, 'actual-record-digest')
    return row


def _chain(module, provider, member=None):
    """Derive projections from authentic owner records and their original joins."""
    need(type(module) is l.Model and module.config['role'] == 'module'
         and type(provider) is l.Model and provider.config['role'] == 'provider', 'lifecycle-owner-type')
    module._integrity(); provider._integrity()
    mn, pn = module._owner, provider._owner
    mc, pc = module.config['native'], provider.config['native']
    need(all(m.same(mc[k], pc[k]) for k in ('actor', 'scope', 'environment', 'purpose', 'clock', 'epoch', 'test_context', 'lineage', 'capability')), 'lifecycle-context')
    if member is None:
        need(mn._installed is not None and mn._enabled is not None and pn._reservation is not None
             and pn._configuration_head is not None, 'member-chain-unavailable')
        installs = [x['result']['decision'] for x in mn._replays.values()
                    if mn._resolve(x['result']['decision']).get('installation') == mn._installed
                    and mn._resolve(x['result']['decision'])['outcome'] == 'installed']
        need(len(installs) == 1, 'installation-decision-unique')
        refs = dict(installation=installs[0], enabling=mn._enabled,
                    configuration=pn._configuration_head, activation=pn._reservation)
    else:
        refs = {name: member[name]['ref'] for name in ('installation', 'enabling', 'configuration', 'activation')}
    kinds = dict(installation='module-decision', enabling='module-decision',
                 configuration='provider-configuration-decision', activation='provider-activation-decision')
    records = {name: _record(mn if name in ('installation', 'enabling') else pn, ref, kinds[name]) for name, ref in refs.items()}
    inst, ena, cfg, act = (records[x]['payload'] for x in ('installation', 'enabling', 'configuration', 'activation'))
    need(inst['action'] == 'finish' and inst['outcome'] == 'installed'
         and ena['action'] == 'enable' and ena['outcome'] == 'enabled'
         and cfg['action'] == 'configure' and cfg['outcome'] == 'active'
         and act['action'] == 'activate' and act['outcome'] == 'active', 'positive-formal-chain')
    installation = _record(mn, inst['installation'], 'module-installation')
    ib = installation['payload']; bound = ib['binding']; admission = ib['admission']
    need(ena['installation'] == installation['ref'] and ena['admission'] == cfg['admission'] == act['admission'] == admission, 'same-formal-admission')
    need(act['configuration_decision'] == records['configuration']['ref'] and act['configuration'] == cfg['configuration'], 'actual-configuration-predecessor')
    configuration = _record(pn, cfg['configuration'], 'provider-configuration')
    cb = configuration['payload']; deployment = cb['deployment']
    need(deployment == dict(kind='package', package=bound['package'], contract=bound['contract'], module_configuration=bound['configuration'])
         and act['binding'] == cb['binding'], 'actual-package-binding')
    package = _record(mn, bound['package'], 'module-package')
    definition = _record(mn, package['payload']['definition'], 'module-definition')
    need(package['payload']['dependencies'] == definition['payload']['dependencies'] == [], 'empty-dependency-profile')
    need(len(definition['payload']['surfaces']) == 1 and cb['profiles'] == definition['payload']['surfaces'], 'exact-internal-surface')
    # A configure/activate proof must refer to a prefix of THIS actual Module,
    # with the same installation/enabling; equal package names are insufficient.
    for name in ('configuration', 'activation'):
        candidates = [x for x in provider._applications.values() if x['result']['decision'] == records[name]['ref']]
        need(len(candidates) == 1, 'actual-provider-application')
        command = candidates[0]['event']['envelope']['request']
        reading = pn._readings[p.command_digest(pn.config_digest, command)]
        cut = reading['cuts']['module-lifecycle']
        need(cut['config'] == digest(module.config) and len(module._events) >= len(cut['journal'])
             and [digest(x) for x in module._events[:len(cut['journal'])]] == cut['journal'], 'member-module-prefix')
        historical = _module_replay(mc, module.config['seed'], module._events[:len(cut['journal'])])
        need(historical._owner._installed == installation['ref'] and historical._owner._enabled == records['enabling']['ref']
             and historical._proof() == reading['module_cut'], 'member-module-predecessor')
    env = environment(mc['environment'])
    projected = {}
    for name in ('installation', 'enabling', 'configuration', 'activation'):
        source = records[name]['payload']
        need(source['issuer'] == (m.OWNER if name in ('installation', 'enabling') else p.OWNER)
             and source['purpose'] == 'formal' and source['scope'] == mc['scope']
             and source['environment'] == mc['environment'], 'chain-owner-context')
        projected[name] = dict(ref=records[name]['ref'], issuer=source['issuer'], purpose='formal',
                               admission=admission, package=bound['package'], environment=env,
                               scope=copy.deepcopy(mc['scope']), installation=installation['ref'], action=source['action'])
        if name in ('configuration', 'activation'):
            projected[name].update(enabling=records['enabling']['ref'], configuration=configuration['ref'], binding=cb['binding'])
        if name == 'activation': projected[name].update(configuration_decision=records['configuration']['ref'], instance=act['instance'])
    result = dict(instance=act['instance'], package=bound['package'], admission=admission, dependencies=[], **projected)
    current = mn._installed == installation['ref'] and mn._enabled == records['enabling']['ref'] and mn._pending is None
    current = current and pn._configuration == configuration['ref'] and pn._configuration_head == records['configuration']['ref']
    current = current and pn._activation == pn._reservation == records['activation']['ref'] and pn._configured and pn._use_enabled
    for owner in (module, provider):
        current = current and bool(owner._events) and owner._events[-1]['kind'] == 'application' and owner._events[-1]['receipt'] == owner._latest
        current = current and digest(admission) not in owner._invalid
    return result, dict(records=records, installation=installation, configuration=configuration,
                        package=package, definition=definition, lifecycle_environment=mc['environment']), bool(current)


def member_projection(module, provider): return copy.deepcopy(_chain(module, provider)[0])


class _Owner(f.Model):
    def __init__(self, config, readings=None, history=(), schemas=None):
        self._readings = copy.deepcopy(readings or {}); self._set_revision = None
        if schemas is not None:
            super().__init__(config, history, schemas)
            return
        base = _constructed('ct45-empty', config, lambda: f.Model(config))
        self.__dict__.update(base.__dict__)
        need(type(history) in (list, tuple) and len(history) <= 16, 'history-limit')
        for event in history:
            before = len(self._history)
            self._execute(event)
            need(len(self._history) == before + 1, 'duplicate-history-command')
    def _integrity(self):
        expected = _Owner(self.config, self._readings, self._history, self.schemas)
        need(m.same(self._view(), expected._view()), 'native-owner-integrity')
    def _append(self, kind, body, q):
        return self._store(c.record(kind, digest([PROFILE, inputs(), self.config_digest, kind, q['idempotency']]), body))
    def _decision(self, kind, q, **extra):
        need(kind == 'formal-activation-set-observation', 'set-only-profile')
        reading = self._readings[f.command_digest(self.config_digest, q)]
        verdicts = copy.deepcopy(extra['verdicts'])
        verdicts['freeze_contract'] = reading['formal_status']
        verdicts['formal_chain_verification'] = reading['status']
        state = l.verdict(verdicts.values()); formal_set = None
        if state == 'permit' and q['action'] == 'consume' and self._set_revision is not None:
            issued = self._resolve(self._set_revision)
            if issued['proposal'] != self._proposal or issued['proposal'] != q['data']['proposal']:
                state = 'unknown'; verdicts['issued_proposal'] = 'unknown'
            elif issued['lifecycle_inputs'] != reading['source_cut']:
                state = 'unknown'; verdicts['issued_input_versions'] = 'unknown'
        if state == 'permit':
            if q['action'] == 'assemble':
                body = copy.deepcopy(self._resolve(self._proposal, 'formal-activation-set-proposal'))
                body.update(issuer=f.OWNER, purpose='formal', proposal=self._proposal,
                            lifecycle_inputs=copy.deepcopy(reading['source_cut']), admission=reading['formal']['admission']['ref'])
                self._set_revision = self._store(c.record('formal-activation-set', self.config['owner_id'], body, self._proposal['revision']))
            formal_set = self._set_revision
            if formal_set is None: state = 'unknown'
        extra.update(verdicts=verdicts, reasons=sorted(k for k, v in verdicts.items() if v != 'permit'), formal_set=formal_set)
        return self._append(kind, dict(issuer=f.OWNER, actor=q['actor'], scope=q['scope'], purpose='formal',
            action=q['action'], request_digest=f.command_digest(self.config_digest, q), inputs=copy.deepcopy(self._input_cut),
            proof_cut=q['proof_cut'], outcome={'permit':'current', 'refuse':'denied', 'unknown':'unresolved'}[state], **extra), q)


class Model:
    def __init__(self, native_config, history=()):
        need(native_config['owner_id'].startswith('ct69:' + digest(inputs())[7:] + ':'), 'explicit-owner-profile')
        self.config = dict(native=copy.deepcopy(native_config), inputs=inputs())
        self._owner = _Owner(native_config); self._events = []; self._latest = None
        self._observations = {}; self._applications = {}; self._seen = {}; self._heads = {}; self._outcomes = {}
        self._subjects = {}
        self._proposal_bindings = {}
        self._formal_heads = {}; self._formal_outcomes = {}; self._formal_invalid = []; self._invalid = []; self._now = 0
        need(type(history) in (tuple, list) and len(history) <= 16, 'event-limit')
        for event in history:
            count = len(self._events); self._push(event); need(len(self._events) == count + 1, 'duplicate-history')
        digest([self.config, self._events])
    def _view(self): return dict(config=self.config, owner=self._owner._view(), events=self._events, latest=self._latest,
        observations=self._observations, applications=self._applications, seen=self._seen, heads=self._heads,
        outcomes=self._outcomes, subjects=self._subjects, proposal_bindings=self._proposal_bindings,
        formal_heads=self._formal_heads, formal_outcomes=self._formal_outcomes,
        formal_invalid=self._formal_invalid, invalid=self._invalid, now=self._now)
    def _integrity(self):
        need(type(self._owner) is _Owner, 'native-owner-type')
        expected = Model(self.config['native'], self._events)
        need(m.same(self._view(), expected._view()), 'owned-state-integrity')
    def _envelope(self, envelope, historical=False):
        self._owner.schemas.check(envelope, 'envelope'); q = envelope['request']
        need(q['action'] in ('assemble', 'consume') and envelope['module'] is None, 'set-only-profile')
        self._owner.schemas.check(q['data'], q['action']); f.check_targets(q['targets'])
        need(historical or q['now'] >= self._now, 'clock-rollback')
        for key in ('actor', 'scope', 'policy', 'clock', 'epoch'): need(m.same(q[key], self.config['native'][key]), 'request-binding')
        return q
    def _proposal(self, envelope):
        q = envelope['request']
        if q['action'] == 'assemble': return copy.deepcopy(q['data']['proposal'])
        ref = q['data']['proposal']; return dict(ref=copy.deepcopy(ref), payload=copy.deepcopy(self._owner._resolve(ref, 'formal-activation-set-proposal')))
    def _source(self, key, source, outcome):
        self._owner.schemas.check(source, 'ref'); need(outcome in ('permit', 'refuse', 'unknown'), 'source-outcome')
        slot = digest([key, source['kind'], source['id'], source['revision']]); previous = self._heads.get(key)
        known = self._outcomes.get(slot); need(known is None or known == [source['digest'], outcome], 'source-equivocation')
        need(previous is None or (previous['kind'] == source['kind'] and previous['id'] == source['id']
             and int(source['revision']) >= int(previous['revision'])), 'source-rollback')
        self._heads[key] = copy.deepcopy(source); self._outcomes[slot] = [source['digest'], outcome]
    def _knowledge(self, reading, envelope):
        need(set(reading) == {'status', 'formal_status', 'formal', 'module_config', 'probe', 'cuts', 'chain', 'sources', 'inspections', 'source_cut'}, 'reading-shape')
        need(reading['status'] in ('permit', 'refuse', 'unknown') and reading['formal_status'] in ('permit', 'refuse', 'unknown'), 'reading-status')
        proposal = self._proposal(envelope); ref = proposal['ref']
        need(proposal == c.record('formal-activation-set-proposal', ref['id'], proposal['payload'], ref['revision']), 'proposal-record-digest')
        prior_digest = self._proposal_bindings.get(c.key(ref))
        need(prior_digest is None or prior_digest == ref['digest'], 'proposal-reference-rebind')
        self._proposal_bindings[c.key(ref)] = ref['digest']
        for name, cut in reading['cuts'].items():
            prior = self._seen.get(name)
            need(prior is None or prior['config'] == cut['config'] and len(cut['journal']) >= len(prior['journal'])
                 and cut['journal'][:len(prior['journal'])] == prior['journal'], 'owner-history-rollback')
            self._seen[name] = copy.deepcopy(cut)
        statuses = [reading['status'], reading['formal_status']]
        if reading['formal'] is not None:
            scratch = _module_replay(reading['module_config'])
            scratch._seen = copy.deepcopy(self._seen); scratch._source_heads = copy.deepcopy(self._formal_heads)
            scratch._source_outcomes = copy.deepcopy(self._formal_outcomes); scratch._invalid = copy.deepcopy(self._formal_invalid)
            statuses.append(scratch._knowledge(reading['formal'], reading['probe']))
            self._formal_heads = scratch._source_heads; self._formal_outcomes = scratch._source_outcomes; self._formal_invalid = scratch._invalid
        else: statuses.append('unknown')
        for row in envelope['guards']:
            g = row['payload']; self._source('set.' + g['role'], g['source'], g['outcome'])
            key = digest([g['role'], g['source']]); subject = self._owner.source_subject(g['role'], envelope['request'])
            known = self._subjects.get(key)
            need(known is None or m.same(known, subject), 'source-subject-rebind')
            self._subjects[key] = copy.deepcopy(subject)
            statuses.append(g['outcome'] if g['observed_at'] <= envelope['request']['now'] < g['expires_at'] else 'unknown')
        by_role = {}; expected = reading['sources']; ctx = context(self.config['native'], envelope)
        need(type(reading['inspections']) is list and len(reading['inspections']) <= 32, 'inspection-limit')
        for row in reading['inspections']:
            self._owner.schemas.check(row, 'record'); g = row['payload']
            need(set(g) == {'owner_role','owner_config','role','authority','issuer','source','outcome','actor','scope','purpose','context','observed_at','expires_at'}, 'inspection-shape')
            key = g['owner_role'] + '.' + g['role']; first = expected.get(key)
            need(first is not None and key not in by_role and row == c.record('ct69-lifecycle-inspection', digest([PROFILE, g]), g), 'inspection-record-role')
            need(g['owner_config'] == first['owner_config'] and g['authority'] == first['authority'] and g['issuer'] == first['authority']['id']
                 and g['actor'] == self.config['native']['actor'] and g['scope'] == self.config['native']['scope']
                 and g['purpose'] == 'formal' and g['context'] == ctx, 'inspection-binding')
            source = g['source']; original = first['source']
            need(source['kind'] == original['kind'] and source['id'] == original['id'] and int(source['revision']) >= int(original['revision']), 'inspection-source-identity')
            if source['revision'] == original['revision']: need(source == original and g['outcome'] == first['outcome'], 'inspection-source-equivocation')
            self._source(key, source, g['outcome'])
            need(type(g['observed_at']) is int and type(g['expires_at']) is int and 0 <= g['observed_at'] < g['expires_at'], 'inspection-validity')
            by_role[key] = g['outcome'] if source == original and g['observed_at'] <= envelope['request']['now'] < g['expires_at'] else 'unknown'
        statuses.extend(by_role.get(key, 'unknown') for key in expected)
        status = l.verdict(statuses); key = digest(ref)
        if status != 'permit' and key not in self._invalid: self._invalid.append(key)
        elif status == 'permit' and key in self._invalid: status = 'unknown'
        return status
    def _read(self, envelope, member):
        q = self._envelope(envelope); proposal = self._proposal(envelope); body = self._owner._proposal_body(proposal)
        ref = proposal['ref']
        need(proposal == c.record('formal-activation-set-proposal', ref['id'], body, ref['revision']), 'proposal-record-digest')
        known = self._proposal_bindings.get(c.key(ref))
        need(known is None or known == ref['digest'], 'proposal-reference-rebind')
        need(len(body['members']) == 1 and body['required_instances'] == [body['members'][0]['instance']], 'single-complete-member-profile')
        need(body['members'][0]['dependencies'] == [], 'empty-dependency-profile')
        probe_owner = copy.deepcopy(self._owner); probe_owner._now = q['now']; guards = probe_owner._guards(envelope)
        reading = dict(status=l.verdict(guards.values()), formal_status='unknown', formal=None, module_config=None,
                       probe=None, cuts={}, chain=None, sources={}, inspections=[], source_cut=[])
        if member is not None:
            need(type(member) is dict and set(member) == {'module', 'provider', 'formal', 'inspections'}, 'member-bundle')
            module, provider = member['module'], member['provider']
            need(type(module) is l.Model and type(provider) is l.Model, 'lifecycle-owner-type')
            before = [copy.deepcopy(x._view()) for x in (module, provider)]
            projected, chain, current = _chain(module, provider, body['members'][0])
            need(projected == body['members'][0], 'actual-member-projection')
            cfg = module.config['native']
            need(all(m.same(cfg[k], self.config['native'][k]) for k in ('actor','scope','lineage','capability','clock','epoch')), 'set-member-context')
            need(body['environment'] == environment(cfg['environment']), 'formal-lifecycle-environment')
            probe = formal_probe(module, q['now']); formal = module._read(probe, member['formal'], None)
            if formal['subject'] is not None:
                need(all(body[k] == formal['subject'][k] for k in ('kernel','contract','freeze')), 'exact-frozen-set-inputs')
                need(formal['admission']['ref'] == projected['admission'], 'set-formal-admission')
            for owner_role, owner, api in (('module', module, m), ('provider', provider, p)):
                reading['cuts'][owner_role + '-lifecycle'] = dict(config=digest(owner.config), journal=[digest(x) for x in owner._events])
                # Unapplied observations and known formal revocations are narrowing.
                if digest(projected['admission']) in owner._invalid: current = False
                for name, cut in owner._seen.items():
                    actual = formal['cuts'].get(name)
                    if actual is not None:
                        need(actual['config'] == cut['config'] and len(actual['journal']) >= len(cut['journal'])
                             and actual['journal'][:len(cut['journal'])] == cut['journal'], 'member-known-owner-rollback')
                required = set(api.roles('consume') if api is m else api.roles('activate', 'package')) - {'admission','module'}
                if api is m: required.update(('physical','fencing'))
                for role in sorted(required):
                    ref = owner._owner._guard_heads.get(role)
                    need(ref is not None, 'original-lifecycle-input')
                    g = owner._owner._resolve(ref)
                    source = owner._owner._sources[role]
                    need(g['source'] == source, 'native-source-head')
                    reading['sources'][owner_role + '.' + role] = dict(owner_config=digest(owner.config), authority=api.authority(role, 'formal'), source=copy.deepcopy(source), outcome=g['outcome'])
                    if g['outcome'] != 'permit' or not g['observed_at'] <= q['now'] < g['expires_at']: current = False
            reading.update(status=l.verdict([reading['status'], 'permit' if current else 'unknown']), formal_status=formal['status'], formal=formal,
                           module_config=copy.deepcopy(cfg), probe=probe, chain=chain, inspections=copy.deepcopy(member['inspections']))
            reading['cuts'].update(copy.deepcopy(formal['cuts']))
            reading['source_cut'] = m.ordered([dict(role=k, source=v['source']) for k, v in reading['sources'].items()])
            need(all(m.same(previous, owner._view()) for previous, owner in zip(before, (module, provider))), 'member-reader-race')
        if q['action'] == 'consume' and self._owner._set_revision is not None:
            issued = self._owner._resolve(self._owner._set_revision)
            if issued['proposal'] != proposal['ref'] or issued['lifecycle_inputs'] != reading['source_cut']:
                reading['status'] = 'unknown'
        staged = copy.deepcopy(self); reading['status'] = staged._knowledge(reading, envelope)
        return reading
    def _observation(self, envelope, reading):
        identity = digest([self.config, envelope, reading]); body = dict(kind='ct69-set-observation', id=identity, revision='1', payload=reading)
        return dict(ref=dict(kind=body['kind'], id=identity, revision='1', digest=digest(body)), payload=copy.deepcopy(reading))
    def _push(self, event):
        need(type(event) is dict and event.get('kind') in ('observation','application'), 'event-shape')
        envelope = event['envelope']; old = self._applications.get(envelope['request']['idempotency']) if event['kind'] == 'application' else None
        q = self._envelope(envelope, historical=old is not None)
        if old is not None:
            need(old['event'] == event, 'idempotency-conflict'); return dict(copy.deepcopy(old['result']), fixture_current=False, historical_replay=True)
        if event['kind'] == 'observation':
            need(set(event) == {'kind','envelope','reading'}, 'observation-event'); row = event['reading']
            need(row == self._observation(envelope, row['payload']), 'observation-record')
            self._knowledge(row['payload'], envelope)
            if row['ref'] == self._latest: return copy.deepcopy(row)
            self._observations[c.key(row['ref'])] = copy.deepcopy(row); self._latest = row['ref']; output = row
        else:
            need(set(event) == {'kind','envelope','receipt'} and event['receipt'] == self._latest, 'latest-observation')
            row = self._observations.get(c.key(event['receipt'])); need(row is not None and row == self._observation(envelope,row['payload']), 'observation-command')
            reading = copy.deepcopy(row['payload']); reading['status'] = self._knowledge(reading, envelope)
            self._owner._readings[f.command_digest(self._owner.config_digest, q)] = reading
            output = self._owner._execute(envelope); output.update(NO_GRANTS)
            output['fixture_current'] = self._owner._resolve(output['decision'])['outcome'] == 'current'
            self._applications[q['idempotency']] = dict(event=copy.deepcopy(event), result=copy.deepcopy(output))
        need(len(self._events) < 16, 'event-limit'); self._events.append(copy.deepcopy(event)); self._now = q['now']
        digest([self.config, self._events]); return copy.deepcopy(output)
    def observe(self, envelope, *, member=None):
        self._integrity(); before = copy.deepcopy(self._view()); reading = self._read(envelope, member)
        staged = copy.deepcopy(self); output = staged._push(dict(kind='observation', envelope=copy.deepcopy(envelope), reading=self._observation(envelope,reading)))
        staged._integrity(); need(m.same(before, self._view()), 'set-reader-race'); self.__dict__ = staged.__dict__; return output
    def apply(self, envelope, receipt, *, member=None, fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'), 'fault-hook'); self._integrity()
        event = dict(kind='application', envelope=copy.deepcopy(envelope), receipt=copy.deepcopy(receipt))
        if envelope['request']['idempotency'] not in self._applications:
            reading = self._read(envelope,member); row = self._observation(envelope,reading)
            if row['ref'] != receipt or receipt != self._latest:
                self.observe(envelope,member=member); need(False,'new-observation-required')
        before = copy.deepcopy(self._view()); staged = copy.deepcopy(self); output = staged._push(event)
        staged._integrity(); need(m.same(before,self._view()), 'set-owner-race')
        if fail_at == 'before_commit': raise f.SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise f.SimulatedCrash(True)
        return output
    def native(self): self._integrity(); return copy.deepcopy(self._owner)
    def history(self): self._integrity(); return copy.deepcopy(self._events)
    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def resolve(self, ref): self._integrity(); return copy.deepcopy(self._owner._resolve(ref))
    def status(self):
        self._integrity(); return dict(proposal=copy.deepcopy(self._owner._proposal), issued_set=copy.deepcopy(self._owner._set_revision), **NO_GRANTS)


if __name__ == '__main__':
    import sys, unittest
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'), pattern='test_consumption.py')
    need(suite.countTestCases() > 0, 'fixtures-missing')
    result = unittest.TextTestRunner(verbosity=2, failfast=True).run(suite)
    sys.exit(not result.wasSuccessful())
