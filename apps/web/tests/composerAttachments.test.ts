import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

import {
  MAX_STAGED_ATTACHMENTS,
  MAX_UPLOAD_BYTES,
  classifyUploadErrorKind,
  clearStagedAttachments,
  extractClipboardFiles,
  extractDroppedFiles,
  formatAttachmentBytes,
  formatPromptWithUploadedAttachments,
  isPreviewableImageFile,
  isValidSandboxUploadPath,
  parseUploadReceipt,
  removeStagedAttachment,
  stageAttachmentFiles,
} from '../lib/workspace/composerAttachments.ts';
import { distillSemanticSessionTitle } from '../lib/workspace/sessionTitle.ts';
import { MESSAGE_CATALOGS } from '../lib/i18n/index.ts';

function makeFile(name: string, size: number, type = 'application/octet-stream', lastModified = 1_700_000_000_000): File {
  const bytes = new Uint8Array(size);
  return new File([bytes], name, { type, lastModified });
}

test('stageAttachmentFiles validates 16 MiB size cap, 6-file batch cap, duplicates, and allocates ObjectURLs only for accepted raster images', () => {
  let urlSeq = 0;
  const createdUrls: string[] = [];
  const revokedUrls: string[] = [];
  const lifecycle = {
    createObjectURL: () => {
      const url = `blob:test/${++urlSeq}`;
      createdUrls.push(url);
      return url;
    },
    revokeObjectURL: (url: string) => {
      revokedUrls.push(url);
    },
    nextId: () => `id-${urlSeq}-${Math.random().toString(36).slice(2, 6)}`,
  };

  // Exact 16 MiB boundary succeeds; 16 MiB + 1 fails upfront without allocating ObjectURL
  const exactLimit = makeFile('exact.bin', MAX_UPLOAD_BYTES, 'application/octet-stream', 100);
  const oversizedImg = makeFile('huge.png', MAX_UPLOAD_BYTES + 1, 'image/png', 101);
  const screenshot = makeFile('chart.png', 2048, 'image/png', 102);
  const svg = makeFile('diagram.svg', 512, 'image/svg+xml', 103);
  const emptyText = makeFile('empty.txt', 0, 'text/plain', 104);

  const r1 = stageAttachmentFiles([], [exactLimit, oversizedImg, screenshot, svg, emptyText], lifecycle);
  assert.equal(r1.addedCount, 4);
  assert.deepEqual(r1.rejectedTooLarge, ['huge.png']);
  assert.equal(r1.rejectedTooManyCount, 0);
  assert.equal(createdUrls.length, 1, 'only accepted raster image should create an ObjectURL');
  assert.equal(r1.next.find((a) => a.name === 'chart.png')?.previewUrl, 'blob:test/1');
  assert.equal(r1.next.find((a) => a.name === 'diagram.svg')?.previewUrl, null);
  assert.equal(r1.next.find((a) => a.name === 'empty.txt')?.size, 0);

  // Duplicate file (same name, size, lastModified) is skipped silently without allocating another ObjectURL
  const dupScreenshot = makeFile('chart.png', 2048, 'image/png', 102);
  const rDup = stageAttachmentFiles(r1.next, [dupScreenshot], lifecycle);
  assert.equal(rDup.addedCount, 0);
  assert.deepEqual(rDup.skippedDuplicates, ['chart.png']);
  assert.equal(createdUrls.length, 1);

  // Adding 4 more when 4 already staged takes 2 (up to MAX_STAGED_ATTACHMENTS=6) and rejects 2 overflow images without leaking URLs
  const extra = [
    makeFile('a.pdf', 100, 'application/pdf', 201),
    makeFile('b.jpg', 100, 'image/jpeg', 202),
    makeFile('c.png', 100, 'image/png', 203),
    makeFile('d.webp', 100, 'image/webp', 204),
  ];
  const rCap = stageAttachmentFiles(r1.next, extra, lifecycle);
  assert.equal(rCap.next.length, MAX_STAGED_ATTACHMENTS);
  assert.equal(rCap.addedCount, 2);
  assert.equal(rCap.rejectedTooManyCount, 2);
  assert.equal(createdUrls.length, 2, 'overflow images must not allocate ObjectURLs');

  // Remove one image -> revokes only its ObjectURL
  const chartId = rCap.next.find((a) => a.name === 'chart.png')!.id;
  const afterRemove = removeStagedAttachment(rCap.next, chartId, lifecycle.revokeObjectURL);
  assert.equal(afterRemove.length, MAX_STAGED_ATTACHMENTS - 1);
  assert.deepEqual(revokedUrls, ['blob:test/1']);

  // Clear remaining -> revokes remaining image ObjectURLs cleanly
  const afterClear = clearStagedAttachments(afterRemove, lifecycle.revokeObjectURL);
  assert.deepEqual(afterClear, []);
  assert.deepEqual(revokedUrls, ['blob:test/1', 'blob:test/2']);
});

