"""Injected fixture policy owner; inherited native evidence mechanism is unchanged."""
import copy
from pathlib import Path
import group
import sys
native=sys.modules['_ct53_pinned_evidence_fixture']
v,up,ref,p,PolicyBuilder=native.v,native.up,native.ref,native.p,native.PolicyBuilder

class EvidenceBuilder(native.Builder):
    def __init__(self, package, root, gate='ContractArtifactGate',policy=None):
        self.gate = up.Builder(package, gate, create_model=False)
        self.data = self.gate.data()
        self.suffix = self.data['subject']['digest'][7:23]
        self.data['execution'] = ref('gate-execution', 'execution-' + self.suffix)
        if policy is None:
            self.policy = PolicyBuilder(name='trust-' + gate.lower(), gate=gate)
            self.policy.config['purpose'] = copy.deepcopy(self.gate.config['purpose'])
            self.policy.model = p.PolicyModel(self.policy.config)
            self.policy.row = self.policy.policy(); self.policy.create()
        else:
            self.policy = policy
            assert self.policy.config['gate']==gate
            assert all(self.policy.config[name]==self.gate.config[name] for name in ('actor','scope','purpose'))
        self.path = Path(root) / ('evidence-' + gate.lower()); self.path.mkdir()
        (self.path / 'artifacts').mkdir()
        # Synthetic per-issuer material exists only in this test's protected service.
        self.keys = {'collector-one': b'C' * 32, 'evaluator-one': b'E' * 32}
        self.key_state = 'current'; self.key_expiry = 1000; self.access_state = 'allowed'
        self.denied_target = None; self.access_calls = []; self.resolver_calls = []
        self.key_binding_wrong = False; self.access_binding_wrong = False
        self.verifier = v.HMACVerifier(self.key_provider)
        self.access = v.ProtectedAccess(self.authorize, self.rule)
        self.allowed_representations = ['full']; self.projection = None
        self.protected = {}; self.artifacts = []; self.manifest_gaps = []
        self.roles = {}
        for obligation in self.data['evidence']['payload']['obligations']:
            identity = obligation['id']
            payload = dict(definition=self.data['definition']['ref'], subject=self.data['subject'],
                execution=self.data['execution'], scope=self.policy.config['scope'],
                purpose=self.policy.config['purpose'], producer='evaluator-one', role='evaluator',
                obligation=copy.deepcopy(obligation), sources=[ref('source-fact', identity, 'source-owner')],
                source_cut=ref('source-cut', identity, 'source-owner'),
                collection=ref('collection-definition', identity), producer_execution=ref('evidence-producer-execution', identity + '-' + self.suffix), dependencies=[ref('dependency', identity)],
                governance=self.governance(identity), representation='full', projection_rule=None,
                gaps=[], valid_from=0, expires_at=1000)
            self.artifacts.append(v.record('evidence-artifact', 'evaluator-one', identity + '-' + self.suffix, payload))
        self.rule_bindings = {v.digest(a['payload']['obligation']['rule']):
            {k: copy.deepcopy(a['payload'][k]) for k in ('sources','source_cut','collection','dependencies','producer_execution')}
            for a in self.artifacts}
        self.assemble()
        self.receipt = None


def bind_group(formals):
    first=formals[0].module_evidence
    assert all(row.module_evidence.policy is first.policy for row in formals)
    extra=v.source_refs(dict(frames=[v.evidence_sources(row.module_evidence.manifest,
        row.module_evidence.bundle,row.module_evidence.artifacts) for row in formals]))
    receipt=first.policy.inspect(extra=extra,now=formals[0].now)['assessment']
    sources={}
    for row in formals:
        evidence=row.module_evidence;evidence.receipt=copy.deepcopy(receipt)
        source=dict(evidence.source(),inspection_extra=copy.deepcopy(extra))
        assert v.verify_evidence(data=evidence.data,now=row.now,**source)==evidence.data['evidence']
        sources[evidence.manifest['ref']['digest']]=source
    context=group.Group([dict(model=row.module_adapter.model,receipt=row.module_receipt,
                             live=row.module_live) for row in formals],sources)
    for row in formals:
        row.module_sources=sources
        row.module_adapter=group.GroupAdapter(context,row.module_adapter.model)
        row.module.update(adapter=row.module_adapter,sources=sources)
    return context
