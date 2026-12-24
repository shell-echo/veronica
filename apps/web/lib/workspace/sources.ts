export interface Source {
  source_id: string;
  url: string;
  title: string;
  snippet?: string;
  retrieved_at: string;
  content_digest: string;
}

type Message = {
  role: string; content: string; tool_call_id?: string;
  tool_calls?: Array<{name?: string; call_id?: string}>;
};

export function webSources(payload: unknown): Source[] {
  const result = payload as Record<string, unknown> | null;
  if (result?.ok !== true || result.trust !== 'untrusted_external_data' || !Array.isArray(result.sources)) return [];
  const sources = new Map<string, Source>();
  for (const row of result.sources) {
    if (!row || typeof row.source_id !== 'string' || typeof row.content_digest !== 'string' ||
        typeof row.url !== 'string' || !/^src_[a-f0-9]{20}$/.test(row.source_id) ||
        !/^[a-f0-9]{64}$/.test(row.content_digest)) continue;
    const url = URL.parse(row.url);
    if (!url || !['https:', 'http:'].includes(url.protocol) || url.username || url.password) continue;
    sources.set(row.source_id, {
      source_id: row.source_id, content_digest: row.content_digest, url: url.href,
      title: typeof row.title === 'string' && row.title.trim() ? row.title.slice(0, 160) : url.hostname,
      retrieved_at: typeof row.retrieved_at === 'string' ? row.retrieved_at : '',
      snippet: typeof row.snippet === 'string' ? row.snippet.slice(0, 350) : undefined,
    });
  }
  return [...sources.values()];
}

export function sourceIndex(messages: Message[]) {
  const sources = new Map<string, Source>();
  const calls = new Set<string>();
  for (const msg of messages) {
    if (msg.role === 'assistant' || msg.role === 'user') calls.clear();
    if (msg.role === 'assistant') for (const call of msg.tool_calls ?? []) {
      if (call.call_id && (call.name === 'web_search' || call.name === 'web_fetch')) calls.add(call.call_id);
    }
    if (msg.role !== 'tool' || !msg.tool_call_id || !calls.delete(msg.tool_call_id)) continue;
    try {
      for (const row of webSources(JSON.parse(msg.content))) sources.set(row.source_id, row);
    } catch { /* A partial tool result carries no new authority. */ }
  }
  return sources;
}