test('isPreviewableImageFile and formatAttachmentBytes handle edge cases cleanly', () => {
  assert.equal(isPreviewableImageFile({ name: 'photo.JPG', type: '' }), true);
  assert.equal(isPreviewableImageFile({ name: 'blob', type: 'image/webp' }), true);
  assert.equal(isPreviewableImageFile({ name: 'icon.svg', type: 'image/svg+xml' }), false);
  assert.equal(isPreviewableImageFile({ name: 'report.pdf', type: 'application/pdf' }), false);

  assert.equal(formatAttachmentBytes(0), '0 B');
  assert.equal(formatAttachmentBytes(-10), '0 B');
  assert.equal(formatAttachmentBytes(Number.NaN), '0 B');
  assert.equal(formatAttachmentBytes(512), '512 B');
  assert.equal(formatAttachmentBytes(1536), '1.5 KB');
  assert.equal(formatAttachmentBytes(128 * 1024), '128 KB');
  assert.equal(formatAttachmentBytes(2.5 * 1024 * 1024), '2.50 MB');
  assert.equal(formatAttachmentBytes(16 * 1024 * 1024), '16.0 MB');
});

test('extractClipboardFiles handles screenshot pastes, Finder file pastes, unique naming, and rich-text/Excel pastes', () => {
  // 1) Pure screenshot paste with generic image.png -> accepted + prevents default
  const shot1 = makeFile('image.png', 1024, 'image/png', 1000);
  const res1 = extractClipboardFiles(
    {
      items: [{ kind: 'file', type: 'image/png', getAsFile: () => shot1 }],
      getData: () => '',
    },
    [],
    1_700_000_000_000,
  );
  assert.equal(res1.files.length, 1);
  assert.equal(res1.files[0].name, 'image.png');
  assert.equal(res1.shouldPreventDefault, true);

  // 2) Second screenshot paste when image.png is already staged -> receives collision-free name
  const shot2 = makeFile('image.png', 2048, 'image/png', 2000);
  const res2 = extractClipboardFiles(
    {
      items: [{ kind: 'file', type: 'image/png', getAsFile: () => shot2 }],
      getData: () => '',
    },
    ['image.png'],
    1_700_000_000_000,
  );
  assert.equal(res2.files.length, 1);
  assert.notEqual(res2.files[0].name, 'image.png');
  assert.match(res2.files[0].name, /^pasted-image-.*\.png$/);
  assert.equal(res2.shouldPreventDefault, true);

  // 3) Finder file copy puts filename in text/plain alongside the file -> attaches file & prevents raw filename insertion
  const pdf = makeFile('Q4_Report.pdf', 4096, 'application/pdf', 3000);
  const res3 = extractClipboardFiles(
    {
      files: [pdf],
      getData: (fmt) => (fmt === 'text/plain' ? 'Q4_Report.pdf' : ''),
    },
    [],
  );
  assert.equal(res3.files.length, 1);
  assert.equal(res3.files[0].name, 'Q4_Report.pdf');
  assert.equal(res3.shouldPreventDefault, true);

  // 4) Excel/rich-text paste puts real text in text/plain + fallback generic image.png -> preserves normal text paste!
  const fallbackThumb = makeFile('image.png', 512, 'image/png', 4000);
  const res4 = extractClipboardFiles(
    {
      items: [
        { kind: 'string', type: 'text/plain', getAsFile: () => null },
        { kind: 'file', type: 'image/png', getAsFile: () => fallbackThumb },
      ],
      getData: (fmt) => (fmt === 'text/plain' ? 'Quarter\tRevenue\nQ1\t120' : ''),
    },
    [],
  );
  assert.equal(res4.files.length, 0);
  assert.equal(res4.shouldPreventDefault, false);

  // 5) Unnamed blob with unknown MIME must receive `.bin` fallback (never a trailing dot)
  const unnamedBlob = makeFile('', 256, 'application/octet-stream', 5000);
  const res5 = extractClipboardFiles(
    {
      items: [{ kind: 'file', type: 'application/octet-stream', getAsFile: () => unnamedBlob }],
      getData: () => '',
    },
    [],
    1_700_000_000_000,
  );
  assert.equal(res5.files.length, 1);
  assert.match(res5.files[0].name, /^pasted-file-.*\.bin$/);

  // 6) Unnamed Office workbook blob receives `.xlsx` extension so companion conversion activates
  const xlsxMime = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';
  const unnamedSheet = makeFile('', 1024, xlsxMime, 6000);
  const res6 = extractClipboardFiles(
    {
      items: [{ kind: 'file', type: xlsxMime, getAsFile: () => unnamedSheet }],
      getData: () => '',
    },
    [],
    1_700_000_000_000,
  );
  assert.equal(res6.files.length, 1);
  assert.match(res6.files[0].name, /^pasted-file-.*\.xlsx$/);
});

