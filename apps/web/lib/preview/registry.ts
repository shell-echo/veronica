/**
 * Typed lazy PreviewRendererRegistry enforcing privilege narrowing only.
 *
 * Only trusted built-in renderers may execute in the Studio host page.
 * Renderers may narrow isolation/capabilities relative to the server descriptor,
 * never widen them.
 */

import {
  resolveEffectiveIsolationTier,
  type IsolationTier,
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
  supportsStructuredEdit: boolean;
}

const ISOLATION_RANK: Record<IsolationTier, number> = {
  trusted_ui: 0,
  media_element: 1,
  static_sandbox_iframe: 2,
  isolated_origin_iframe: 3,
  office_engine_frame: 4,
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
    supportsStructuredEdit: false,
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
  };
}

export function listBuiltinPreviewRenderers(): readonly PreviewRendererRegistration[] {
  return BUILTIN_RENDERERS;
}
