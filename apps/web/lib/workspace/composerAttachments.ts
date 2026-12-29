import { MAX_UPLOAD_BYTES } from './uploads.ts';

export { MAX_UPLOAD_BYTES };
export const MAX_STAGED_ATTACHMENTS = 6;

export type AttachmentUploadStatus = 'staged' | 'uploading' | 'converting' | 'uploaded' | 'error';

export interface UploadedAttachmentReceipt {
  uploadId: string;
  path: string;
  companion?: string;
  conversion: string;
  byteLength: number;
  sha256?: string;
}

export interface StagedAttachment {
  id: string;
  file: File;
  name: string;
  size: number;
  mediaType: string;
  isImage: boolean;
  previewUrl: string | null;
  status: AttachmentUploadStatus;
  error?: string;
  receipt?: UploadedAttachmentReceipt;
  uploadedSessionId?: string;
}

export interface ObjectUrlLifecycle {
  createObjectURL?: (file: Blob) => string;
  revokeObjectURL?: (url: string) => void;
}

export interface StageAttachmentsResult {
  next: StagedAttachment[];
  addedCount: number;
  rejectedTooLarge: string[];
  rejectedTooManyCount: number;
  skippedDuplicates: string[];
}

const PREVIEWABLE_IMAGE_MIMES = new Set([
  'image/png',
  'image/jpeg',
  'image/jpg',
  'image/webp',
  'image/gif',
  'image/avif',
  'image/bmp',
]);

const PREVIEWABLE_IMAGE_EXTS = new Set(['png', 'jpg', 'jpeg', 'webp', 'gif', 'avif', 'bmp']);

const MIME_TO_EXT: Record<string, string> = {
  'image/png': 'png',
  'image/jpeg': 'jpg',
  'image/jpg': 'jpg',
  'image/webp': 'webp',
  'image/gif': 'gif',
  'image/avif': 'avif',
  'image/bmp': 'bmp',
  'image/heic': 'heic',
  'image/heif': 'heif',
  'image/tiff': 'tiff',
  'image/svg+xml': 'svg',
  'application/pdf': 'pdf',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'docx',
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'xlsx',
  'application/vnd.openxmlformats-officedocument.presentationml.presentation': 'pptx',
  'text/plain': 'txt',
  'text/markdown': 'md',
  'text/csv': 'csv',
  'application/json': 'json',
};

const GENERIC_PASTED_IMAGE_NAMES = new Set(['', 'image.png', 'image.jpg', 'image.jpeg', 'image.webp', 'image.gif', 'blob']);

function defaultCreateObjectURL(file: Blob): string {
  return typeof URL !== 'undefined' && typeof URL.createObjectURL === 'function'
    ? URL.createObjectURL(file)
    : '';
}

function defaultRevokeObjectURL(url: string): void {
  if (url && typeof URL !== 'undefined' && typeof URL.revokeObjectURL === 'function') {
    URL.revokeObjectURL(url);
  }
}

export function isPreviewableImageFile(file: Pick<File, 'name' | 'type'>): boolean {
  const mt = (file.type || '').trim().toLowerCase();
  if (PREVIEWABLE_IMAGE_MIMES.has(mt)) return true;
  if (mt && !mt.startsWith('image/')) return false;
  if (mt === 'image/svg+xml') return false;
  const name = (file.name || '').trim().toLowerCase();
  const dot = name.lastIndexOf('.');
  if (dot < 0 || dot === name.length - 1) return false;
  return PREVIEWABLE_IMAGE_EXTS.has(name.slice(dot + 1));
}

export function formatAttachmentBytes(bytes: number): string {
  const safe = Number.isFinite(bytes) && bytes > 0 ? bytes : 0;
  if (safe < 1024) return `${Math.round(safe)} B`;
  if (safe < 1024 * 1024) {
    const kb = safe / 1024;
    return kb >= 100 ? `${Math.round(kb)} KB` : `${kb.toFixed(1)} KB`;
  }
  const mb = safe / (1024 * 1024);
  return mb >= 10 ? `${mb.toFixed(1)} MB` : `${mb.toFixed(2)} MB`;
}

