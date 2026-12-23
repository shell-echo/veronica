"""Opt-in policy-scoped search and fetch. Source records are returned as tool data only."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from threading import BoundedSemaphore
import time
from typing import Protocol
from uuid import uuid4

from .web_fetch_boundary import fetch, public_target


class SearchProvider(Protocol):
    def search(self, query: str, *, network_policy_ref: str, limit: int, timeout: float) -> list[dict]: ...


class PublicResearch:
    def __init__(self, transport, search: SearchProvider | None = None):
        self.transport = transport
        self.search = search
        self.slots = BoundedSemaphore(4)

    def run(self, name, args, policy):
        if not policy or not self.slots.acquire(blocking=False):
            raise PermissionError('web-egress-unavailable')
        deadline = time.monotonic() + 12

        def remaining():
            left = deadline - time.monotonic()
            if left <= 0:
                raise TimeoutError
            return left

        def source(url, title, text):
            if not isinstance(title, str) or not isinstance(text, str) or not text.strip():
                raise ValueError('invalid-source')
            return dict(source_id='src_' + uuid4().hex[:20], title=title[:160] or url, url=url,
                        retrieved_at=datetime.now(timezone.utc).isoformat(), content_digest=sha256(text.encode()).hexdigest())

        try:
            result = dict(ok=True, trust='untrusted_external_data', sources=[])
            if name == 'web_fetch' and set(args) == {'url'}:
                url, title, text = fetch(self.transport, args['url'], policy, remaining)
                result['sources'].append(source(url, title, text))
                result.update(text=text[:4000], source_truncated=len(text) > 4000)
            elif name == 'web_search' and self.search and set(args) == {'query'}:
                query = args['query']
                if not isinstance(query, str) or not 1 <= len(query.strip()) <= 512:
                    raise ValueError('invalid-search-query')
                hits = self.search.search(query, network_policy_ref=policy, limit=5, timeout=remaining())
                if not isinstance(hits, list) or len(hits) > 5:
                    raise ValueError('invalid-search-response')
                for hit in hits:
                    url, _ = public_target(hit['url'], self.transport, policy, remaining)
                    item = source(url, hit['title'], hit['snippet'])
                    item['snippet'] = hit['snippet'][:350]
                    result['sources'].append(item)
            else:
                raise ValueError('invalid-research-request')
            while len(json.dumps(result, ensure_ascii=False)) > 7300:
                if len(result['sources']) <= 1:
                    raise ValueError('oversized-source')
                result['sources'].pop()
                result['source_truncated'] = True
            remaining()
            return result
        except Exception:
            return dict(ok=False, error='web-request-rejected')
        finally:
            self.slots.release()
