/**
 * Collabora WOPI `postMessage` verification helper (P2-05).
 *
 * Enforces strict source window identity (`event.source === iframe.contentWindow`),
 * exact non-opaque origin match, and active session ID match before parsing
 * Collabora `App_LoadingStatus` messages.
 */

export interface CollaboraMessageVerificationInput {
  event: {
    source: unknown;
    origin: string;
    data: unknown;
  };
  expectedSourceWindow: unknown;
  expectedOrigin: string;
  boundSessionId: string;
  activeSessionId: string | null | undefined;
}

export interface VerifiedCollaboraMessage {
  messageId: string;
  values: Record<string, unknown>;
}

export function verifyCollaboraPostMessageEvent(
  input: CollaboraMessageVerificationInput,
): VerifiedCollaboraMessage | null {
  if (!input.expectedSourceWindow || input.event.source !== input.expectedSourceWindow) {
    return null;
  }
  if (!input.expectedOrigin || input.expectedOrigin === 'null' || input.event.origin !== input.expectedOrigin) {
    return null;
  }
  if (!input.boundSessionId || input.activeSessionId !== input.boundSessionId) {
    return null;
  }

  let parsed: Record<string, unknown> | null = null;
  if (typeof input.event.data === 'string') {
    try {
      const obj = JSON.parse(input.event.data);
      if (obj && typeof obj === 'object' && !Array.isArray(obj)) {
        parsed = obj as Record<string, unknown>;
      }
    } catch {
      return null;
    }
  } else if (input.event.data && typeof input.event.data === 'object' && !Array.isArray(input.event.data)) {
    parsed = input.event.data as Record<string, unknown>;
  }
  if (!parsed) return null;

  const messageId = typeof parsed.MessageId === 'string' ? parsed.MessageId : '';
  if (!messageId) return null;
  const rawValues = parsed.Values;
  const values =
    rawValues && typeof rawValues === 'object' && !Array.isArray(rawValues)
      ? (rawValues as Record<string, unknown>)
      : {};
  return { messageId, values };
}
