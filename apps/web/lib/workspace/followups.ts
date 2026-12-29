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

export interface PostDeliveryHintInput {
  filename?: string;
  media_type?: string;
}

/**
 * Derive calm, task-grounded follow-up suggestions matching newly delivered artifacts or
 * analytical outputs when the model did not emit an explicit `veronica-followup` block.
 */
export function buildContextualPostDeliverySuggestions(
  deliveries: readonly PostDeliveryHintInput[],
  assistantText: string,
  locale: 'zh-CN' | 'en',
): string[] {
  const isZh = locale === 'zh-CN';
  const names = deliveries.map((d) => (d.filename || '').toLowerCase());
  const types = deliveries.map((d) => (d.media_type || '').toLowerCase());

  const hasSpreadsheet =
    names.some((n) => /\.(xlsx|xls|csv|tsv|ods)$/.test(n)) ||
    types.some((m) => m.includes('spreadsheet') || m.includes('csv'));
  const hasHtml =
    names.some((n) => /\.(html|htm)$/.test(n)) ||
    types.some((m) => m.includes('text/html'));
  const hasDocument =
    names.some((n) => /\.(md|docx|pdf|pptx|txt)$/.test(n)) ||
    types.some((m) => m.includes('markdown') || m.includes('pdf') || m.includes('wordprocessingml'));
  const hasImage =
    names.some((n) => /\.(png|jpe?g|webp|svg)$/.test(n)) ||
    types.some((m) => m.startsWith('image/'));
  const hasCode = names.some((n) => /\.(py|ts|tsx|js|jsx|go|sql|sh)$/.test(n));

  // When a turn paused/finished without delivering files (or explicitly left planned outputs ungenerated), offer continue chips.
  if (
    /(?:未完成|还没有生成|尚未.{0,8}生成|目前没有可交付|如果你希望我继续|未能?生成|步数用尽|下一轮补充|not yet generated|unable to finish|reply.*continue|out of steps)/i.test(
      assistantText,
    ) &&
    (deliveries.length === 0 || /(?:步数用尽|下一轮补充|未能?生成|out of steps)/i.test(assistantText))
  ) {
    return isZh
      ? ['继续完成剩余步骤并交付文件', '先输出精简可用版本并发布']
      : ['Continue and deliver the files', 'Deliver a concise working version first'];
  }

  if (hasSpreadsheet) {
    return isZh
      ? ['核查工作簿公式与异常值', '提炼一页管理层经营摘要', '补充关键指标对比图表']
      : ['Audit workbook formulas & outliers', 'Draft a one-page executive brief', 'Add comparative KPI charts'];
  }
  if (hasHtml) {
    return isZh
      ? ['优化窄屏布局与交互边界', '补充筛选与数据导出能力', '核查离线静态预览兼容性']
      : ['Refine responsive layout & interactions', 'Add filtering and data export', 'Verify static sandbox compatibility'];
  }
  if (hasDocument) {
    return isZh
      ? ['提炼核心结论与行动清单', '复核引用来源与数据口径', '整理为高管汇报要点']
      : ['Extract key takeaways & action items', 'Verify citations and source metrics', 'Condense into executive talking points'];
  }
  if (hasImage) {
    return isZh
      ? ['补充配套数据解读说明', '调整配色与标注细节']
      : ['Add companion data commentary', 'Refine chart labels and contrast'];
  }
  if (hasCode) {
    return isZh
      ? ['补充边界用例与回归测试', '整理使用说明与参数文档']
      : ['Add edge-case regression tests', 'Document usage and parameters'];
  }

  // Fallback for substantial research/analysis replies without file artifacts
  if (assistantText.trim().length >= 600) {
    return isZh
      ? ['整理为可交付的 Markdown / HTML 报告', '提炼关键风险与后续行动项']
      : ['Export as a deliverable Markdown/HTML report', 'Summarize key risks and next actions'];
  }
  return [];
}
