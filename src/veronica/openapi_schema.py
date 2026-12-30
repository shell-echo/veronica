"""OpenAPI 3.1.0 schema generator driven by the shared declarative route table (P2-02).

Zero external dependencies (Python 3.14+ stdlib only) and strictly acyclic:
depends only on `veronica.tenant_authz` (honest maturity metadata) and
`veronica.tenant_http_router` (`TENANT_HTTP_ROUTES`).
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Mapping, Sequence

from veronica.tenant_authz import _honest_maturity
from veronica.tenant_http_router import RouteSpec, TENANT_HTTP_ROUTES


_PATH_PARAM_RE = re.compile(r'\{([A-Za-z0-9_]+)\}')


def _path_params(path_template: str) -> List[Dict[str, Any]]:
    return [
        {
            'name': name,
            'in': 'path',
            'required': True,
            'schema': {'type': 'string'},
        }
        for name in _PATH_PARAM_RE.findall(path_template)
    ]


def _json_body(schema_ref: str, *, required: bool = True) -> Dict[str, Any]:
    return {
        'required': required,
        'content': {
            'application/json': {
                'schema': {'$ref': f'#/components/schemas/{schema_ref}'},
            },
        },
    }


def _response_profiles() -> Mapping[str, Dict[str, Any]]:
    tenant_auth = {
        '200': {'description': 'Success'},
        '400': {'description': 'Validation or malformed payload error'},
        '401': {'description': 'Missing or invalid HMAC/Ed25519 signature or caller headers'},
        '403': {'description': 'Cross-tenant, cross-principal, grant, model, tool, or budget denial'},
    }
    return {
        'public_200': {'200': {'description': 'Success'}},
        'ready': {
            '200': {'description': 'Runtime ready to accept requests'},
            '503': {'description': 'Runtime draining, closed, or shared store probe failed'},
        },
        'ui': {
            '200': {'description': 'Interactive Veronica Workbench HTML page'},
        },
        'metrics': {
            '200': {'description': 'Operational metrics (JSON or Prometheus text exposition)'},
            '401': {'description': 'Missing or invalid signature when auth is enforced'},
        },
        'tenant_auth': tenant_auth,
        'tenant_stream': {
            **tenant_auth,
            '429': {'description': 'Concurrent stream limit exceeded'},
        },
        'tenant_delete': {
            **tenant_auth,
            '404': {'description': 'Resource not found'},
            '409': {'description': 'Resource conflict or active lock preventing deletion'},
        },
        'preview_stream': {
            **tenant_auth,
            '206': {'description': 'Partial byte range content'},
            '304': {'description': 'Not Modified (If-None-Match matched)'},
            '404': {'description': 'Resource not found'},
            '412': {'description': 'Precondition failed (If-Match mismatch)'},
            '416': {'description': 'Requested range not satisfiable'},
        },
        'public_share': {
            '200': {'description': 'Success'},
            '206': {'description': 'Partial byte range content'},
            '401': {'description': 'Share passcode or visitor authentication required'},
            '403': {'description': 'Share revoked, expired, or action forbidden'},
            '404': {'description': 'Share or item not found'},
            '429': {'description': 'Share visitor rate limit or passcode lockout active'},
        },
        'public_handoff_meta': {
            '200': {'description': 'Success'},
            '401': {'description': 'Missing or invalid Sig v2 BFF signature or X-Veronica-Handoff-Access header'},
            '403': {'description': 'Handoff revoked, policy disabled, or tenant inactive'},
            '404': {'description': 'Handoff not found'},
            '410': {'description': 'Handoff expired or origin session erased'},
            '429': {'description': 'Prepare budget or rate limit exhausted'},
        },
        'public_handoff_head': {
            '200': {'description': 'Verified media headers (does not debit GET fetch count)'},
            '401': {'description': 'Missing or invalid Sig v2 BFF signature or X-Veronica-Handoff-Access header'},
            '403': {'description': 'Handoff or media capability revoked, policy disabled, or tenant inactive'},
            '404': {'description': 'Media capability or slot not found'},
            '409': {'description': 'Source artifact digest or byte-length integrity mismatch'},
            '410': {'description': 'Handoff or capability expired, or origin session erased'},
            '429': {'description': 'Rate limit exhausted'},
        },
        'public_handoff_media': {
            '200': {'description': 'Full verified PNG/JPEG handoff media'},
            '206': {'description': 'Partial single byte range media content'},
            '401': {'description': 'Missing or invalid Sig v2 BFF signature or X-Veronica-Handoff-Access header'},
            '403': {'description': 'Handoff or media capability revoked, policy disabled, or tenant inactive'},
            '404': {'description': 'Media capability or slot not found'},
            '409': {'description': 'Source artifact digest or byte-length integrity mismatch'},
            '410': {'description': 'Handoff or capability expired, or origin session erased'},
            '416': {'description': 'Requested byte range not satisfiable'},
            '429': {'description': 'Slot fetch, egress byte, or rate limit exhausted'},
        },
        'session_document_read': {
            **tenant_auth,
            '404': {'description': 'Session or structured document not found'},
            '410': {'description': 'Session erased under BP03R2 barrier'},
        },
        'session_document_write': {
            **tenant_auth,
            '404': {'description': 'Session or structured document not found'},
            '409': {'description': 'Optimistic CAS revision, branch leaf, or idempotency payload conflict'},
            '410': {'description': 'Session erased under BP03R2 barrier'},
            '412': {'description': 'Explicit strong If-Match precondition failed'},
        },
        'session_action_read': {
            **tenant_auth,
            '404': {'description': 'Session, action, or handoff not found'},
            '410': {'description': 'Session erased under BP03R2 barrier'},
        },
        'session_action_create': {
            **tenant_auth,
            '201': {'description': 'Created'},
            '404': {'description': 'Session or referenced resource not found'},
            '409': {'description': 'Idempotency payload conflict or state mismatch'},
            '410': {'description': 'Session erased under BP03R2 barrier'},
        },
        'session_action_mutate': {
            **tenant_auth,
            '404': {'description': 'Session, action, or handoff not found'},
            '409': {'description': 'State transition, target/type/digest mismatch, document revision drift, or expiry conflict'},
            '410': {'description': 'Session erased under BP03R2 barrier'},
        },
        'handoff_create': {
            '201': {'description': 'External media handoff created'},
            '400': {'description': 'Invalid request parameters, TTL, or strict JSON violation'},
            '401': {'description': 'Missing or invalid interservice signature'},
            '403': {'description': 'Outbound preview policy, watermark, approval, or active share quota denied'},
            '404': {'description': 'Session or active-branch artifact revision not found'},
            '409': {'description': 'Source artifact digest drift or action approval conflict'},
            '410': {'description': 'Session erased under BP03R2 barrier'},
            '413': {'description': 'Single image or total handoff media size exceeds policy limit'},
            '415': {'description': 'Unsupported media representation (verified PNG/JPEG only)'},
            '422': {'description': 'Image magic/trailer verification mismatch'},
        },
        'zip_binary': {
            **tenant_auth,
            '200': {
                'description': 'Governed multi-artifact ZIP archive',
                'content': {
                    'application/zip': {
                        'schema': {'type': 'string', 'format': 'binary'},
                    },
                },
            },
            '404': {'description': 'Session or active-branch artifact revision not found'},
            '413': {'description': 'Artifact bundle item or total size limit exceeded'},
            '429': {'description': 'Concurrent artifact bundle build limit reached'},
        },
        'office_protocol': {
            '200': {'description': 'Success'},
            '401': {'description': 'Missing or invalid Office session token or JWT'},
            '403': {'description': 'Read-only Office session or policy denied'},
            '404': {'description': 'Office session or file not found'},
            '409': {'description': 'WOPI lock or source version conflict'},
        },
        'platform': {
            '200': {'description': 'Success'},
            '201': {'description': 'Created'},
            '400': {'description': 'Validation or malformed payload error'},
            '401': {'description': 'Missing or invalid Sig v2 HMAC/Ed25519 signature'},
            '403': {'description': 'Platform admin policy unconfigured or permission denied'},
            '404': {'description': 'Resource not found'},
            '409': {'description': 'Version CAS conflict, anti-lockout violation, or state transition conflict'},
            '410': {'description': 'Tenant archived'},
            '423': {'description': 'Tenant suspended'},
            '500': {'description': 'Internal error'},
        },
    }


def _build_component_schemas() -> Dict[str, Any]:
    return {
        'WorkOrderStepRequest': {
            'type': 'object',
            'properties': {
                'cross_tenant': {'type': 'boolean', 'default': False},
                'attempt_reuse_while_unknown': {'type': 'boolean', 'default': False},
            },
        },
        'UploadInitRequest': {
            'type': 'object',
            'required': ['filename', 'size_bytes', 'sha256', 'chunk_count'],
            'properties': {
                'filename': {'type': 'string', 'minLength': 1, 'maxLength': 128},
                'size_bytes': {'type': 'integer', 'minimum': 1, 'maximum': 16777216},
                'sha256': {'type': 'string', 'pattern': '^[0-9a-f]{64}$'},
                'chunk_count': {'type': 'integer', 'minimum': 1, 'maximum': 512},
            },
        },
        'UploadChunkRequest': {
            'type': 'object',
            'required': ['index', 'content_base64'],
            'properties': {
                'index': {'type': 'integer', 'minimum': 0, 'maximum': 511},
                'content_base64': {'type': 'string', 'contentEncoding': 'base64', 'maxLength': 43692},
            },
        },
        'ArtifactBundleRequest': {
            'type': 'object',
            'required': ['revision_ids'],
            'properties': {
                'revision_ids': {'type': 'array', 'minItems': 1, 'maxItems': 32, 'items': {'type': 'string'}},
                'bundle_name': {'type': 'string', 'maxLength': 64},
                'companion_text': {'type': 'string', 'maxLength': 65536},
                'companion_filename': {'type': 'string', 'maxLength': 64},
                'include_manifest': {'type': 'boolean', 'default': True},
            },
        },
        'SessionDocumentPutRequest': {
            'type': 'object',
            'description': (
                'Structured document upsert payload. Caller MUST supply `idempotency_key` in either '
                'this JSON body or the `X-Veronica-Idempotency-Key` header (and both must match if both are sent).'
            ),
            'required': ['document_type', 'expected_revision', 'payload'],
            'properties': {
                'document_type': {'type': 'string', 'maxLength': 48},
                'expected_revision': {'type': 'integer', 'minimum': 0},
                'idempotency_key': {'type': 'string', 'minLength': 8, 'maxLength': 128},
                'expected_branch_leaf_id': {'type': 'string', 'maxLength': 128},
                'payload': {'type': 'object'},
            },
        },
        'SessionActionCreateRequest': {
            'type': 'object',
            'description': (
                'Session action creation payload. Caller MUST supply `idempotency_key` in either '
                'this JSON body or the `X-Veronica-Idempotency-Key` header (and both must match if both are sent).'
            ),
            'required': ['action_type'],
            'properties': {
                'action_type': {'type': 'string', 'maxLength': 64},
                'idempotency_key': {'type': 'string', 'minLength': 8, 'maxLength': 128},
                'target_id': {'type': 'string', 'maxLength': 128},
                'doc_id': {'type': 'string', 'maxLength': 64},
                'expected_revision': {'type': 'integer', 'minimum': 0},
                'expected_branch_leaf_id': {'type': 'string', 'maxLength': 128},
                'requires_approval': {'type': 'boolean', 'default': False},
                'enforce_sod': {'type': 'boolean', 'default': False},
                'ttl_seconds': {'type': 'integer', 'minimum': 30, 'maximum': 3600},
                'payload': {'type': 'object'},
            },
        },
        'SessionActionDecisionRequest': {
            'type': 'object',
            'properties': {
                'reason': {'type': 'string', 'maxLength': 256},
            },
        },
        'SessionActionConsumeRequest': {
            'type': 'object',
            'properties': {
                'approval_token': {'type': 'string', 'maxLength': 128},
            },
        },
        'MediaHandoffCreateRequest': {
            'type': 'object',
            'required': ['revision_ids'],
            'properties': {
                'revision_ids': {'type': 'array', 'minItems': 1, 'maxItems': 18, 'items': {'type': 'string'}},
                'title': {'type': 'string', 'maxLength': 160},
                'plain_text': {'type': 'string', 'maxLength': 16384},
                'ttl_seconds': {'type': 'integer', 'minimum': 60, 'maximum': 1800},
                'action_approval': {
                    'type': 'object',
                    'properties': {
                        'action_id': {'type': 'string'},
                        'approval_token': {'type': 'string'},
                    },
                },
            },
        },
        'EmptyObjectRequest': {
            'type': 'object',
            'additionalProperties': True,
            'description': 'Optional JSON object body (empty object `{}` by default).',
        },
        'LlmMessage': {
            'type': 'object',
            'required': ['role', 'content'],
            'properties': {
                'role': {'type': 'string', 'enum': ['system', 'user', 'assistant', 'tool']},
                'content': {'type': 'string'},
                'tool_call_id': {'type': 'string'},
            },
        },
        'ToolDefinition': {
            'type': 'object',
            'required': ['name', 'description'],
            'properties': {
                'name': {'type': 'string'},
                'description': {'type': 'string'},
                'parameters': {'type': 'object'},
            },
        },
        'ModuleActionRequest': {
            'type': 'object',
            'properties': {
                'payload': {'type': 'object', 'description': 'Module input payload for `invoke` action.'},
            },
            'additionalProperties': True,
        },
        'IssueAgentGrantRequest': {
            'type': 'object',
            'required': ['grant_id', 'allowed_models', 'budget_token_limit'],
            'properties': {
                'grant_id': {'type': 'string'},
                'principal_id': {'type': 'string', 'description': 'Optional delegated principal (requires RBAC tenant_admin).'},
                'allowed_models': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1},
                'budget_token_limit': {'type': 'integer', 'minimum': 1},
                'max_tokens_per_call': {'type': 'integer', 'minimum': 1, 'default': 256},
            },
        },
        'AgentTurnRequest': {
            'type': 'object',
            'required': ['grant_id', 'work_order_id', 'model', 'messages'],
            'properties': {
                'grant_id': {'type': 'string'},
                'work_order_id': {'type': 'string'},
                'model': {'type': 'string'},
                'messages': {'type': 'array', 'items': {'$ref': '#/components/schemas/LlmMessage'}, 'minItems': 1},
                'max_tokens': {'type': 'integer', 'minimum': 1, 'maximum': 32768, 'default': 256},
                'temperature': {'type': 'number', 'minimum': 0.0, 'maximum': 2.0, 'default': 0.0},
            },
        },
        'AgentToolTurnRequest': {
            'type': 'object',
            'required': ['grant_id', 'work_order_id', 'model', 'messages', 'tools'],
            'properties': {
                'grant_id': {'type': 'string'},
                'work_order_id': {'type': 'string'},
                'model': {'type': 'string'},
                'messages': {'type': 'array', 'items': {'$ref': '#/components/schemas/LlmMessage'}, 'minItems': 1},
                'tools': {'type': 'array', 'items': {'$ref': '#/components/schemas/ToolDefinition'}, 'minItems': 1},
                'allowed_tools': {'type': 'array', 'items': {'type': 'string'}},
                'max_steps': {'type': 'integer', 'minimum': 1, 'maximum': 8, 'default': 4},
                'max_tokens': {'type': 'integer', 'minimum': 1, 'maximum': 32768, 'default': 256},
                'temperature': {'type': 'number', 'minimum': 0.0, 'maximum': 2.0, 'default': 0.0},
            },
        },
        'CreateAgentSessionRequest': {
            'type': 'object',
            'required': ['session_id', 'grant_id'],
            'properties': {
                'session_id': {'type': 'string'},
                'grant_id': {'type': 'string'},
                'system_prompt': {'type': 'string', 'default': ''},
            },
        },
        'DeleteAgentSessionRequest': {
            'type': 'object',
            'properties': {
                'reason': {'type': 'string', 'default': 'user-requested'},
            },
        },
        'AgentSessionTurnRequest': {
            'type': 'object',
            'required': ['work_order_id', 'model', 'message'],
            'properties': {
                'work_order_id': {'type': 'string'},
                'model': {'type': 'string'},
                'message': {'type': 'string'},
                'max_tokens': {'type': 'integer', 'minimum': 1, 'maximum': 32768, 'default': 256},
                'temperature': {'type': 'number', 'minimum': 0.0, 'maximum': 2.0, 'default': 0.0},
                'tools': {'type': 'array', 'items': {'$ref': '#/components/schemas/ToolDefinition'}},
                'allowed_tools': {'type': 'array', 'items': {'type': 'string'}},
                'max_steps': {'type': 'integer', 'minimum': 1, 'maximum': 64, 'default': 4},
                'stream': {'type': 'boolean', 'default': False},
                'run_id': {'type': 'string'},
                'enable_memory': {'type': 'boolean', 'default': False},
                'enable_external_mcp': {'type': 'boolean', 'default': False},
                'allowed_mcp_servers': {'type': 'array', 'items': {'type': 'string'}},
            },
        },
        'SaveLongTermMemoryRequest': {
            'type': 'object',
            'required': ['scope', 'memory_key', 'category', 'value'],
            'properties': {
                'scope': {'type': 'string', 'enum': ['principal', 'project']},
                'memory_key': {'type': 'string', 'minLength': 1, 'maxLength': 64, 'pattern': '^[a-z0-9][a-z0-9._:-]{0,63}$'},
                'category': {
                    'type': 'string',
                    'enum': ['preference', 'deliverable_standard', 'workspace_fact', 'terminology'],
                },
                'value': {'type': 'string', 'minLength': 1, 'maxLength': 1024},
                'project_id': {'type': 'string'},
                'tags': {'type': 'array', 'items': {'type': 'string'}, 'maxItems': 6},
            },
            'allOf': [
                {
                    'if': {'properties': {'scope': {'const': 'project'}}},
                    'then': {'required': ['project_id'], 'properties': {'project_id': {'type': 'string', 'minLength': 1}}},
                },
                {
                    'if': {'properties': {'scope': {'const': 'principal'}}},
                    'then': {'properties': {'project_id': {'type': 'string', 'maxLength': 0}}},
                },
            ],
        },
        'DeleteLongTermMemoryRequest': {
            'type': 'object',
            'properties': {
                'project_id': {'type': 'string', 'minLength': 1},
            },
        },
        'ErasePrincipalMemoriesRequest': {
            'type': 'object',
            'required': ['confirm_erase_all'],
            'properties': {
                'confirm_erase_all': {'type': 'boolean', 'const': True},
            },
        },
        'RegisterExternalMcpServerRequest': {
            'type': 'object',
            'required': ['server_id', 'endpoint_url'],
            'properties': {
                'server_id': {'type': 'string', 'minLength': 1, 'maxLength': 32, 'pattern': '^[a-z0-9][a-z0-9-]{0,31}$'},
                'endpoint_url': {'type': 'string', 'format': 'uri', 'pattern': '^https://'},
                'display_name': {'type': 'string', 'maxLength': 80},
                'require_read_only': {'type': 'boolean', 'default': True},
                'enabled': {'type': 'boolean', 'default': True},
                'timeout_seconds': {'type': 'number', 'minimum': 1.0, 'maximum': 60.0, 'default': 15.0},
                'allowed_tools': {'type': 'array', 'items': {'type': 'string'}, 'maxItems': 64},
                'denied_tools': {'type': 'array', 'items': {'type': 'string'}, 'maxItems': 64},
                'auth_header_name': {'type': 'string', 'default': 'Authorization'},
                'auth_token': {'type': 'string', 'writeOnly': True},
            },
        },
        'BranchAgentSessionRequest': {
            'type': 'object',
            'required': ['target_entry_id'],
            'properties': {
                'target_entry_id': {'oneOf': [{'type': 'string'}, {'type': 'null'}]},
                'expected_version': {'type': 'integer', 'minimum': 1},
            },
        },
        'ContextCompactRequest': {
            'type': 'object',
            'properties': {
                'model': {'type': 'string'},
                'force': {'type': 'boolean', 'default': False},
            },
            'additionalProperties': True,
        },
        'OpenAiChatCompletionsRequest': {
            'type': 'object',
            'required': ['model', 'messages'],
            'properties': {
                'model': {'type': 'string'},
                'messages': {'type': 'array', 'items': {'$ref': '#/components/schemas/LlmMessage'}, 'minItems': 1},
                'max_tokens': {'type': 'integer', 'minimum': 1, 'maximum': 32768},
                'max_completion_tokens': {'type': 'integer', 'minimum': 1, 'maximum': 32768},
                'temperature': {'type': 'number', 'minimum': 0.0, 'maximum': 2.0, 'default': 0.0},
                'stream': {'type': 'boolean', 'default': False},
                'tools': {'type': 'array', 'items': {'type': 'object'}},
            },
        },
        'OpenAiResponsesRequest': {
            'type': 'object',
            'required': ['model', 'input'],
            'properties': {
                'model': {'type': 'string'},
                'input': {'oneOf': [{'type': 'string'}, {'type': 'array', 'items': {'type': 'object'}}]},
                'instructions': {'type': 'string'},
                'max_output_tokens': {'type': 'integer', 'minimum': 1, 'maximum': 32768},
                'temperature': {'type': 'number', 'minimum': 0.0, 'maximum': 2.0, 'default': 0.0},
                'stream': {'type': 'boolean', 'default': False},
                'tools': {'type': 'array', 'items': {'type': 'object'}},
            },
        },
        'McpJsonRpcRequest': {
            'type': 'object',
            'required': ['jsonrpc', 'method'],
            'properties': {
                'jsonrpc': {'type': 'string', 'enum': ['2.0']},
                'id': {'oneOf': [{'type': 'string'}, {'type': 'integer'}, {'type': 'null'}]},
                'method': {'type': 'string'},
                'params': {'type': 'object'},
            },
        },
        'TenantQuota': {
            'type': 'object',
            'properties': {
                'max_active_streams': {'type': 'integer', 'minimum': 1},
                'max_concurrent_runs': {'type': 'integer', 'minimum': 1},
                'max_grants': {'type': 'integer', 'minimum': 1},
                'max_budget_tokens_per_day': {'type': 'integer', 'minimum': 1},
                'max_session_entries': {'type': 'integer', 'minimum': 1},
            },
        },
        'CreateTenantRequest': {
            'type': 'object',
            'required': ['tenant_id', 'display_name'],
            'properties': {
                'tenant_id': {'type': 'string'},
                'display_name': {'type': 'string'},
                'metadata': {'type': 'object'},
                'quota': {'$ref': '#/components/schemas/TenantQuota'},
            },
        },
        'TenantPatchRequest': {
            'type': 'object',
            'required': ['expected_version'],
            'properties': {
                'expected_version': {'type': 'integer', 'minimum': 1},
                'display_name': {'type': 'string'},
                'metadata': {'type': 'object'},
                'quota': {'$ref': '#/components/schemas/TenantQuota'},
                'reason': {'type': 'string'},
            },
        },
        'TenantLifecycleRequest': {
            'type': 'object',
            'required': ['expected_version', 'reason'],
            'properties': {
                'expected_version': {'type': 'integer', 'minimum': 1},
                'reason': {'type': 'string'},
            },
        },
        'RbacPolicyUpdateRequest': {
            'type': 'object',
            'required': ['expected_version', 'bindings', 'reason'],
            'properties': {
                'expected_version': {'type': 'integer', 'minimum': 0},
                'bindings': {
                    'type': 'object',
                    'additionalProperties': {'type': 'array', 'items': {'type': 'string'}},
                },
                'reason': {'type': 'string'},
            },
        },
        'TenantCapabilityEntitlementRequest': {
            'type': 'object',
            'properties': {
                'expected_version': {'type': 'integer', 'minimum': 0},
                'reason': {'type': 'string'},
            },
            'additionalProperties': True,
        },
        'GrantFreezeRequest': {
            'type': 'object',
            'required': ['frozen', 'reason'],
            'properties': {
                'frozen': {'type': 'boolean'},
                'reason': {'type': 'string'},
            },
        },
        'BudgetReconcileRequest': {
            'type': 'object',
            'required': [
                'grant_id', 'work_order_id', 'provider_id', 'model',
                'prompt_tokens', 'completion_tokens', 'total_tokens',
                'response_digest', 'entry_digest', 'execution_id', 'owner_epoch', 'reason',
            ],
            'properties': {
                'grant_id': {'type': 'string'},
                'work_order_id': {'type': 'string'},
                'provider_id': {'type': 'string'},
                'model': {'type': 'string'},
                'prompt_tokens': {'type': 'integer', 'minimum': 0},
                'completion_tokens': {'type': 'integer', 'minimum': 0},
                'total_tokens': {'type': 'integer', 'minimum': 0},
                'response_digest': {'type': 'string'},
                'entry_digest': {'type': 'string'},
                'execution_id': {'type': 'string'},
                'owner_epoch': {'type': 'integer', 'minimum': 1},
                'observed_usage': {'type': 'boolean', 'default': True},
                'reason': {'type': 'string'},
            },
        },
        'CreateModelProviderRequest': {
            'type': 'object',
            'required': ['provider_id', 'display_name', 'models'],
            'properties': {
                'provider_id': {'type': 'string'},
                'display_name': {'type': 'string'},
                'provider_kind': {'type': 'string', 'enum': ['openai_compat', 'stub'], 'default': 'openai_compat'},
                'base_url': {'type': 'string'},
                'api_key_env_var': {'type': 'string'},
                'models': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1},
                'tenant_scope': {'oneOf': [{'type': 'string'}, {'type': 'null'}]},
                'enabled': {'type': 'boolean', 'default': True},
                'timeout_seconds': {'type': 'number', 'minimum': 1.0, 'maximum': 300.0, 'default': 30.0},
            },
        },
        'UpdateModelProviderRequest': {
            'type': 'object',
            'required': ['expected_version'],
            'properties': {
                'expected_version': {'type': 'integer', 'minimum': 1},
                'display_name': {'type': 'string'},
                'base_url': {'type': 'string'},
                'api_key_env_var': {'type': 'string'},
                'models': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1},
                'enabled': {'type': 'boolean'},
                'timeout_seconds': {'type': 'number', 'minimum': 1.0, 'maximum': 300.0},
                'reason': {'type': 'string'},
            },
        },
        'ResetProviderCircuitRequest': {
            'type': 'object',
            'required': ['reason'],
            'properties': {
                'reason': {'type': 'string'},
            },
        },
        'TenantRoutingExplainRequest': {
            'type': 'object',
            'properties': {
                'grant_id': {'type': 'string'},
                'session_id': {'type': 'string'},
                'auto_route': {'type': 'boolean', 'default': False},
                'task_tag': {'type': 'string'},
                'model_role': {'type': 'string'},
                'model': {'type': 'string'},
                'has_tools': {'type': 'boolean', 'default': False},
                'execution_surface': {'type': 'string', 'enum': ['sync', 'sse', 'ws'], 'default': 'sync'},
                'input_modalities': {'type': 'array', 'items': {'type': 'string'}},
                'required_input_modalities': {'type': 'array', 'items': {'type': 'string'}},
                'required_output_modalities': {'type': 'array', 'items': {'type': 'string'}},
                'required_completion_mode': {'type': 'string'},
                'prompt_chars': {'type': 'integer', 'minimum': 0, 'default': 0},
                'selection_strategy': {'type': 'string', 'enum': ['priority', 'lowest_cost', 'lowest_latency', 'highest_capacity']},
                'required_tier': {'type': 'string'},
                'min_context_window': {'type': 'integer', 'minimum': 1},
                'max_cost_per_1k_tokens': {'type': 'number', 'minimum': 0.0},
                'max_latency_ms': {'type': 'integer', 'minimum': 1},
            },
        },
        'CreateModelRoleRequest': {
            'type': 'object',
            'required': [
                'role_id', 'display_name', 'default_input_modalities',
                'default_output_modalities', 'allowed_completion_modes', 'default_usage_dimension',
            ],
            'properties': {
                'role_id': {'type': 'string'},
                'display_name': {'type': 'string'},
                'description': {'type': 'string'},
                'default_input_modalities': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1},
                'default_output_modalities': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1},
                'allowed_completion_modes': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1},
                'default_usage_dimension': {'type': 'string'},
                'default_allow_tool_calls': {'type': 'boolean', 'default': True},
                'require_structured_output': {'type': 'boolean', 'default': False},
                'enabled': {'type': 'boolean', 'default': True},
                'metadata': {'type': 'object', 'additionalProperties': True},
            },
        },
        'UpdateModelRoleRequest': {
            'type': 'object',
            'required': ['expected_version'],
            'properties': {
                'expected_version': {'type': 'integer', 'minimum': 1},
                'display_name': {'type': 'string'},
                'description': {'type': 'string'},
                'default_input_modalities': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1},
                'default_output_modalities': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1},
                'allowed_completion_modes': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1},
                'default_usage_dimension': {'type': 'string'},
                'default_allow_tool_calls': {'type': 'boolean'},
                'require_structured_output': {'type': 'boolean'},
                'enabled': {'type': 'boolean'},
                'metadata': {'type': 'object', 'additionalProperties': True},
                'reason': {'type': 'string'},
            },
        },
        'CreateModelOfferingRequest': {
            'type': 'object',
            'required': ['offering_id', 'provider_id', 'model_id', 'display_name', 'model_role'],
            'properties': {
                'offering_id': {'type': 'string'},
                'provider_id': {'type': 'string'},
                'model_id': {'type': 'string'},
                'display_name': {'type': 'string'},
                'model_role': {'type': 'string'},
                'input_modalities': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1},
                'output_modalities': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1},
                'completion_mode': {'type': 'string'},
                'usage_dimension': {'type': 'string'},
                'context_window': {'type': 'integer', 'minimum': 1, 'default': 128000},
                'priority': {'type': 'integer', 'minimum': 0, 'default': 100},
                'allow_tool_calls': {'type': 'boolean'},
                'tier': {'type': 'string', 'default': 'balanced'},
                'cost_per_1k_tokens': {'type': 'number', 'minimum': 0.0, 'default': 0.0},
                'latency_ms_p50': {'type': 'integer', 'minimum': 0, 'default': 0},
                'tenant_scope': {'oneOf': [{'type': 'string'}, {'type': 'null'}]},
                'enabled': {'type': 'boolean', 'default': True},
                'metadata': {'type': 'object', 'additionalProperties': True},
            },
        },
        'UpdateModelOfferingRequest': {
            'type': 'object',
            'required': ['expected_version'],
            'properties': {
                'expected_version': {'type': 'integer', 'minimum': 1},
                'provider_id': {'type': 'string'},
                'model_id': {'type': 'string'},
                'display_name': {'type': 'string'},
                'model_role': {'type': 'string'},
                'input_modalities': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1},
                'output_modalities': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1},
                'completion_mode': {'type': 'string'},
                'usage_dimension': {'type': 'string'},
                'context_window': {'type': 'integer', 'minimum': 1},
                'priority': {'type': 'integer', 'minimum': 0},
                'allow_tool_calls': {'type': 'boolean'},
                'tier': {'type': 'string'},
                'cost_per_1k_tokens': {'type': 'number', 'minimum': 0.0},
                'latency_ms_p50': {'type': 'integer', 'minimum': 0},
                'enabled': {'type': 'boolean'},
                'metadata': {'type': 'object', 'additionalProperties': True},
                'reason': {'type': 'string'},
            },
        },
        'ResolveModelOfferingRequest': {
            'type': 'object',
            'required': ['tenant_id', 'model_role'],
            'properties': {
                'tenant_id': {'type': 'string'},
                'model_role': {'type': 'string'},
                'required_input_modalities': {'type': 'array', 'items': {'type': 'string'}},
                'required_output_modalities': {'type': 'array', 'items': {'type': 'string'}},
                'required_completion_mode': {'type': 'string'},
                'allowed_models': {'type': 'array', 'items': {'type': 'string'}},
                'explicit_model': {'type': 'string'},
                'selection_strategy': {'type': 'string', 'enum': ['priority', 'lowest_cost', 'lowest_latency', 'highest_capacity'], 'default': 'priority'},
                'required_tier': {'type': 'string'},
                'min_context_window': {'type': 'integer', 'minimum': 1},
                'max_cost_per_1k_tokens': {'type': 'number', 'minimum': 0.0},
                'max_latency_ms': {'type': 'integer', 'minimum': 0},
                'exclude_provider_ids': {'type': 'array', 'items': {'type': 'string'}},
                'use_circuit_breaker': {'type': 'boolean', 'default': False},
                'use_live_telemetry': {'type': 'boolean', 'default': False},
            },
        },
        'CreateRoutingRuleRequest': {
            'type': 'object',
            'required': ['rule_id', 'display_name', 'target_model_role'],
            'properties': {
                'rule_id': {'type': 'string'},
                'display_name': {'type': 'string'},
                'description': {'type': 'string'},
                'priority': {'type': 'integer', 'minimum': 0, 'default': 100},
                'tenant_scope': {'oneOf': [{'type': 'string'}, {'type': 'null'}]},
                'match': {'type': 'object', 'additionalProperties': True},
                'target_model_role': {'type': 'string'},
                'selection_strategy': {'type': 'string', 'enum': ['priority', 'lowest_cost', 'lowest_latency', 'highest_capacity'], 'default': 'priority'},
                'required_tier': {'type': 'string'},
                'min_context_window': {'type': 'integer', 'minimum': 1},
                'max_cost_per_1k_tokens': {'type': 'number', 'minimum': 0.0},
                'max_latency_ms': {'type': 'integer', 'minimum': 0},
                'required_input_modalities': {'type': 'array', 'items': {'type': 'string'}},
                'required_output_modalities': {'type': 'array', 'items': {'type': 'string'}},
                'enabled': {'type': 'boolean', 'default': True},
                'metadata': {'type': 'object', 'additionalProperties': True},
            },
        },
        'UpdateRoutingRuleRequest': {
            'type': 'object',
            'required': ['expected_version'],
            'properties': {
                'expected_version': {'type': 'integer', 'minimum': 1},
                'display_name': {'type': 'string'},
                'description': {'oneOf': [{'type': 'string'}, {'type': 'null'}]},
                'priority': {'type': 'integer', 'minimum': 0},
                'match': {'type': 'object', 'additionalProperties': True},
                'target_model_role': {'type': 'string'},
                'selection_strategy': {'type': 'string', 'enum': ['priority', 'lowest_cost', 'lowest_latency', 'highest_capacity']},
                'required_tier': {'oneOf': [{'type': 'string'}, {'type': 'null'}]},
                'min_context_window': {'oneOf': [{'type': 'integer', 'minimum': 1}, {'type': 'null'}]},
                'max_cost_per_1k_tokens': {'oneOf': [{'type': 'number', 'minimum': 0.0}, {'type': 'null'}]},
                'max_latency_ms': {'oneOf': [{'type': 'integer', 'minimum': 0}, {'type': 'null'}]},
                'required_input_modalities': {'type': 'array', 'items': {'type': 'string'}},
                'required_output_modalities': {'type': 'array', 'items': {'type': 'string'}},
                'enabled': {'type': 'boolean'},
                'metadata': {'type': 'object', 'additionalProperties': True},
                'reason': {'type': 'string'},
            },
        },
        'EvaluateRoutingRulesRequest': {
            'type': 'object',
            'required': ['tenant_id'],
            'properties': {
                'tenant_id': {'type': 'string'},
                'task_tag': {'type': 'string'},
                'has_tools': {'type': 'boolean', 'default': False},
                'input_modalities': {'type': 'array', 'items': {'type': 'string'}},
                'required_input_modalities': {'type': 'array', 'items': {'type': 'string'}},
                'required_output_modalities': {'type': 'array', 'items': {'type': 'string'}},
                'required_completion_mode': {'type': 'string'},
                'execution_surface': {'type': 'string', 'enum': ['sync', 'sse', 'ws']},
                'prompt_chars': {'type': 'integer', 'minimum': 0, 'default': 0},
                'allowed_models': {'type': 'array', 'items': {'type': 'string'}},
                'exclude_provider_ids': {'type': 'array', 'items': {'type': 'string'}},
                'use_circuit_breaker': {'type': 'boolean', 'default': False},
                'use_live_telemetry': {'type': 'boolean', 'default': False},
            },
        },
        # ── Newly exposed domain schemas (Applications, Capabilities, Sandbox, Computer, Projects, Preview, Shares, Annotations, Office, Storage) ──
        'UpsertApplicationRequest': {
            'type': 'object',
            'required': ['app_id', 'display_name'],
            'properties': {
                'app_id': {'type': 'string'},
                'display_name': {'type': 'string'},
                'expected_version': {'type': 'integer', 'minimum': 0},
            },
            'additionalProperties': True,
        },
        'TransitionStateRequest': {
            'type': 'object',
            'required': ['target_state'],
            'properties': {
                'target_state': {'type': 'string'},
                'expected_version': {'type': 'integer', 'minimum': 0},
                'reason': {'type': 'string'},
            },
            'additionalProperties': True,
        },
        'CapabilityDraftRequest': {
            'type': 'object',
            'properties': {
                'manifest': {'type': 'object', 'additionalProperties': True},
                'expected_version': {'type': 'integer', 'minimum': 0},
            },
            'additionalProperties': True,
        },
        'CapabilityLifecycleRequest': {
            'type': 'object',
            'properties': {
                'revision_id': {'type': 'string'},
                'expected_version': {'type': 'integer', 'minimum': 0},
                'reason': {'type': 'string'},
            },
            'additionalProperties': True,
        },
        'UpsertSandboxConnectionRequest': {
            'type': 'object',
            'required': ['connection_id', 'provider_kind'],
            'properties': {
                'connection_id': {'type': 'string'},
                'provider_kind': {'type': 'string'},
                'endpoint_url': {'type': 'string'},
                'expected_version': {'type': 'integer', 'minimum': 0},
            },
            'additionalProperties': True,
        },
        'SandboxInteractionPolicyRequest': {
            'type': 'object',
            'properties': {
                'preset': {'type': 'string'},
                'expected_version': {'type': 'integer', 'minimum': 0},
            },
            'additionalProperties': True,
        },
        'EnsureSandboxRequest': {
            'type': 'object',
            'properties': {
                'connection_id': {'type': 'string'},
                'capabilities': {'type': 'array', 'items': {'type': 'string'}},
            },
            'additionalProperties': True,
        },
        'SandboxExecRequest': {
            'type': 'object',
            'properties': {
                'command': {'type': 'string'},
                'code': {'type': 'string'},
                'timeout_seconds': {'type': 'number', 'minimum': 0.1},
            },
            'additionalProperties': True,
        },
        'SandboxWriteFileRequest': {
            'type': 'object',
            'required': ['path'],
            'properties': {
                'path': {'type': 'string'},
                'content': {'type': 'string'},
                'content_base64': {'type': 'string'},
            },
            'additionalProperties': True,
        },
        'SandboxGrantRequest': {
            'type': 'object',
            'properties': {
                'slot': {'type': 'string'},
                'access_mode': {'type': 'string'},
                'ttl_seconds': {'type': 'integer', 'minimum': 1},
            },
            'additionalProperties': True,
        },
        'ComputerFrameRequest': {
            'type': 'object',
            'properties': {
                'slot': {'type': 'string'},
                'surface': {'type': 'string'},
            },
            'additionalProperties': True,
        },
        'ComputerConnectionRequest': {
            'type': 'object',
            'properties': {
                'slot': {'type': 'string'},
                'mode': {'type': 'string', 'enum': ['view', 'control']},
                'protocol_profile': {'type': 'string'},
            },
            'additionalProperties': True,
        },
        'ComputerConnectionModeRequest': {
            'type': 'object',
            'required': ['mode'],
            'properties': {
                'mode': {'type': 'string', 'enum': ['view', 'control']},
                'takeover': {'type': 'boolean', 'default': False},
            },
            'additionalProperties': True,
        },
        'ComputerControlRequest': {
            'type': 'object',
            'properties': {
                'slot': {'type': 'string'},
                'takeover': {'type': 'boolean', 'default': False},
                'ttl_seconds': {'type': 'integer', 'minimum': 1},
            },
            'additionalProperties': True,
        },
        'ProjectCreateRequest': {
            'type': 'object',
            'required': ['name'],
            'properties': {
                'project_id': {'type': 'string'},
                'name': {'type': 'string'},
                'description': {'type': 'string'},
            },
            'additionalProperties': True,
        },
        'ProjectPatchRequest': {
            'type': 'object',
            'properties': {
                'name': {'type': 'string'},
                'description': {'type': 'string'},
                'expected_version': {'type': 'integer', 'minimum': 0},
            },
            'additionalProperties': True,
        },
        'ProjectSessionLinkRequest': {
            'type': 'object',
            'required': ['session_id'],
            'properties': {
                'session_id': {'type': 'string'},
            },
        },
        'PreviewPolicyRequest': {
            'type': 'object',
            'properties': {
                'app_id': {'type': 'string'},
                'policy': {'type': 'object', 'additionalProperties': True},
            },
            'additionalProperties': True,
        },
        'PreviewReconcileRequest': {
            'type': 'object',
            'properties': {
                'resolution': {'type': 'string'},
                'reason': {'type': 'string'},
            },
            'additionalProperties': True,
        },
        'OfficeEngineProbeRequest': {
            'type': 'object',
            'properties': {
                'engine_provider': {'type': 'string'},
                'endpoint_url': {'type': 'string'},
            },
            'additionalProperties': True,
        },
        'PreviewResolveRequest': {
            'type': 'object',
            'required': ['source'],
            'properties': {
                'source': {'type': 'object', 'additionalProperties': True},
                'app_id': {'type': 'string'},
            },
            'additionalProperties': True,
        },
        'OfficeSessionRequest': {
            'type': 'object',
            'properties': {
                'mode': {'type': 'string', 'enum': ['view', 'edit', 'present'], 'default': 'view'},
            },
            'additionalProperties': True,
        },
        'OfficePatchRequest': {
            'type': 'object',
            'required': ['operations', 'base_version_token', 'idempotency_key'],
            'properties': {
                'operations': {'type': 'array', 'items': {'type': 'object'}},
                'base_version_token': {'type': 'string'},
                'idempotency_key': {'type': 'string'},
                'save_mode': {'type': 'string', 'enum': ['in_place_overwrite', 'save_as_new_revision', 'save_as_copy']},
                'target_path': {'type': 'string'},
            },
            'additionalProperties': True,
        },
        'PreviewSearchRequest': {
            'type': 'object',
            'required': ['query'],
            'properties': {
                'query': {'type': 'string'},
                'case_sensitive': {'type': 'boolean', 'default': False},
                'max_matches': {'type': 'integer', 'minimum': 1},
            },
            'additionalProperties': True,
        },
        'PreviewEditRequest': {
            'type': 'object',
            'required': ['content', 'base_version_token', 'idempotency_key'],
            'properties': {
                'content': {'type': 'string'},
                'base_version_token': {'type': 'string'},
                'idempotency_key': {'type': 'string'},
                'save_mode': {'type': 'string', 'enum': ['in_place_overwrite', 'save_as_new_revision', 'save_as_copy']},
                'target_path': {'type': 'string'},
            },
            'additionalProperties': True,
        },
        'AnnotationCreateRequest': {
            'type': 'object',
            'required': ['anchor', 'body'],
            'properties': {
                'anchor': {'type': 'object', 'additionalProperties': True},
                'body': {'type': 'string'},
                'parent_id': {'type': 'string'},
            },
            'additionalProperties': True,
        },
        'AnnotationPatchRequest': {
            'type': 'object',
            'properties': {
                'body': {'type': 'string'},
                'resolved': {'type': 'boolean'},
                'expected_version': {'type': 'integer', 'minimum': 1},
            },
            'additionalProperties': True,
        },
        'ShareGrantCreateRequest': {
            'type': 'object',
            'required': ['session_id'],
            'properties': {
                'session_id': {'type': 'string'},
                'title': {'type': 'string'},
                'include_transcript': {'type': 'boolean', 'default': False},
                'allow_download': {'type': 'boolean', 'default': False},
                'passcode': {'type': 'string'},
                'expires_in_seconds': {'type': 'integer', 'minimum': 60},
                'items': {'type': 'array', 'items': {'type': 'object'}},
            },
            'additionalProperties': True,
        },
        'ShareUnlockRequest': {
            'type': 'object',
            'required': ['passcode'],
            'properties': {
                'passcode': {'type': 'string'},
            },
        },
        'StorageConnectionUpsertRequest': {
            'type': 'object',
            'required': ['connection_id', 'backend_kind', 'provider'],
            'properties': {
                'connection_id': {'type': 'string'},
                'backend_kind': {'type': 'string', 'enum': ['object_storage', 'cloud_fs']},
                'provider': {'type': 'string'},
                'endpoint_url': {'type': 'string'},
                'allowed_buckets': {'type': 'array', 'items': {'type': 'string'}},
                'allowed_prefixes': {'type': 'array', 'items': {'type': 'string'}},
            },
            'additionalProperties': True,
        },
        'OnlyOfficeCallbackRequest': {
            'type': 'object',
            'required': ['status'],
            'properties': {
                'status': {'type': 'integer'},
                'url': {'type': 'string'},
                'token': {'type': 'string'},
            },
            'additionalProperties': True,
        },
    }


def build_openapi_schema(routes: Sequence[RouteSpec] = TENANT_HTTP_ROUTES) -> Dict[str, Any]:
    """Build machine-readable OpenAPI 3.1.0 contract directly from the declarative route table (zero PII)."""
    profiles = _response_profiles()
    tenant_security = [{'VeronicaEd25519': []}, {'VeronicaHmacSha256': []}]
    platform_security = [{'PlatformVeronicaEd25519': []}, {'PlatformVeronicaHmacSha256': []}]
    caller_params = [
        {'$ref': '#/components/parameters/TenantHeader'},
        {'$ref': '#/components/parameters/PrincipalHeader'},
    ]
    platform_params = [
        {'$ref': '#/components/parameters/PlatformPrincipalHeader'},
        {'$ref': '#/components/parameters/VeronicaSigVersion'},
    ]

    paths: Dict[str, Dict[str, Any]] = {}
    for spec in routes:
        method_key = spec.method.lower()
        op: Dict[str, Any] = {
            'summary': spec.summary,
            'tags': [spec.tag],
            'responses': dict(profiles.get(spec.response_profile, profiles['tenant_auth'])),
        }
        if spec.auth_tier == 'tenant':
            op['security'] = tenant_security
            if spec.require_caller_headers:
                op['parameters'] = list(caller_params)
            if spec.delegated_router in ('session_action', 'handoff'):
                op.setdefault('parameters', []).append({'$ref': '#/components/parameters/VeronicaSigVersion'})
            if spec.path_template.endswith('/documents/{doc_id}') and spec.method == 'PUT':
                op.setdefault('parameters', []).extend([
                    {'$ref': '#/components/parameters/IdempotencyKeyHeader'},
                    {'$ref': '#/components/parameters/IfMatchHeader'},
                ])
            elif spec.path_template.endswith('/actions') and spec.method == 'POST':
                op.setdefault('parameters', []).append({'$ref': '#/components/parameters/IdempotencyKeyHeader'})
        elif spec.auth_tier == 'platform':
            op['security'] = platform_security
            op['parameters'] = list(platform_params)
        elif spec.auth_tier == 'public_handoff':
            op['security'] = tenant_security
            pub_params = [
                {'$ref': '#/components/parameters/VeronicaSigVersion'},
                {'$ref': '#/components/parameters/HandoffAccessHeader'},
            ]
            if spec.path_template.endswith('/media/{cap}/{filename}') and spec.method == 'GET':
                pub_params.append({'$ref': '#/components/parameters/RangeHeader'})
            op['parameters'] = pub_params
        if spec.query_params:
            op.setdefault('parameters', []).extend(dict(qp) for qp in spec.query_params)
        if spec.request_body_schema is not None:
            op['requestBody'] = _json_body(spec.request_body_schema, required=spec.request_body_required)
        if spec.streaming:
            op['x-veronica-streaming'] = True

        item = paths.setdefault(spec.path_template, {})
        pp = _path_params(spec.path_template)
        if pp and 'parameters' not in item:
            item['parameters'] = pp
        item[method_key] = op

    return {
        'openapi': '3.1.0',
        'info': {
            'title': 'Veronica Multi-Tenant Governed Platform API (Option A2 Prototype)',
            'version': '0.1.0-ap00',
            'description': (
                'Per-tenant physically isolated governed runtime covering 17-store WorkOrders, '
                'B08 Governed Modules, BP03/B08 dual-gated Agent LLM Tool-Calling, Sandbox & Computer Live Viewer, '
                'Projects, Unified Preview/Share/Annotations/Office/Storage, and Enterprise Control Plane.'
            ),
        },
        'x-veronica-maturity': _honest_maturity(),
        'components': {
            'securitySchemes': {
                'VeronicaEd25519': {
                    'type': 'apiKey',
                    'in': 'header',
                    'name': 'X-Veronica-Ed25519-Signature',
                    'description': 'Option A2 Ed25519 request signature with key_id rotation and timestamp/nonce replay guard.',
                },
                'VeronicaHmacSha256': {
                    'type': 'apiKey',
                    'in': 'header',
                    'name': 'X-Veronica-Signature',
                    'description': 'HMAC-SHA256 request signature with dual-secret overlap rotation and replay guard.',
                },
                'PlatformVeronicaEd25519': {
                    'type': 'apiKey',
                    'in': 'header',
                    'name': 'X-Veronica-Ed25519-Signature',
                    'description': 'Platform Control Plane Ed25519 signature (strictly requires X-Veronica-Sig-Version: 2).',
                },
                'PlatformVeronicaHmacSha256': {
                    'type': 'apiKey',
                    'in': 'header',
                    'name': 'X-Veronica-Signature',
                    'description': 'Platform Control Plane HMAC-SHA256 signature (strictly requires X-Veronica-Sig-Version: 2).',
                },
            },
            'parameters': {
                'TenantHeader': {
                    'name': 'X-Veronica-Tenant-Id',
                    'in': 'header',
                    'required': True,
                    'schema': {'type': 'string'},
                },
                'PrincipalHeader': {
                    'name': 'X-Veronica-Principal-Id',
                    'in': 'header',
                    'required': True,
                    'schema': {'type': 'string'},
                },
                'PlatformPrincipalHeader': {
                    'name': 'X-Veronica-Principal-Id',
                    'in': 'header',
                    'required': True,
                    'schema': {'type': 'string'},
                },
                'VeronicaSigVersion': {
                    'name': 'X-Veronica-Sig-Version',
                    'in': 'header',
                    'required': True,
                    'schema': {'type': 'string', 'enum': ['2']},
                },
                'IdempotencyKeyHeader': {
                    'name': 'X-Veronica-Idempotency-Key',
                    'in': 'header',
                    'required': False,
                    'schema': {'type': 'string', 'minLength': 8, 'maxLength': 128},
                },
                'IfMatchHeader': {
                    'name': 'If-Match',
                    'in': 'header',
                    'required': False,
                    'schema': {'type': 'string', 'pattern': '^"(?:0|[1-9][0-9]{0,18}|sha256:[0-9a-f]{64})"$'},
                },
                'HandoffAccessHeader': {
                    'name': 'X-Veronica-Handoff-Access',
                    'in': 'header',
                    'required': True,
                    'schema': {'type': 'string', 'enum': ['public']},
                },
                'RangeHeader': {
                    'name': 'Range',
                    'in': 'header',
                    'required': False,
                    'schema': {'type': 'string', 'example': 'bytes=0-1023'},
                },
            },
            'schemas': _build_component_schemas(),
        },
        'paths': paths,
    }


__all__ = ('build_openapi_schema',)
