"""CT52 finite owner of immutable EvidenceTrustPolicy revisions.

Protected current-source and BP03 authorization rows are premises supplied by their
owners.  This model neither holds HMAC keys nor grants evidence or Gate authority.
"""
import copy

import validate_evidence as v


def _same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return set(a) == set(b) and all(_same(a[k], b[k]) for k in a)
    if type(a) in (list, tuple):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    return a == b


def _unique_sources(rows):
    v.unique(rows)
    seen = {}
    for row in rows:
        k = v.slot(row)
        v.need(k not in seen or seen[k] == row, 'policy-source-conflict')
        seen[k] = row
    v.need(len(seen) == len(rows), 'policy-source-duplicate')


def _required(payload, extra=()):
    rows = v.source_refs(payload)
    by_key = {v.key(row): row for row in rows}
    for row in extra:
        k = v.key(row)
        v.need(k not in by_key or by_key[k] == row, 'policy-source-rebind')
        by_key[k] = row
    result = v.ordered(list(by_key.values()))
    _unique_sources(result)
    v.need(len(result) <= 256, 'policy-source-limit')
    return result


def policy_payload(row, schemas=None):
    schemas = schemas or v.Schemas()
    schemas.check(row, 'policy_record')
    ref, payload = row['ref'], row['payload']
    v.need(ref['kind'] == 'evidence-trust-policy' and ref['owner'] == v.OWNER,
           'policy-record-owner')
    v.need(row == v.record('evidence-trust-policy', v.OWNER, ref['id'], payload,
                           ref['revision']), 'policy-record-integrity')
    v.need(payload['gate'] in v.g.CATALOG, 'policy-gate')
    schemas.lineage.check('scope', payload['scope'])
    v.need(payload['valid_from'] < payload['expires_at'], 'policy-validity')
    v.unique(payload['issuers'])
    v.unique(payload['bp03_inputs'])
    issuer_roles = set()
    keys = {}
    roles = set()
    for item in payload['issuers']:
        pair = (item['issuer'], item['role'])
        v.need(pair not in issuer_roles, 'policy-issuer-role-duplicate')
        issuer_roles.add(pair)
        roles.add(item['role'])
        key = v.slot(item['key'])
        previous = keys.get(key)
        v.need(previous is None or previous == item['issuer'], 'policy-key-multiple-issuers')
        keys[key] = item['issuer']
    v.need(roles == {'collector', 'evaluator'}, 'policy-issuer-roles')
    v.need(all(row['owner'] == 'BP03 Authorization Authority'
               for row in payload['bp03_inputs']), 'policy-bp03-owner')
    _required(payload)
    return copy.deepcopy(payload)


def make_policy(identity, payload, revision='1', schemas=None):
    row = v.record('evidence-trust-policy', v.OWNER, identity,
                   copy.deepcopy(payload), revision)
    policy_payload(row, schemas)
    return row


class SimulatedCrash(RuntimeError):
    def __init__(self, committed):
        self.committed = committed
        super().__init__('response lost' if committed else 'pre-commit failure')


