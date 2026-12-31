/**
 * Pure-TypeScript, Zero-Dependency PKZIP Store (Method 0) Archive Builder (CAP-05).
 *
 * Runs identically in Node (`node --test`) and browsers with zero third-party packages.
 * Designed for client-side packaging of validated static assets (such as PNG slides +
 * plain-text captions) with strict bounds and path-traversal / reserved-name neutralization.
 *
 * Format invariants:
 * - Standard PKZIP 2.0 Store (compression method 0), IEEE 802.3 CRC-32, little-endian.
 * - UTF-8 filename flag bit 11 (`0x0800`) set on both local headers and central directory.
 * - Filename byte lengths computed strictly from UTF-8 encoded bytes (`TextEncoder`).
 * - Archive byte ceiling covers the ENTIRE output ZIP (headers + payloads + central dir + EOCD).
 * - Fails closed before returning any truncated or corrupted archive.
 */

import { safeTruncateGraphemes, toWellFormedUnicode, utf8ByteLength } from './htmlCompileUtils.ts';

export const STORE_ZIP_DEFAULTS = {
  maxEntries: 64,
  maxEntryBytes: 16 * 1024 * 1024,
  maxArchiveBytes: 64 * 1024 * 1024,
  maxFilenameUtf8Bytes: 180,
} as const;

export interface StoreZipEntryInput {
  /** Preferred filename (always flattened and sanitized to a safe single-segment name). */
  filename: string;
  /** Raw bytes or UTF-8 string payload. */
  data: Uint8Array | string;
}

export interface StoreZipLimits {
  maxEntries?: number;
  maxEntryBytes?: number;
  maxArchiveBytes?: number;
}

export interface StoreZipResult {
  bytes: Uint8Array;
  entries: readonly { filename: string; byteLength: number; crc32: number }[];
}

const UTF8_ENCODER = new TextEncoder();

const WINDOWS_RESERVED_BASENAMES = new Set([
  'con',
  'prn',
  'aux',
  'nul',
  'com1',
  'com2',
  'com3',
  'com4',
  'com5',
  'com6',
  'com7',
  'com8',
  'com9',
  'lpt1',
  'lpt2',
  'lpt3',
  'lpt4',
  'lpt5',
  'lpt6',
  'lpt7',
  'lpt8',
  'lpt9',
]);

// Precomputed standard IEEE 802.3 CRC-32 lookup table (polynomial 0xEDB88320)
const CRC32_TABLE = new Uint32Array(256);
for (let i = 0; i < 256; i += 1) {
  let c = i;
  for (let k = 0; k < 8; k += 1) {
    c = (c & 1) !== 0 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
  }
  CRC32_TABLE[i] = c >>> 0;
}

/**
 * Compute standard unsigned 32-bit IEEE 802.3 CRC-32 checksum.
 */
export function crc32(bytes: Uint8Array): number {
  let crc = 0xffffffff;
  for (let i = 0; i < bytes.length; i += 1) {
    crc = CRC32_TABLE[(crc ^ bytes[i]) & 0xff] ^ (crc >>> 8);
  }
  return (crc ^ 0xffffffff) >>> 0;
}

function truncateUtf8Safe(text: string, maxBytes: number): string {
  if (utf8ByteLength(text) <= maxBytes) return text;
  let lo = 0;
  let hi = text.length;
  while (lo < hi) {
    const mid = Math.ceil((lo + hi) / 2);
    const candidate = safeTruncateGraphemes(text, mid);
    if (utf8ByteLength(candidate) <= maxBytes) {
      lo = mid;
    } else {
      hi = mid - 1;
    }
  }
  return safeTruncateGraphemes(text, lo);
}

/**
 * Sanitize an entry name into a safe, flat, cross-platform ZIP filename:
 * - Unicode NFC normalizes and strips lone surrogates / NUL / ASCII control chars.
 * - Flattens slashes/backslashes, strips drive prefixes (`C:`), and rejects `.` / `..`.
 * - Neutralizes Windows reserved device names across single and multi-extension chains
 *   (e.g. `CON`, `NUL.txt`, `COM1.tar.png`).
 * - Strips leading/trailing dots and spaces and caps UTF-8 byte length safely.
 */
