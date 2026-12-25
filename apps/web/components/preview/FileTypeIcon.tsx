'use client';

import React from 'react';
import { cn } from '@/lib/utils';
import type { PreviewFormat } from '@/lib/preview/contract';

export type ResolvedFileIconKind =
  | 'pdf'
  | 'word'
  | 'ppt'
  | 'excel'
  | 'csv'
  | 'markdown'
  | 'html'
  | 'svg'
  | 'image'
  | 'video'
  | 'audio'
  | 'json'
  | 'yaml'
  | 'python'
  | 'typescript'
  | 'javascript'
  | 'go'
  | 'shell'
  | 'code'
  | 'text'
  | 'archive'
  | 'binary';

export function resolveFileIconKind({
  filename,
  format,
  mediaType,
}: {
  filename?: string;
  format?: PreviewFormat | string;
  mediaType?: string;
}): ResolvedFileIconKind {
  const name = (filename || '').trim().toLowerCase();
  const ext = name.includes('.') ? name.slice(name.lastIndexOf('.') + 1) : '';
  const fmt = (format || '').trim().toLowerCase();
  const mt = (mediaType || '').trim().toLowerCase();

  // Prefer authoritative server-detected PreviewFormat for Office / media / structured types
  if (fmt === 'pdf') return 'pdf';
  if (fmt === 'docx' || fmt === 'odt') return 'word';
  if (fmt === 'pptx' || fmt === 'odp') return 'ppt';
  if (fmt === 'xlsx' || fmt === 'ods') return 'excel';
  if (fmt === 'csv' || fmt === 'tsv') return 'csv';
  if (fmt === 'markdown') return 'markdown';
  if (fmt === 'html') return 'html';
  if (fmt === 'svg') return 'svg';
  if (fmt === 'image') return 'image';
  if (fmt === 'video') return 'video';
  if (fmt === 'audio') return 'audio';
  if (fmt === 'json') return 'json';
  if (fmt === 'yaml') return 'yaml';
  if (fmt === 'binary') {
    if (['zip', 'tar', 'gz', 'tgz', '7z', 'rar', 'bz2', 'xz'].includes(ext)) return 'archive';
    return 'binary';
  }

  // Extension-based consensus matching (also refines `code` / `text` into language-specific icons)
  if (ext === 'pdf' || mt === 'application/pdf') return 'pdf';
  if (['docx', 'doc', 'odt', 'rtf'].includes(ext) || mt.includes('wordprocessingml') || mt === 'application/msword') {
    return 'word';
  }
  if (['pptx', 'ppt', 'odp', 'key'].includes(ext) || mt.includes('presentationml') || mt.includes('powerpoint')) {
    return 'ppt';
  }
  if (['xlsx', 'xls', 'ods'].includes(ext) || mt.includes('spreadsheetml') || mt.includes('ms-excel')) {
    return 'excel';
  }
  if (['csv', 'tsv'].includes(ext) || mt === 'text/csv' || mt === 'text/tab-separated-values') return 'csv';
  if (['md', 'mdx', 'markdown'].includes(ext) || mt === 'text/markdown') return 'markdown';
  if (['html', 'htm'].includes(ext) || mt === 'text/html') return 'html';
  if (ext === 'svg' || mt === 'image/svg+xml') return 'svg';
  if (['png', 'jpg', 'jpeg', 'webp', 'gif', 'bmp', 'ico', 'avif', 'tif', 'tiff'].includes(ext) || mt.startsWith('image/')) {
    return 'image';
  }
  if (['mp4', 'webm', 'mov', 'mkv', 'avi', 'm4v', 'ogv'].includes(ext) || mt.startsWith('video/')) return 'video';
  if (['wav', 'mp3', 'ogg', 'flac', 'm4a', 'aac', 'opus'].includes(ext) || mt.startsWith('audio/')) return 'audio';
  if (['json', 'jsonl', 'ndjson'].includes(ext) || mt === 'application/json') return 'json';
  if (['yaml', 'yml', 'toml', 'ini', 'conf', 'env'].includes(ext) || mt.includes('yaml')) return 'yaml';
  if (ext === 'py' || ext === 'pyi') return 'python';
  if (ext === 'ts' || ext === 'tsx' || ext === 'mts' || ext === 'cts') return 'typescript';
  if (ext === 'js' || ext === 'jsx' || ext === 'mjs' || ext === 'cjs') return 'javascript';
  if (ext === 'go') return 'go';
  if (['sh', 'bash', 'zsh', 'fish'].includes(ext)) return 'shell';
  if (['zip', 'tar', 'gz', 'tgz', '7z', 'rar', 'bz2', 'xz'].includes(ext) || mt.includes('zip') || mt.includes('tar')) {
    return 'archive';
  }
  if (['bin', 'wasm', 'dat', 'exe', 'dll', 'so', 'dylib'].includes(ext) || mt === 'application/octet-stream') {
    return 'binary';
  }
  if (
    fmt === 'code' ||
    ['rs', 'java', 'kt', 'swift', 'c', 'h', 'cpp', 'hpp', 'cs', 'rb', 'php', 'sql', 'css', 'scss', 'less', 'xml', 'dockerfile', 'makefile'].includes(
      ext,
    )
  ) {
    return 'code';
  }
  return 'text';
}