class PolicyModel:
    """One owner stream; every public mutation is staged and replay checked."""

    def __init__(self, config, history=(), schemas=None):
        self.schemas = schemas or v.Schemas()
        self.schemas.check(config, 'policy_config')
        v.check_source()
        v.launcher.blueprint_check()
        v.need(config['owner'] == v.OWNER and config['gate'] in v.g.CATALOG,
               'policy-owner-gate')
        v.need(config['inputs'] == v.inputs(), 'policy-contract-inputs')
        lineage = v.c.reuse.Snapshot(config['lineage'], v.c.reuse.Schemas())
        lineage.actor(config['actor'])
        lineage.scope(config['scope'])
        v.need(config['scope']['kind'] == 'principal' and
               lineage.actor_scope(config['actor']) == config['scope'],
               'policy-actor-scope')
        self.config = copy.deepcopy(config)
        self._history = []
        self._replays = {}
        self._records = {}
        self._policies = {}
        self._head = None
        self._policy = None
        self._revoked = False
        self._now = 0
        self._assessment = None
        self._bindings = {}
        self._source_heads = {}
        self._source_dispositions = {}
        self._auth_claims = {}
        self._auth_head = None
        v.need(type(history) in (list, tuple) and len(history) <= 48,
               'policy-history-limit')
        for envelope in history:
            length = len(self._history)
            self._execute(envelope)
            v.need(len(self._history) == length + 1, 'policy-duplicate-history')

    def _view(self):
        return {k: value for k, value in self.__dict__.items() if k != 'schemas'}

    def _integrity(self):
        v.need(_same(self._view(),
                     PolicyModel(self.config, self._history, self.schemas)._view()),
               'policy-owned-state-integrity')

    def snapshot(self):
        self._integrity()
        return copy.deepcopy(self._view())

    def history(self):
        self._integrity()
        return copy.deepcopy(self._history)

    def status(self):
        self._integrity()
        return dict(head=copy.deepcopy(self._head),
                    policy=copy.deepcopy(self._policy), revoked=self._revoked,
                    assessment=copy.deepcopy(self._assessment), now=self._now,
                    **v.NO_GRANTS)

    def _known(self, ref):
        old = self._bindings.get(v.key(ref))
        v.need(old is None or old == ref['digest'], 'policy-reference-rebind')

    def _bind(self, ref):
        self._known(ref)
        self._bindings[v.key(ref)] = ref['digest']

    def _store(self, row):
        ref = row['ref']
        self._bind(ref)
        old = self._records.get(v.key(ref))
        v.need(old is None or old == row, 'policy-record-conflict')
        self._records[v.key(ref)] = copy.deepcopy(row)
        return copy.deepcopy(ref)

    def _append(self, kind, payload, request):
        identity = v.digest([kind, v.digest(self.config), request['idempotency']])
        return self._store(v.record(kind, v.OWNER, identity, payload))

    def resolve(self, ref):
        self._integrity()
        self.schemas.check(ref, 'policy_source_ref')
        row = self._records.get(v.key(ref))
        v.need(row is not None and row['ref'] == ref, 'policy-owned-reference')
        return copy.deepcopy(row)

    def current_policy(self):
        self._integrity()
        if self._policy is None or self._revoked:
            return None
        return copy.deepcopy(self._policy_row(self._policy))

    def _policy_row(self, ref):
        self.schemas.check(ref, 'policy_policy_ref')
        row = self._policies.get(v.key(ref))
        v.need(row is not None and row['ref'] == ref, 'policy-owned-policy')
        policy_payload(row, self.schemas)
        return row

    def _authorize(self, authorization, request):
        if authorization is None:
            return 'unknown'
        self.schemas.check(authorization, 'policy_authorization')
        ref = authorization['source']
        v.need(authorization['command'] == v.digest(dict(
            config=v.digest(self.config), request=request)),
            'policy-authorization-command')
        v.need(ref['owner'] == 'BP03 Authorization Authority' and
               ref['id'] == self.config['owner_id'], 'policy-authorization-owner')
        claim = (authorization['command'], authorization['outcome'])
        old = self._auth_claims.get(v.key(ref))
        v.need(old is None or old == claim, 'policy-authorization-equivocation')
        self._bind(ref)
        self._auth_claims[v.key(ref)] = claim
        stale = self._auth_head is not None and int(ref['revision']) < int(
            self._auth_head['revision'])
        if not stale:
            self._auth_head = copy.deepcopy(ref)
        v.need(authorization['valid_from'] < authorization['expires_at'],
               'policy-authorization-validity')
        return ('unknown' if stale or not authorization['valid_from'] <= self._now <
                authorization['expires_at'] else authorization['outcome'])

    def _cut(self, cut, row, extra):
        v.need(cut is not None, 'policy-source-cut-missing')
        self.schemas.check(cut, 'policy_source_cut')
        v.need(cut['policy'] == row['ref'], 'policy-cut-identity')
        v.unique(cut['rows'])
        required = _required(row['payload'], extra)
        v.need(v.ordered([item['required'] for item in cut['rows']]) == required,
               'policy-source-closure')
        v.need(cut['valid_from'] < cut['expires_at'], 'policy-source-validity')
        timely = (cut['observed_at'] == self._now and
                  cut['valid_from'] <= self._now < cut['expires_at'])
        status = 'current' if timely else 'unresolved'
        for item in cut['rows']:
            required_ref = item['required']
            actual = item['current']
            v.need(item['issuer'] == required_ref['owner'], 'policy-source-issuer')
            v.need((item['state'] in ('current', 'revoked')) == (actual is not None),
                   'policy-source-state-shape')
            serial = int(item['serial'])
            claim = v.digest(dict(issuer=item['issuer'], current=actual,
                                  state=item['state']))
            previous = self._source_dispositions.get(v.slot(required_ref))
            if previous is not None and serial == previous[0]:
                v.need(claim == previous[1], 'policy-source-equivocation')
            if previous is not None and serial < previous[0]:
                status = 'unresolved'
            learned = timely and (previous is None or serial >= previous[0])
            if learned:
                self._source_dispositions[v.slot(required_ref)] = (serial, claim)
            self._known(required_ref)
            if actual is not None:
                v.need(v.slot(actual) == v.slot(required_ref), 'policy-source-slot')
                if v.key(actual) == v.key(required_ref):
                    v.need(actual == required_ref, 'policy-source-rebind')
                self._known(actual)
                if learned:
                    old = self._source_heads.get(v.slot(actual))
                    if old is not None and int(actual['revision']) < int(old['revision']):
                        status = 'unresolved'
                    else:
                        self._source_heads[v.slot(actual)] = copy.deepcopy(actual)
                    self._bind(actual)
            if item['state'] in ('missing', 'unknown'):
                status = 'unresolved'
            elif item['state'] == 'revoked' or actual != required_ref:
                if status != 'unresolved':
                    status = 'invalid'
        return status

    def _execute(self, envelope):
        self.schemas.check(envelope, 'policy_envelope')
        request = envelope['request']
        action = request['action']
        self.schemas.check(request['data'], 'policy_' + action)
        replay = self._replays.get(request['idempotency'])
        if replay is not None:
            v.need(_same(envelope, replay['envelope']), 'policy-idempotency-conflict')
            return copy.deepcopy(replay['result'])
        v.need(len(self._history) < 48, 'policy-history-limit')
        v.need(request['issuer'] == v.OWNER and
               request['actor'] == self.config['actor'] and
               request['scope'] == self.config['scope'] and
               request['purpose'] == self.config['purpose'], 'policy-request-binding')
        v.need(request['expected'] == self._head, 'policy-expected-current')
        v.need(request['now'] >= self._now, 'policy-clock-rollback')
        self._now = request['now']
        v.need(request['source_cut_digest'] ==
               (v.digest(envelope['source_cut']) if envelope['source_cut'] is not None
                else None), 'policy-request-source-cut')
        self._assessment = None
        publication = None
        assessment = None
        status = 'unresolved'
        applied = False
        if action in ('create', 'replace'):
            row = request['data']['policy']
            payload = policy_payload(row, self.schemas)
            ref = row['ref']
            v.need(ref['id'] == self.config['owner_id'] and
                   payload['gate'] == self.config['gate'] and
                   payload['scope'] == self.config['scope'] and
                   payload['purpose'] == self.config['purpose'],
                   'policy-context')
            v.need((action == 'create') == (self._policy is None),
                   'policy-expected-absence')
            v.need(int(ref['revision']) ==
                   (int(self._policy['revision']) + 1 if self._policy else 1),
                   'policy-successor')
            self._known(ref)
            for source in _required(payload):
                self._known(source)
            authorization = self._authorize(envelope['authorization'], request)
            saved = (copy.deepcopy(self._bindings),
                     copy.deepcopy(self._source_heads),
                     copy.deepcopy(self._source_dispositions))
            current = self._cut(envelope['source_cut'], row, ())
            status = ('unresolved' if 'unresolved' in (authorization, current)
                      else 'invalid' if authorization == 'deny' or current == 'invalid'
                      else 'current')
            if (authorization == 'permit' and current == 'current' and
                    payload['valid_from'] <= self._now < payload['expires_at']):
                self._store(row)
                for source in _required(payload):
                    self._bind(source)
                self._policies[v.key(ref)] = copy.deepcopy(row)
                self._policy = copy.deepcopy(ref)
                self._revoked = False
                applied = True
                status = 'current'
            elif not applied:
                self._bindings, self._source_heads, self._source_dispositions = saved
                if status == 'current':
                    status = 'unresolved'
        elif action == 'revoke':
            v.need(envelope['source_cut'] is None, 'policy-revocation-cut')
            v.need(request['data']['policy'] == self._policy and not self._revoked,
                   'policy-revoke-current')
            self._policy_row(self._policy)
            authorization = self._authorize(envelope['authorization'], request)
            status = 'invalid' if authorization == 'deny' else 'unresolved'
            if authorization == 'permit':
                self._bind(request['data']['reason'])
                self._revoked = True
                applied = True
                status = 'invalid'
        else:
            v.need(envelope['authorization'] is None,
                   'policy-inspection-authorization')
            ref = request['data']['policy']
            row = self._policy_row(ref)
            extra = request['data']['extra']
            _unique_sources(extra)
            current = self._cut(envelope['source_cut'], row, extra)
            payload = row['payload']
            status = current
            if ref != self._policy or self._revoked:
                status = 'invalid'
            elif not payload['valid_from'] <= self._now < payload['expires_at']:
                status = 'unresolved'
            assessment = self._append('evidence-policy-assessment', dict(
                policy=ref, head=self._head, status=status,
                extra=copy.deepcopy(extra), observed_at=self._now,
                expires_at=min(payload['expires_at'],
                               envelope['source_cut']['expires_at'])), request)
            self._assessment = assessment
        if applied:
            previous = self._head
            revision = str(int(previous['revision']) + 1 if previous else 1)
            self._head = self._store(v.record('evidence-policy-disposition', v.OWNER,
                self.config['owner_id'], dict(previous=previous, policy=self._policy,
                disposition='revoked' if self._revoked else 'current',
                request_digest=v.digest(dict(config=v.digest(self.config), request=request))),
                revision))
            publication = self._append('evidence-policy-publication-intent', dict(
                disposition=self._head, policy=self._policy,
                request_digest=v.digest(dict(config=v.digest(self.config), request=request)),
                delivery='untransported'), request)
        result = dict(head=copy.deepcopy(self._head),
                      policy=copy.deepcopy(self._policy), applied=applied,
                      status=status, publication=publication,
                      assessment=assessment, **v.NO_GRANTS)
        self._history.append(copy.deepcopy(envelope))
        self._replays[request['idempotency']] = dict(
            envelope=copy.deepcopy(envelope), result=copy.deepcopy(result))
        return copy.deepcopy(result)

    def apply(self, envelope, fail_at=None):
        v.need(fail_at in (None, 'before_commit', 'after_commit'),
               'policy-fault-hook')
        self._integrity()
        staged = copy.deepcopy(self)
        result = staged._execute(envelope)
        if fail_at == 'before_commit':
            raise SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit':
            raise SimulatedCrash(True)
        return result

    def assessment(self, receipt, policy_ref, now, extra):
        self._integrity()
        self.schemas.check(now, 'policy_time')
        self.schemas.check(receipt, 'policy_assessment_ref')
        self.schemas.check(policy_ref, 'policy_policy_ref')
        self.schemas.check(extra, 'policy_extra')
        _unique_sources(extra)
        row = self._records.get(v.key(receipt))
        v.need(row is not None and row['ref'] == receipt, 'policy-owned-assessment')
        payload = row['payload']
        v.need(receipt == self._assessment and payload['head'] == self._head and
               payload['policy'] == policy_ref, 'policy-assessment-current')
        v.need(policy_ref == self._policy and not self._revoked,
               'policy-current')
        v.need(payload['extra'] == extra, 'policy-assessment-extra')
        v.need(now >= self._now, 'policy-clock-rollback')
        return (payload['status'] == 'current' and now == self._now ==
                payload['observed_at'] and now < payload['expires_at'])