function makeAttachmentId(nextId?: () => string): string {
  if (nextId) return nextId();
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return `att_${crypto.randomUUID()}`;
  }
  return `att_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;
}

function isSameFileCandidate(existing: StagedAttachment, incoming: File, displayName: string): boolean {
  return (
    existing.name === displayName &&
    existing.size === incoming.size &&
    existing.file.lastModified === incoming.lastModified
  );
}

/**
 * Validate and stage incoming files upfront (size <= 16 MiB, batch cap <= 6, dedupe exact files),
 * allocating preview ObjectURLs only for accepted raster images.
 */
export function stageAttachmentFiles(
  existing: readonly StagedAttachment[],
  incoming: Iterable<File>,
  opts?: ObjectUrlLifecycle & {
    maxCount?: number;
    maxBytes?: number;
    nextId?: () => string;
  },
): StageAttachmentsResult {
  const maxCount = opts?.maxCount ?? MAX_STAGED_ATTACHMENTS;
  const maxBytes = opts?.maxBytes ?? MAX_UPLOAD_BYTES;
  const createUrl = opts?.createObjectURL ?? defaultCreateObjectURL;

  const next = [...existing];
  const rejectedTooLarge: string[] = [];
  const skippedDuplicates: string[] = [];
  let rejectedTooManyCount = 0;
  let addedCount = 0;

  for (const file of incoming) {
    if (!file) continue;
    const displayName = file.name?.trim() || 'upload.bin';

    if (file.size > maxBytes) {
      rejectedTooLarge.push(displayName);
      continue;
    }

    if (next.some((item) => isSameFileCandidate(item, file, displayName))) {
      skippedDuplicates.push(displayName);
      continue;
    }

    if (next.length >= maxCount) {
      rejectedTooManyCount += 1;
      continue;
    }

    const isImage = isPreviewableImageFile(file);
    let previewUrl: string | null = null;
    if (isImage) {
      const url = createUrl(file);
      previewUrl = url || null;
    }

    next.push({
      id: makeAttachmentId(opts?.nextId),
      file,
      name: displayName,
      size: file.size,
      mediaType: file.type || '',
      isImage,
      previewUrl,
      status: 'staged',
    });
    addedCount += 1;
  }

  return {
    next,
    addedCount,
    rejectedTooLarge,
    rejectedTooManyCount,
    skippedDuplicates,
  };
}

export function removeStagedAttachment(
  existing: readonly StagedAttachment[],
  id: string,
  revokeObjectURL: (url: string) => void = defaultRevokeObjectURL,
): StagedAttachment[] {
  const next: StagedAttachment[] = [];
  for (const item of existing) {
    if (item.id === id) {
      if (item.previewUrl) revokeObjectURL(item.previewUrl);
      continue;
    }
    next.push(item);
  }
  return next;
}

export function clearStagedAttachments(
  existing: readonly StagedAttachment[],
  revokeObjectURL: (url: string) => void = defaultRevokeObjectURL,
): StagedAttachment[] {
  for (const item of existing) {
    if (item.previewUrl) revokeObjectURL(item.previewUrl);
  }
  return [];
}

export interface ClipboardDataLike {
  items?: ArrayLike<{ kind: string; type?: string; getAsFile: () => File | null }>;
  files?: ArrayLike<File>;
  getData?: (format: string) => string;
}

/**
 * Extract files from a paste event while avoiding hijacking spreadsheet/rich-text pastes
 * that bundle a generic bitmap thumbnail alongside meaningful plain text.
 * Assigns collision-free filenames to unnamed or duplicate generic clipboard screenshots.
 */
export function extractClipboardFiles(
  clipboardData: ClipboardDataLike | null | undefined,
  existingNames: readonly string[] = [],
  now = Date.now(),
): { files: File[]; shouldPreventDefault: boolean } {
  if (!clipboardData) return { files: [], shouldPreventDefault: false };

  const rawFiles: File[] = [];
  if (clipboardData.items && clipboardData.items.length > 0) {
    for (let i = 0; i < clipboardData.items.length; i += 1) {
      const item = clipboardData.items[i];
      if (item?.kind === 'file') {
        const f = item.getAsFile();
        if (f) rawFiles.push(f);
      }
    }
  }
  if (rawFiles.length === 0 && clipboardData.files && clipboardData.files.length > 0) {
    for (let i = 0; i < clipboardData.files.length; i += 1) {
      const f = clipboardData.files[i];
      if (f) rawFiles.push(f);
    }
  }
  if (rawFiles.length === 0) {
    return { files: [], shouldPreventDefault: false };
  }

  const plainText = (clipboardData.getData?.('text/plain') ?? '').trim();
  const normalizedNames = new Set(rawFiles.map((f) => (f.name || '').trim()).filter(Boolean));
  const plainMatchesFilenames =
    plainText.length > 0 &&
    plainText
      .split(/\r?\n/)
      .map((line) => line.trim())
      .filter(Boolean)
      .every((line) => normalizedNames.has(line));
  const allGenericImages = rawFiles.every(
    (f) => f.type.startsWith('image/') && GENERIC_PASTED_IMAGE_NAMES.has((f.name || '').trim().toLowerCase()),
  );

  // Rich text / spreadsheet table paste often includes a fallback PNG alongside full plain text.
  if (plainText && !plainMatchesFilenames && allGenericImages) {
    return { files: [], shouldPreventDefault: false };
  }

  const usedNames = new Set(existingNames.map((n) => n.toLowerCase()));
  const normalized: File[] = [];
  let seq = 1;
  for (const file of rawFiles) {
    const rawName = (file.name || '').trim();
    const lower = rawName.toLowerCase();
    const needsUniqueName = !rawName || (GENERIC_PASTED_IMAGE_NAMES.has(lower) && usedNames.has(lower));
    if (!needsUniqueName) {
      usedNames.add(lower);
      normalized.push(file);
      continue;
    }
    const rawExt = rawName.includes('.')
      ? (rawName.split('.').pop() ?? '').replace(/[^a-zA-Z0-9]/g, '').slice(0, 12)
      : '';
    const ext = MIME_TO_EXT[(file.type || '').toLowerCase()] || rawExt || 'bin';
    const prefix = file.type.startsWith('image/') ? 'pasted-image' : 'pasted-file';
    let candidate = `${prefix}-${now.toString(36)}-${seq}.${ext}`;
    while (usedNames.has(candidate.toLowerCase())) {
      seq += 1;
      candidate = `${prefix}-${now.toString(36)}-${seq}.${ext}`;
    }
    seq += 1;
    usedNames.add(candidate.toLowerCase());
    normalized.push(new File([file], candidate, { type: file.type, lastModified: file.lastModified || now }));
  }

  const shouldPreventDefault = !plainText || plainMatchesFilenames;
  return { files: normalized, shouldPreventDefault };
}

export interface DropDataTransferItemLike {
  kind: string;
  getAsFile: () => File | null;
  webkitGetAsEntry?: () => { isDirectory?: boolean; name?: string } | null;
}

export interface DropDataTransferLike {
  items?: ArrayLike<DropDataTransferItemLike>;
  files?: ArrayLike<File>;
}

/**
 * Extract regular files from a drop event while rejecting OS directories upfront
 * via `webkitGetAsEntry()?.isDirectory` when exposed by the browser.
 */
export function extractDroppedFiles(
  dataTransfer: DropDataTransferLike | null | undefined,
): { files: File[]; rejectedDirectories: string[] } {
  if (!dataTransfer) return { files: [], rejectedDirectories: [] };

  const files: File[] = [];
  const rejectedDirectories: string[] = [];

  if (dataTransfer.items && dataTransfer.items.length > 0) {
    let sawFileItem = false;
    for (let i = 0; i < dataTransfer.items.length; i += 1) {
      const item = dataTransfer.items[i];
      if (!item || item.kind !== 'file') continue;
      sawFileItem = true;
      let entry: { isDirectory?: boolean; name?: string } | null = null;
      try {
        entry = item.webkitGetAsEntry?.() ?? null;
      } catch {
        entry = null;
      }
      if (entry?.isDirectory) {
        const fallbackFile = item.getAsFile();
        rejectedDirectories.push(entry.name?.trim() || fallbackFile?.name?.trim() || 'folder');
        continue;
      }
      const f = item.getAsFile();
      if (f) files.push(f);
    }
    if (sawFileItem) {
      return { files, rejectedDirectories };
    }
  }

  if (dataTransfer.files && dataTransfer.files.length > 0) {
    for (let i = 0; i < dataTransfer.files.length; i += 1) {
      const f = dataTransfer.files[i];
      if (f) files.push(f);
    }
  }

  return { files, rejectedDirectories };
}

const SANDBOX_UPLOADS_PREFIX = '/mnt/user-data/uploads/';

export function isValidSandboxUploadPath(value: unknown): value is string {
  if (typeof value !== 'string' || !value.startsWith(SANDBOX_UPLOADS_PREFIX)) return false;
  const basename = value.slice(SANDBOX_UPLOADS_PREFIX.length);
  if (!basename || basename === '.' || basename === '..') return false;
  if (basename.includes('/') || basename.includes('\\') || basename.includes('`')) return false;
  if (/[\u0000-\u001f\u007f]/.test(basename)) return false;
  return true;
}

