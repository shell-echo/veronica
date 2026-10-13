"""Real CT49/CT51/CT52 zero-target Kernel Gate chain for CT53 fixtures.

The issuer/key, BP03 access, policy cut, and source-cut services below are the
protected *test* adapters supplied by the byte-pinned CT52 fixtures. This helper
does not issue a Kernel freeze decision. Its caller owns the scratch directory.
"""

import copy
import sys
from pathlib import Path
from unittest.mock import patch

import validate_freeze as f


v, g = f.v, f.g
launcher = f.launcher
EVIDENCE_ROOT = v.ROOT
POLICY_SHA = '0cf6956c0f5c441f1eef9eb48235743910cc7736bbac32e5b744cb0874d55421'
POLICY_TEST_SHA = '191bf9107558f5a2ba9ba01f677791ec0398ad18bc6c5f1a42a6816ab2cac94d'
EVIDENCE_TEST_SHA = '70009453fe0f01a6337e56917d4d99edf92d3eb40b012326318ebc06726e7ca1'

# Keep the same PolicyModel class object used by resolve_evidence's local import.
sys.modules['validate_evidence'] = v
policy = launcher.load_checked('_ct53_pinned_policy', EVIDENCE_ROOT / 'policy.py', POLICY_SHA)
sys.modules['policy'] = policy
policy_fixture = launcher.load_checked('_ct53_pinned_policy_fixture',
    EVIDENCE_ROOT / 'tests/test_policy_contract.py', POLICY_TEST_SHA)
sys.modules['test_policy_contract'] = policy_fixture
sys.modules['validate_gate'] = g
evidence_fixture = launcher.load_checked('_ct53_pinned_evidence_fixture',
    EVIDENCE_ROOT / 'tests/test_evidence_contract.py', EVIDENCE_TEST_SHA)
gate_fixture = evidence_fixture.up
subject_fixture = gate_fixture.up49
EvidenceBuilder = evidence_fixture.Builder


class KernelChain:
    """Build one same-tick, physically resolved eight-predecessor Gate chain.

    ``root`` must be a dedicated writable CT53 scratch directory. ``refresh``
    is deliberately limited to the construction tick: these pinned fixture
    Builders do not represent live upstream owner services at a later time.
    """

    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.now = 2
        self.evidence = {}
        self._adapters = {}
        self._issued = {}
        self._sources = {}
        self._packages = {}
        self._closed = False
        old_root = subject_fixture.TEMP_ROOT
        subject_fixture.TEMP_ROOT = self.root
        try:
            self.package = subject_fixture.Builder()
        finally:
            subject_fixture.TEMP_ROOT = old_root
        try:
            kernel = self.package.references['KernelBaselineRevision']
            assert self.package.documents['KernelBaselineRevision']['content']['qualified_candidates'] == []
            assert self.package.documents['KernelBaselineRevision']['content']['target_declaration']['members'] == []
            assert self.package.documents['ExtensionQualificationSubjectRevision']['content']['qualified_candidates'] == []
            self._build('KernelFreezeGate', kernel)
            self.gate_builder = self.evidence['KernelFreezeGate'].gate
            self.adapter = self._adapters['KernelFreezeGate']
            self.sources = copy.copy(self._sources['KernelFreezeGate'])
            self.live = dict(package=str(self._packages['KernelFreezeGate'].path),
                             environment=None, environment_assessment=None,
                             test_environments=(), predecessor_packages={})
            receipt = self.adapter.apply(self.gate_builder.envelope('inspect', now=self.now),
                                         self.sources, **self.live)
            assert receipt['status'] == 'passed' and receipt['receipt'] is not None
            self.receipt = receipt['receipt']
            assert len(self.evidence['KernelFreezeGate'].data['predecessors']) == 8
        except BaseException:
            self.close()
            raise

    def _slice(self, gate, subject):
        """Materialize one exact CT49 root without mixing another root's index."""
        result = copy.copy(self.package)
        result.path = self.root / ('ct53-chain-subject-' + gate)
        result.path.mkdir()
        result.materialize_reference(subject)
        return result

    def _build(self, gate, subject):
        identity = (gate, g.canonical(subject))
        if identity in self._issued:
            return copy.deepcopy(self._issued[identity])
        package = self._slice(gate, subject)
        self._packages[gate] = package
        root = self.root / ('ct53-chain-evidence-' + gate)
        root.mkdir()
        original_data = gate_fixture.Builder.data

        def with_accepted_mapping(builder, *args, **kwargs):
            if builder.gate in ('ExtensionFreezeGate', 'CompatibilityEvolutionGate'):
                kwargs.setdefault('mapping', gate_fixture.protected_mapping(builder.gate))
            return original_data(builder, *args, **kwargs)

        with patch.object(gate_fixture.Builder, 'data', with_accepted_mapping):
            evidence = EvidenceBuilder(package, root, gate)
        assert evidence.data['subject'] == subject
        self.evidence[gate] = evidence
        expected = evidence.data['applicability']['payload']['predecessors']
        rows = [self._build(row['gate'], row['subject']) for row in expected]
        evidence.data['predecessors'] = copy.deepcopy(rows)
        evidence.ready(now=self.now)
        adapter = evidence.adapter()
        self._adapters[gate] = adapter
        sources = {evidence.manifest['ref']['digest']: evidence.source()}
        for row in expected:
            child = self._sources[row['gate']]
            for digest, source in child.items():
                assert digest not in sources or sources[digest]['path'] == source['path']
                sources[digest] = source
        self._sources[gate] = sources
        live = dict(package=str(package.path), environment=None,
                    environment_assessment=None, test_environments=(),
                    predecessor_packages={})
        applied = adapter.apply(evidence.gate.envelope(data=evidence.data, now=self.now),
                                sources, **live)
        assert applied['applied'] and applied['status'] == 'passed'
        row = dict(assessment=copy.deepcopy(evidence.data),
                   applicability=evidence.gate.model.resolve(applied['applicability']),
                   result=evidence.gate.model.resolve(applied['result']))
        self._issued[identity] = copy.deepcopy(row)
        return row

    def refresh(self, now):
        """Reinspect at the construction tick; later ticks need new owner cuts."""
        if now != self.now:
            raise ValueError('CT53 fixture supports only its exact construction tick')
        checked = self.adapter.apply(self.gate_builder.envelope('inspect', now=now),
                                     self.sources, **self.live)
        assert checked['status'] == 'passed' and checked['receipt'] is not None
        self.receipt = checked['receipt']
        return copy.deepcopy(self.receipt)

    def close(self):
        if not self._closed:
            self._closed = True
            self.package.__exit__(None, None, None)