export function sanitizeZipEntryName(rawName: string, fallback = 'file.bin'): string {
  const wellFormed = toWellFormedUnicode(String(rawName || '')).normalize('NFC');
  // Strip control characters and path separators by taking the safest non-traversal leaf segment
  const noCtrl = wellFormed.replace(/[\u0000-\u001f\u007f]/g, '');
  const parts = noCtrl
    .split(/[\\/]+/)
    .map((seg) => seg.replace(/^[A-Za-z]:/, '').trim())
    .filter((seg) => seg.length > 0 && seg !== '.' && seg !== '..');

  let leaf = parts.length > 0 ? parts[parts.length - 1] : '';
  leaf = leaf
    .replace(/[<>:"|?*]/g, '-')
    .replace(/\s+/g, ' ')
    .replace(/\s+\./g, '.')
    .replace(/^[.\s]+|[.\s]+$/g, '');

  if (!leaf || leaf === '.' || leaf === '..') {
    leaf = fallback;
  }

  // Neutralize Windows reserved device names on the stem before the first dot,
  // including trailing-space variants (`CON .txt`) and NFKC superscripts (`COM¹`, `LPT²`).
  const firstDot = leaf.indexOf('.');
  const firstStem = (firstDot >= 0 ? leaf.slice(0, firstDot) : leaf)
    .normalize('NFKC')
    .trim()
    .toLowerCase();
  if (WINDOWS_RESERVED_BASENAMES.has(firstStem)) {
    leaf = `_${leaf}`;
  }

  // Cap UTF-8 byte length while preserving final extension if short and safe
  if (utf8ByteLength(leaf) > STORE_ZIP_DEFAULTS.maxFilenameUtf8Bytes) {
    const lastDot = leaf.lastIndexOf('.');
    const ext = lastDot > 0 && leaf.length - lastDot <= 12 ? leaf.slice(lastDot) : '';
    const stem = ext ? leaf.slice(0, lastDot) : leaf;
    const extBytes = utf8ByteLength(ext);
    const stemBudget = Math.max(8, STORE_ZIP_DEFAULTS.maxFilenameUtf8Bytes - extBytes);
    const safeStem = truncateUtf8Safe(stem, stemBudget).replace(/[.\s]+$/g, '') || 'file';
    leaf = `${safeStem}${ext}`;
  }

  return leaf || fallback;
}

function deduplicateFilename(candidate: string, seenLower: Set<string>): string {
  const lower = candidate.toLowerCase();
  if (!seenLower.has(lower)) {
    seenLower.add(lower);
    return candidate;
  }
  const lastDot = candidate.lastIndexOf('.');
  const hasExt = lastDot > 0 && candidate.length - lastDot <= 12;
  const stem = hasExt ? candidate.slice(0, lastDot) : candidate;
  const ext = hasExt ? candidate.slice(lastDot) : '';
  for (let seq = 2; seq <= 10_000; seq += 1) {
    const suffix = `-${seq}`;
    const budget = Math.max(
      4,
      STORE_ZIP_DEFAULTS.maxFilenameUtf8Bytes - utf8ByteLength(suffix) - utf8ByteLength(ext),
    );
    const trimmedStem = truncateUtf8Safe(stem, budget).replace(/[.\s]+$/g, '') || 'file';
    const next = `${trimmedStem}${suffix}${ext}`;
    const nextLower = next.toLowerCase();
    if (!seenLower.has(nextLower)) {
      seenLower.add(nextLower);
      return next;
    }
  }
  throw new Error('store-zip-filename-collision-overflow');
}

// Deterministic valid DOS timestamp: 2026-01-01 00:00:00 (avoids wall-clock non-determinism)
const FIXED_DOS_TIME = 0x0000;
const FIXED_DOS_DATE = ((2026 - 1980) << 9) | (1 << 5) | 1;
const UTF8_FLAG = 0x0800;

/**
 * Assemble a standards-compliant PKZIP Store (method 0) archive in memory with strict
 * entry count and total archive byte ceilings (including all ZIP structural headers).
 */
export function buildStoreZipBytes(
  rawEntries: readonly StoreZipEntryInput[],
  limits: StoreZipLimits = {},
): StoreZipResult {
  const maxEntries = Math.max(1, Math.min(256, Math.floor(limits.maxEntries ?? STORE_ZIP_DEFAULTS.maxEntries)));
  const maxEntryBytes = Math.max(
    1,
    Math.min(STORE_ZIP_DEFAULTS.maxArchiveBytes, Math.floor(limits.maxEntryBytes ?? STORE_ZIP_DEFAULTS.maxEntryBytes)),
  );
  const maxArchiveBytes = Math.max(
    1,
    Math.min(256 * 1024 * 1024, Math.floor(limits.maxArchiveBytes ?? STORE_ZIP_DEFAULTS.maxArchiveBytes)),
  );

  if (!Array.isArray(rawEntries) || rawEntries.length === 0) {
    throw new Error('store-zip-empty-entries');
  }
  if (rawEntries.length > maxEntries) {
    throw new Error(`store-zip-entry-count-exceeded:${rawEntries.length}>${maxEntries}`);
  }

  interface PreparedEntry {
    filename: string;
    nameBytes: Uint8Array;
    payload: Uint8Array;
    crc: number;
    localHeaderOffset: number;
  }

  const seenLower = new Set<string>();
  const prepared: PreparedEntry[] = [];
  let runningLocalOffset = 0;
  let runningCentralSize = 0;
  const EOCD_SIZE = 22;

  for (let i = 0; i < rawEntries.length; i += 1) {
    const item = rawEntries[i];
    const safeBase = sanitizeZipEntryName(item.filename, `item-${String(i + 1).padStart(2, '0')}.bin`);
    const filename = deduplicateFilename(safeBase, seenLower);
    const nameBytes = UTF8_ENCODER.encode(filename);
    const payload =
      typeof item.data === 'string'
        ? UTF8_ENCODER.encode(toWellFormedUnicode(item.data))
        : item.data;

    if (!(payload instanceof Uint8Array)) {
      throw new Error('store-zip-invalid-payload');
    }
    if (payload.byteLength > maxEntryBytes) {
      throw new Error(`store-zip-entry-size-exceeded:${filename}:${payload.byteLength}>${maxEntryBytes}`);
    }

    const localRecordSize = 30 + nameBytes.byteLength + payload.byteLength;
    const centralRecordSize = 46 + nameBytes.byteLength;
    const projectedTotal = runningLocalOffset + localRecordSize + runningCentralSize + centralRecordSize + EOCD_SIZE;
    if (projectedTotal > maxArchiveBytes) {
      throw new Error(`store-zip-archive-size-exceeded:${projectedTotal}>${maxArchiveBytes}`);
    }

    prepared.push({
      filename,
      nameBytes,
      payload,
      crc: crc32(payload),
      localHeaderOffset: runningLocalOffset,
    });
    runningLocalOffset += localRecordSize;
    runningCentralSize += centralRecordSize;
  }

  const totalSize = runningLocalOffset + runningCentralSize + EOCD_SIZE;
  const output = new Uint8Array(totalSize);
  const view = new DataView(output.buffer);

  // 1. Write local file headers + raw payloads (Store method 0)
  let offset = 0;
  for (const entry of prepared) {
    view.setUint32(offset, 0x04034b50, true); // Local file header signature
    view.setUint16(offset + 4, 20, true); // Version needed to extract (2.0)
    view.setUint16(offset + 6, UTF8_FLAG, true); // UTF-8 filename encoding
    view.setUint16(offset + 8, 0, true); // Compression method 0 (Store)
    view.setUint16(offset + 10, FIXED_DOS_TIME, true);
    view.setUint16(offset + 12, FIXED_DOS_DATE, true);
    view.setUint32(offset + 14, entry.crc, true);
    view.setUint32(offset + 18, entry.payload.byteLength, true);
    view.setUint32(offset + 22, entry.payload.byteLength, true);
    view.setUint16(offset + 26, entry.nameBytes.byteLength, true);
    view.setUint16(offset + 28, 0, true); // Extra field length
    offset += 30;
    output.set(entry.nameBytes, offset);
    offset += entry.nameBytes.byteLength;
    output.set(entry.payload, offset);
    offset += entry.payload.byteLength;
  }

  // 2. Write central directory records
  const centralDirOffset = offset;
  for (const entry of prepared) {
    view.setUint32(offset, 0x02014b50, true); // Central directory header signature
    view.setUint16(offset + 4, 20, true); // Version made by
    view.setUint16(offset + 6, 20, true); // Version needed
    view.setUint16(offset + 8, UTF8_FLAG, true); // UTF-8 flag
    view.setUint16(offset + 10, 0, true); // Store method 0
    view.setUint16(offset + 12, FIXED_DOS_TIME, true);
    view.setUint16(offset + 14, FIXED_DOS_DATE, true);
    view.setUint32(offset + 16, entry.crc, true);
    view.setUint32(offset + 20, entry.payload.byteLength, true);
    view.setUint32(offset + 24, entry.payload.byteLength, true);
    view.setUint16(offset + 28, entry.nameBytes.byteLength, true);
    view.setUint16(offset + 30, 0, true); // Extra length
    view.setUint16(offset + 32, 0, true); // File comment length
    view.setUint16(offset + 34, 0, true); // Disk number start
    view.setUint16(offset + 36, 0, true); // Internal file attributes
    view.setUint32(offset + 38, 0, true); // External file attributes
    view.setUint32(offset + 42, entry.localHeaderOffset, true);
    offset += 46;
    output.set(entry.nameBytes, offset);
    offset += entry.nameBytes.byteLength;
  }

  const centralDirSize = offset - centralDirOffset;

  // 3. Write End of Central Directory (EOCD) record
  view.setUint32(offset, 0x06054b50, true); // EOCD signature
  view.setUint16(offset + 4, 0, true); // Number of this disk
  view.setUint16(offset + 6, 0, true); // Disk with start of central dir
  view.setUint16(offset + 8, prepared.length, true); // Entries on this disk
  view.setUint16(offset + 10, prepared.length, true); // Total entries
  view.setUint32(offset + 12, centralDirSize, true);
  view.setUint32(offset + 16, centralDirOffset, true);
  view.setUint16(offset + 20, 0, true); // Comment length

  return {
    bytes: output,
    entries: prepared.map((e) => ({
      filename: e.filename,
      byteLength: e.payload.byteLength,
      crc32: e.crc,
    })),
  };
}
