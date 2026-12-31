/**
 * Two-tier governed Session Title Generation:
 * 1. Instant deterministic semantic distiller (zero latency, strips project/skill preambles,
 *    sandbox paths, polite filler, and delivery instructions).
 * 2. Governed LLM title generation via `POST /api/tenant/agent/turns` (stateless, tool-free,
 *    BP03-budgeted) with strict output sanitization and automatic fallback to Tier 1.
 */

import { apiJson } from '../studioApi.ts';
import { extractDisplayUserPrompt } from './skillPromptDisplay.ts';

export type SessionTitleSource = 'manual' | 'ai' | 'heuristic';

const MAX_CJK_TITLE_LEN = 24;
const MAX_LATIN_TITLE_LEN = 52;
const PROJECT_CTX_BLOCK_RE = /^\[项目上下文：[^\]]+\][\s\S]*?(?:\n{2,}(?!项目指令：|项目参考资料：)|$)/;
const SKILL_PREFIX_RE = /^(?:\/[a-z0-9_-]+\s+|\[(?:skill|技能)[^\]]*\]\s*)/i;
const SANDBOX_PATH_RE = /`?\/mnt\/user-data\/(?:outputs|workspace|uploads)\/[^\s，。；,;)）"'`]*`?/gi;
const DELIVERY_TAIL_RE =
  /(?:[，,。；;]?\s*(?:保存为|保存到|输出到|导出为|并通过|并调用|然后调用|要求每页|请确保|最终通过|并交付)[\s\S]*$)/i;
const CN_FILLER_PREFIX_RE =
  /^(?:你好[，,！!\s]*|请问[，,\s]*|麻烦(?:你|帮我)?|请(?:你)?(?:帮我|为我|给我)?|帮我(?:去)?|能否(?:帮我)?|可以(?:帮我)?|我想(?:让你)?|我需要(?:你)?|在\s*)\s*/;
const EN_FILLER_PREFIX_RE =
  /^(?:hi[,\s!]+|hello[,\s!]+|please\s+|can you\s+|could you\s+|help me\s+(?:to\s+)?|i want you to\s+|i need you to\s+)/i;

function isMostlyCjk(text: string): boolean {
  const cjk = (text.match(/[\u4e00-\u9fff]/g) ?? []).length;
  return cjk >= 3 || cjk * 3 >= text.length;
}

/**
 * Strip markdown, quotes, prefixes (`标题：`, `Title:`), and enforce clean length bounds.
 */
export function sanitizeGeneratedTitle(raw: string): string {
  if (!raw || typeof raw !== 'string') return '';
  let line = raw
    .replace(/\r/g, '\n')
    .split('\n')
    .map((l) => l.trim())
    .find((l) => Boolean(l)) ?? '';

  line = line
    .replace(/^#+\s*/, '')
    .replace(/^(?:会话标题|对话标题|标题|title|session title)\s*[:：]\s*/i, '')
    .replace(/^\*\*|\*\*$/g, '')
    .replace(/^["'“”‘’「」『』《》`]+|["'“”‘’「」『』《》`]+$/g, '')
    .replace(/\s+/g, ' ')
    .replace(/[。！？!?,，；;：:…]+$/, '')
    .trim();

  if (!line) return '';
  // Reject JSON/code or error fragments masquerading as titles
  if (line.startsWith('{') || line.startsWith('[') || line.startsWith('```')) return '';

  const maxLen = isMostlyCjk(line) ? MAX_CJK_TITLE_LEN : MAX_LATIN_TITLE_LEN;
  if (line.length <= maxLen) return line;
  if (isMostlyCjk(line)) {
    return line.slice(0, maxLen).replace(/[，,、；;：:\s]+$/, '');
  }
  const clipped = line.slice(0, maxLen);
  const lastSpace = clipped.lastIndexOf(' ');
  return (lastSpace >= Math.floor(maxLen * 0.6) ? clipped.slice(0, lastSpace) : clipped).trim();
}

/**
 * Strip injected project/skill preambles so we extract the actual user intent.
 */
export function extractCoreUserPrompt(rawPrompt: string): string {
  let text = String(rawPrompt || '').replace(/\r\n/g, '\n').trim();
  if (!text) return '';

  // Remove `[项目上下文：...]` preamble block when followed by the real user message
  if (text.startsWith('[项目上下文：')) {
    const blocks = text.split(/\n{2,}/);
    const filtered: string[] = [];
    for (const blk of blocks) {
      const trimmed = blk.trim();
      if (
        trimmed.startsWith('[项目上下文：') ||
        trimmed.startsWith('项目指令：') ||
        trimmed.startsWith('项目参考资料：')
      ) {
        continue;
      }
      filtered.push(trimmed);
    }
    if (filtered.length > 0) {
      text = filtered.join('\n');
    } else {
      text = text.replace(PROJECT_CTX_BLOCK_RE, '').trim();
    }
  }

  text = extractDisplayUserPrompt(text);
  text = text.replace(SKILL_PREFIX_RE, '').trim();
  return text;
}

