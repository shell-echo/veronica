#!/usr/bin/env python3
"""Unissued CT90: complete authorized original bundle-native Run response."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT90 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

b = launcher.load_base()
c, p, need, ERRORS = b.c, b.p, b.need, b.ERRORS
ROOT = Path(__file__).resolve().parent
VERSION = 'ct90.full-run-observation.v1'
NO_GRANTS = dict(b.NO_GRANTS, fixture_full_run_observation_current=False)


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_full_run_observation.py')}
    return dict(revision='ct90-unissued-bundle-native-full-run-v1',
                digest=c.digest(hashes), parent_files=c.digest(launcher.pins.FILES))


def response_size(value):
    """Original complete JSON primitive and 64-KiB JCS bound; no segmentation."""
    return len(c.common.canonical_json(value))


class Model:
    def __init__(self, execution, database, config, inputs, history=()):
        c.common.canonical_json(inputs)
        need(p.same_state(inputs, contract_inputs()), 'full-run-contract-inputs')
        self._owner = b.Model(execution, database, config, history)
        self._owner._integrity()
        self._meta = dict(inputs=copy.deepcopy(inputs), bootstrap=b.event_digest(self._owner._bootstrap))
        c.common.canonical_json(self._meta)
        self._seal = copy.deepcopy(self._meta)

    def _integrity(self):
        c.common.canonical_json(self._meta); c.common.canonical_json(self._seal)
        need(p.same_state(self._meta, self._seal), 'full-run-metadata-integrity')
        need(type(self._owner) is b.Model, 'full-run-owner-type')
        self._owner._integrity()
        expected = dict(inputs=contract_inputs(), bootstrap=b.event_digest(self._owner._bootstrap))
        need(p.same_state(self._meta, expected), 'full-run-metadata-binding')

    def _run(self, run):
        need(type(run) is str, 'full-run-profile')
        self._integrity()
        need(run in self._owner._anchors, 'full-run-profile')
        state = self._owner._execution._machine.snapshot()
        need(run == state['workorder']['root'] or
             state['runs'][run]['parent'] == state['workorder']['root'], 'full-run-profile')

    def _cut(self, run):
        return dict(version=VERSION, inputs=self._meta['inputs'], run=run,
                    source=self._owner._cut(run))

    def snapshot(self):
        self._integrity()
        return copy.deepcopy(dict(metadata=self._meta, native=self._owner.snapshot()))

    def history(self):
        self._integrity(); return self._owner.history()

    def preview(self, event):
        self._integrity(); return self._owner.preview(event)

    def apply(self, event, fail_at=None):
        self._integrity(); return self._owner.apply(event, fail_at=fail_at)

    def consumer_value(self, entry):
        self._integrity(); return self._owner.consumer_value(entry)

    def view(self, run):
        # Protected construction inputs, as in CT61; this is never a permission.
        self._run(run); return self._owner.view(run)

    def reconnect(self, envelope, run):
        self._run(run)
        before = self._owner.snapshot(); cut = copy.deepcopy(self._cut(run))
        view = self._owner.view(run)
        result = self._owner.reconnect(envelope, run)
        self._integrity()
        need(p.same_state(before, self._owner._state()) and p.same_state(cut, self._cut(run)),
             'full-run-observation-changed')
        material = dict(projection=None, snapshot=None, events=None, database=None, cut=None)
        if result['disposition'] == 'unresolved':
            response = dict(NO_GRANTS, version=VERSION, disposition='unresolved',
                            reason=result['reason'], sources=None, **material)
        else:
            need(result['disposition'] == 'observed' and len(result['sources']) == 1,
                 'full-run-native-observation')
            db = c.Database(view['database'], c.Schemas()); q = view['request']
            closure = db.closure(dict(snapshot=q['snapshot'], events=q['events']))
            need(not any(ref['kind'] == 'predicate' for ref in closure), 'full-run-source-profile')
            selected = {c.key(ref) for ref in closure
                        if ref['kind'] in c.NATIVE}
            rows = [row for row in view['database']['records'] if c.key(row['ref']) in selected]
            source = self._owner._projection['execution_map'][c.key(cut['source']['source'])]
            need(result['sources'] == [source] and c.key(source) in selected, 'full-run-current-projection')
            response = dict(NO_GRANTS, version=VERSION, disposition='observed', sources=[source],
                projection=source, snapshot=q['snapshot'], events=q['events'],
                cut=dict(projection=source, snapshot=q['snapshot'], events=q['events']),
                database=dict(records=rows, current=[ref for ref in view['database']['current']
                                                     if c.key(ref) in selected]),
                gap_detected=result['gap_detected'])
            response['fixture_full_run_observation_current'] = True
        response_size(response)
        return copy.deepcopy(response)


def check_source():
    launcher.verify_sources(); b.check_source()
    return dict(bundle_native_only=True, complete_authorized_run_response=True,
                opaque_result_cut_supported=False, contract_issued=False, platform_gate=False)
