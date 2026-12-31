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

const FOLDED_PAGE_PATH =
  'M4.9 2h7.1l4.5 4.5v10.1a1.4 1.4 0 0 1-1.4 1.4H4.9a1.4 1.4 0 0 1-1.4-1.4V3.4A1.4 1.4 0 0 1 4.9 2Z';
const FOLDED_CORNER_PATH = 'M12 2v3.3a1.2 1.2 0 0 0 1.2 1.2h3.3L12 2Z';

function FoldedDocBadge({
  label,
  fontSize = 6,
  y = 14.5,
  letterSpacing = '-0.25',
  className,
}: {
  label: string;
  fontSize?: number;
  y?: number;
  letterSpacing?: string;
  className?: string;
}) {
  return (
    <svg
      viewBox="0 0 20 20"
      fill="none"
      aria-hidden="true"
      className={cn('size-4 shrink-0 text-muted-foreground', className)}
    >
      <path
        d={FOLDED_PAGE_PATH}
        fill="currentColor"
        fillOpacity="0.06"
        stroke="currentColor"
        strokeOpacity="0.72"
        strokeWidth="1.2"
        strokeLinejoin="round"
      />
      <path
        d={FOLDED_CORNER_PATH}
        fill="currentColor"
        fillOpacity="0.18"
        stroke="currentColor"
        strokeOpacity="0.55"
        strokeWidth="1"
        strokeLinejoin="round"
      />
      <text
        x="10"
        y={y}
        textAnchor="middle"
        fill="currentColor"
        fontSize={fontSize}
        fontWeight="700"
        fontFamily="ui-sans-serif, -apple-system, BlinkMacSystemFont, sans-serif"
        letterSpacing={letterSpacing}
      >
        {label}
      </text>
    </svg>
  );
}

