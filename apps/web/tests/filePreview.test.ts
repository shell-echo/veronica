import test from 'node:test';
import assert from 'node:assert/strict';
import {
  base64ToUint8Array,
  detectFilePreviewKind,
  detectMonacoLanguage,
  getPreviewMimeType,
  parseCsvPreview,
  shouldRequestLargePreview,
  utf8ByteLength,
  utf8ToBase64,
} from '../lib/workspace/filePreview.ts';

test('detectFilePreviewKind classifies code, markdown, html, csv, image, svg, pdf, and binary', () => {
  assert.equal(detectFilePreviewKind('/mnt/user-data/workspace/app.py', true), 'code');
  assert.equal(detectFilePreviewKind('/mnt/user-data/workspace/README.md', true), 'markdown');
  assert.equal(detectFilePreviewKind('/mnt/user-data/outputs/report.HTML', true), 'html');
  assert.equal(detectFilePreviewKind('/mnt/user-data/outputs/metrics.csv', true), 'csv');
  assert.equal(detectFilePreviewKind('/mnt/user-data/outputs/metrics.tsv', true), 'csv');
  assert.equal(detectFilePreviewKind('/mnt/user-data/outputs/chart.png', false), 'image');
  assert.equal(detectFilePreviewKind('/mnt/user-data/outputs/diagram.svg', true), 'svg');
  assert.equal(detectFilePreviewKind('/mnt/user-data/outputs/brief.pdf', false), 'pdf');
  assert.equal(detectFilePreviewKind('/mnt/user-data/outputs/ascii.pdf', true), 'pdf');
  assert.equal(detectFilePreviewKind('/mnt/user-data/outputs/archive.tar.gz', false), 'binary');
  assert.equal(detectFilePreviewKind('/mnt/user-data/workspace/corrupt.md', false), 'binary');
});

test('shouldRequestLargePreview enables 1 MiB preview only for images, svg, and pdf', () => {
  assert.equal(shouldRequestLargePreview('/mnt/user-data/outputs/shot.webp'), true);
  assert.equal(shouldRequestLargePreview('/mnt/user-data/outputs/doc.pdf'), true);
  assert.equal(shouldRequestLargePreview('/mnt/user-data/outputs/logo.svg'), true);
  assert.equal(shouldRequestLargePreview('/mnt/user-data/workspace/main.py'), false);
  assert.equal(shouldRequestLargePreview('/mnt/user-data/workspace/data.csv'), false);
});

test('detectMonacoLanguage maps extensions and special filenames', () => {
  assert.equal(detectMonacoLanguage('/mnt/user-data/workspace/script.py'), 'python');
  assert.equal(detectMonacoLanguage('/mnt/user-data/workspace/index.tsx'), 'typescript');
  assert.equal(detectMonacoLanguage('/mnt/user-data/workspace/config.yaml'), 'yaml');
  assert.equal(detectMonacoLanguage('/mnt/user-data/workspace/config.toml'), 'ini');
  assert.equal(detectMonacoLanguage('/mnt/user-data/workspace/Dockerfile'), 'dockerfile');
  assert.equal(detectMonacoLanguage('/mnt/user-data/workspace/.env.local'), 'ini');
  assert.equal(detectMonacoLanguage('/mnt/user-data/workspace/unknown.xyz'), 'plaintext');
});

test('getPreviewMimeType resolves image and pdf mime types safely', () => {
  assert.equal(getPreviewMimeType('/a/b/c.png'), 'image/png');
  assert.equal(getPreviewMimeType('/a/b/c.jpeg'), 'image/jpeg');
  assert.equal(getPreviewMimeType('/a/b/c.svg'), 'image/svg+xml');
  assert.equal(getPreviewMimeType('/a/b/c.pdf'), 'application/pdf');
  assert.equal(getPreviewMimeType('/a/b/c.bin'), 'application/octet-stream');
});

test('parseCsvPreview handles RFC-4180 quotes, commas, newlines, BOM, TSV, and row caps', () => {
  const csv = '\uFEFFName,Role,Note\r\n"Alice, Jr.","Engineer","Line 1\n""Quoted"" Line 2"\r\nBob,PM,Ready\r\n';
  const parsed = parseCsvPreview(csv, ',');
  assert.deepEqual(parsed.headers, ['Name', 'Role', 'Note']);
  assert.equal(parsed.totalRows, 2);
  assert.equal(parsed.truncatedRows, false);
  assert.deepEqual(parsed.rows[0], ['Alice, Jr.', 'Engineer', 'Line 1\n"Quoted" Line 2']);
  assert.deepEqual(parsed.rows[1], ['Bob', 'PM', 'Ready']);

  const tsv = 'k\tv\na\t1\nb\t2\nc\t3\n';
  const capped = parseCsvPreview(tsv, '\t', 2);
  assert.deepEqual(capped.headers, ['k', 'v']);
  assert.equal(capped.totalRows, 3);
  assert.equal(capped.truncatedRows, true);
  assert.equal(capped.rows.length, 2);
});

test('utf8ToBase64 and base64ToUint8Array round-trip multibyte Chinese and emoji text', () => {
  const sample = '你好 Veronica 🚀\nline 2';
  const b64 = utf8ToBase64(sample);
  const bytes = base64ToUint8Array(b64);
  assert.equal(bytes.length, utf8ByteLength(sample));
  assert.equal(new TextDecoder().decode(bytes), sample);
});

import { buildInteractiveSandboxedHtmlDoc, buildSandboxedPreviewDoc, canDownloadPreview } from '../lib/workspace/filePreview.ts';

test('only confirmed complete preview bytes can be downloaded', () => {
  assert.equal(canDownloadPreview(null), false);
  assert.equal(canDownloadPreview({ truncated: true }), false);
  assert.equal(canDownloadPreview({ truncated: false }), true);
});

test('policy precedes untrusted markup without changing the document layout', () => {
  const markup = '<html lang="zh"><head><script src="https://example.org"></script></head><body><svg></svg></body></html>';
  const doc = buildSandboxedPreviewDoc('<!DOCTYPE html>' + markup);
  assert.ok(doc.endsWith(markup));
  assert.doesNotMatch(doc, /display:|place-items/);
  for (const directive of ['default-src', 'script-src', 'connect-src', 'base-uri', 'form-action']) {
    assert.ok(doc.split('<html')[0].includes(directive + " 'none'"));
  }
  assert.match(buildSandboxedPreviewDoc('<svg></svg>'), /place-items:center/);
});

test('interactive sandboxed HTML doc enforces strict zero-network CSP and strips competing base/CSP tags', () => {
  const raw = '<!DOCTYPE html><html><head><base href="https://evil.test/"><meta http-equiv="Content-Security-Policy" content="default-src *"></head><body><h1>Demo</h1><script>localStorage.setItem("k","v")</script></body></html>';
  const doc = buildInteractiveSandboxedHtmlDoc(raw);
  assert.ok(!doc.includes('https://evil.test/'));
  assert.ok(!doc.includes('default-src *'));
  assert.ok(doc.includes("connect-src 'none'"));
  assert.ok(doc.includes("form-action 'none'"));
  assert.ok(doc.includes("base-uri 'none'"));
  assert.ok(doc.includes('localStorage'));
  assert.ok(doc.includes('makeStore'));
  assert.ok(doc.indexOf('makeStore') < doc.indexOf('localStorage.setItem'));
});
