"""Join complete native closures to independent exact selection and declared use.

All values remain private candidate content, never authenticated source facts.
Expected root AND members must be independently selected before actual content.
"""
from datetime import datetime, timezone
from functools import lru_cache

import scenario as n


@lru_cache(maxsize=1)
def relations():
    root = n.launcher.REPO / 'spec/contract/source_inputs/scenario_exact_selection'
    selected = n.launcher.load('selection', root / 'selection.py', n.launcher.EXPECTED['selection_sha256'])
    window = n.launcher.load('_r36_native_window', root / 'window.py', n.launcher.EXPECTED['window_sha256'])
    return selected, window


def _ref(root, raw):
    s, _ = relations()
    identity = root['identity']
    return s.Ref('WitnessScenarioRevision', root['issuer'],
                 s.Identity(*(identity[k] for k in ('space', 'namespace_owner', 'local_identity'))),
                 identity['revision'], n.b.digest(raw))


def _pair(raw, branch_contents, row_contents, expected_raw, expected_branches, expected_rows,
          expected_ref, expected_key, actual_key, known_claims):
    actual, _ = n._closure(raw, branch_contents, row_contents)
    expected, _ = n._closure(expected_raw, expected_branches, expected_rows)
    s, _ = relations()
    s.need(_ref(expected, expected_raw) == expected_ref, 'independent-native-ref')
    comparison = s.compare(s.Content(_ref(actual, raw), raw), expected=s.Content(expected_ref, expected_raw),
                           expected_key=expected_key, actual_key=actual_key, known_claims=known_claims)
    return actual, expected, comparison


def compare(raw, *, branch_contents, row_contents, expected_raw, expected_branches, expected_rows,
            expected_ref, expected_key, actual_key, known_claims):
    """Both complete closures are checked, then CT317 enforces whole bytes/Ref/key/claim.

The returned CT317 relation retains its original unproven list; this composition
proves only the declared finite native closure, not actual required coverage or
source trust. It grants none of the seven permissions in that relation.
"""
    return _pair(raw, branch_contents, row_contents, expected_raw, expected_branches, expected_rows,
                 expected_ref, expected_key, actual_key, known_claims)[2]


def _tick(timestamp):
    # Strict native UTC seconds, no host clock, float timestamp or local timezone.
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    elapsed = n._time(timestamp) - epoch
    return elapsed.days * 86400 + elapsed.seconds


def _design(root, raw):
    _, w = relations()
    profile = root['profile']
    scope = w.Scope(_ref(root, raw), profile['name'], n.b.digest(n.c.canonical_json(profile)), profile['time_domain'])
    declared = root['validity']
    window = None if declared is None else w.Window(scope, _tick(declared['not_before']), _tick(declared['not_after']))
    return w.Design(scope, profile['window_requirement'] == 'required', window)


def design(raw, *, branch_contents, row_contents):
    """Extract one declared design only after validating its complete native closure.

    This is a declaration, not independent profile authority or governed time.
    """
    root, _ = n._closure(raw, branch_contents, row_contents)
    return _design(root, raw)


def assess(raw, *, branch_contents, row_contents, expected_raw, expected_branches, expected_rows,
           expected_ref, expected_key, actual_key, known_claims, expected_use, actual_use, time_claim=None):
    """Bind both native designs and one separately selected occurrence to CT318.

    time_claim uses explicit UTC seconds in the bound declared domain. The caller
    must establish its governed provenance/freshness independently; none is inferred.
    """
    actual, expected, _ = _pair(raw, branch_contents, row_contents, expected_raw, expected_branches, expected_rows,
                               expected_ref, expected_key, actual_key, known_claims)
    s, w = relations()
    return w.assess(s.Content(_ref(actual, raw), raw), expected=s.Content(expected_ref, expected_raw),
                    expected_key=expected_key, actual_key=actual_key, known_claims=known_claims,
                    actual_design=_design(actual, raw), expected_design=_design(expected, expected_raw),
                    expected_use=expected_use, actual_use=actual_use, time_claim=time_claim)
