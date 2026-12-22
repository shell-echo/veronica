import assert from 'node:assert/strict';
import test from 'node:test';
import { buildAssistantCopyText, copyTextToClipboard } from '../lib/workspace/messageActions.ts';

test('buildAssistantCopyText prefers cleaned Markdown prose over tool steps', () => {
  const out = buildAssistantCopyText('  ## Summary\nDone!  ', [
    {
      id: 's1',
      toolName: 'sandbox_exec',
      status: 'success',
      argsPreview: 'ls',
      summary: 'ok',
    },
  ]);
  assert.equal(out, '## Summary\nDone!');
});

test('buildAssistantCopyText formats structured tool summary when reply prose is empty', () => {
  const out = buildAssistantCopyText('   ', [
    {
      id: 's1',
      toolName: 'sandbox_exec',
      status: 'success',
      argsPreview: 'pwd',
      summary: '/mnt/user-data/workspace',
    },
    {
      id: 's2',
      toolName: 'sandbox_read_file',
      status: 'error',
      argsPreview: 'missing.txt',
      summary: '',
    },
  ]);
  assert.match(out, /1\. \[success\] sandbox_exec \(pwd\)/);
  assert.match(out, /\/mnt\/user-data\/workspace/);
  assert.match(out, /2\. \[error\] sandbox_read_file \(missing\.txt\)/);
});

test('buildAssistantCopyText returns empty string when neither prose nor steps exist', () => {
  assert.equal(buildAssistantCopyText('', []), '');
});

test('copyTextToClipboard uses navigator.clipboard when available', async () => {
  let written = '';
  const origDescriptor = Object.getOwnPropertyDescriptor(globalThis, 'navigator');
  Object.defineProperty(globalThis, 'navigator', {
    configurable: true,
    value: {
      clipboard: {
        writeText: async (text: string) => {
          written = text;
        },
      },
    },
  });
  try {
    const ok = await copyTextToClipboard('hello veronica');
    assert.equal(ok, true);
    assert.equal(written, 'hello veronica');
    assert.equal(await copyTextToClipboard(''), false);
  } finally {
    if (origDescriptor) {
      Object.defineProperty(globalThis, 'navigator', origDescriptor);
    } else {
      delete (globalThis as { navigator?: unknown }).navigator;
    }
  }
});
