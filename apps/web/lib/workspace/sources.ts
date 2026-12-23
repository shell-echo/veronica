export interface Source {
  source_id: string;
  url: string;
  title: string;
  retrieved_at: string;
  content_digest: string;
}

type Message = {
  role: string; content: string; tool_call_id?: string;
  tool_calls?: Array<{name?: string; call_id?: string}>;
};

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
      const result = JSON.parse(msg.content);
      if (result?.ok !== true || result.trust !== 'untrusted_external_data' || !Array.isArray(result.sources)) continue;
      for (const row of result.sources) {
        if (!/^src_[a-f0-9]{20}$/.test(row.source_id) || !/^[a-f0-9]{64}$/.test(row.content_digest)) continue;
        const url = new URL(row.url);
        if (!['https:', 'http:'].includes(url.protocol) || url.username || url.password) continue;
        sources.set(row.source_id, row);
      }
    } catch { /* A partial tool result carries no new authority. */ }
  }
  return sources;
}
