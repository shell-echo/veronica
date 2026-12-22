import type { ExecutionStepItem } from './toolPresentation';

/**
 * Copy plain/Markdown text to the system clipboard with an execCommand fallback
 * for non-secure (plain HTTP LAN) or restricted browser contexts.
 */
export async function copyTextToClipboard(text: string): Promise<boolean> {
  if (!text) return false;
  try {
    if (typeof navigator !== 'undefined' && navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch {
    // Fall through to legacy textarea selection copy
  }
  if (typeof document === 'undefined' || !document.body) return false;
  try {
    const textarea = document.createElement('textarea');
    textarea.value = text;
    textarea.setAttribute('readonly', '');
    textarea.style.position = 'fixed';
    textarea.style.top = '-9999px';
    textarea.style.left = '-9999px';
    textarea.style.opacity = '0';
    document.body.appendChild(textarea);
    textarea.focus();
    textarea.select();
    textarea.setSelectionRange(0, textarea.value.length);
    const ok = typeof document.execCommand === 'function' ? document.execCommand('copy') : false;
    document.body.removeChild(textarea);
    return ok;
  } catch {
    return false;
  }
}

/**
 * Build copyable text for an assistant turn. Prefers clean Markdown prose;
 * falls back to a concise structured summary of executed tool steps when the
 * turn only produced tool activity.
 */
export function buildAssistantCopyText(cleanedReply: string, steps: ExecutionStepItem[]): string {
  const trimmed = cleanedReply.trim();
  if (trimmed) return trimmed;
  if (!steps || steps.length === 0) return '';
  return steps
    .map((s, idx) => {
      const head = `${idx + 1}. [${s.status}] ${s.toolName}${s.argsPreview ? ` (${s.argsPreview})` : ''}`;
      return s.summary ? `${head}\n   ${s.summary}` : head;
    })
    .join('\n');
}

/**
 * Trigger a client-side download of a Markdown reply.
 */
export function downloadMarkdownReply(content: string, filename: string): boolean {
  if (!content.trim() || typeof document === 'undefined' || typeof Blob === 'undefined') return false;
  try {
    const blob = new Blob([content], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename.endsWith('.md') ? filename : `${filename}.md`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    return true;
  } catch {
    return false;
  }
}