test('extractDroppedFiles rejects OS directories upfront via webkitGetAsEntry while keeping sibling files', () => {
  const validPdf = makeFile('report.pdf', 1024, 'application/pdf', 1000);
  const fakeDirFile = makeFile('project-folder', 0, '', 1001);
  const res = extractDroppedFiles({
    items: [
      {
        kind: 'file',
        getAsFile: () => fakeDirFile,
        webkitGetAsEntry: () => ({ isDirectory: true, name: 'project-folder' }),
      },
      {
        kind: 'file',
        getAsFile: () => validPdf,
        webkitGetAsEntry: () => ({ isDirectory: false, name: 'report.pdf' }),
      },
    ],
    files: [fakeDirFile, validPdf],
  });
  assert.deepEqual(res.rejectedDirectories, ['project-folder']);
  assert.equal(res.files.length, 1);
  assert.equal(res.files[0].name, 'report.pdf');

  // Fallback when items is absent
  const fallback = extractDroppedFiles({ files: [validPdf] });
  assert.deepEqual(fallback.rejectedDirectories, []);
  assert.equal(fallback.files.length, 1);
});

test('parseUploadReceipt validates sandbox upload paths fail-closed and preserves companion metadata', () => {
  const valid = parseUploadReceipt(
    {
      upload_id: 'up_0123456789abcdef0123456789abcdef',
      path: '/mnt/user-data/uploads/up_0123456789abcdef0123456789abcdef-report.pdf',
      companion: '/mnt/user-data/uploads/up_0123456789abcdef0123456789abcdef-report.pdf.md',
      conversion: 'success',
      byte_length: 4096,
      sha256: 'a'.repeat(64),
    },
    123,
  );
  assert.equal(valid.path, '/mnt/user-data/uploads/up_0123456789abcdef0123456789abcdef-report.pdf');
  assert.equal(valid.companion, '/mnt/user-data/uploads/up_0123456789abcdef0123456789abcdef-report.pdf.md');
  assert.equal(valid.byteLength, 4096);

  // Suspicious companion outside /mnt/user-data/uploads/ is stripped
  const strippedCompanion = parseUploadReceipt(
    {
      upload_id: 'up_1',
      path: '/mnt/user-data/uploads/up_1-a.txt',
      companion: '/etc/passwd',
      conversion: 'success',
    },
    99,
  );
  assert.equal(strippedCompanion.companion, undefined);
  assert.equal(strippedCompanion.byteLength, 99);

  // Path outside /mnt/user-data/uploads/, traversal, empty basename, nested path, or backticks throw fail-closed
  assert.equal(isValidSandboxUploadPath('/mnt/user-data/uploads/up_1-ok.pdf'), true);
  assert.equal(isValidSandboxUploadPath('/mnt/user-data/uploads/'), false);
  assert.equal(isValidSandboxUploadPath('/mnt/user-data/uploads/..'), false);
  assert.equal(isValidSandboxUploadPath('/mnt/user-data/uploads/../etc/passwd'), false);
  assert.equal(isValidSandboxUploadPath('/mnt/user-data/uploads/sub/file.txt'), false);
  assert.equal(isValidSandboxUploadPath('/mnt/user-data/uploads/bad`name.txt'), false);
  assert.equal(isValidSandboxUploadPath('/mnt/user-data/uploads/bad\nname.txt'), false);
  assert.throws(
    () => parseUploadReceipt({ path: '/etc/passwd', upload_id: 'up_bad' }, 10),
    /invalid-upload-receipt/,
  );
  assert.throws(
    () => parseUploadReceipt({ path: '/mnt/user-data/uploads/../etc/passwd', upload_id: 'up_bad' }, 10),
    /invalid-upload-receipt/,
  );
});