function FoldedDocBadge({
  fill,
  foldFill,
  label,
  labelColor = '#FFFFFF',
  fontSize = 6.2,
  className,
}: {
  fill: string;
  foldFill: string;
  label: string;
  labelColor?: string;
  fontSize?: number;
  className?: string;
}) {
  return (
    <svg viewBox="0 0 20 20" fill="none" aria-hidden="true" className={cn('size-4 shrink-0', className)}>
      <path d="M4.5 2.25h7.25L16.5 7v10.25a1.25 1.25 0 0 1-1.25 1.25H4.75a1.25 1.25 0 0 1-1.25-1.25V3.5A1.25 1.25 0 0 1 4.75 2.25Z" fill={fill} />
      <path d="M11.75 2.25V6a1 1 0 0 0 1 1h3.75l-4.75-4.75Z" fill={foldFill} />
      <text
        x="10"
        y="14.3"
        textAnchor="middle"
        fill={labelColor}
        fontSize={fontSize}
        fontWeight="800"
        fontFamily="ui-sans-serif, -apple-system, BlinkMacSystemFont, sans-serif"
        letterSpacing="-0.25"
      >
        {label}
      </text>
    </svg>
  );
}

/**
 * Industry-consensus, color-coded file type icon used consistently across
 * Sandbox Explorer, Preview Header, Artifacts Panel, Library, and Public Share.
 */
