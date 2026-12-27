import type { SaveMode, XlsxEditCell } from './contract';

export type XlsxEditableValueType = 'string' | 'number' | 'boolean' | 'empty';

export interface XlsxPendingCellEdit {
  sheet_r_id: string;
  cell_ref: string;
  rawInput: string;
  valueType: XlsxEditableValueType;
  expected_sha256: string;
}

export const XLSX_NUMBER_LITERAL_RE = /^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]{1,3})?$/;
export const XLSX_NUMBER_MAX_LEN = 64;
export const XLSX_NUMBER_MAX_ABS_EXP = 308;

export function resolveInitialXlsxCellType(
  cell?: Pick<XlsxEditCell, 'raw_type'> | null,
): XlsxEditableValueType {
  if (!cell) return 'string';
  if (cell.raw_type === 'number' || cell.raw_type === 'boolean' || cell.raw_type === 'string') {
    return cell.raw_type;
  }
  return 'string';
}

export function isValidXlsxNumberString(raw: string): boolean {
  const s = raw.trim();
  if (!s || s.length > XLSX_NUMBER_MAX_LEN) return false;
  if (!XLSX_NUMBER_LITERAL_RE.test(s)) return false;
  const expIdx = s.search(/[eE]/);
  if (expIdx >= 0) {
    const expVal = Number.parseInt(s.slice(expIdx + 1), 10);
    if (!Number.isFinite(expVal) || Math.abs(expVal) > XLSX_NUMBER_MAX_ABS_EXP) {
      return false;
    }
  }
  return Number.isFinite(Number(s));
}

export function exceedsExcelNumericPrecision(raw: string): boolean {
  const s = raw.trim();
  if (!XLSX_NUMBER_LITERAL_RE.test(s)) return false;
  const mantissa = s.split(/[eE]/)[0].replace(/^-/, '');
  const digitsOnly = mantissa.replace('.', '').replace(/^0+/, '');
  const trimmed = mantissa.includes('.') ? digitsOnly.replace(/0+$/, '') : digitsOnly;
  return trimmed.length > 15;
}

export function normalizeXlsxBooleanString(raw: string): boolean | null {
  const lowered = raw.trim().toLowerCase();
  if (lowered === 'true' || lowered === '1') return true;
  if (lowered === 'false' || lowered === '0') return false;
  return null;
}

export function isXlsxCellDraftDirty(
  draft: { rawInput: string; valueType: XlsxEditableValueType },
  originalCell?: Pick<XlsxEditCell, 'raw_type' | 'display'> | null,
): boolean {
  if (!originalCell || originalCell.raw_type === 'empty') {
    if (draft.valueType === 'empty') return false;
    if (draft.valueType === 'string' && draft.rawInput === '') return false;
    return true;
  }

  const origType = resolveInitialXlsxCellType(originalCell);
  if (draft.valueType !== origType) return true;
  if (origType === 'boolean') {
    const draftBool = normalizeXlsxBooleanString(draft.rawInput);
    const origBool = normalizeXlsxBooleanString(originalCell.display);
    if (draftBool === null || origBool === null) {
      return draft.rawInput !== originalCell.display;
    }
    return draftBool !== origBool;
  }
  return draft.rawInput !== originalCell.display;
}

export function buildXlsxPatchOperation(
  entry: XlsxPendingCellEdit,
): { ok: true; op: Record<string, unknown> } | { ok: false; error: string } {
  if (entry.valueType === 'empty') {
    return {
      ok: true,
      op: {
        op: 'xlsx_set_cell',
        sheet_r_id: entry.sheet_r_id,
        cell_ref: entry.cell_ref,
        value_type: 'empty',
        value: null,
        expected_sha256: entry.expected_sha256,
      },
    };
  }
  if (entry.valueType === 'string') {
    return {
      ok: true,
      op: {
        op: 'xlsx_set_cell',
        sheet_r_id: entry.sheet_r_id,
        cell_ref: entry.cell_ref,
        value_type: 'string',
        value: entry.rawInput,
        expected_sha256: entry.expected_sha256,
      },
    };
  }
  if (entry.valueType === 'number') {
    const trimmed = entry.rawInput.trim();
    if (!isValidXlsxNumberString(trimmed)) {
      return { ok: false, error: `invalid-number:${entry.cell_ref}` };
    }
    return {
      ok: true,
      op: {
        op: 'xlsx_set_cell',
        sheet_r_id: entry.sheet_r_id,
        cell_ref: entry.cell_ref,
        value_type: 'number',
        value: trimmed,
        expected_sha256: entry.expected_sha256,
      },
    };
  }
  const parsedBool = normalizeXlsxBooleanString(entry.rawInput);
  if (parsedBool === null) {
    return { ok: false, error: `invalid-boolean:${entry.cell_ref}` };
  }
  return {
    ok: true,
    op: {
      op: 'xlsx_set_cell',
      sheet_r_id: entry.sheet_r_id,
      cell_ref: entry.cell_ref,
      value_type: 'boolean',
      value: parsedBool,
      expected_sha256: entry.expected_sha256,
    },
  };
}

export function resolveOfficePatchSaveMode(
  allowedModes: readonly SaveMode[],
  selectedMode?: SaveMode | null,
): SaveMode {
  if (selectedMode && allowedModes.includes(selectedMode)) {
    return selectedMode;
  }
  if (allowedModes.includes('in_place_overwrite')) {
    return 'in_place_overwrite';
  }
  return allowedModes[0] ?? 'in_place_overwrite';
}

export function buildNonCollidingCopyFilename(
  filename: string,
  now: Date = new Date(),
  suffix?: string,
): string {
  const base = filename.split(/[\\/]/).pop()?.trim() || 'document.xlsx';
  const dotIdx = base.lastIndexOf('.');
  const stem = dotIdx > 0 ? base.slice(0, dotIdx) : base;
  const ext = dotIdx > 0 ? base.slice(dotIdx) : '';
  const pad = (n: number) => String(n).padStart(2, '0');
  const stamp = [
    now.getUTCFullYear(),
    pad(now.getUTCMonth() + 1),
    pad(now.getUTCDate()),
    '-',
    pad(now.getUTCHours()),
    pad(now.getUTCMinutes()),
    pad(now.getUTCSeconds()),
  ].join('');
  const rand =
    suffix ??
    Math.floor(Math.random() * 0xffff)
      .toString(16)
      .padStart(4, '0');
  return `${stem}.copy-${stamp}-${rand}${ext}`;
}
