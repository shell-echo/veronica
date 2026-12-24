// Only structured tool events can represent execution. Never interpret model text as a call.
const marker = /<\/?[｜|]{2}DSML[｜|]{2}\s*(?:(?:function_|tool_)?calls|invoke|parameter)(?=[\s>]|$)/i;
const tagNames = ['calls', 'tool_calls', 'function_calls', 'invoke', 'parameter'];

function unfinishedTag(line: string, streaming: boolean) {
  const index = line.lastIndexOf('<');
  if (index < 0) return -1;
  const tail = line.slice(index).replaceAll('｜', '|').replace(/^<\//, '<').toLowerCase();
  const prefix = '<||dsml||';
  if (streaming && prefix.startsWith(tail)) return index;
  if (!tail.startsWith(prefix)) return -1;
  const name = tail.slice(prefix.length).trimStart();
  return tagNames.some(tag => tag.startsWith(name)) ? index : -1;
}

/** Keep ordinary prose and literal Markdown examples. Hold a possible split tag during SSE. */
export function assistantOutput(text: string, streaming = false) {
  if (!text.includes('<')) return { text, invalid: false };
  if (!/[｜|]{2}DSML/i.test(text)) {
    const pending = streaming ? unfinishedTag(text, true) : -1;
    return { text: pending < 0 ? text : text.slice(0, pending), invalid: false };
  }
  const candidate = text.trimEnd();
  let fence = '';
  let offset = 0;
  for (const line of candidate.split('\n')) {
    const delimiter = /^ {0,3}(`{3,}|~{3,})/.exec(line)?.[1];
    if (fence) {
      if (delimiter?.startsWith(fence) && line.trim() === delimiter) fence = '';
    } else if (delimiter) {
      fence = delimiter;
    } else {
      const prose = line.replace(/(`+)[^`\n]*?\1/g, match => ' '.repeat(match.length));
      const start = prose.search(marker);
      if (start < 0 && offset + line.length === candidate.length) {
        const pending = unfinishedTag(prose, streaming);
        if (pending >= 0) return { text: text.slice(0, offset + pending).trimEnd(), invalid: !streaming };
      }
      if (start !== -1) {
        // A malformed or truncated call can contain arbitrary arguments. Do not show the tail.
        return { text: text.slice(0, offset + start).trimEnd(), invalid: true };
      }
    }
    offset += line.length + 1;
  }
  return { text, invalid: false };
}

export function presentMessage<T extends { role: string; content?: string }>(message: T, notice: string): T {
  if (message.role !== 'assistant' || !message.content) return message;
  const output = assistantOutput(message.content);
  if (!output.invalid) return message;
  // Keep a complete text fallback for copy/export and the branch tree.
  return {
    ...message,
    content: [output.text, notice].filter(Boolean).join('\n\n'),
    unexecutedCall: true,
    ...(output.text && { proseBeforeCall: output.text }),
  };
}