export function parseUploadReceipt(
  raw: Record<string, unknown>,
  fallbackByteLength: number,
): UploadedAttachmentReceipt {
  const path = isValidSandboxUploadPath(raw.path) ? raw.path : '';
  if (!path) {
    throw new Error('invalid-upload-receipt');
  }
  const uploadId = typeof raw.upload_id === 'string' ? raw.upload_id : '';
  const companion = isValidSandboxUploadPath(raw.companion) ? raw.companion : undefined;
  const conversion = typeof raw.conversion === 'string' ? raw.conversion : 'unsupported';
  const byteLength =
    typeof raw.byte_length === 'number' && Number.isFinite(raw.byte_length) && raw.byte_length >= 0
      ? raw.byte_length
      : fallbackByteLength;
  const sha256 = typeof raw.sha256 === 'string' ? raw.sha256 : undefined;
  return { uploadId, path, companion, conversion, byteLength, sha256 };
}

export interface UploadedPromptAttachmentItem {
  filename: string;
  size: number;
  path: string;
  companion?: string;
  conversion?: string;
}

/**
 * Compose the user message sent to Veronica when attachments are present:
 * - Keeps the user's prompt verbatim at the top (or falls back to a localized default instruction)
 * - Appends exact `/mnt/user-data/uploads/...` paths and any extracted Markdown companion paths
 *   so the agent immediately inspects the exact sandbox files.
 */
