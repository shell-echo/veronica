"""Deferred Tool Loading & Deterministic On-Demand Tool Discovery (`tool_search`).

Prevents prompt-token explosion when tenants attach external MCP servers or large governed
module catalogs. Pre-authorized deferred tools stay outside the LLM's upfront `tools` schema
list until matched via `tool_search`, keeping initial prompt overhead minimal.

Security Invariant:
  - `DeferredToolCatalog` NEVER grants authorization: only tools that have ALREADY passed
    tenant RBAC, capability policy, B08 admission, and MCP read-only/allowlist gates may be
    registered into a turn's catalog.
  - Activating a tool via `tool_search` only adds its schema to the active turn's `tools`
    window (capped at `MAX_ACTIVATED_DEFERRED_TOOLS = 12`); execution STILL re-verifies live
    authorization at dispatch time.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import re
import threading
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from veronica.adapters.llm_wire_core import LlmToolDefinition


MAX_DEFERRED_CATALOG_TOOLS = 256
MAX_ACTIVATED_DEFERRED_TOOLS = 12
MAX_TOOL_SEARCH_RESULTS = 8
MAX_TOOL_SEARCH_QUERY_CHARS = 200

_TOKEN_RE = re.compile(r'[a-z0-9]+', re.ASCII)


TOOL_SEARCH_DEFINITION = LlmToolDefinition(
    name='tool_search',
    description=(
        'Search and load pre-authorized deferred tools (sandbox browser/capabilities, external MCP, or governed modules) '
        'by keyword or namespace so their schemas become callable on the next step.'
    ),
    parameters_json=json.dumps(
        {
            'type': 'object',
            'additionalProperties': False,
            'required': ['query'],
            'properties': {
                'query': {
                    'type': 'string',
                    'minLength': 1,
                    'maxLength': MAX_TOOL_SEARCH_QUERY_CHARS,
                    'description': 'Keywords for needed tool, capability, or namespace (e.g. "browser", "capability").',
                },
                'namespace': {'type': 'string', 'maxLength': 64},
                'limit': {'type': 'integer', 'minimum': 1, 'maximum': MAX_TOOL_SEARCH_RESULTS},
            },
        },
        separators=(',', ':'),
    ),
)


@dataclass(frozen=True)
class DeferredToolEntry:
    """Single pre-authorized deferred tool registered in a turn's `DeferredToolCatalog`."""

    definition: LlmToolDefinition
    namespace: str
    read_only: bool = True
    server_id: str = ''
    remote_name: str = ''
    registration_generation: int = 0
    executor: Optional[Callable[[str, dict], dict]] = None
    schema_keywords: Tuple[str, ...] = ()


def _extract_schema_keywords(parameters_json: str) -> Tuple[str, ...]:
    try:
        obj = json.loads(parameters_json)
    except Exception:
        return ()
    if not isinstance(obj, dict):
        return ()
    props = obj.get('properties')
    if not isinstance(props, dict):
        return ()
    keys: List[str] = []
    for k in list(props.keys())[:32]:
        if isinstance(k, str):
            keys.extend(_TOKEN_RE.findall(k.lower()))
    return tuple(dict.fromkeys(keys))


def _tokenize(text: str) -> List[str]:
    return _TOKEN_RE.findall(text.lower())