test('formatPromptWithUploadedAttachments formats paths & companions cleanly and preserves semantic session title distillation', () => {
  const zhBlank = formatPromptWithUploadedAttachments({
    userPrompt: '   ',
    defaultPrompt: MESSAGE_CATALOGS['zh-CN']['workspace.attachments.defaultPrompt'],
    uploads: [
      {
        filename: '季度财报.xlsx',
        size: 131072,
        path: '/mnt/user-data/uploads/up_abc-季度财报.xlsx',
        companion: '/mnt/user-data/uploads/up_abc-季度财报.xlsx.md',
        conversion: 'success',
      },
      {
        filename: '扫描件.pdf',
        size: 2048,
        path: '/mnt/user-data/uploads/up_def-扫描件.pdf',
        companion: '/mnt/user-data/uploads/up_def-扫描件.pdf.md',
        conversion: 'partial',
      },
    ],
    locale: 'zh-CN',
  });
  assert.ok(zhBlank.startsWith('请查看并分析我上传的文件。'));
  assert.ok(zhBlank.includes('[已上传文件]'));
  assert.ok(zhBlank.includes('`/mnt/user-data/uploads/up_abc-季度财报.xlsx`'));
  assert.ok(zhBlank.includes('Markdown 提取文本：`/mnt/user-data/uploads/up_abc-季度财报.xlsx.md`'));
  assert.ok(zhBlank.includes('部分 Markdown 提取文本：`/mnt/user-data/uploads/up_def-扫描件.pdf.md`'));

  const enWithPrompt = formatPromptWithUploadedAttachments({
    userPrompt: 'Summarize Q4 churn drivers from this CSV',
    defaultPrompt: MESSAGE_CATALOGS.en['workspace.attachments.defaultPrompt'],
    uploads: [
      {
        filename: 'churn.csv',
        size: 4096,
        path: '/mnt/user-data/uploads/up_999-churn.csv',
        conversion: 'unsupported',
      },
    ],
    locale: 'en',
  });
  assert.ok(enWithPrompt.startsWith('Summarize Q4 churn drivers from this CSV\n\n[Uploaded Files]\n'));
  assert.ok(enWithPrompt.includes('- churn.csv (4.0 KB): `/mnt/user-data/uploads/up_999-churn.csv`'));
  assert.equal(distillSemanticSessionTitle(enWithPrompt), 'Summarize Q4 churn drivers from this CSV');

  const pendingNote = formatPromptWithUploadedAttachments({
    userPrompt: 'Check this deck',
    defaultPrompt: MESSAGE_CATALOGS.en['workspace.attachments.defaultPrompt'],
    uploads: [
      {
        filename: 'deck.pptx',
        size: 512000,
        path: '/mnt/user-data/uploads/up_777-deck.pptx',
        conversion: 'pending',
      },
    ],
    locale: 'en',
  });
  assert.ok(pendingNote.includes('text extraction in progress'));

  const sanitizedName = formatPromptWithUploadedAttachments({
    userPrompt: 'Check file',
    defaultPrompt: MESSAGE_CATALOGS.en['workspace.attachments.defaultPrompt'],
    uploads: [
      {
        filename: 'bad\n`name`\r.csv',
        size: 128,
        path: '/mnt/user-data/uploads/up_888-bad_name_.csv',
      },
    ],
    locale: 'en',
  });
  assert.ok(sanitizedName.includes('- bad name .csv (128 B): `/mnt/user-data/uploads/up_888-bad_name_.csv`'));
});

test('classifyUploadErrorKind maps transport, quota, permission, takeover, and cancel errors accurately', () => {
  assert.equal(classifyUploadErrorKind(new Error('upload-cancelled')), 'cancelled');
  assert.equal(classifyUploadErrorKind(new Error('upload-too-large')), 'too-large');
  assert.equal(classifyUploadErrorKind(new Error('upload-quota')), 'quota');
  assert.equal(classifyUploadErrorKind(new Error('sandbox-human-control-active')), 'human-control');
  assert.equal(classifyUploadErrorKind(new Error('rbac-permission-denied:sandbox:files:write')), 'permission');
  assert.equal(classifyUploadErrorKind(new Error('capability-entitlement-denied:sandbox_profile:exec')), 'permission');
  assert.equal(classifyUploadErrorKind(new TypeError('upload-transport-error')), 'unavailable');
  assert.equal(classifyUploadErrorKind(new TypeError('internal-server-error')), 'unavailable');
  assert.equal(classifyUploadErrorKind(new Error('sandbox-provider-not-configured')), 'unavailable');
  assert.equal(classifyUploadErrorKind(new Error('something-custom')), 'unknown');
});

