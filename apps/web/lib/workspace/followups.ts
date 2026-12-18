export interface FollowUpSuggestionBlock {
  question?: string;
  options: string[];
}

export interface ParsedAssistantFollowUps {
  cleanedContent: string;
  followUps: FollowUpSuggestionBlock[];
}

const FOLLOWUP_FENCE_RE = /```veronica-followup\s*\n([\s\S]*?)```/gi;

/**
 * Extracts optional structured `veronica-followup` JSON clarification blocks from an assistant
 * message so the Workspace can render interactive one-click follow-up chips beneath the reply.
 * Malformed blocks are left untouched (fail-safe) and bounded to prevent UI spam.
 */
export function extractFollowUpsFromContent(content: string): ParsedAssistantFollowUps {
  if (!content || !content.includes('veronica-followup')) {
    return { cleanedContent: content, followUps: [] };
  }
  const followUps: FollowUpSuggestionBlock[] = [];
  const cleanedContent = content
    .replace(FOLLOWUP_FENCE_RE, (fullMatch, rawJson: string) => {
      try {
        const parsed = JSON.parse(rawJson.trim()) as Record<string, unknown>;
        if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
          return fullMatch;
        }
        const rawOpts = parsed.options;
        if (!Array.isArray(rawOpts)) {
          return fullMatch;
        }
        const opts = rawOpts
          .filter((x): x is string => typeof x === 'string' && x.trim().length > 0)
          .map((x) => x.trim().slice(0, 120))
          .slice(0, 6);
        if (opts.length === 0) {
          return fullMatch;
        }
        const q = typeof parsed.question === 'string' && parsed.question.trim() ? parsed.question.trim().slice(0, 180) : undefined;
        followUps.push({ question: q, options: opts });
        return '';
      } catch {
        return fullMatch;
      }
    })
    .trim();

  return { cleanedContent, followUps };
}