/**
 * Monochrome, silhouette-coded file type icon harmonized with Veronica's neutral
 * design system across Sandbox Explorer, Preview Header, Artifacts Panel, Library, and Public Share.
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
  const cls = cn('size-4 shrink-0 text-muted-foreground', className);

  switch (kind) {
    case 'pdf':
      return <FoldedDocBadge label="PDF" fontSize={4.8} y={14.2} letterSpacing="-0.25" className={cls} />;
    case 'word':
      return <FoldedDocBadge label="W" fontSize={7.4} y={14.9} letterSpacing="-0.2" className={cls} />;
    case 'ppt':
      return <FoldedDocBadge label="P" fontSize={7.8} y={15} letterSpacing="-0.2" className={cls} />;
    case 'excel':
      return <FoldedDocBadge label="X" fontSize={7.8} y={15} letterSpacing="-0.2" className={cls} />;
    case 'csv':
      return (
        <svg viewBox="0 0 20 20" fill="none" aria-hidden="true" className={cls}>
          <rect
            x="2.5"
            y="3"
            width="15"
            height="14"
            rx="2.2"
            fill="currentColor"
            fillOpacity="0.06"
            stroke="currentColor"
            strokeOpacity="0.72"
            strokeWidth="1.2"
          />
          <path d="M2.5 5.2A2.2 2.2 0 0 1 4.7 3h10.6a2.2 2.2 0 0 1 2.2 2.2v2.1h-15V5.2Z" fill="currentColor" fillOpacity="0.16" />
          <path
            d="M2.5 7.3h15M2.5 11.7h15M7.5 7.3V17M12.5 7.3V17"
            stroke="currentColor"
            strokeOpacity="0.65"
            strokeWidth="1.1"
          />
        </svg>
      );
    case 'markdown':
      return (
        <svg viewBox="0 0 20 20" fill="none" aria-hidden="true" className={cls}>
          <rect
            x="2.2"
            y="3.5"
            width="15.6"
            height="13"
            rx="2.2"
            fill="currentColor"
            fillOpacity="0.06"
            stroke="currentColor"
            strokeOpacity="0.72"
            strokeWidth="1.2"
          />
          <path
            d="M4.6 13.1V6.9h1.4l1.8 2.6L9.6 6.9H11v6.2H9.65V9.2L7.8 11.8 5.95 9.2v3.9H4.6Z"
            fill="currentColor"
          />
          <path
            d="M13.7 6.9v3.4h1.35l-2 2.8-2-2.8h1.35V6.9h1.3Z"
            fill="currentColor"
            fillOpacity="0.85"
          />
        </svg>
      );
    case 'html':
      return <FoldedDocBadge label="HTM" fontSize={4.6} y={14.2} letterSpacing="-0.3" className={cls} />;
    case 'svg':
      return (
        <svg viewBox="0 0 20 20" fill="none" aria-hidden="true" className={cls}>
          <rect
            x="2.5"
            y="2.5"
            width="15"
            height="15"
            rx="2.4"
            fill="currentColor"
            fillOpacity="0.06"
            stroke="currentColor"
            strokeOpacity="0.72"
            strokeWidth="1.2"
          />
          <path
            d="M6.2 13.8C6.2 9.4 13.8 10.6 13.8 6.2"
            stroke="currentColor"
            strokeOpacity="0.75"
            strokeWidth="1.35"
            strokeLinecap="round"
          />
          <circle cx="6.2" cy="13.8" r="1.5" fill="currentColor" />
          <circle cx="13.8" cy="6.2" r="1.5" fill="currentColor" />
          <rect x="8.9" y="8.9" width="2.2" height="2.2" rx="0.45" fill="currentColor" fillOpacity="0.7" />
        </svg>
      );
    case 'image':
      return (
        <svg viewBox="0 0 20 20" fill="none" aria-hidden="true" className={cls}>
          <rect
            x="2.5"
            y="3"
            width="15"
            height="14"
            rx="2.2"
            fill="currentColor"
            fillOpacity="0.06"
            stroke="currentColor"
            strokeOpacity="0.72"
            strokeWidth="1.2"
          />
          <circle cx="7" cy="7.3" r="1.35" fill="currentColor" fillOpacity="0.82" />
          <path
            d="M3.9 15.1l3.5-4 2.45 2.55 2.1-2.25 4.15 3.7H3.9Z"
            fill="currentColor"
            fillOpacity="0.42"
            stroke="currentColor"
            strokeOpacity="0.82"
            strokeWidth="0.9"
            strokeLinejoin="round"
          />
        </svg>
      );
    case 'video':
      return (
        <svg viewBox="0 0 20 20" fill="none" aria-hidden="true" className={cls}>
          <rect
            x="2.2"
            y="3.2"
            width="15.6"
            height="13.6"
            rx="2.4"
            fill="currentColor"
            fillOpacity="0.06"
            stroke="currentColor"
            strokeOpacity="0.72"
            strokeWidth="1.2"
          />
          <path
            d="M8.35 7l5.3 3-5.3 3V7Z"
            fill="currentColor"
            stroke="currentColor"
            strokeWidth="0.6"
            strokeLinejoin="round"
          />
        </svg>
      );
    case 'audio':
      return (
        <svg viewBox="0 0 20 20" fill="none" aria-hidden="true" className={cls}>
          <rect
            x="2.5"
            y="2.5"
            width="15"
            height="15"
            rx="2.6"
            fill="currentColor"
            fillOpacity="0.06"
            stroke="currentColor"
            strokeOpacity="0.72"
            strokeWidth="1.2"
          />
          <path
            d="M8.8 13.3V7.3l4.9-1.1v5.7"
            stroke="currentColor"
            strokeWidth="1.35"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <circle cx="7.4" cy="13.5" r="1.45" fill="currentColor" />
          <circle cx="12.3" cy="12.2" r="1.45" fill="currentColor" />
        </svg>
      );
    case 'json':
      return <FoldedDocBadge label="{ }" fontSize={6.2} y={14.3} letterSpacing="-0.35" className={cls} />;
    case 'yaml':
      return <FoldedDocBadge label="YML" fontSize={4.6} y={14.2} letterSpacing="-0.3" className={cls} />;
    case 'python':
      return <FoldedDocBadge label="PY" fontSize={6.1} y={14.5} letterSpacing="-0.25" className={cls} />;
    case 'typescript':
      return <FoldedDocBadge label="TS" fontSize={6.1} y={14.5} letterSpacing="-0.25" className={cls} />;
    case 'javascript':
      return <FoldedDocBadge label="JS" fontSize={6.1} y={14.5} letterSpacing="-0.25" className={cls} />;
    case 'go':
      return <FoldedDocBadge label="GO" fontSize={5.9} y={14.5} letterSpacing="-0.25" className={cls} />;
    case 'shell':
      return <FoldedDocBadge label="&gt;_" fontSize={6.2} y={14.3} letterSpacing="-0.2" className={cls} />;
    case 'code':
      return <FoldedDocBadge label="&lt;/&gt;" fontSize={5.4} y={14.3} letterSpacing="-0.35" className={cls} />;
    case 'archive':
      return <FoldedDocBadge label="ZIP" fontSize={4.9} y={14.2} letterSpacing="-0.2" className={cls} />;
    case 'binary':
      return <FoldedDocBadge label="01" fontSize={6.2} y={14.5} letterSpacing="-0.2" className={cls} />;
    case 'text':
    default:
      return (
        <svg viewBox="0 0 20 20" fill="none" aria-hidden="true" className={cls}>
          <path
            d={FOLDED_PAGE_PATH}
            fill="currentColor"
            fillOpacity="0.06"
            stroke="currentColor"
            strokeOpacity="0.72"
            strokeWidth="1.2"
            strokeLinejoin="round"
          />
          <path
            d={FOLDED_CORNER_PATH}
            fill="currentColor"
            fillOpacity="0.18"
            stroke="currentColor"
            strokeOpacity="0.55"
            strokeWidth="1"
            strokeLinejoin="round"
          />
          <path
            d="M6.4 9.8h7.2M6.4 12.4h7.2M6.4 15h4.6"
            stroke="currentColor"
            strokeOpacity="0.82"
            strokeWidth="1.25"
            strokeLinecap="round"
          />
        </svg>
      );
  }
}
