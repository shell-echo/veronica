import type { PreviewDescriptor } from './contract';

export type UnifiedOfficeEditBackend = 'office_engine' | 'native_ooxml' | 'none';

export type DocxParagraphVariant = 'title' | 'h1' | 'h2' | 'h3' | 'list' | 'quote' | 'body';

export type SpreadsheetNavDirection = 'up' | 'down' | 'left' | 'right' | 'tab' | 'shift-tab' | 'enter';

const OFFICE_FORMATS = new Set(['docx', 'pptx', 'xlsx', 'odt', 'odp', 'ods']);

/**
 * Resolves the single unified editing backend for an Office suite document.
 *
 * Veronica intentionally exposes ONE unified "Edit" entry for Office files
 * (never splitting into separate "Quick Edit" vs "Pro Engine" buttons):
 * 1. When a governed Boundary-4 Office engine (Collabora/ONLYOFFICE) is configured
 *    and permitted for in-place editing, "Edit" launches it directly in edit mode.
 * 2. Otherwise, when lossless native OOXML editing (`office_patch`) is permitted
 *    (zero-external-dependency deployments or save-as-only delivery revisions),
 *    "Edit" opens Veronica's unified native Office editor.
 */
export function resolveUnifiedOfficeEditBackend(
  descriptor: Pick<
    PreviewDescriptor,
    'source' | 'representation' | 'allowed_actions' | 'edit_capability' | 'office_session_url' | 'office_patch'
  >,
): UnifiedOfficeEditBackend {
  if (descriptor.source.kind === 'share_snapshot') {
    return 'none';
  }
  const fmt = descriptor.representation.format;
  if (!OFFICE_FORMATS.has(fmt)) {
    return 'none';
  }

  if (
    Boolean(descriptor.office_session_url) &&
    descriptor.allowed_actions.edit_in_place &&
    descriptor.edit_capability.edit_mode === 'office_session'
  ) {
    return 'office_engine';
  }

  const patch = descriptor.office_patch;
  if (
    patch &&
    patch.save_modes.length > 0 &&
    ((fmt === 'xlsx' && patch.operations.includes('xlsx_set_cell')) ||
      (fmt === 'pptx' && patch.operations.includes('pptx_set_text')) ||
      (fmt === 'docx' && patch.operations.includes('docx_set_paragraph')))
  ) {
    return 'native_ooxml';
  }

  return 'none';
}

export function isOfficeEditSaveAsOnly(
  descriptor: Pick<PreviewDescriptor, 'office_patch'>,
  backend: UnifiedOfficeEditBackend,
): boolean {
  if (backend !== 'native_ooxml') return false;
  const modes = descriptor.office_patch?.save_modes ?? [];
  return modes.length > 0 && !modes.includes('in_place_overwrite');
}

export function classifyDocxParagraphVariant(style: string | null | undefined): DocxParagraphVariant {
  const s = (style || '').trim().toLowerCase().replace(/[\s_-]+/g, '');
  if (!s || s === 'normal' || s === 'bodytext') return 'body';
  if (s === 'title' || s === 'subtitle') return 'title';
  if (s === 'heading1' || s === 'h1' || s === 'tocheading') return 'h1';
  if (s === 'heading2' || s === 'h2') return 'h2';
  if (s.startsWith('heading') || s === 'h3' || s === 'h4') return 'h3';
  if (s.includes('list') || s.includes('bullet')) return 'list';
  if (s.includes('quote') || s.includes('citation')) return 'quote';
  return 'body';
}

export function moveSpreadsheetSelection(
  current: { row: number; col: number } | null,
  direction: SpreadsheetNavDirection,
  bounds: { maxRow: number; maxCol: number },
): { row: number; col: number } {
  const maxRow = Math.max(1, bounds.maxRow);
  const maxCol = Math.max(1, bounds.maxCol);
  if (!current) {
    return { row: 1, col: 1 };
  }
  let { row, col } = current;
  row = Math.min(maxRow, Math.max(1, row));
  col = Math.min(maxCol, Math.max(1, col));

  switch (direction) {
    case 'up':
      return { row: Math.max(1, row - 1), col };
    case 'down':
    case 'enter':
      return { row: Math.min(maxRow, row + 1), col };
    case 'left':
      return { row, col: Math.max(1, col - 1) };
    case 'right':
      return { row, col: Math.min(maxCol, col + 1) };
    case 'tab':
      if (col < maxCol) return { row, col: col + 1 };
      if (row < maxRow) return { row: row + 1, col: 1 };
      return { row, col };
    case 'shift-tab':
      if (col > 1) return { row, col: col - 1 };
      if (row > 1) return { row: row - 1, col: maxCol };
      return { row, col };
  }
}

export function estimateParagraphRows(text: string, variant: DocxParagraphVariant): number {
  const charsPerLine = variant === 'title' ? 32 : variant === 'h1' ? 40 : variant === 'h2' ? 48 : 68;
  const approxLines = Math.max(1, Math.ceil((text.length || 1) / charsPerLine));
  return Math.min(12, Math.max(variant === 'body' ? 2 : 1, approxLines));
}