export function FileTypeIcon({
  filename,
  format,
  mediaType,
  className,
}: {
  filename?: string;
  format?: PreviewFormat | string;
  mediaType?: string;
  className?: string;
}) {
  const kind = resolveFileIconKind({ filename, format, mediaType });
  const cls = cn('size-4 shrink-0', className);

  switch (kind) {
    case 'pdf':
      return <FoldedDocBadge fill="#E53935" foldFill="#B71C1C" label="PDF" fontSize={5.1} className={cls} />;
    case 'word':
      return <FoldedDocBadge fill="#2563EB" foldFill="#1D4ED8" label="W" fontSize={8.2} className={cls} />;
    case 'ppt':
      return <FoldedDocBadge fill="#EA580C" foldFill="#C2410C" label="P" fontSize={8.4} className={cls} />;
    case 'excel':
      return <FoldedDocBadge fill="#16A34A" foldFill="#15803D" label="X" fontSize={8.4} className={cls} />;
    case 'csv':
      return (
        <svg viewBox="0 0 20 20" fill="none" aria-hidden="true" className={cls}>
          <rect x="2.5" y="3" width="15" height="14" rx="2.2" fill="#0D9488" />
          <path d="M2.5 7.2h15M2.5 11.4h15M7.5 7.2V17M12.5 7.2V17" stroke="#CCFBF1" strokeWidth="1.25" />
          <path d="M4.5 5.1h11" stroke="#FFFFFF" strokeWidth="1.4" strokeLinecap="round" />
        </svg>
      );
    case 'markdown':
      return (
        <svg viewBox="0 0 20 20" fill="none" aria-hidden="true" className={cls}>
          <rect x="2.2" y="3.5" width="15.6" height="13" rx="2.2" fill="#0284C7" />
          <path d="M4.8 13.2V6.8h1.5l1.95 2.7 1.95-2.7h1.5v6.4h-1.4V9.1l-2.05 2.75L6.2 9.1v4.1H4.8Z" fill="#FFFFFF" />
          <path d="M14.3 6.8v3.7h1.4l-2.1 2.7-2.1-2.7h1.4V6.8h1.4Z" fill="#BAE6FD" />
        </svg>
      );
    case 'html':
      return <FoldedDocBadge fill="#F97316" foldFill="#C2410C" label="&lt;/&gt;" fontSize={5.8} className={cls} />;
    case 'svg':
      return (
        <svg viewBox="0 0 20 20" fill="none" aria-hidden="true" className={cls}>
          <rect x="2.5" y="2.5" width="15" height="15" rx="2.4" fill="#D97706" />
          <path d="M6 14C6 9.5 14 10.5 14 6" stroke="#FEF3C7" strokeWidth="1.5" strokeLinecap="round" />
          <circle cx="6" cy="14" r="1.7" fill="#FFFFFF" />
          <circle cx="14" cy="6" r="1.7" fill="#FFFFFF" />
          <rect x="8.8" y="8.8" width="2.4" height="2.4" rx="0.5" fill="#FDE68A" />
        </svg>
      );
    case 'image':
      return (
        <svg viewBox="0 0 20 20" fill="none" aria-hidden="true" className={cls}>
          <rect x="2.5" y="3" width="15" height="14" rx="2.2" fill="#0891B2" />
          <circle cx="7" cy="7.3" r="1.5" fill="#FEF08A" />
          <path d="M3.8 14.8l3.7-4.1 2.6 2.7 2.2-2.4 3.9 3.8H3.8Z" fill="#ECFEFF" />
        </svg>
      );
    case 'video':
      return (
        <svg viewBox="0 0 20 20" fill="none" aria-hidden="true" className={cls}>
          <rect x="2.2" y="3.2" width="15.6" height="13.6" rx="2.4" fill="#7C3AED" />
          <path d="M8.3 6.9l5.5 3.1-5.5 3.1V6.9Z" fill="#FFFFFF" />
        </svg>
      );
    case 'audio':
      return (
        <svg viewBox="0 0 20 20" fill="none" aria-hidden="true" className={cls}>
          <rect x="2.5" y="2.5" width="15" height="15" rx="3" fill="#DB2777" />
          <path
            d="M8.7 13.4V7.3l5-1.1v5.8"
            stroke="#FFFFFF"
            strokeWidth="1.45"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <circle cx="7.3" cy="13.6" r="1.55" fill="#FFFFFF" />
          <circle cx="12.3" cy="12.3" r="1.55" fill="#FFFFFF" />
        </svg>
      );
    case 'json':
      return <FoldedDocBadge fill="#CA8A04" foldFill="#A16207" label="{ }" fontSize={7.2} className={cls} />;
    case 'yaml':
      return <FoldedDocBadge fill="#E11D48" foldFill="#BE123C" label="YML" fontSize={4.9} className={cls} />;
    case 'python':
      return <FoldedDocBadge fill="#2563EB" foldFill="#1E40AF" label="PY" labelColor="#FDE047" fontSize={6.5} className={cls} />;
    case 'typescript':
      return <FoldedDocBadge fill="#3178C6" foldFill="#1E4E8C" label="TS" fontSize={6.5} className={cls} />;
    case 'javascript':
      return <FoldedDocBadge fill="#EAB308" foldFill="#CA8A04" label="JS" labelColor="#18181B" fontSize={6.6} className={cls} />;
    case 'go':
      return <FoldedDocBadge fill="#00ADD8" foldFill="#0284C7" label="GO" fontSize={6.3} className={cls} />;
    case 'shell':
      return <FoldedDocBadge fill="#15803D" foldFill="#166534" label="&gt;_" fontSize={6.8} className={cls} />;
    case 'code':
      return <FoldedDocBadge fill="#4F46E5" foldFill="#3730A3" label="&lt;/&gt;" fontSize={5.8} className={cls} />;
    case 'archive':
      return <FoldedDocBadge fill="#B45309" foldFill="#92400E" label="ZIP" fontSize={5.2} className={cls} />;
    case 'binary':
      return <FoldedDocBadge fill="#52525B" foldFill="#3F3F46" label="01" fontSize={6.8} className={cls} />;
    case 'text':
    default:
      return (
        <svg viewBox="0 0 20 20" fill="none" aria-hidden="true" className={cls}>
          <path d="M4.5 2.25h7.25L16.5 7v10.25a1.25 1.25 0 0 1-1.25 1.25H4.75a1.25 1.25 0 0 1-1.25-1.25V3.5A1.25 1.25 0 0 1 4.75 2.25Z" fill="#64748B" />
          <path d="M11.75 2.25V6a1 1 0 0 0 1 1h3.75l-4.75-4.75Z" fill="#475569" />
          <path d="M6.4 10h7.2M6.4 12.6h7.2M6.4 15.2h4.8" stroke="#F1F5F9" strokeWidth="1.25" strokeLinecap="round" />
        </svg>
      );
  }
}
