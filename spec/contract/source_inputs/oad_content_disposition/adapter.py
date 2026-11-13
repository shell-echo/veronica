"""Exact original content plus one owner-internal local disposition snapshot."""
from dataclasses import dataclass, field
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('_oad_content_disposition_launcher', Path(__file__).parent / 'run.py')
launcher = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(launcher)

b, local = launcher.backends()
Rejection = b.Rejection
UNPROVEN = b.UNPROVEN + ('lawful_oad_specific_disclosure_and_independent_source_trust',
                         'local_snapshot_is_not_future_nonrevocation_or_external_currentness')


@dataclass(frozen=True)
class ContentDisposition:
    content: b.ContentBinding
    local: local.LocalDisposition
    remaining_proofs: tuple = field(default=UNPROVEN, init=False)


def inspect_current(store, payload_raw, decision_raw, consumer_raw, *, selection_raw, expected_context):
    """Read the existing original owner's committed cut after exact content checks.

    The connection/store and context selection are independent owner-internal
    inputs, never derived from the submitted OAD. There is no disclosure endpoint,
    producer authentication, native-outcome conversion, positive permission or
    caching. A returned cut may become old immediately after its transaction.
    """
    b.need(type(store) is local.LocalStore, 'exact-local-store')
    # Validate the independently supplied context's existing encoding before SQL.
    local.empty(expected_context)
    b.need(store.context == expected_context, 'independent-local-context')
    content = b.bind(payload_raw, decision_raw, consumer_raw, selection_raw=selection_raw)
    native = b.c.decode(decision_raw, b.NATIVE)
    own = b.c.native.content_reference(native, decision_raw, b.c)
    # Freeze and validate this adapter's representable local Ref before source access.
    requested = local.decode('Ref', local.encode('Ref', own))
    disposition = store.read_current(requested)
    return ContentDisposition(content, disposition)
