export type Usage = { calls: number; input: number; output: number; total: number };
export type Insight = {
  created_at?: string; tier: string; mode: string; trigger: 'manual' | 'automatic' | 'overflow';
  before: number; after: number; pruned: number;
  counts: { retained: number; summarized: number; reduced: number; truncated: number };
  items: { role: string; entry_id: string | null; entries?: string[]; action: 'summarized' | 'reduced' | 'truncated';
    before: number; after: number | null }[];
};
export type ContextRecord = { leaf: string; elapsed_ms?: number; events: Insight[]; usage?: Usage | null };
export type LiveUsage = {
  session: string; leaf?: string; origin: string | null; settled: Usage; pending: number | null; outputUnits: number;
  status: 'running' | 'interrupted' | 'complete'; events: Insight[];
};

export function startUsage(session: string, origin: string | null = null): LiveUsage {
  return { session, origin, settled: { calls: 0, input: 0, output: 0, total: 0 },
    pending: null, outputUnits: 0, status: 'running', events: [] };
}

function validUsage(value: unknown): value is Usage {
  if (!value || typeof value !== 'object') return false;
  const u = value as Usage;
  return [u.calls, u.input, u.output, u.total].every(n => Number.isSafeInteger(n) && n >= 0)
    && u.total >= u.input + u.output;
}

// Snapshot totals replace previous totals. A repeated turn_end or agent_end cannot double-charge.
export function advanceUsage(prev: LiveUsage, event: string, payload: Record<string, unknown>): LiveUsage {
  if (prev.status !== 'running') return prev;
  if (event === 'agent_start' && payload.session_id === prev.session &&
      (typeof payload.origin_leaf === 'string' || payload.origin_leaf === null)) {
    return { ...prev, origin: payload.origin_leaf };
  }
  const reported = payload.turn_usage;
  const settled = validUsage(reported) && reported.calls >= prev.settled.calls ? reported : prev.settled;
  if (event === 'turn_start') {
    const input = payload.estimated_input;
    return { ...prev, settled, pending: typeof input === 'number' && Number.isSafeInteger(input) && input >= 0 ? input : null, outputUnits: 0 };
  }
  if (event === 'text_delta') {
    const delta = payload.delta ?? payload.text;
    if (typeof delta !== 'string') return prev;
    let outputUnits = prev.outputUnits;
    for (const char of delta) outputUnits += /[\u3000-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af\uff00-\uffef]/u.test(char) ? 207 : 50;
    return { ...prev, outputUnits };
  }
  if (event === 'context_compacted' && payload.insight) {
    return { ...prev, settled, pending: null, outputUnits: 0, events: [...prev.events, payload.insight as Insight] };
  }
  if (event === 'error' || event === 'cancelled') return { ...prev, settled, pending: null, outputUnits: 0, status: 'interrupted' };
  if (event === 'turn_end' || event === 'agent_end') return {
    ...prev, settled, leaf: (payload.session as {active_leaf_id?:string} | undefined)?.active_leaf_id,
    pending: null, outputUnits: 0, status: event === 'agent_end' ? 'complete' : 'running',
  };
  return settled === prev.settled ? prev : { ...prev, settled };
}

export function formatTokenCount(n: number) {
  return n < 10_000 ? n.toLocaleString('en-US') : (n / 1000).toFixed(1) + 'K';
}

export function usageDisplay(live: LiveUsage) {
  const { settled, pending, outputUnits } = live;
  const estimated = pending !== null || outputUnits > 0;
  const input = settled.input + (pending ?? 0);
  const output = settled.output + Math.ceil(outputUnits / 180);
  return { estimated, input, output, total: settled.total + input - settled.input + output - settled.output };
}

export function reconcileTurn(live: LiveUsage | null, leaf: string | null) {
  if (!live || live.status === 'running') return live;
  const expected = live.status === 'interrupted' ? live.origin : live.leaf;
  return expected === leaf ? live : null;
}