test('WorkspaceClient wires + upload button, drag/paste, staged strip, governed transferUpload, single-line toolbar, and i18n parity', () => {
  const webRoot = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
  const workspaceSrc = fs.readFileSync(path.join(webRoot, 'components/workspace/WorkspaceClient.tsx'), 'utf8');

  // Far-left + button with hidden multiple file input and exact disabled condition
  assert.match(workspaceSrc, /data-testid="composer-file-input"/);
  assert.match(workspaceSrc, /type="file"\s+multiple/);
  assert.match(workspaceSrc, /data-testid="composer-attach-btn"/);
  assert.match(
    workspaceSrc,
    /data-testid="composer-attach-btn"[\s\S]*?disabled=\{!canExecute \|\| streaming \|\| uploadingAttachments \|\| Boolean\(sessionDetail\?\.tombstone_digest\)\}/,
  );
  // Drag-and-drop (with directory filter) & clipboard paste handlers wired
  assert.match(workspaceSrc, /onDragEnter=\{handleComposerDragEnter\}/);
  assert.match(workspaceSrc, /onDrop=\{handleComposerDrop\}/);
  assert.match(workspaceSrc, /extractDroppedFiles\(e\.dataTransfer\)/);
  assert.match(workspaceSrc, /onPaste=\{handleComposerPaste\}/);
  // Staged attachments strip rendered above textarea inside InputGroup
  const stripPos = workspaceSrc.indexOf('<ComposerAttachmentsStrip');
  const textareaPos = workspaceSrc.indexOf('<InputGroupTextarea');
  assert.ok(stripPos > 0 && textareaPos > stripPos, 'ComposerAttachmentsStrip must appear above InputGroupTextarea');
  // Single-line bottom toolbar preserved (`flex-nowrap`) without desktop overflow breakpoints
  assert.match(workspaceSrc, /<InputGroupAddon align="block-end" className="@container [^"]*flex-nowrap/);
  // Governed upload uses transferUpload + network retry TypeError + HITL header + refreshes sandboxRefreshKey
  assert.match(workspaceSrc, /transferUpload\(item\.file, send, active\)/);
  assert.match(workspaceSrc, /res\.errorKind === 'network' \|\| res\.status >= 500/);
  assert.match(workspaceSrc, /\[HITL_APPROVED_HEADER\]: '1'/);
  assert.match(workspaceSrc, /setSandboxRefreshKey\(\(k\) => k \+ 1\)/);

  // Regression: createSessionOnDemand sets justCreatedSessionIdRef BEFORE await loadSidebar(), and loadSidebar respects it
  const createStart = workspaceSrc.indexOf('const createSessionOnDemand = useCallback(');
  const createEnd = workspaceSrc.indexOf('const handleStartNewChat = useCallback(', createStart);
  assert.ok(createStart > 0 && createEnd > createStart);
  const createBody = workspaceSrc.slice(createStart, createEnd);
  assert.ok(
    createBody.indexOf('justCreatedSessionIdRef.current = sid;') < createBody.indexOf('await loadSidebar();'),
    'justCreatedSessionIdRef must be set before await loadSidebar() to prevent wiping staged attachments on /chat',
  );
  assert.match(workspaceSrc, /if \(justCreatedSessionIdRef\.current\) return prev;/);

  // Regression: readonly mode fails closed before creating session & setAutonomousMode only runs after HITL gate
  const dispatchStart = workspaceSrc.indexOf('const dispatchTurn = useCallback(');
  const dispatchEnd = workspaceSrc.indexOf('const handleSendTurn = async', dispatchStart);
  assert.ok(dispatchStart > 0 && dispatchEnd > dispatchStart);
  const dispatchBody = workspaceSrc.slice(dispatchStart, dispatchEnd);
  assert.match(dispatchBody, /approvalPolicy === 'readonly'[\s\S]*?workspace\.attachments\.errReadonlyMode/);
  assert.ok(
    dispatchBody.indexOf('setPendingHitl({') < dispatchBody.indexOf('setAutonomousMode(true)'),
    'setAutonomousMode(true) must not mutate state before HITL approval check passes',
  );

  // All attachment i18n keys exist in both en and zh-CN
  const attachmentKeys = Object.keys(MESSAGE_CATALOGS.en).filter((k) => k.startsWith('workspace.attachments.'));
  assert.ok(attachmentKeys.length >= 20);
  for (const key of attachmentKeys) {
    assert.ok(
      key in MESSAGE_CATALOGS['zh-CN'],
      `Missing zh-CN translation for ${key}`,
    );
  }
});
