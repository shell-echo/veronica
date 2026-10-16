"""Real CT67/CT68 owners behind CT69's finite activation-set fixture.

Protected inspections are explicit test inputs, not issuer authentication.
"""
import copy
import sys

import validate_formal_set as v


sys.modules['validate_formal_lifecycle'] = v.l
ct68 = v.launcher.load_checked(
    '_ct69_ct68_fixtures',
    v.ROOT.parent / 'formal_lifecycle_consumption_v1/tests/fixtures.py',
    v.pins.UPSTREAM['formal_lifecycle_consumption_v1/tests/fixtures.py'])
sys.modules['validate_formal_admission'] = v.f
ct45 = v.launcher.load_checked(
    '_ct69_ct45_fixtures',
    v.ROOT.parent / 'formal_admission_v1/tests/test_formal_admission_contract.py',
    v.pins.UPSTREAM['formal_admission_v1/tests/test_formal_admission_contract.py'])


def shared_ready():
    return ct68.shared_ready()


def clone_ready():
    return ct68.clone_ready()


class Harness:
    def __init__(self, lifecycle=None):
        self.live = lifecycle if lifecycle is not None else shared_ready()
        native = self.live.mod.config['native']
        self.config = dict(owner_id=v.owner_id('set-one'),
                           actor=copy.deepcopy(native['actor']),
                           scope=copy.deepcopy(native['scope']),
                           lineage=copy.deepcopy(native['lineage']),
                           capability=copy.deepcopy(native['capability']),
                           policy=ct45.ext('formal-admission-policy'),
                           clock=copy.deepcopy(native['clock']),
                           epoch=native['epoch'], inputs=v.f.contract_inputs())
        self.model = v.Model(self.config)
        self.builder = ct45.Builder.__new__(ct45.Builder)
        self.builder.config = self.config
        self.builder.model = self.model.native()
        self.builder.seq = 0

    def sync(self):
        self.builder.model = self.model.native()

    def proposal(self, revision='1', *, member=None, required='auto', **changes):
        actual = member if member is not None else v.member_projection(self.live.mod,
                                                                       self.live.provider)
        subject = self.live.formal.model.resolve(self.live.admission)['subject']
        formal_subject = self.live.formal.model.resolve(subject)
        required_instances = ([actual['instance']] if required == 'auto' else required)
        body = dict(scope=copy.deepcopy(self.config['scope']),
                    kernel=copy.deepcopy(formal_subject['kernel']),
                    contract=copy.deepcopy(formal_subject['contract']),
                    freeze=copy.deepcopy(formal_subject['freeze']),
                    environment=v.environment(self.live.mod.config['native']['environment']),
                    application_closure=ct45.ext('application-kernel-closure'),
                    requirements=ct45.ext('activation-requirements'),
                    required_instances=required_instances, members=[actual], expires_at=1000)
        body.update(changes)
        return v.c.record('formal-activation-set-proposal', self.config['owner_id'],
                          body, revision)

    def envelope(self, action='assemble', *, proposal=None, outcomes=None, omit=(),
                 now=None, expires=None, idempotency=None, expected='current',
                 source_revisions=None):
        self.sync()
        revisions = dict(source_revisions or {})
        known = self.model.snapshot()['heads']
        for role in v.f.roles(action):
            head = known.get('set.' + role)
            if head is not None and role not in revisions:
                revisions[role] = int(head['revision']) + 1
        if now is None:
            # Formal BP05 has already admitted at this clock. Its current proof
            # cannot be read by moving the new set owner back to Builder's 1.
            now = self.live.formal.now
        if action == 'assemble':
            proposal = proposal if proposal is not None else self.proposal()
            data = dict(proposal=proposal, previous=self.builder.model._proposal)
        else:
            data = dict(proposal=proposal if proposal is not None else
                        self.builder.model._proposal)
        return self.builder.envelope(action, data=data, module=None, outcomes=outcomes,
                                     omit=omit, now=now, expires=expires,
                                     source_revisions=revisions,
                                     idempotency=idempotency, expected=expected)

    def bundle(self, envelope, *, module=None, provider=None, formal=None,
               inspections=None):
        module = self.live.mod if module is None else module
        provider = self.live.provider if provider is None else provider
        if formal is None:
            probe = v.formal_probe(module, envelope['request']['now'])
            formal = self.live._formal_bundle('module', module.config['native'], probe)
        if inspections is None:
            inspections = []
            for owner, api in ((module, v.m), (provider, v.p)):
                roles = set(api.roles('consume') if api is v.m else
                            api.roles('activate', 'package')) - {'admission', 'module'}
                if api is v.m:
                    roles.update(('physical', 'fencing'))
                for role in sorted(roles):
                    native = owner._owner
                    original = native._resolve(native._guard_heads[role])
                    inspections.append(v.inspection(
                        owner, role, native._sources[role], original['outcome'],
                        self.config, envelope, envelope['request']['now']))
        return dict(module=module, provider=provider, formal=formal,
                    inspections=inspections)

    def observe(self, envelope, *, member='auto'):
        bundle = self.bundle(envelope) if member == 'auto' else member
        return self.model.observe(envelope, member=bundle)

    def apply(self, envelope, receipt, *, member='auto', fail_at=None):
        bundle = self.bundle(envelope) if member == 'auto' else member
        return self.model.apply(envelope, receipt, member=bundle, fail_at=fail_at)

    def enact(self, action='assemble', *, member='auto', **options):
        envelope = self.envelope(action, **options)
        bundle = self.bundle(envelope) if member == 'auto' else member
        observation = self.model.observe(envelope, member=bundle)
        result = self.model.apply(envelope, observation['ref'], member=bundle)
        return envelope, observation, result
