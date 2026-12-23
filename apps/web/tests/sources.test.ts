import test from 'node:test';
import assert from 'node:assert/strict';
import { sourceIndex } from '../lib/workspace/sources.ts';

test('a citation must follow a recorded web tool call on the current branch', () => {
  const source = { source_id: 'src_' + 'a'.repeat(20), content_digest: 'b'.repeat(64), url: 'https://example.org/' };
  const assistant = { role: 'assistant', content: '', tool_calls: [{ call_id: 'x', name: 'web_search' }] };
  const tool = { role: 'tool', tool_call_id: 'x', content: JSON.stringify({
    trust: 'untrusted_external_data', ok: true, sources: [source],
  }) };
  assert.equal(sourceIndex([assistant, tool]).get(source.source_id)?.url, source.url);
  assert.equal(sourceIndex([tool]).size, 0);
  assert.equal(sourceIndex([assistant, { ...tool, role: 'assistant' }]).size, 0);
  assert.equal(sourceIndex([assistant, { ...tool, content: tool.content.replace(source.url, 'javascript:void(0)') }]).size, 0);
});
