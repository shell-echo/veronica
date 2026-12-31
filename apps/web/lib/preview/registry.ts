/**
 * Typed PreviewRendererRegistry enforcing privilege narrowing and exhaustive dispatch (P2-03).
 *
 * Only trusted built-in renderers may execute in the Studio host page.
 * Renderers may narrow isolation/capabilities relative to the server descriptor,
 * never widen them.
 *
 * Structured edit support is evaluated per exact format + server `office_patch.operations`
 * + permitted save modes + caller actions, preserving Veronica's single unified
 * professional Office editing UX (zero Quick Edit split).
 */

import {
  resolveEffectiveIsolationTier,
  type IsolationTier,
  type OfficePatchOperationKind,
  type PreviewDescriptor,
  type PreviewFormat,
} from './contract.ts';

export type BuiltinRendererId =
  | 'monaco_code'
  | 'markdown_view'
  | 'html_isolated'
  | 'svg_isolated'
  | 'structured_json_yaml'
  | 'tabular_grid'
  | 'raster_image'
  | 'pdf_pages'
  | 'media_stream'
  | 'office_document'
  | 'binary_fallback';

export interface PreviewRendererRegistration {
  id: BuiltinRendererId;
  formats: readonly PreviewFormat[];
  maxAllowedIsolationTier: IsolationTier;
  supportsSplitEdit: boolean;
  /**
   * Whether any format handled by this renderer can support structured editing
   * when authorized by the server descriptor (`office_patch.operations`, `save_modes`,
   * and `allowed_actions`). Always evaluate per-descriptor via `resolveStructuredEditSupport`.
   */
  supportsStructuredEdit: boolean;
}

const ISOLATION_RANK: Record<IsolationTier, number> = {
  trusted_ui: 0,
  media_element: 1,
  static_sandbox_iframe: 2,
  isolated_origin_iframe: 3,
  office_engine_frame: 4,
};

const OFFICE_PATCH_OPS_BY_FORMAT: Readonly<Partial<Record<PreviewFormat, readonly OfficePatchOperationKind[]>>> = {
  xlsx: ['xlsx_set_cell'],
  docx: ['docx_set_paragraph'],
  pptx: ['pptx_set_text', 'pptx_set_notes', 'pptx_reorder_slides'],
};

const BUILTIN_RENDERERS: readonly PreviewRendererRegistration[] = [
  {
    id: 'monaco_code',
    formats: ['code', 'text'],
    maxAllowedIsolationTier: 'trusted_ui',
    supportsSplitEdit: false,
    supportsStructuredEdit: false,
  },
  {
    id: 'markdown_view',
    formats: ['markdown'],
    maxAllowedIsolationTier: 'trusted_ui',
    supportsSplitEdit: true,
    supportsStructuredEdit: false,
  },
  {
    id: 'html_isolated',
    formats: ['html'],
    maxAllowedIsolationTier: 'isolated_origin_iframe',
    supportsSplitEdit: false,
    supportsStructuredEdit: false,
  },
  {
    id: 'svg_isolated',
    formats: ['svg'],
    maxAllowedIsolationTier: 'static_sandbox_iframe',
    supportsSplitEdit: false,
    supportsStructuredEdit: false,
  },
  {
    id: 'structured_json_yaml',
    formats: ['json', 'yaml'],
    maxAllowedIsolationTier: 'trusted_ui',
    supportsSplitEdit: false,
    supportsStructuredEdit: true,
  },
  {
    id: 'tabular_grid',
    formats: ['csv', 'tsv', 'xlsx', 'ods'],
    maxAllowedIsolationTier: 'office_engine_frame',
    supportsSplitEdit: false,
    supportsStructuredEdit: true,
  },
  {
    id: 'raster_image',
    formats: ['image'],
    maxAllowedIsolationTier: 'media_element',
    supportsSplitEdit: false,
    supportsStructuredEdit: false,
  },
  {
    id: 'pdf_pages',
    formats: ['pdf'],
    maxAllowedIsolationTier: 'trusted_ui',
    supportsSplitEdit: false,
    supportsStructuredEdit: false,
  },
  {
    id: 'media_stream',
    formats: ['video', 'audio'],
    maxAllowedIsolationTier: 'media_element',
    supportsSplitEdit: false,
    supportsStructuredEdit: false,
  },
  {
    id: 'office_document',
    formats: ['docx', 'pptx', 'odt', 'odp'],
    maxAllowedIsolationTier: 'office_engine_frame',
    supportsSplitEdit: false,
    supportsStructuredEdit: true,
  },
  {
    id: 'binary_fallback',
    formats: ['binary'],
    maxAllowedIsolationTier: 'trusted_ui',
    supportsSplitEdit: false,
    supportsStructuredEdit: false,
  },
];

export interface ResolvedRendererSelection {
  renderer: PreviewRendererRegistration;
  effectiveIsolationTier: IsolationTier;
  allowRender: boolean;
  /**
   * Descriptor-level runtime evaluation of structured editing capability
   * (format + server `office_patch.operations` + save modes + permissions).
   */
  supportsStructuredEdit: boolean;
}

