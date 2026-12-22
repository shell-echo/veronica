export type LiveProtocolProfile =
  | 'product-rfb.v1'
  | 'product-terminal.v1'
  | 'product-desktop.v1'
  | 'product-browser-live.v1';

export interface ObservationFeaturesLike {
  frame_capture?: boolean;
  frame_surfaces?: string[];
  terminal_stream?: boolean;
  webrtc?: boolean;
  rfb?: boolean;
  live_protocols?: string[];
  human_control?: boolean;
  recording?: boolean;
}

export function supportsRfb(obs: ObservationFeaturesLike | undefined): boolean {
  if (!obs) return false;
  if (obs.rfb === true) return true;
  return Array.isArray(obs.live_protocols) && obs.live_protocols.includes('product-rfb.v1');
}

export function supportsWebRtcDesktop(obs: ObservationFeaturesLike | undefined): boolean {
  if (!obs) return false;
  if (Array.isArray(obs.live_protocols) && obs.live_protocols.length > 0) {
    return obs.live_protocols.includes('product-desktop.v1');
  }
  return Boolean(obs.webrtc);
}

export function supportsWebRtcBrowser(obs: ObservationFeaturesLike | undefined): boolean {
  if (!obs) return false;
  if (Array.isArray(obs.live_protocols) && obs.live_protocols.length > 0) {
    return obs.live_protocols.includes('product-browser-live.v1');
  }
  return Boolean(obs.webrtc);
}

/**
 * Select the preferred live desktop streaming protocol for a slot:
 *   1. `product-rfb.v1` (60fps native RFB with 0ms view<->control hot-switching)
 *   2. `product-desktop.v1` (WebRTC VP8 fallback)
 *   3. `null` (fall back to keyframe capture)
 */
export function selectDesktopLiveProtocol(
  obs: ObservationFeaturesLike | undefined,
): 'product-rfb.v1' | 'product-desktop.v1' | null {
  if (supportsRfb(obs)) return 'product-rfb.v1';
  if (supportsWebRtcDesktop(obs)) return 'product-desktop.v1';
  return null;
}

/**
 * Select the preferred live browser streaming protocol for a slot:
 *   1. `product-browser-live.v1` (dedicated CDP WebRTC browser stream)
 *   2. `product-rfb.v1` (native RFB desktop hosting shared GUI Chromium when WebRTC is unavailable)
 *   3. `null` (fall back to keyframe capture)
 */
export function selectBrowserLiveProtocol(
  obs: ObservationFeaturesLike | undefined,
): 'product-browser-live.v1' | 'product-rfb.v1' | null {
  if (supportsWebRtcBrowser(obs)) return 'product-browser-live.v1';
  if (supportsRfb(obs)) return 'product-rfb.v1';
  return null;
}

/**
 * Only `product-rfb.v1` supports zero-disconnect server-side mode switching
 * (`POST /composable/connections/:id/mode`) with synchronized stuck-input flush.
 */
export function canHotSwitchConnectionMode(protocol: LiveProtocolProfile | string | undefined): boolean {
  return protocol === 'product-rfb.v1';
}

export interface VideoCoordinateBox {
  left: number;
  top: number;
  width: number;
  height: number;
}

export interface VideoPoint {
  x: number;
  y: number;
}

/**
 * Map viewport client coordinates onto the active video/image frame inside an
 * `object-fit: contain` element, accounting for horizontal or vertical
 * letterboxing so remote clicks never drift at any pane aspect ratio.
 */
export function mapClientPointToVideoCoords(
  clientX: number,
  clientY: number,
  box: VideoCoordinateBox,
  videoWidth: number,
  videoHeight: number,
): VideoPoint | null {
  if (box.width <= 0 || box.height <= 0 || videoWidth <= 0 || videoHeight <= 0) {
    return null;
  }
  const boxAspect = box.width / box.height;
  const videoAspect = videoWidth / videoHeight;
  let renderW = box.width;
  let renderH = box.height;
  let offsetX = 0;
  let offsetY = 0;
  if (boxAspect > videoAspect) {
    renderW = box.height * videoAspect;
    offsetX = (box.width - renderW) / 2;
  } else {
    renderH = box.width / videoAspect;
    offsetY = (box.height - renderH) / 2;
  }
  if (renderW <= 0 || renderH <= 0) return null;
  const relX = (clientX - box.left - offsetX) / renderW;
  const relY = (clientY - box.top - offsetY) / renderH;
  if (relX < 0 || relX > 1 || relY < 0 || relY > 1) {
    return null;
  }
  return {
    x: Math.max(0, Math.min(Math.round(videoWidth) - 1, Math.round(relX * videoWidth))),
    y: Math.max(0, Math.min(Math.round(videoHeight) - 1, Math.round(relY * videoHeight))),
  };
}

export type LiveKeyboardModifier = 'Control' | 'Shift' | 'Alt' | 'Meta';

export interface KeyboardInputLike {
  key: string;
  ctrlKey?: boolean;
  altKey?: boolean;
  metaKey?: boolean;
  shiftKey?: boolean;
}

export interface ClassifiedKeyAction {
  kind: 'keyboard';
  event: 'press';
  key: string;
  modifiers?: LiveKeyboardModifier[];
}

const STANDALONE_MODIFIERS = new Set(['Shift', 'Control', 'Alt', 'Meta', 'CapsLock', 'NumLock', 'ScrollLock']);

/**
 * Decide whether a keydown event should be dispatched as a `keyboard` action
 * (special keys or modified shortcuts) vs left to the IME/text input pipeline
 * (plain printable characters and CJK composition).
 */
export function classifyControlKeyDown(ev: KeyboardInputLike): ClassifiedKeyAction | null {
  const key = ev.key;
  if (!key || STANDALONE_MODIFIERS.has(key) || key === 'Process' || key === 'Dead') {
    return null;
  }
  const hasShortcutMod = Boolean(ev.ctrlKey || ev.altKey || ev.metaKey);
  const isSpecialKey = key.length > 1;
  if (!isSpecialKey && !hasShortcutMod) {
    return null;
  }
  const modifiers: LiveKeyboardModifier[] = [];
  if (ev.ctrlKey) modifiers.push('Control');
  if (ev.altKey) modifiers.push('Alt');
  if (ev.metaKey) modifiers.push('Meta');
  if (ev.shiftKey && isSpecialKey) modifiers.push('Shift');
  return {
    kind: 'keyboard',
    event: 'press',
    key,
    ...(modifiers.length > 0 ? { modifiers } : {}),
  };
}

/**
 * Split arbitrary UTF-8 text (including CJK / emoji) into chunks strictly
 * bounded by `maxUtf8Bytes` without ever splitting a Unicode code point in half.
 */
export function chunkUtf8Text(text: string, maxUtf8Bytes = 1024): string[] {
  if (!text || maxUtf8Bytes <= 0) return [];
  const encoder = new TextEncoder();
  const chunks: string[] = [];
  let current = '';
  let currentBytes = 0;

  for (const ch of text) {
    const chBytes = encoder.encode(ch).length;
    if (chBytes > maxUtf8Bytes) continue;
    if (currentBytes + chBytes > maxUtf8Bytes && current.length > 0) {
      chunks.push(current);
      current = ch;
      currentBytes = chBytes;
    } else {
      current += ch;
      currentBytes += chBytes;
    }
  }
  if (current.length > 0) {
    chunks.push(current);
  }
  return chunks;
}
