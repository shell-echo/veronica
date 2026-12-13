"""Read the current BP01 contribution disclosure from one SQLite snapshot."""

from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sqlite3

from approval_use_r36.allocation import Identity
from shared_store_r36.sqlite_tx import open_uri_transaction

from . import handling_coverage as handling
from . import merge_admissions as merge
from . import merge_preconditions as preconditions
from . import safety_source_access as reads


MAX_PAYLOAD_BYTES = 131_072


def _reference(record):
    return merge.Ref(**{**record, 'identity': Identity(**record['identity'])})


def _source(record):
    return merge.Source(**{key: _reference(value) for key, value in record.items()})


def _contribution(record):
    fields = dict(record)
    for key in ('cut', 'workspace', 'head', 'visibility', 'provenance'):
        fields[key] = _reference(fields[key])
    for key in ('business_application', 'client_application', 'tenant', 'principal'):
        fields[key] = Identity(**fields[key])
    return preconditions.Contribution(**fields)


def _validate_payload(payload, query):
    body = json.loads(payload)
    context = body['context']
    roles = tuple(handling.DeclaredContentRole(
        **{**role, 'source': _source(role['source']), 'contribution': _reference(role['contribution'])},
    ) for role in context['roles'])
    parsed = handling.ContentSafetyContext(roles, _source(context['precedence']))
    contributions = tuple(_contribution(item) for item in body['contributions'])
    cuts = query.action.merge.request.contribution_cuts
    if (body['state'] != 'current'
            or not all(preconditions._contribution(item) for item in contributions)
            or tuple(item.cut for item in contributions) != cuts
            or not handling._content_context(parsed, cuts)
            or (parsed.precedence, *(role.source for role in roles)) != query.targets
            or reads.context_contribution_payload(parsed, 'current', contributions) != payload):
        raise ValueError('workspace-context-records')


class ContextSourceStore:
    """Resolve an admitted BP01 query using an independently selected database."""

    def __init__(self, database_path, *, scope, environment, endpoint):
        if (not merge._request(scope)
                or not merge._ref(environment, kind='EnvironmentRevision')
                or not merge._ref(endpoint, kind='ProtectedMutationEndpoint')):
            raise ValueError('workspace-context-source-binding')
        self._database_uri = Path(database_path).absolute().as_uri()
        self._scope = scope
        self._environment = environment
        self._endpoint = endpoint
        self._binding = reads._encode('workspace-context-source-v1', {
            'scope': asdict(scope), 'environment': asdict(environment), 'endpoint': asdict(endpoint),
        })

    def read_payload(self, query, disclosure):
        """Fetch the exact payload for the currently admitted disclosure cut."""
        if (type(query) is not reads.ContextReadRequest or not handling._at_action(query.action, query.action)
                or query.action.merge.request != self._scope or query.environment != self._environment
                or query.action.endpoint != self._endpoint or query.destination != self._endpoint
                or not merge._ref(query.reader, 'Lineage Authority', 'OperationActorRef')
                or query.reader != self._scope.actor
                or type(query.observed_at) is not int or not 0 <= query.observed_at < 2**63
                or type(query.targets) is not tuple
                or len(query.targets) != 1 + len(self._scope.contribution_cuts)
                or not merge._source(query.targets[0], merge.CONTEXT, 'InstructionPrecedence')
                or not all(merge._source(item, merge.CONTEXT, 'ContextContentRole') for item in query.targets[1:])
                or query.operation != 'read' or query.purpose != 'verify workspace content safety'
                or query.representation != 'workspace-context-contributions'
                or not merge._source(disclosure, merge.CONTEXT, 'SourceDisclosureDecision')):
            raise ValueError('workspace-context-source-query')
        cut = reads._encode('workspace-context-source-cut', asdict(disclosure.cut))
        try:
            # A new read-only URI transaction cannot inherit an implicit snapshot from another cursor.
            with open_uri_transaction(
                self._database_uri,
                write=False,
                create=False,
                isolation_reason='workspace-context-source-isolation',
            ) as db:
                rows = db.execute('''
                    SELECT typeof(current.cut), current.cut = ?,
                           CASE WHEN typeof(records.payload) = 'blob' AND length(records.payload) <= ?
                                THEN records.payload END
                    FROM main.bp01_context_current AS current
                    LEFT JOIN main.bp01_context_records AS records
                        ON records.binding = current.binding AND records.cut = current.cut
                    WHERE current.binding = ?
                    LIMIT 2
                ''', (cut, MAX_PAYLOAD_BYTES, self._binding)).fetchall()
        except sqlite3.Error as error:
            raise OSError('workspace-context-source-unavailable') from error
        if len(rows) != 1 or rows[0][:2] != ('blob', 1):
            raise ValueError('workspace-context-source-current')
        payload = rows[0][2]
        if type(payload) is not bytes or 'sha256:' + hashlib.sha256(payload).hexdigest() != disclosure.cut.digest:
            raise ValueError('workspace-context-source-integrity')
        try:
            _validate_payload(payload, query)
        except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
            raise ValueError('workspace-context-source-payload') from error
        return payload