export function formatPromptWithUploadedAttachments(params: {
  userPrompt: string;
  defaultPrompt: string;
  uploads: readonly UploadedPromptAttachmentItem[];
  locale: 'zh-CN' | 'en';
}): string {
  const basePrompt = params.userPrompt.trim() || params.defaultPrompt.trim();
  if (params.uploads.length === 0) return basePrompt;

  const isZh = params.locale === 'zh-CN';
  const header = isZh ? '[已上传文件]' : '[Uploaded Files]';
  const lines = params.uploads.map((item) => {
    const safeName = item.filename.replace(/[\r\n`]+/g, ' ').trim() || 'upload.bin';
    const sizeLabel = formatAttachmentBytes(item.size);
    let suffix = '';
    if (item.companion) {
      if (item.conversion === 'partial') {
        suffix = isZh
          ? `（部分 Markdown 提取文本：\`${item.companion}\`，必要时请对照原件）`
          : ` (partial Markdown extract: \`${item.companion}\`; check original if needed)`;
      } else {
        suffix = isZh
          ? `（Markdown 提取文本：\`${item.companion}\`）`
          : ` (Markdown companion: \`${item.companion}\`)`;
      }
    } else if (item.conversion === 'pending') {
      suffix = isZh
        ? '（文本提取仍在进行中，可直接读取原件）'
        : ' (text extraction in progress; original file is ready)';
    }
    return isZh
      ? `- ${safeName} (${sizeLabel})：\`${item.path}\`${suffix}`
      : `- ${safeName} (${sizeLabel}): \`${item.path}\`${suffix}`;
  });

  return `${basePrompt}\n\n${header}\n${lines.join('\n')}`;
}

export type UploadErrorKind =
  | 'too-large'
  | 'quota'
  | 'permission'
  | 'human-control'
  | 'cancelled'
  | 'unavailable'
  | 'unknown';

export function classifyUploadErrorKind(error: unknown): UploadErrorKind {
  const msg = (error instanceof Error ? error.message : String(error ?? '')).toLowerCase();
  if (msg.includes('upload-cancelled') || msg.includes('abort')) return 'cancelled';
  if (msg.includes('upload-too-large')) return 'too-large';
  if (msg.includes('upload-quota')) return 'quota';
  if (msg.includes('human-control') || msg.includes('human_control') || msg.includes('takeover')) {
    return 'human-control';
  }
  if (
    msg.includes('permission') ||
    msg.includes('entitlement') ||
    msg.includes('forbidden') ||
    msg.includes('403') ||
    msg.includes('unauthorized') ||
    msg.includes('401') ||
    msg.includes('hitl')
  ) {
    return 'permission';
  }
  if (
    error instanceof TypeError ||
    msg.includes('transport') ||
    msg.includes('network') ||
    msg.includes('sandbox-unconfigured') ||
    msg.includes('not-configured') ||
    msg.includes('sandbox-unreachable') ||
    msg.includes('unavailable') ||
    msg.includes('failed to fetch') ||
    msg.includes('internal-server') ||
    msg.includes('500') ||
    msg.includes('502') ||
    msg.includes('503') ||
    msg.includes('504')
  ) {
    return 'unavailable';
  }
  return 'unknown';
}