class DeferredToolCatalog:
    """Thread-safe per-turn deferred tool registry with bounded deterministic activation."""

    def __init__(
        self,
        entries: Sequence[DeferredToolEntry] = (),
        *,
        max_activated: int = MAX_ACTIVATED_DEFERRED_TOOLS,
    ) -> None:
        self._lock = threading.RLock()
        self._max_activated = max(1, min(int(max_activated), MAX_ACTIVATED_DEFERRED_TOOLS))
        self._entries: Dict[str, DeferredToolEntry] = {}
        self._activated_order: List[str] = []
        self._activated_set: set[str] = set()
        for entry in list(entries)[:MAX_DEFERRED_CATALOG_TOOLS]:
            name = entry.definition.name
            if not name or name == 'tool_search' or name in self._entries:
                continue
            kw = entry.schema_keywords or _extract_schema_keywords(entry.definition.parameters_json)
            self._entries[name] = DeferredToolEntry(
                definition=entry.definition,
                namespace=entry.namespace,
                read_only=bool(entry.read_only),
                server_id=str(entry.server_id or ''),
                remote_name=str(entry.remote_name or ''),
                registration_generation=int(entry.registration_generation or 0),
                executor=entry.executor,
                schema_keywords=kw,
            )

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)

    def has_tools(self) -> bool:
        with self._lock:
            return bool(self._entries)

    def namespaces(self) -> Tuple[str, ...]:
        with self._lock:
            return tuple(sorted({e.namespace for e in self._entries.values() if e.namespace}))

    def is_known(self, tool_name: str) -> bool:
        with self._lock:
            return tool_name in self._entries

    def is_activated(self, tool_name: str) -> bool:
        with self._lock:
            return tool_name in self._activated_set

    def is_read_only(self, tool_name: str) -> bool:
        with self._lock:
            entry = self._entries.get(tool_name)
            return bool(entry.read_only) if entry is not None else False

    def get_entry(self, tool_name: str) -> Optional[DeferredToolEntry]:
        with self._lock:
            return self._entries.get(tool_name)

    def active_definitions(self) -> Tuple[LlmToolDefinition, ...]:
        with self._lock:
            return tuple(self._entries[n].definition for n in self._activated_order if n in self._entries)

    def active_names(self) -> frozenset[str]:
        with self._lock:
            return frozenset(self._activated_set)

    def activate_explicit(self, tool_names: Iterable[str]) -> Tuple[LlmToolDefinition, ...]:
        """Pre-activate explicitly allowlisted deferred tools up to the per-turn ceiling."""
        activated: List[LlmToolDefinition] = []
        with self._lock:
            for name in tool_names:
                if name not in self._entries:
                    continue
                if name not in self._activated_set:
                    if len(self._activated_order) >= self._max_activated:
                        break
                    self._activated_order.append(name)
                    self._activated_set.add(name)
                activated.append(self._entries[name].definition)
        return tuple(activated)

    def summary_hint(self) -> str:
        with self._lock:
            total = len(self._entries)
            if total == 0:
                return ''
            ns_list = sorted({e.namespace for e in self._entries.values() if e.namespace})[:12]
        ns_str = ', '.join(ns_list) if ns_list else 'extensions'
        return (
            f'Deferred tool catalog: {total} additional pre-authorized tool(s) available across '
            f'[{ns_str}]. Call tool_search(query=...) to inspect and load matching tools on demand.'
        )

    def search_and_activate(
        self,
        query: str,
        *,
        namespace: str = '',
        limit: int = 5,
    ) -> Dict[str, Any]:
        if not isinstance(query, str) or not query.strip():
            raise ValueError('tool-search-invalid-query')
        q_clean = query.strip()[:MAX_TOOL_SEARCH_QUERY_CHARS]
        if namespace is not None and not isinstance(namespace, str):
            raise ValueError('tool-search-invalid-namespace')
        ns_filter = (namespace or '').strip().lower()
        if type(limit) is not int or limit < 1 or limit > MAX_TOOL_SEARCH_RESULTS:
            raise ValueError('tool-search-invalid-limit')

        q_tokens = _tokenize(q_clean)
        q_lower = q_clean.lower()

        scored: List[Tuple[int, str, DeferredToolEntry]] = []
        with self._lock:
            for name, entry in self._entries.items():
                if ns_filter and entry.namespace.lower() != ns_filter:
                    continue
                name_low = name.lower()
                ns_low = entry.namespace.lower()
                desc_low = entry.definition.description.lower()
                score = 0
                if q_lower == name_low:
                    score += 100
                elif q_lower in name_low:
                    score += 40
                if q_lower in desc_low:
                    score += 20
                if q_lower in ns_low:
                    score += 15
                name_toks = set(_tokenize(name_low))
                desc_toks = set(_tokenize(desc_low))
                schema_toks = set(entry.schema_keywords)
                for tok in q_tokens:
                    if tok in name_toks:
                        score += 18
                    elif any(tok in nt for nt in name_toks):
                        score += 10
                    if tok == ns_low:
                        score += 12
                    if tok in desc_toks:
                        score += 8
                    if tok in schema_toks:
                        score += 6
                # Wildcard query '*' lists top tools alphabetically within namespace.
                if q_clean == '*':
                    score = max(score, 1)
                if score > 0:
                    scored.append((score, name, entry))

            scored.sort(key=lambda item: (-item[0], item[1]))
            top = scored[:limit]
            matches: List[Dict[str, Any]] = []
            activation_capped = False
            for score, name, entry in top:
                already_active = name in self._activated_set
                newly_activated = False
                if not already_active:
                    if len(self._activated_order) < self._max_activated:
                        self._activated_order.append(name)
                        self._activated_set.add(name)
                        newly_activated = True
                    else:
                        activation_capped = True
                matches.append({
                    'name': name,
                    'namespace': entry.namespace,
                    'description': entry.definition.description[:200],
                    'read_only': entry.read_only,
                    'activated': already_active or newly_activated,
                    'score': score,
                })
            active_count = len(self._activated_order)
            total_deferred = len(self._entries)

        return {
            'ok': True,
            'query': q_clean,
            'matches': matches,
            'matched_count': len(matches),
            'active_deferred_count': active_count,
            'max_activated_deferred': self._max_activated,
            'total_deferred_catalog': total_deferred,
            'activation_capped': activation_capped,
        }