export type PreviewRendererDispatchTable<TResult> = Record<
  BuiltinRendererId,
  (selection: ResolvedRendererSelection) => TResult
>;

function hasPermittedSaveAction(
  descriptor: Pick<PreviewDescriptor, 'allowed_actions'>,
  saveModes: readonly string[],
): boolean {
  if (saveModes.length === 0) return false;
  const actions = descriptor.allowed_actions;
  return saveModes.some((mode) => {
    if (mode === 'in_place_overwrite') return Boolean(actions.edit_in_place);
    if (mode === 'save_as_new_revision') return Boolean(actions.save_as_new_revision);
    if (mode === 'save_as_copy') return Boolean(actions.save_as_copy);
    return false;
  });
}

/**
 * Evaluates structured edit support fail-closed for a specific server descriptor.
 * - Share snapshots are strictly read-only.
 * - OOXML formats (`xlsx`, `docx`, `pptx`) require explicit server `office_patch.operations`
 *   matching the exact format plus at least one permitted save mode matching `allowed_actions`.
 * - ODF formats (`odt`, `odp`, `ods`) edit online via WOPI/ONLYOFFICE `office_session`;
 *   native structured OOXML `office_patch` remains scoped to `docx`/`pptx`/`xlsx` (`false` here).
 * - Text-structured formats (`json`, `yaml`, `csv`, `tsv`) require `structured_or_source`
 *   edit mode plus at least one permitted save mode matching `allowed_actions`.
 */
export function resolveStructuredEditSupport(
  descriptor: Pick<
    PreviewDescriptor,
    'source' | 'representation' | 'allowed_actions' | 'edit_capability' | 'office_patch'
  >,
  registration?: PreviewRendererRegistration,
): boolean {
  if (registration && !registration.supportsStructuredEdit) {
    return false;
  }
  if (descriptor.source.kind === 'share_snapshot') {
    return false;
  }
  const fmt = descriptor.representation.format;

  // OOXML structured patch path (`xlsx`, `docx`, `pptx`)
  const requiredPatchOps = OFFICE_PATCH_OPS_BY_FORMAT[fmt];
  if (requiredPatchOps) {
    const patch = descriptor.office_patch;
    if (!patch || !requiredPatchOps.some((op) => patch.operations.includes(op))) {
      return false;
    }
    return hasPermittedSaveAction(descriptor, patch.save_modes);
  }

  // ODF online editing runs via WOPI/ONLYOFFICE `office_session`; native structured OOXML
  // `office_patch` remains scoped to `docx`/`pptx`/`xlsx`.
  if (fmt === 'odt' || fmt === 'odp' || fmt === 'ods') {
    return false;
  }

  // Structured text formats (`json`, `yaml`, `csv`, `tsv`)
  if (fmt === 'json' || fmt === 'yaml' || fmt === 'csv' || fmt === 'tsv') {
    if (descriptor.edit_capability.edit_mode !== 'structured_or_source') {
      return false;
    }
    return hasPermittedSaveAction(descriptor, descriptor.edit_capability.save_modes);
  }

  return false;
}

export function resolvePreviewRenderer(
  descriptor: PreviewDescriptor,
  browserCaps: {
    hasDedicatedCrossSiteOrigin: boolean;
    supportsCredentiallessIframe: boolean;
  },
): ResolvedRendererSelection {
  const fmt = descriptor.representation.format;
  const fallback = BUILTIN_RENDERERS[BUILTIN_RENDERERS.length - 1];
  const reg = BUILTIN_RENDERERS.find((r) => r.formats.includes(fmt)) ?? fallback;

  const serverAndBrowserTier = resolveEffectiveIsolationTier(descriptor, browserCaps);
  // Renderer may only narrow isolation privilege, never widen it
  const narrowedTier =
    ISOLATION_RANK[serverAndBrowserTier] <= ISOLATION_RANK[reg.maxAllowedIsolationTier]
      ? serverAndBrowserTier
      : reg.maxAllowedIsolationTier;

  return {
    renderer: reg,
    effectiveIsolationTier: narrowedTier,
    allowRender: descriptor.allowed_actions.render,
    supportsStructuredEdit: resolveStructuredEditSupport(descriptor, reg),
  };
}

/**
 * Exhaustively dispatches a resolved renderer selection to its registered component factory.
 * Falls back fail-closed to `binary_fallback` if an unknown renderer ID is ever supplied.
 */
export function dispatchPreviewRenderer<TResult>(
  selection: ResolvedRendererSelection,
  handlers: PreviewRendererDispatchTable<TResult>,
): TResult {
  const handler = handlers[selection.renderer.id] ?? handlers.binary_fallback;
  return handler(selection);
}

export function getBuiltinPreviewRenderer(id: BuiltinRendererId): PreviewRendererRegistration {
  return BUILTIN_RENDERERS.find((r) => r.id === id) ?? BUILTIN_RENDERERS[BUILTIN_RENDERERS.length - 1];
}

export function listBuiltinPreviewRenderers(): readonly PreviewRendererRegistration[] {
  return BUILTIN_RENDERERS;
}
