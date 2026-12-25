import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {
  canHotSwitchConnectionMode,
  chunkUtf8Text,
  classifyControlKeyDown,
  mapClientPointToVideoCoords,
  selectBrowserLiveProtocol,
  selectDesktopLiveProtocol,
  supportsRfb,
} from '../lib/workspace/liveControl.ts';

test('selectDesktopLiveProtocol prioritizes product-rfb.v1 over WebRTC and falls back cleanly', () => {
  assert.equal(
    selectDesktopLiveProtocol({
      rfb: true,
      webrtc: true,
      live_protocols: ['product-rfb.v1', 'product-desktop.v1', 'product-terminal.v1'],
    }),
    'product-rfb.v1',
  );
  assert.equal(
    selectDesktopLiveProtocol({
      rfb: false,
      live_protocols: ['product-rfb.v1'],
    }),
    'product-rfb.v1',
  );
  assert.equal(
    selectDesktopLiveProtocol({
      rfb: false,
      webrtc: true,
      live_protocols: ['product-desktop.v1', 'product-terminal.v1'],
    }),
    'product-desktop.v1',
  );
  assert.equal(
    selectDesktopLiveProtocol({
      webrtc: true,
    }),
    'product-desktop.v1',
  );
  assert.equal(
    selectDesktopLiveProtocol({
      frame_capture: true,
      rfb: false,
      webrtc: false,
    }),
    null,
  );
  assert.equal(supportsRfb(undefined), false);
});

test('selectBrowserLiveProtocol prefers browser WebRTC, then RFB, then frame capture fallback', () => {
  assert.equal(
    selectBrowserLiveProtocol({
      rfb: true,
      webrtc: true,
      live_protocols: ['product-rfb.v1', 'product-browser-live.v1'],
    }),
    'product-browser-live.v1',
  );
  assert.equal(
    selectBrowserLiveProtocol({
      rfb: true,
      webrtc: false,
      live_protocols: ['product-rfb.v1', 'product-terminal.v1'],
    }),
    'product-rfb.v1',
  );
  assert.equal(
    selectBrowserLiveProtocol({
      frame_capture: true,
      rfb: false,
      webrtc: false,
    }),
    null,
  );
});

test('canHotSwitchConnectionMode is true only for product-rfb.v1', () => {
  assert.equal(canHotSwitchConnectionMode('product-rfb.v1'), true);
  assert.equal(canHotSwitchConnectionMode('product-desktop.v1'), false);
  assert.equal(canHotSwitchConnectionMode('product-browser-live.v1'), false);
  assert.equal(canHotSwitchConnectionMode('product-terminal.v1'), false);
  assert.equal(canHotSwitchConnectionMode(undefined), false);
});

test('mapClientPointToVideoCoords handles exact fit, horizontal letterboxing, and vertical letterboxing', () => {
  // Exact 16:9 box (640x360) for 1280x720 video
  assert.deepEqual(
    mapClientPointToVideoCoords(320, 180, { left: 0, top: 0, width: 640, height: 360 }, 1280, 720),
    { x: 640, y: 360 },
  );

  // Tall box (640x600): 16:9 video occupies y in [120..480], height 360
  assert.equal(
    mapClientPointToVideoCoords(320, 50, { left: 0, top: 0, width: 640, height: 600 }, 1280, 720),
    null,
  );
  assert.deepEqual(
    mapClientPointToVideoCoords(320, 300, { left: 0, top: 0, width: 640, height: 600 }, 1280, 720),
    { x: 640, y: 360 },
  );

  // Wide box (1000x360): 16:9 video occupies x in [180..820], width 640
  assert.equal(
    mapClientPointToVideoCoords(100, 180, { left: 0, top: 0, width: 1000, height: 360 }, 1280, 720),
    null,
  );
  assert.deepEqual(
    mapClientPointToVideoCoords(500, 180, { left: 0, top: 0, width: 1000, height: 360 }, 1280, 720),
    { x: 640, y: 360 },
  );
});

test('classifyControlKeyDown routes special keys and shortcuts while deferring plain printable text to IME', () => {
  assert.equal(classifyControlKeyDown({ key: 'a' }), null);
  assert.equal(classifyControlKeyDown({ key: 'A', shiftKey: true }), null);
  assert.equal(classifyControlKeyDown({ key: 'Shift', shiftKey: true }), null);
  assert.equal(classifyControlKeyDown({ key: 'Process' }), null);

  assert.deepEqual(classifyControlKeyDown({ key: 'Enter' }), {
    kind: 'keyboard',
    event: 'press',
    key: 'Enter',
  });
  assert.deepEqual(classifyControlKeyDown({ key: 'Tab', shiftKey: true }), {
    kind: 'keyboard',
    event: 'press',
    key: 'Tab',
    modifiers: ['Shift'],
  });
  assert.deepEqual(classifyControlKeyDown({ key: 'c', ctrlKey: true }), {
    kind: 'keyboard',
    event: 'press',
    key: 'c',
    modifiers: ['Control'],
  });
});

test('chunkUtf8Text splits CJK and emoji text cleanly within UTF-8 byte cap', () => {
  const sample = '你好世界🚀'.repeat(120); // ~1920 bytes
  const chunks = chunkUtf8Text(sample, 1024);
  assert.equal(chunks.length, 2);
  for (const chunk of chunks) {
    assert.ok(new TextEncoder().encode(chunk).length <= 1024);
  }
  assert.equal(chunks.join(''), sample);
});

test('vendored RFB chunk drains ExtendedClipboard Provide bytes in viewOnly mode and stops on unknown messages', () => {
  const rfbPath = path.resolve(import.meta.dirname, '../vendor/sandbox-viewer/chunks/rfb-4VMRJCJ2.js');
  const src = fs.readFileSync(rfbPath, 'utf8');

  assert.match(
    src,
    /actions === extendedClipboardActionProvide\) \{\s*if \(this\._viewOnly \|\| !\(formats & extendedClipboardFormatText\)\) \{\s*if \(remaining > 0\) \{\s*this\._sock\.rQskipBytes\(remaining\);/,
    'ExtendedClipboard Provide must drain remaining payload bytes in viewOnly/non-text mode',
  );
  assert.match(
    src,
    /this\._fail\("Unexpected server message \(type " \+ msgType \+ "\)"\);\s*Debug\([^\n]+\);\s*return false;/,
    'Unknown server message must return false to abort message parsing loop',
  );
  assert.match(
    src,
    /case "connected":\s*while \(this\._rfbConnectionState === "connected"\)/,
    '_handleMessage must stop immediately once _rfbConnectionState leaves connected',
  );
});
