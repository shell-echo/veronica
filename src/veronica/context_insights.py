"""Branch-scoped context projections. Never copy message text into diagnostics."""
from __future__ import annotations

from collections import Counter
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import datetime, timezone
import threading
from time import monotonic

from veronica.context_compaction import estimate_message_tokens, _is_already_micro_compacted


def branch_view(state, rows):
    """An anchor describes what was folded. The leaf describes who may see the result."""
    state = state or {}
    ids = {r['entry_id'] for r in rows if r.get('entry_id')}
    checkpoints = state.get('checkpoints', [])
    active = next((c for c in reversed(checkpoints)
                   if c.get('anchor_entry_id') in ids and c.get('scope_leaf') in ids), None)
    return (None if active and active.get('cleared') else active), [r for r in state.get('records', []) if r.get('leaf') in ids]


def merge_state(state, checkpoint, leaf, events, usage=None, elapsed_ms=None):
    state = state or {}
    checkpoints = state.get('checkpoints', [])
    if checkpoint:
        checkpoints = [*checkpoints, dict(checkpoint, scope_leaf=leaf)]
    records = state.get('records', [])
    if events or usage:
        record = dict(leaf=leaf, events=events, usage=usage)
        if elapsed_ms is not None:
            record['elapsed_ms'] = elapsed_ms
        records = [*records, record]
    return dict(checkpoints=checkpoints[-12:], records=records[-40:],
                generation=state.get('generation', 0) + int(bool(checkpoint)))


@dataclass
class TurnUsage:
    """One snapshot per completed model call, including synchronous nested calls."""
    calls: dict = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False, compare=False)

    def add(self, turn_id, usage):
        with self._lock:
            self.calls[turn_id] = (usage.prompt_tokens, usage.completion_tokens, usage.total_tokens)

    def snapshot(self):
        with self._lock:
            vals = list(self.calls.values())
        return dict(calls=len(vals), input=sum(v[0] for v in vals),
                    output=sum(v[1] for v in vals), total=sum(v[2] for v in vals))


# Bound only inside synchronous call frames. Never hold this across an SSE yield.
nested_usage: ContextVar[TurnUsage | None] = ContextVar('nested_usage', default=None)


def measured(usage, fn, *args, **kwargs):
    token = nested_usage.set(usage)
    try:
        return fn(*args, **kwargs)
    finally:
        nested_usage.reset(token)


@dataclass(frozen=True)
class Source:
    # Integers are indices into this turn's pending CAS append, never public IDs.
    entry: str | int | None
    summary: bool = False
    tokens: int = 0


@dataclass
class Trace:
    sources: list[list[Source]]
    events: list = field(default_factory=list)
    anchor: str | int | None = None
    started: float = field(default_factory=monotonic, init=False, compare=False)

    @classmethod
    def for_rows(cls, rows, system, checkpoint):
        sources = [[]] if system else []
        for row in rows:
            if row.get('_is_checkpoint'):
                sources.append([Source(checkpoint['anchor_entry_id'], True)])
            else:
                sources.append([Source(row.get('entry_id'))])
        return cls(sources)

    def pending(self, history, entry_index):
        # Warnings, recovery notes and wrap-up instructions have no durable entry.
        while len(self.sources) < len(history):
            self.sources.append([])
        self.sources[len(history)-1] = [Source(entry_index)]

    def summary_budget(self, history):
        for group, msg in zip(self.sources, history):
            for src in group:
                if src.summary:
                    return dict(summary_message=msg, summary_tokens=src.tokens or None)
        return {}

    def record(self, before, outcome, trigger):
        """Track original identities through successive many-to-one folds."""
        if not outcome.compacted:
            return None
        end = outcome.anchor_index + 1
        start = end - outcome.compacted_messages
        after = outcome.history
        indices = outcome.projected_indices
        sizes = Counter(indices)
        counts = dict(retained=0, summarized=0, reduced=0, truncated=0)
        items = []
        projected = [[] for _ in after]
        for i, message in enumerate(before):
            group = self.sources[i] if i < len(self.sources) else []
            if start <= i < end:
                action, current = 'summarized', None
                for src in group:
                    if src.entry is not None:
                        self.anchor = src.entry
            else:
                j = i if i < end or not end else i - (end - start) + 1
                j = indices[j] if indices else j
                current = after[j]
                projected[j].extend(Source(src.entry, src.summary, src.tokens or estimate_message_tokens(message))
                                    for src in group)
                if current == message or (sizes[j] > 1 and j not in outcome.clipped_indices):
                    counts['retained'] += 1
                    continue
                action = 'reduced' if message.role == 'tool' and _is_already_micro_compacted(current.content) else 'truncated'
            counts[action] += 1
            if len(items) < 96:
                refs = [src.entry for src in group if not src.summary and src.entry is not None]
                items.append(dict(role='summary' if group and all(src.summary for src in group) else message.role,
                                  entry_id=refs[0] if refs else None, entries=refs,
                                  action=action, before=estimate_message_tokens(message),
                                  after=estimate_message_tokens(current) if current else None))
        if end:
            target = projected[indices[start]]
            pos = sum(len(group) for group, j in zip(self.sources[:start], indices) if j == indices[start])
            target.insert(pos, Source(self.anchor, True, outcome.summary_tokens))
        self.sources = projected
        event = dict(created_at=datetime.now(timezone.utc).isoformat(), tier=outcome.tier, mode=outcome.mode, trigger=trigger,
                     before=outcome.tokens_before, after=outcome.tokens_after,
                     counts=counts, items=items, pruned=outcome.pruned_tool_outputs,
                     summary_tokens=outcome.summary_tokens or None)
        self.events.append(event)
        return self.resolve(event, [])

    @staticmethod
    def resolve(event, ids):
        items = []
        for item in event['items']:
            refs = [ids[x] if isinstance(x, int) else x for x in item['entries']
                    if isinstance(x, str) or x < len(ids)]
            items.append(dict(item, entries=refs, entry_id=refs[0] if refs else None))
        return dict(event, items=items)

    def commit(self, saver, rec, cas, usage):
        if not saver or not cas.get('active_leaf_id'):
            return
        ids = cas.get('appended_entry_ids') or []
        anchor = self.anchor
        if isinstance(anchor, int):
            anchor = ids[anchor] if anchor < len(ids) else None
        saver(dict(rec, anchor_entry_id=anchor, scope_leaf=cas['active_leaf_id'],
                   elapsed_ms=round((monotonic() - self.started) * 1000),
                   events=[self.resolve(ev, ids) for ev in self.events], usage=usage))