/**
 * Tier 1: Deterministic instant semantic title distillation (zero latency, offline-safe).
 */
export function distillSemanticSessionTitle(userPrompt: string, assistantReply?: string): string {
  const core = extractCoreUserPrompt(userPrompt);
  if (!core) return '';

  // Work on the first meaningful sentence/line
  let candidate = core
    .split('\n')
    .map((l) => l.trim())
    .find((l) => Boolean(l)) ?? core;

  // Strip sandbox output paths & delivery boilerplate
  candidate = candidate.replace(SANDBOX_PATH_RE, ' ');
  const withoutTail = candidate.replace(DELIVERY_TAIL_RE, '').trim();
  if (withoutTail.length >= 4) {
    candidate = withoutTail;
  }

  // Strip polite filler prefixes (up to 2 passes for compound fillers like "请帮我制作一份")
  for (let i = 0; i < 2; i += 1) {
    const next = candidate
      .replace(CN_FILLER_PREFIX_RE, '')
      .replace(EN_FILLER_PREFIX_RE, '')
      .replace(/^(?:在\s+)?(?:生成|制作|写|创建|整理|编写)(?:一份|一个|一篇)?\s*(?:\d+\s*[页份个篇条段项]的?)?\s*/u, '')
      .trim();
    if (next.length >= 4 && next !== candidate) {
      candidate = next;
    } else {
      break;
    }
  }

  // Keep only the primary clause if punctuated early with a clean natural break
  const firstClause = candidate.split(/[。！？!?\n]/)[0]?.trim() ?? candidate;
  if (firstClause.length >= 4) {
    candidate = firstClause;
  }

  const cleaned = sanitizeGeneratedTitle(candidate);
  if (cleaned) return cleaned;

  // Fallback to assistant first heading if user prompt was only a path/attachment
  if (assistantReply) {
    const heading = assistantReply.match(/^#+\s+(.+)$/m)?.[1];
    if (heading) {
      const hClean = sanitizeGeneratedTitle(heading);
      if (hClean) return hClean;
    }
  }
  return sanitizeGeneratedTitle(core) || core.slice(0, 24).trim();
}

export interface GenerateLlmTitleParams {
  grantId: string;
  model?: string;
  csrfToken?: string;
  locale: 'zh-CN' | 'en';
  userPrompt: string;
  assistantReply?: string;
}

export interface GenerateLlmTitleResult {
  title: string;
  source: 'ai' | 'heuristic';
}

/**
 * Tier 2: Governed LLM session title generation via `POST /api/tenant/agent/turns`.
 * Automatically falls back to Tier 1 semantic distillation on any error or budget constraint.
 */
export async function generateSessionTitleWithLlm(
  params: GenerateLlmTitleParams,
): Promise<GenerateLlmTitleResult> {
  const fallback = distillSemanticSessionTitle(params.userPrompt, params.assistantReply);
  const coreUser = extractCoreUserPrompt(params.userPrompt).slice(0, 800);
  if (!coreUser || !params.grantId.trim()) {
    return { title: fallback, source: 'heuristic' };
  }

  const assistantSnippet = (params.assistantReply ?? '').replace(/\s+/g, ' ').trim().slice(0, 400);
  const preferZh = /[\u4e00-\u9fff]/.test(coreUser) || params.locale === 'zh-CN';
  const systemInstruction = preferZh
    ? '你是一个对话标题生成器。根据用户的核心诉求（可参考助手回复），生成一个极简、准确、自然的中文会话标题（6 到 16 个汉字，保留核心主题或产物类型）。不要包含引号、书名号、句号、文件路径或“标题：”前缀，只输出标题本身。'
    : 'You are a concise conversation title generator. Produce a clear 3 to 7 word title summarizing the user request. Output ONLY the plain title with no quotes, trailing punctuation, file paths, or prefixes.';

  const userPayload = assistantSnippet
    ? `User request:\n${coreUser}\n\nAssistant summary:\n${assistantSnippet}`
    : `User request:\n${coreUser}`;

  const workOrderId = `title_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;

  try {
    const res = await apiJson<{ response?: { content?: string }; content?: string }>(
      '/api/tenant/agent/turns',
      {
        method: 'POST',
        csrfToken: params.csrfToken,
        body: {
          grant_id: params.grantId.trim(),
          work_order_id: workOrderId,
          ...(params.model && params.model !== '__auto__' ? { model: params.model } : { auto_route: true }),
          max_tokens: 48,
          temperature: 0.2,
          messages: [
            { role: 'system', content: systemInstruction },
            { role: 'user', content: userPayload },
          ],
        },
      },
    );
    if (!res.ok) {
      return { title: fallback, source: 'heuristic' };
    }
    const rawContent = res.data?.response?.content ?? res.data?.content ?? '';
    const clean = sanitizeGeneratedTitle(rawContent);
    if (clean && clean.length >= 2) {
      return { title: clean, source: 'ai' };
    }
  } catch {
    // Graceful fallback to semantic distillation
  }
  return { title: fallback, source: 'heuristic' };
}
